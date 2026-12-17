//! Zero-copy CPU & WebAssembly SIMD int8 engine for Mayek's 18+18 layer IndicTrans2-200M (MTK2).
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::collections::HashMap;

use crate::Output;

#[derive(Deserialize)]
pub struct RotaryHeader {
    pub d: usize,
    pub heads: usize,
    pub ffn: usize,
    pub enc: usize,
    pub dec: usize,
    pub limit: usize,
    pub src: Vec<String>,
    pub tgt: Vec<String>,
    pub spm: Vec<(String, f32)>,
    pub memory: HashMap<String, String>,
}

#[derive(Clone, Copy)]
struct SliceF32 {
    off: usize,
}

#[derive(Clone, Copy)]
struct LayerNorm {
    gamma: SliceF32,
    beta: SliceF32,
}

#[derive(Clone, Copy)]
struct QuantMat {
    mult: SliceF32,
    bias: Option<SliceF32>,
    data_off: usize,
    rows: usize,
    cols: usize,
}

struct EncLayer {
    sa_ln: LayerNorm,
    sa_qkv: QuantMat,
    sa_out: QuantMat,
    ffn_ln: LayerNorm,
    ffn_0: QuantMat,
    ffn_1: QuantMat,
}

struct DecLayer {
    sa_ln: LayerNorm,
    sa_qkv: QuantMat,
    sa_out: QuantMat,
    ca_ln: LayerNorm,
    ca_q: QuantMat,
    ca_kv: QuantMat,
    ca_out: QuantMat,
    ffn_ln: LayerNorm,
    ffn_0: QuantMat,
    ffn_1: QuantMat,
}

struct Cursor {
    pos: usize,
    end: usize,
}

impl Cursor {
    fn align4(&mut self) -> Result<(), &'static str> {
        let rem = self.pos & 3;
        if rem != 0 {
            self.pos = self.pos.checked_add(4 - rem).ok_or("Overflow")?;
        }
        if self.pos > self.end {
            return Err("Truncated MTK2 weights");
        }
        Ok(())
    }

    fn f32_slice(&mut self, len: usize) -> Result<SliceF32, &'static str> {
        self.align4()?;
        let bytes = len.checked_mul(4).ok_or("Overflow")?;
        let next = self.pos.checked_add(bytes).ok_or("Overflow")?;
        if next > self.end {
            return Err("Truncated MTK2 f32 tensor");
        }
        let s = SliceF32 { off: self.pos };
        self.pos = next;
        Ok(s)
    }

    fn ln(&mut self, d: usize) -> Result<LayerNorm, &'static str> {
        Ok(LayerNorm {
            gamma: self.f32_slice(d)?,
            beta: self.f32_slice(d)?,
        })
    }

    fn qmat(&mut self, rows: usize, cols: usize, has_bias: bool) -> Result<QuantMat, &'static str> {
        let mult = self.f32_slice(rows)?;
        let bias = if has_bias {
            Some(self.f32_slice(rows)?)
        } else {
            None
        };
        let n = rows.checked_mul(cols).ok_or("Overflow")?;
        let next = self.pos.checked_add(n).ok_or("Overflow")?;
        if next > self.end {
            return Err("Truncated MTK2 int8 matrix");
        }
        let data_off = self.pos;
        self.pos = next;
        self.align4()?;
        Ok(QuantMat {
            mult,
            bias,
            data_off,
            rows,
            cols,
        })
    }
}

pub struct RotaryModel {
    blob: Vec<u8>,
    pub header: RotaryHeader,
    src_map: HashMap<String, usize>,
    spm_map: HashMap<String, f32>,
    cos: Vec<[f32; 16]>,
    sin: Vec<[f32; 16]>,
    enc_emb: QuantMat,
    enc_emb_ln: LayerNorm,
    enc_layers: Vec<EncLayer>,
    enc_ln: LayerNorm,
    dec_emb: QuantMat,
    dec_emb_ln: LayerNorm,
    dec_layers: Vec<DecLayer>,
    dec_ln: LayerNorm,
    pub fingerprint: String,
}

#[inline]
fn read_f32(blob: &[u8], off: usize, idx: usize) -> f32 {
    let p = off + idx * 4;
    f32::from_le_bytes([blob[p], blob[p + 1], blob[p + 2], blob[p + 3]])
}

#[inline]
fn gelu_exact(x: f32) -> f32 {
    // Abramowitz & Stegun 7.1.26 erf approximation (max error < 1.5e-7)
    let z = x * std::f32::consts::FRAC_1_SQRT_2;
    let sign = if z < 0.0 { -1.0 } else { 1.0 };
    let a = z.abs();
    let t = 1.0 / (1.0 + 0.3275911 * a);
    let poly = t
        * (0.254_829_6
            + t * (-0.284_496_74
                + t * (1.421_413_7 + t * (-1.453_152 + t * 1.061_405_4))));
    let erf = sign * (1.0 - poly * (-a * a).exp());
    0.5 * x * (1.0 + erf)
}

#[inline]
fn dot_i8(w: &[u8], xq: &[i8]) -> i32 {
    #[cfg(all(target_arch = "wasm32", target_feature = "simd128"))]
    {
        use core::arch::wasm32::*;
        let mut acc = i32x4_splat(0);
        let chunks = w.len() / 16;
        let wp = w.as_ptr();
        let xp = xq.as_ptr() as *const u8;
        for i in 0..chunks {
            unsafe {
                let va = v128_load(wp.add(i * 16) as *const v128);
                let vb = v128_load(xp.add(i * 16) as *const v128);
                let lo = i16x8_extmul_low_i8x16(va, vb);
                let hi = i16x8_extmul_high_i8x16(va, vb);
                let s = i16x8_add(lo, hi);
                acc = i32x4_add(acc, i32x4_extadd_pairwise_i16x8(s));
            }
        }
        let mut sum = i32x4_extract_lane::<0>(acc)
            + i32x4_extract_lane::<1>(acc)
            + i32x4_extract_lane::<2>(acc)
            + i32x4_extract_lane::<3>(acc);
        for i in (chunks * 16)..w.len() {
            sum += (w[i] as i8 as i32) * (xq[i] as i32);
        }
        return sum;
    }
    #[cfg(not(all(target_arch = "wasm32", target_feature = "simd128")))]
    {
        let mut s0 = 0i32;
        let mut s1 = 0i32;
        let mut s2 = 0i32;
        let mut s3 = 0i32;
        let (wc, w_rem) = w.as_chunks::<4>();
        let (xc, x_rem) = xq.as_chunks::<4>();
        for (a, b) in wc.iter().zip(xc.iter()) {
            s0 += (a[0] as i8 as i32) * (b[0] as i32);
            s1 += (a[1] as i8 as i32) * (b[1] as i32);
            s2 += (a[2] as i8 as i32) * (b[2] as i32);
            s3 += (a[3] as i8 as i32) * (b[3] as i32);
        }
        let mut sum = (s0 + s1) + (s2 + s3);
        for (&a, &b) in w_rem.iter().zip(x_rem) {
            sum += (a as i8 as i32) * (b as i32);
        }
        sum
    }
}

struct Scratch200M {
    xq: Vec<i8>,
    normed: Vec<f32>,
    qkv: Vec<f32>,
    q: Vec<f32>,
    ctx: Vec<f32>,
    proj: Vec<f32>,
    ffn: Vec<f32>,
    scores: Vec<f32>,
    logits: Vec<f32>,
}

impl Scratch200M {
    fn new(d: usize, ffn_dim: usize, vocab: usize) -> Self {
        Self {
            xq: vec![0; ffn_dim.max(d)],
            normed: vec![0.0; d],
            qkv: vec![0.0; 3 * d],
            q: vec![0.0; d],
            ctx: vec![0.0; d],
            proj: vec![0.0; d],
            ffn: vec![0.0; ffn_dim],
            scores: Vec::with_capacity(256),
            logits: vec![0.0; vocab],
        }
    }
}

fn is_abbrev(token_no_dot: &str) -> bool {
    matches!(
        token_no_dot.to_ascii_lowercase().as_str(),
        "mr" | "mrs" | "ms" | "dr" | "prof" | "sr" | "jr" | "st" | "vs" | "rs" | "no" | "fig"
    )
}

pub fn moses_pretokenize(input: &str) -> String {
    let mut norm = String::with_capacity(input.len() + 16);
    for c in input.chars() {
        match c {
            '“' | '”' | '„' => norm.push('"'),
            '‘' | '’' => norm.push('\''),
            '\u{00a0}' | '\t' | '\r' | '\n' => norm.push(' '),
            _ => norm.push(c),
        }
    }
    let chars: Vec<char> = norm.chars().collect();
    let n = chars.len();
    let mut out = String::with_capacity(n + 32);
    let mut i = 0;
    while i < n {
        let c = chars[i];
        if c.is_whitespace() {
            if !out.ends_with(' ') && !out.is_empty() {
                out.push(' ');
            }
            i += 1;
            continue;
        }
        // Contractions: 's, 'm, 'd, 't, 'll, 're, 've
        if c == '\'' && i > 0 && chars[i - 1].is_alphabetic() && i + 1 < n {
            let rem: String = chars[i + 1..n.min(i + 4)]
                .iter()
                .take_while(|ch| ch.is_alphabetic())
                .collect();
            let low = rem.to_ascii_lowercase();
            if matches!(low.as_str(), "s" | "m" | "d" | "t" | "ll" | "re" | "ve") {
                if !out.ends_with(' ') {
                    out.push(' ');
                }
                out.push('\'');
                out.push_str(&rem);
                i += 1 + rem.chars().count();
                if i < n && !chars[i].is_whitespace() {
                    out.push(' ');
                }
                continue;
            }
        }
        // Numeric internal separator (e.g. 2,198.50 or 10:30 or 12/09/2026)
        if matches!(c, '.' | ',' | ':' | '/')
            && i > 0
            && i + 1 < n
            && chars[i - 1].is_ascii_digit()
            && chars[i + 1].is_ascii_digit()
        {
            out.push(c);
            i += 1;
            continue;
        }
        // Hyphen inside words/numbers (e.g. State-Level, 9-Man, 2026-27)
        if c == '-'
            && i > 0
            && i + 1 < n
            && chars[i - 1].is_alphanumeric()
            && chars[i + 1].is_alphanumeric()
        {
            out.push('-');
            i += 1;
            continue;
        }
        // Title abbreviation dot (Dr., Rs., Mr.) when followed by space + word
        if c == '.' && i + 1 < n && chars[i + 1].is_whitespace() {
            let last_word = out.rsplit(' ').next().unwrap_or("");
            if is_abbrev(last_word) {
                out.push('.');
                i += 1;
                continue;
            }
        }
        if c.is_ascii_punctuation() || matches!(c, '—' | '–' | '…' | '₹') {
            if !out.ends_with(' ') && !out.is_empty() {
                out.push(' ');
            }
            out.push(c);
            out.push(' ');
            i += 1;
            continue;
        }
        out.push(c);
        i += 1;
    }
    out.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn clean_mayek_output(raw: &str) -> String {
    let mut s = String::with_capacity(raw.len());
    for c in raw.replace('▁', " ").trim().chars() {
        if ('꯰'..='꯹').contains(&c) {
            s.push(char::from_u32('0' as u32 + (c as u32 - '꯰' as u32)).unwrap_or(c));
        } else {
            s.push(c);
        }
    }
    // Remove spaces before punctuation: ꯫ . , : ; ? ! % )
    let chars: Vec<char> = s.chars().collect();
    let mut out = String::with_capacity(s.len());
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == ' '
            && i + 1 < chars.len()
            && matches!(
                chars[i + 1],
                '꯫' | '.' | ',' | ':' | ';' | '?' | '!' | '%' | ')' | '꯭'
            )
        {
            i += 1;
            continue;
        }
        if chars[i] == '꯭' && i + 1 < chars.len() && chars[i + 1] == ' ' {
            out.push('꯭');
            i += 2;
            continue;
        }
        out.push(chars[i]);
        i += 1;
    }
    out
}

impl RotaryModel {
    pub fn load_owned(blob: Vec<u8>) -> Result<Self, &'static str> {
        if blob.len() < 8 || &blob[..4] != b"MTK2" {
            return Err("Invalid MTK2 magic");
        }
        let fingerprint = format!("{:x}", Sha256::digest(&blob));
        let hlen = u32::from_le_bytes(blob[4..8].try_into().unwrap()) as usize;
        if 8 + hlen > blob.len() {
            return Err("Truncated MTK2 header");
        }
        let header: RotaryHeader =
            serde_json::from_slice(&blob[8..8 + hlen]).map_err(|_| "Bad MTK2 header")?;
        if header.d != 512
            || header.heads != 8
            || header.ffn != 2048
            || !(1..=24).contains(&header.enc)
            || !(1..=24).contains(&header.dec)
            || !(16..=512).contains(&header.limit)
        {
            return Err("Unsupported MTK2 shape");
        }
        let mut cur = Cursor {
            pos: 8 + hlen,
            end: blob.len(),
        };
        cur.align4()?;
        let d = header.d;
        let ffn = header.ffn;
        let enc_emb = cur.qmat(header.src.len(), d, false)?;
        let enc_emb_ln = cur.ln(d)?;
        let mut enc_layers = Vec::with_capacity(header.enc);
        for _ in 0..header.enc {
            enc_layers.push(EncLayer {
                sa_ln: cur.ln(d)?,
                sa_qkv: cur.qmat(3 * d, d, true)?,
                sa_out: cur.qmat(d, d, true)?,
                ffn_ln: cur.ln(d)?,
                ffn_0: cur.qmat(ffn, d, true)?,
                ffn_1: cur.qmat(d, ffn, true)?,
            });
        }
        let enc_ln = cur.ln(d)?;
        let dec_emb = cur.qmat(header.tgt.len(), d, false)?;
        let dec_emb_ln = cur.ln(d)?;
        let mut dec_layers = Vec::with_capacity(header.dec);
        for _ in 0..header.dec {
            dec_layers.push(DecLayer {
                sa_ln: cur.ln(d)?,
                sa_qkv: cur.qmat(3 * d, d, true)?,
                sa_out: cur.qmat(d, d, true)?,
                ca_ln: cur.ln(d)?,
                ca_q: cur.qmat(d, d, true)?,
                ca_kv: cur.qmat(2 * d, d, true)?,
                ca_out: cur.qmat(d, d, true)?,
                ffn_ln: cur.ln(d)?,
                ffn_0: cur.qmat(ffn, d, true)?,
                ffn_1: cur.qmat(d, ffn, true)?,
            });
        }
        let dec_ln = cur.ln(d)?;
        if cur.pos != blob.len() {
            return Err("Trailing MTK2 data");
        }

        let src_map: HashMap<String, usize> = header
            .src
            .iter()
            .enumerate()
            .map(|(i, s)| (s.clone(), i))
            .collect();
        let mut spm_map = HashMap::with_capacity(header.spm.len());
        for (piece, score) in &header.spm {
            spm_map.insert(piece.clone(), *score);
        }

        let mut cos = vec![[0.0f32; 16]; 512];
        let mut sin = vec![[0.0f32; 16]; 512];
        for pos in 0..512 {
            for k in 0..16 {
                let freq = 50000.0f32.powf(-((2 * k) as f32) / 32.0);
                let ang = (pos as f32) * freq;
                cos[pos][k] = ang.cos();
                sin[pos][k] = ang.sin();
            }
        }

        Ok(Self {
            blob,
            header,
            src_map,
            spm_map,
            cos,
            sin,
            enc_emb,
            enc_emb_ln,
            enc_layers,
            enc_ln,
            dec_emb,
            dec_emb_ln,
            dec_layers,
            dec_ln,
            fingerprint,
        })
    }

    pub fn save_memory(&mut self, norm_en: String, mni: String) {
        self.header.memory.insert(norm_en, mni);
    }

    fn spm_encode(&self, text: &str) -> Vec<String> {
        // SentencePiece BPE merge per space-prefixed token (score = -merge_rank)
        let mut out = Vec::new();
        for word in text.split(' ') {
            if word.is_empty() {
                continue;
            }
            let mut syms: Vec<String> = std::iter::once('▁')
                .chain(word.chars())
                .map(|c| c.to_string())
                .collect();
            // Fast path if full ▁word is already a single vocabulary piece with top priority, still run exact BPE
            while syms.len() > 1 {
                let mut best_i = None;
                let mut best_sc = f32::NEG_INFINITY;
                for i in 0..(syms.len() - 1) {
                    let mut cand = String::with_capacity(syms[i].len() + syms[i + 1].len());
                    cand.push_str(&syms[i]);
                    cand.push_str(&syms[i + 1]);
                    if let Some(&sc) = self.spm_map.get(&cand) {
                        if sc > best_sc {
                            best_sc = sc;
                            best_i = Some(i);
                        }
                    }
                }
                let Some(idx) = best_i else {
                    break;
                };
                let right = syms.remove(idx + 1);
                syms[idx].push_str(&right);
            }
            out.extend(syms);
        }
        out
    }

    pub fn encode_ids(&self, en: &str) -> Result<Vec<usize>, &'static str> {
        let pre = moses_pretokenize(en);
        if pre.is_empty() {
            return Err("Empty input");
        }
        let pieces = self.spm_encode(&pre);
        if pieces.len() + 3 > 150 {
            return Err("Split");
        }
        let mut ids = Vec::with_capacity(pieces.len() + 3);
        ids.push(*self.src_map.get("eng_Latn").unwrap_or(&3));
        ids.push(*self.src_map.get("mni_Mtei").unwrap_or(&3));
        for p in pieces {
            ids.push(*self.src_map.get(&p).unwrap_or(&3));
        }
        ids.push(2); // </s>
        Ok(ids)
    }

    #[inline]
    fn layer_norm(&self, x: &[f32], ln: LayerNorm, out: &mut [f32]) {
        let n = x.len() as f32;
        let mean = x.iter().sum::<f32>() / n;
        let var = x.iter().map(|v| (v - mean) * (v - mean)).sum::<f32>() / n;
        let inv = 1.0 / (var + 1e-5).sqrt();
        for i in 0..x.len() {
            let g = read_f32(&self.blob, ln.gamma.off, i);
            let b = read_f32(&self.blob, ln.beta.off, i);
            out[i] = (x[i] - mean) * inv * g + b;
        }
    }

    #[inline]
    fn embed(&self, mat: QuantMat, ln: LayerNorm, id: usize, out: &mut [f32], tmp: &mut [f32]) {
        let scale = read_f32(&self.blob, mat.mult.off, id) * 22.627_417f32; // sqrt(512)
        let row_off = mat.data_off + id * mat.cols;
        let row = &self.blob[row_off..row_off + mat.cols];
        for j in 0..mat.cols {
            tmp[j] = (row[j] as i8 as f32) * scale;
        }
        self.layer_norm(&tmp[..mat.cols], ln, out);
    }

    fn apply_mat(&self, mat: QuantMat, x: &[f32], xq: &mut [i8], out: &mut [f32]) {
        let cols = mat.cols;
        let mut max_abs = 0.0f32;
        for &v in &x[..cols] {
            let a = v.abs();
            if a > max_abs {
                max_abs = a;
            }
        }
        if max_abs < 1e-12 {
            if let Some(b) = mat.bias {
                for (r, dst) in out.iter_mut().enumerate().take(mat.rows) {
                    *dst = read_f32(&self.blob, b.off, r);
                }
            } else {
                out[..mat.rows].fill(0.0);
            }
            return;
        }
        let x_scale = max_abs / 127.0;
        let inv = 127.0 / max_abs;
        for j in 0..cols {
            xq[j] = (x[j] * inv).round().clamp(-127.0, 127.0) as i8;
        }
        let xq_slice = &xq[..cols];
        for (r, dst) in out.iter_mut().enumerate().take(mat.rows) {
            let w_off = mat.data_off + r * cols;
            let dot = dot_i8(&self.blob[w_off..w_off + cols], xq_slice);
            let mult = read_f32(&self.blob, mat.mult.off, r);
            let bias = mat
                .bias
                .map_or(0.0, |b| read_f32(&self.blob, b.off, r));
            *dst = (dot as f32) * (mult * x_scale) + bias;
        }
    }

    #[inline]
    fn apply_rope(&self, v: &mut [f32], pos: usize) {
        let p = pos.min(511);
        let cs = &self.cos[p];
        let sn = &self.sin[p];
        for h in 0..8 {
            let base = h * 64;
            for k in 0..16 {
                let i0 = base + 2 * k;
                let a = v[i0];
                let b = v[i0 + 1];
                v[i0] = a * cs[k] - b * sn[k];
                v[i0 + 1] = b * cs[k] + a * sn[k];
            }
        }
    }

    fn multihead_attend(
        q: &[f32],
        keys: &[Vec<f32>],
        vals: &[Vec<f32>],
        scores: &mut Vec<f32>,
        ctx: &mut [f32],
    ) {
        ctx.fill(0.0);
        let t_len = keys.len();
        scores.resize(t_len, 0.0);
        let inv = 0.125f32; // 1 / sqrt(64)
        for h in 0..8 {
            let range = (h * 64)..((h + 1) * 64);
            let qh = &q[range.clone()];
            let mut max_s = f32::NEG_INFINITY;
            for t in 0..t_len {
                let kh = &keys[t][range.clone()];
                let mut dot = 0.0f32;
                for j in 0..64 {
                    dot += qh[j] * kh[j];
                }
                let s = dot * inv;
                scores[t] = s;
                if s > max_s {
                    max_s = s;
                }
            }
            let mut sum = 0.0f32;
            for s in scores.iter_mut() {
                *s = (*s - max_s).exp();
                sum += *s;
            }
            let inv_sum = 1.0 / sum;
            let ch = &mut ctx[range.clone()];
            for t in 0..t_len {
                let w = scores[t] * inv_sum;
                let vh = &vals[t][range.clone()];
                for j in 0..64 {
                    ch[j] += w * vh[j];
                }
            }
        }
    }

    pub fn decode_tokens(&self, ids: &[usize]) -> Result<Vec<usize>, &'static str> {
        let d = self.header.d;
        let t_src = ids.len();
        let mut sc = Scratch200M::new(d, self.header.ffn, self.header.tgt.len());

        // 1. Encoder forward pass
        let mut x: Vec<Vec<f32>> = (0..t_src).map(|_| vec![0.0; d]).collect();
        for (pos, &id) in ids.iter().enumerate() {
            self.embed(self.enc_emb, self.enc_emb_ln, id, &mut x[pos], &mut sc.proj);
        }
        let mut k_buf: Vec<Vec<f32>> = (0..t_src).map(|_| vec![0.0; d]).collect();
        let mut v_buf: Vec<Vec<f32>> = (0..t_src).map(|_| vec![0.0; d]).collect();
        let mut q_buf: Vec<Vec<f32>> = (0..t_src).map(|_| vec![0.0; d]).collect();

        for layer in &self.enc_layers {
            for pos in 0..t_src {
                self.layer_norm(&x[pos], layer.sa_ln, &mut sc.normed);
                self.apply_mat(layer.sa_qkv, &sc.normed, &mut sc.xq, &mut sc.qkv);
                q_buf[pos].copy_from_slice(&sc.qkv[0..d]);
                k_buf[pos].copy_from_slice(&sc.qkv[d..2 * d]);
                v_buf[pos].copy_from_slice(&sc.qkv[2 * d..3 * d]);
                self.apply_rope(&mut q_buf[pos], pos);
                self.apply_rope(&mut k_buf[pos], pos);
            }
            for pos in 0..t_src {
                Self::multihead_attend(&q_buf[pos], &k_buf, &v_buf, &mut sc.scores, &mut sc.ctx);
                self.apply_mat(layer.sa_out, &sc.ctx, &mut sc.xq, &mut sc.proj);
                for j in 0..d {
                    x[pos][j] += sc.proj[j];
                }
                self.layer_norm(&x[pos], layer.ffn_ln, &mut sc.normed);
                self.apply_mat(layer.ffn_0, &sc.normed, &mut sc.xq, &mut sc.ffn);
                for v in &mut sc.ffn {
                    *v = gelu_exact(*v);
                }
                self.apply_mat(layer.ffn_1, &sc.ffn, &mut sc.xq, &mut sc.proj);
                for j in 0..d {
                    x[pos][j] += sc.proj[j];
                }
            }
        }

        let mut memory: Vec<Vec<f32>> = (0..t_src).map(|_| vec![0.0; d]).collect();
        for pos in 0..t_src {
            self.layer_norm(&x[pos], self.enc_ln, &mut memory[pos]);
        }

        // Precompute cross-attention K & V once per sentence for all 18 decoder layers
        let mut cross_k: Vec<Vec<Vec<f32>>> = Vec::with_capacity(self.dec_layers.len());
        let mut cross_v: Vec<Vec<Vec<f32>>> = Vec::with_capacity(self.dec_layers.len());
        let mut kv_tmp = vec![0.0f32; 2 * d];
        for layer in &self.dec_layers {
            let mut lk = Vec::with_capacity(t_src);
            let mut lv = Vec::with_capacity(t_src);
            for m_row in &memory {
                self.apply_mat(layer.ca_kv, m_row, &mut sc.xq, &mut kv_tmp);
                lk.push(kv_tmp[0..d].to_vec());
                lv.push(kv_tmp[d..2 * d].to_vec());
            }
            cross_k.push(lk);
            cross_v.push(lv);
        }

        // 2. Autoregressive decoder pass (BOS = 2 = </s>, EOS = 2 = </s>)
        let mut self_k: Vec<Vec<Vec<f32>>> = (0..self.dec_layers.len())
            .map(|_| Vec::with_capacity(64))
            .collect();
        let mut self_v: Vec<Vec<Vec<f32>>> = (0..self.dec_layers.len())
            .map(|_| Vec::with_capacity(64))
            .collect();

        let mut out_tokens = Vec::new();
        let mut prev_tok = 2usize;
        let mut h = vec![0.0f32; d];
        let max_steps = self.header.limit.min((t_src * 3 + 24).min(256));

        for step in 0..max_steps {
            self.embed(self.dec_emb, self.dec_emb_ln, prev_tok, &mut h, &mut sc.proj);
            for (li, layer) in self.dec_layers.iter().enumerate() {
                // Causal self-attention with RoPE at position `step`
                self.layer_norm(&h, layer.sa_ln, &mut sc.normed);
                self.apply_mat(layer.sa_qkv, &sc.normed, &mut sc.xq, &mut sc.qkv);
                sc.q.copy_from_slice(&sc.qkv[0..d]);
                let mut cur_k = sc.qkv[d..2 * d].to_vec();
                let cur_v = sc.qkv[2 * d..3 * d].to_vec();
                self.apply_rope(&mut sc.q, step);
                self.apply_rope(&mut cur_k, step);
                self_k[li].push(cur_k);
                self_v[li].push(cur_v);
                Self::multihead_attend(
                    &sc.q,
                    &self_k[li],
                    &self_v[li],
                    &mut sc.scores,
                    &mut sc.ctx,
                );
                self.apply_mat(layer.sa_out, &sc.ctx, &mut sc.xq, &mut sc.proj);
                for j in 0..d {
                    h[j] += sc.proj[j];
                }

                // Cross-attention (no RoPE)
                self.layer_norm(&h, layer.ca_ln, &mut sc.normed);
                self.apply_mat(layer.ca_q, &sc.normed, &mut sc.xq, &mut sc.q);
                Self::multihead_attend(
                    &sc.q,
                    &cross_k[li],
                    &cross_v[li],
                    &mut sc.scores,
                    &mut sc.ctx,
                );
                self.apply_mat(layer.ca_out, &sc.ctx, &mut sc.xq, &mut sc.proj);
                for j in 0..d {
                    h[j] += sc.proj[j];
                }

                // FFN (GELU)
                self.layer_norm(&h, layer.ffn_ln, &mut sc.normed);
                self.apply_mat(layer.ffn_0, &sc.normed, &mut sc.xq, &mut sc.ffn);
                for v in &mut sc.ffn {
                    *v = gelu_exact(*v);
                }
                self.apply_mat(layer.ffn_1, &sc.ffn, &mut sc.xq, &mut sc.proj);
                for j in 0..d {
                    h[j] += sc.proj[j];
                }
            }

            self.layer_norm(&h, self.dec_ln, &mut sc.normed);
            self.apply_mat(self.dec_emb, &sc.normed, &mut sc.xq, &mut sc.logits);

            // Prevent empty 0-step EOS and prevent immediate 4-gram loops
            if step == 0 {
                sc.logits[2] = f32::NEG_INFINITY;
            }
            if out_tokens.len() >= 3 {
                let a = out_tokens[out_tokens.len() - 3];
                let b = out_tokens[out_tokens.len() - 2];
                let c = out_tokens[out_tokens.len() - 1];
                for win in out_tokens.windows(4) {
                    if win[0] == a && win[1] == b && win[2] == c {
                        sc.logits[win[3]] -= 8.0;
                    }
                }
            }

            let next_tok = sc
                .logits
                .iter()
                .enumerate()
                .filter(|&(id, _)| id == 2 || id >= 4) // suppress <pad>=1, <s>=0, <unk>=3
                .max_by(|(_, a), (_, b)| a.total_cmp(b))
                .ok_or("Empty target vocabulary")?
                .0;

            if next_tok == 2 {
                return Ok(out_tokens);
            }
            out_tokens.push(next_tok);
            prev_tok = next_tok;
        }
        Ok(out_tokens)
    }

    pub fn translate(&self, input: &str, use_memory: bool) -> Result<Output, &'static str> {
        let trimmed = input.trim();
        if trimmed.is_empty() {
            return Err("Empty input");
        }
        let norm_key = trimmed
            .split_whitespace()
            .collect::<Vec<_>>()
            .join(" ")
            .to_lowercase();
        if use_memory {
            let plain = norm_key.trim_end_matches(['.', '?', '!']);
            if let Some(t) = self
                .header
                .memory
                .get(&norm_key)
                .or_else(|| self.header.memory.get(plain))
            {
                let mut text = t.clone();
                if !text.ends_with(['꯫', '.', '?', '!']) && plain != norm_key {
                    text.push_str(&norm_key[plain.len()..].replace('.', "꯫"));
                }
                return Ok(Output {
                    text,
                    method: "memory",
                });
            }
        }
        if !trimmed.chars().any(|c| c.is_alphabetic()) {
            return Ok(Output {
                text: trimmed.to_string(),
                method: "literal",
            });
        }
        let ids = self.encode_ids(trimmed)?;
        let toks = self.decode_tokens(&ids)?;
        let joined: String = toks
            .iter()
            .map(|&id| self.header.tgt[id].as_str())
            .collect();
        let text = clean_mayek_output(&joined);
        if text.is_empty() {
            return Err("Empty prediction");
        }
        Ok(Output {
            text,
            method: "model",
        })
    }
}
