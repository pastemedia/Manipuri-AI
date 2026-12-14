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
    #[cfg(test)]
    fn row(&self, i: usize) -> Row {
        self.bytes[i * self.width..(i + 1) * self.width]
            .iter()
            .map(|v| *v as i8 as f32 * self.scales[i])
            .collect()
    }
    fn apply_into(&self, x: &[f32], out: &mut Vec<f32>) {
        let x = &x[..self.width];
        out.resize(self.scales.len(), 0.);
        for ((w, s), dst) in self
            .bytes
            .chunks_exact(self.width)
            .zip(&self.scales)
            .zip(out.iter_mut())
        {
            *dst = w
                .iter()
                .zip(x)
                .map(|(a, b)| *a as i8 as f32 * b)
                .sum::<f32>()
                * s;
        }
    }
    #[cfg(test)]
    fn apply(&self, x: &[f32]) -> Row {
        let mut out = Vec::with_capacity(self.scales.len());
        self.apply_into(x, &mut out);
        out
    }
}

fn norm_into(x: &[f32], out: &mut Vec<f32>) {
    let n = x.len() as f32;
    let mean = x.iter().sum::<f32>() / n;
    let var = x.iter().map(|v| (v - mean) * (v - mean)).sum::<f32>() / n;
    let inv = 1. / (var + 1e-5).sqrt();
    out.resize(x.len(), 0.);
    for (v, dst) in x.iter().zip(out.iter_mut()) {
        *dst = (v - mean) * inv;
    }
}

#[cfg(test)]
fn norm(x: &[f32]) -> Row {
    let mut out = Vec::with_capacity(x.len());
    norm_into(x, &mut out);
    out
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

struct Scratch {
    q: Row,
    scores: Row,
    ctx: Row,
    attn: Row,
    hidden: Row,
    down: Row,
    logits: Row,
}

impl Scratch {
    fn new(d: usize, vocab: usize) -> Self {
        Self {
            q: Vec::with_capacity(d),
            scores: Vec::new(),
            ctx: Vec::with_capacity(d),
            attn: Vec::with_capacity(d),
            hidden: Vec::with_capacity(4 * d),
            down: Vec::with_capacity(d),
            logits: Vec::with_capacity(vocab),
        }
    }
}

impl Attention {
    fn append(&self, x: &[f32], cache: &mut Cache) {
        let mut k = Vec::with_capacity(self.k.scales.len());
        self.k.apply_into(x, &mut k);
        cache.k.push(k);
        let mut v = Vec::with_capacity(self.v.scales.len());
        self.v.apply_into(x, &mut v);
        cache.v.push(v);
    }
    fn keys(&self, x: &Rows) -> Cache {
        let mut cache = Cache {
            k: Vec::with_capacity(x.len()),
            v: Vec::with_capacity(x.len()),
        };
        for row in x {
            self.append(row, &mut cache);
        }
        cache
    }
    fn attend_into(&self, x: &[f32], cache: &Cache, s: &mut Scratch) {
        self.q.apply_into(x, &mut s.q);
        s.ctx.clear();
        s.ctx.resize(s.q.len(), 0.);
        let dim = s.q.len() / 4;
        let inv = 1. / (dim as f32).sqrt();
        for start in (0..s.q.len()).step_by(dim) {
            let range = start..start + dim;
            s.scores.resize(cache.k.len(), 0.);
            for (k, dst) in cache.k.iter().zip(s.scores.iter_mut()) {
                *dst = s.q[range.clone()]
                    .iter()
                    .zip(&k[range.clone()])
                    .map(|(a, b)| a * b)
                    .sum::<f32>()
                    * inv;
            }
            let max = s.scores.iter().copied().fold(f32::NEG_INFINITY, f32::max);
            s.scores.iter_mut().for_each(|v| *v = (*v - max).exp());
            let sum = s.scores.iter().sum::<f32>();
            for (score, v) in s.scores.iter().zip(&cache.v) {
                let weight = *score / sum;
                for (o, val) in s.ctx[range.clone()].iter_mut().zip(&v[range.clone()]) {
                    *o += weight * val;
                }
            }
        }
        self.out.apply_into(&s.ctx, &mut s.attn);
    }
}

struct Block {
    att: Attention,
    cross: Option<Attention>,
    up: Matrix,
    down: Matrix,
}
impl Block {
    fn feed(&self, x: &mut [f32], normed: &mut Row, s: &mut Scratch) {
        norm_into(x, normed);
        self.up.apply_into(normed, &mut s.hidden);
        s.hidden.iter_mut().for_each(|a| *a = a.max(0.));
        self.down.apply_into(&s.hidden, &mut s.down);
        add(x, &s.down);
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
    fn embed_into(&self, weights: &Matrix, id: usize, pos: usize, out: &mut Vec<f32>) {
        out.resize(weights.width, 0.);
        let w = &weights.bytes[id * weights.width..(id + 1) * weights.width];
        let ws = weights.scales[id];
        let p = &self.pos.bytes[pos * self.pos.width..(pos + 1) * self.pos.width];
        let ps = self.pos.scales[pos];
        for ((a, b), dst) in w.iter().zip(p).zip(out.iter_mut()) {
            *dst = *a as i8 as f32 * ws + *b as i8 as f32 * ps;
        }
    }
    pub(super) fn decode(&self, ids: &[usize], limit: usize) -> Result<Vec<usize>> {
        let d = self.source.width;
        let mut s = Scratch::new(d, self.target.scales.len());
        let mut x: Rows = ids
            .iter()
            .enumerate()
            .map(|(i, id)| {
                let mut row = Vec::with_capacity(d);
                self.embed_into(&self.source, *id, i, &mut row);
                row
            })
            .collect();
        let mut pre: Rows = (0..x.len()).map(|_| Vec::with_capacity(d)).collect();
        let mut normed = Vec::with_capacity(d);
        for layer in &self.encoder {
            for (row, dst) in x.iter().zip(&mut pre) {
                norm_into(row, dst);
            }
            let keys = layer.att.keys(&pre);
            for (row, q) in x.iter_mut().zip(&pre) {
                layer.att.attend_into(q, &keys, &mut s);
                add(row, &s.attn);
                layer.feed(row, &mut normed, &mut s);
            }
        }
        for (row, dst) in x.iter().zip(&mut pre) {
            norm_into(row, dst);
        }
        let memory = pre;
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
        let mut y = Vec::with_capacity(d);
        for i in 0..limit {
            self.embed_into(&self.target, last, i, &mut y);
            for (layer, (past, encoder)) in self.decoder.iter().zip(&mut caches) {
                norm_into(&y, &mut normed);
                layer.att.append(&normed, past);
                layer.att.attend_into(&normed, past, &mut s);
                add(&mut y, &s.attn);
                norm_into(&y, &mut normed);
                layer
                    .cross
                    .as_ref()
                    .expect("decoder")
                    .attend_into(&normed, encoder, &mut s);
                add(&mut y, &s.attn);
                layer.feed(&mut y, &mut normed, &mut s);
            }
            norm_into(&y, &mut normed);
            self.target.apply_into(&normed, &mut s.logits);
            last = s
                .logits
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
