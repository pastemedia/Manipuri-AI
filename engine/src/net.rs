//! MTK1 weights are row-wise signed int8, each with a little-endian f32 scale.
//! The decoder caches self-attention and encoder keys/values for one section.
use super::Header;

type Row = Vec<f32>;
type Rows = Vec<Row>;
type Result<T> = std::result::Result<T, &'static str>;

struct Matrix {
    scales: Row,
    bytes: Vec<u8>,
    width: usize,
}

struct Reader<'a>(&'a [u8]);

impl Reader<'_> {
    fn take(&mut self, n: usize) -> Result<&[u8]> {
        let (a, b) = self.0.split_at_checked(n).ok_or("Truncated weights")?;
        self.0 = b;
        Ok(a)
    }
    fn matrix(&mut self, rows: usize, width: usize) -> Result<Matrix> {
        let scales: Row = self
            .take(rows * 4)?
            .as_chunks::<4>()
            .0
            .iter()
            .map(|x| f32::from_le_bytes([x[0], x[1], x[2], x[3]]))
            .collect();
        if scales
            .iter()
            .any(|s| !s.is_finite() || *s <= 0. || *s > 10.)
        {
            return Err("Invalid quantization scale");
        }
        Ok(Matrix {
            scales,
            bytes: self.take(rows * width)?.to_vec(),
            width,
        })
    }
    fn attention(&mut self, d: usize) -> Result<Attention> {
        Ok(Attention {
            q: self.matrix(d, d)?,
            k: self.matrix(d, d)?,
            v: self.matrix(d, d)?,
            out: self.matrix(d, d)?,
        })
    }
    fn block(&mut self, d: usize, decoder: bool) -> Result<Block> {
        Ok(Block {
            att: self.attention(d)?,
            cross: if decoder {
                Some(self.attention(d)?)
            } else {
                None
            },
            up: self.matrix(4 * d, d)?,
            down: self.matrix(d, 4 * d)?,
        })
    }
}

impl Matrix {
    fn row(&self, i: usize) -> Row {
        self.bytes[i * self.width..(i + 1) * self.width]
            .iter()
            .map(|v| *v as i8 as f32 * self.scales[i])
            .collect()
    }
    fn apply(&self, x: &[f32]) -> Row {
        self.bytes
            .chunks_exact(self.width)
            .zip(&self.scales)
            .map(|(w, s)| {
                w.iter()
                    .zip(x)
                    .map(|(a, b)| *a as i8 as f32 * b)
                    .sum::<f32>()
                    * s
            })
            .collect()
    }
}

fn norm(x: &[f32]) -> Row {
    let mean = x.iter().sum::<f32>() / x.len() as f32;
    let var = x.iter().map(|v| (v - mean) * (v - mean)).sum::<f32>() / x.len() as f32;
    let inv = 1. / (var + 1e-5).sqrt();
    x.iter().map(|v| (v - mean) * inv).collect()
}

fn add(x: &mut [f32], y: &[f32]) {
    for (a, b) in x.iter_mut().zip(y) {
        *a += b;
    }
}

#[derive(Default)]
struct Cache {
    k: Rows,
    v: Rows,
}
struct Attention {
    q: Matrix,
    k: Matrix,
    v: Matrix,
    out: Matrix,
}

impl Attention {
    fn append(&self, x: &[f32], cache: &mut Cache) {
        cache.k.push(self.k.apply(x));
        cache.v.push(self.v.apply(x));
    }
    fn keys(&self, x: &Rows) -> Cache {
        let mut cache = Cache::default();
        for row in x {
            self.append(row, &mut cache);
        }
        cache
    }
    fn attend(&self, x: &[f32], cache: &Cache) -> Row {
        let q = self.q.apply(x);
        let mut y = vec![0.; q.len()];
        let dim = q.len() / 4;
        let inv = 1. / (dim as f32).sqrt();
        for start in (0..q.len()).step_by(dim) {
            let range = start..start + dim;
            let mut scores: Row = cache
                .k
                .iter()
                .map(|k| {
                    q[range.clone()]
                        .iter()
                        .zip(&k[range.clone()])
                        .map(|(a, b)| a * b)
                        .sum::<f32>()
                        * inv
                })
                .collect();
            let max = scores.iter().copied().fold(f32::NEG_INFINITY, f32::max);
            scores.iter_mut().for_each(|s| *s = (*s - max).exp());
            let sum = scores.iter().sum::<f32>();
            for (s, v) in scores.iter().zip(&cache.v) {
                for (o, val) in y[range.clone()].iter_mut().zip(&v[range.clone()]) {
                    *o += s / sum * val;
                }
            }
        }
        self.out.apply(&y)
    }
}

struct Block {
    att: Attention,
    cross: Option<Attention>,
    up: Matrix,
    down: Matrix,
}
impl Block {
    fn feed(&self, x: &mut [f32]) {
        let mut hidden = self.up.apply(&norm(x));
        hidden.iter_mut().for_each(|a| *a = a.max(0.));
        add(x, &self.down.apply(&hidden));
    }
}

pub(super) struct Net {
    source: Matrix,
    target: Matrix,
    pos: Matrix,
    encoder: Vec<Block>,
    decoder: Vec<Block>,
}
impl Net {
    pub(super) fn read(bytes: &[u8], h: &Header) -> Result<Self> {
        let mut r = Reader(bytes);
        let net = Self {
            source: r.matrix(h.src.len(), h.d)?,
            target: r.matrix(h.tgt.len(), h.d)?,
            pos: r.matrix(h.limit, h.d)?,
            encoder: (0..h.enc)
                .map(|_| r.block(h.d, false))
                .collect::<Result<_>>()?,
            decoder: (0..h.dec)
                .map(|_| r.block(h.d, true))
                .collect::<Result<_>>()?,
        };
        if !r.0.is_empty() {
            return Err("Trailing model data");
        }
        Ok(net)
    }
    fn embed(&self, weights: &Matrix, id: usize, pos: usize) -> Row {
        let mut row = weights.row(id);
        add(&mut row, &self.pos.row(pos));
        row
    }
    pub(super) fn decode(&self, ids: &[usize], limit: usize) -> Result<Vec<usize>> {
        let mut x: Rows = ids
            .iter()
            .enumerate()
            .map(|(i, id)| self.embed(&self.source, *id, i))
            .collect();
        for layer in &self.encoder {
            let pre: Rows = x.iter().map(|r| norm(r)).collect();
            let keys = layer.att.keys(&pre);
            for (row, q) in x.iter_mut().zip(pre) {
                add(row, &layer.att.attend(&q, &keys));
                layer.feed(row);
            }
        }
        let memory = x.iter().map(|r| norm(r)).collect();
        let mut caches: Vec<_> = self
            .decoder
            .iter()
            .map(|l| {
                (
                    Cache::default(),
                    l.cross.as_ref().expect("decoder").keys(&memory),
                )
            })
            .collect();
        let mut tokens = vec![];
        let mut last = 1;
        for i in 0..limit {
            let mut y = self.embed(&self.target, last, i);
            for (layer, (past, encoder)) in self.decoder.iter().zip(&mut caches) {
                let q = norm(&y);
                layer.att.append(&q, past);
                add(&mut y, &layer.att.attend(&q, past));
                let ctx = layer
                    .cross
                    .as_ref()
                    .expect("decoder")
                    .attend(&norm(&y), encoder);
                add(&mut y, &ctx);
                layer.feed(&mut y);
            }
            let logits = self.target.apply(&norm(&y));
            last = logits
                .iter()
                .enumerate()
                .filter(|(id, _)| *id == 2 || *id >= 4)
                .max_by(|(_, a), (_, b)| a.total_cmp(b))
                .ok_or("No vocabulary")?
                .0;
            if last == 2 {
                return Ok(tokens);
            }
            tokens.push(last);
        }
        Err("Incomplete prediction")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn signed_row_and_scale() {
        let matrix = Matrix {
            bytes: vec![255, 2, 3, 4],
            scales: vec![0.5, 2.],
            width: 2,
        };
        assert_eq!(matrix.row(0), vec![-0.5, 1.]);
        assert_eq!(matrix.apply(&[2., 1.]), vec![0., 20.]);
    }
    #[test]
    fn layer_norm_constant_input() {
        assert_eq!(norm(&[1.; 8]), vec![0.; 8]);
    }
}
