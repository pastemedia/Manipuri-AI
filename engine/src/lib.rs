//! CPU-only translation core, shared between the desktop and phone.
pub const MAX_ASSETS: usize = 250_000_000;

mod net;
pub mod rotary;
#[cfg(target_arch = "wasm32")]
mod wasm;

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::HashMap;

#[derive(Deserialize)]
struct Header {
    d: usize,
    enc: usize,
    dec: usize,
    limit: usize,
    src: Vec<String>,
    tgt: Vec<String>,
    memory: HashMap<String, String>,
}

struct Mtk1Model {
    header: Header,
    net: net::Net,
    vocab: HashMap<String, usize>,
    longest: usize,
}

enum Inner {
    Mtk1(Box<Mtk1Model>),
    Mtk2(Box<rotary::RotaryModel>),
}

pub struct Model {
    inner: Inner,
    pub fingerprint: String,
}

#[derive(Serialize, Debug)]
pub struct Output {
    pub text: String,
    pub method: &'static str,
}

fn normalize(input: &str) -> String {
    input
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
        .to_lowercase()
}

fn mask_numbers(input: &str) -> (String, Vec<String>) {
    let mut out = String::new();
    let mut nums = vec![];
    let mut it = input.chars().peekable();
    while let Some(c) = it.next() {
        if !c.is_ascii_digit() {
            out.push(c);
            continue;
        }
        let mut n = c.to_string();
        while let Some(&v) = it.peek() {
            if v.is_ascii_digit()
                || (".,:/-".contains(v) && it.clone().nth(1).is_some_and(|a| a.is_ascii_digit()))
            {
                n.push(v);
                it.next();
            } else {
                break;
            }
        }
        nums.push(n);
        out.push('▣');
    }
    (out, nums)
}

// A limited subset of the training desk's location grammar. Match the entire
// question to avoid discarding objects, negation or extra clauses.
fn location_question(plain: &str) -> Option<String> {
    let parts = plain.split_whitespace().collect::<Vec<_>>();
    let ["where", aux, subject, rest @ ..] = parts.as_slice() else {
        return None;
    };
    let (person, tail) = match (*aux, *subject, rest) {
        ("am", "i", _) => ("ꯑꯩ", rest),
        ("are" | "r", "you" | "u", ["all", tail @ ..]) => ("ꯅꯈꯣꯏ", tail),
        ("are" | "r", "you" | "u", _) => ("ꯅꯪ", rest),
        ("is", "he" | "she", _) => ("ꯃꯍꯥꯛ", rest),
        ("are", "we", _) => ("ꯑꯩꯈꯣꯏ", rest),
        ("are", "they", _) => ("ꯃꯈꯣꯏ", rest),
        _ => return None,
    };
    if tail == ["from"] {
        return Some(format!("{person} ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?"));
    }
    let (predicate, time) = match tail {
        ["going", time @ ..] => ("ꯆꯠꯂꯤꯕꯅꯣ?", time),
        _ => ("ꯂꯩꯔꯤꯕꯅꯣ?", tail),
    };
    let adverb = match time {
        [] => "",
        ["now"] => "ꯍꯧꯖꯤꯛ ",
        ["right", "now"] => "ꯍꯧꯖꯤꯛꯃꯛ ",
        ["today"] => "ꯉꯁꯤ ",
        _ => return None,
    };
    Some(format!("{person} {adverb}ꯀꯗꯥꯏꯗ {predicate}"))
}

fn mayek(text: &str) -> bool {
    text.chars().any(|c| ('ꯀ'..='ꯣ').contains(&c))
        && text.chars().all(|c| {
            ('ꯀ'..='꯭').contains(&c)
                || ('꯰'..='꯹').contains(&c)
                || c.is_ascii_digit()
                || c.is_whitespace()
                || c.is_ascii_punctuation()
                || "“”‘’—–…।₹".contains(c)
        })
}

impl Model {
    pub fn load(bytes: &[u8]) -> Result<Self, &'static str> {
        if bytes.len() > MAX_ASSETS || bytes.len() < 8 {
            return Err("Invalid model");
        }
        if &bytes[..4] == b"MTK2" {
            return Self::load_owned(bytes.to_vec());
        }
        Self::load_mtk1(bytes)
    }

    pub fn load_owned(bytes: Vec<u8>) -> Result<Self, &'static str> {
        if bytes.len() > MAX_ASSETS || bytes.len() < 8 {
            return Err("Invalid model");
        }
        if &bytes[..4] == b"MTK2" {
            let m = rotary::RotaryModel::load_owned(bytes)?;
            let fingerprint = m.fingerprint.clone();
            return Ok(Self {
                inner: Inner::Mtk2(Box::new(m)),
                fingerprint,
            });
        }
        Self::load_mtk1(&bytes)
    }

    fn load_mtk1(bytes: &[u8]) -> Result<Self, &'static str> {
        if bytes.len() > 50_000_000 || bytes.len() < 8 || &bytes[..4] != b"MTK1" {
            return Err("Invalid model");
        }
        let n = u32::from_le_bytes(bytes[4..8].try_into().unwrap()) as usize;
        let (header, weights) = bytes[8..].split_at_checked(n).ok_or("Truncated header")?;
        let h: Header = serde_json::from_slice(header).map_err(|_| "Bad model header")?;
        if !(4..=512).contains(&h.d)
            || !h.d.is_multiple_of(4)
            || !(1..=12).contains(&h.enc)
            || !(1..=12).contains(&h.dec)
            || !(4..=512).contains(&h.limit)
            || [&h.src, &h.tgt].iter().any(|v| {
                !(5..=32768).contains(&v.len()) || v.iter().any(|s| s.is_empty() || s.len() > 512)
            })
        {
            return Err("Invalid architecture");
        }
        let net = net::Net::read(weights, &h)?;
        let longest = h.src.iter().map(String::len).max().unwrap();
        let vocab = h
            .src
            .iter()
            .enumerate()
            .skip(4)
            .map(|(i, s)| (s.clone(), i))
            .collect();
        Ok(Self {
            inner: Inner::Mtk1(Box::new(Mtk1Model {
                header: h,
                net,
                vocab,
                longest,
            })),
            fingerprint: format!("{:x}", Sha256::digest(bytes)),
        })
    }

    pub fn save_memory(&mut self, en: &str, mni: &str) -> Result<(), &'static str> {
        let key = normalize(en);
        let val = mni.trim().to_string();
        if key.is_empty() || val.is_empty() {
            return Err("Empty memory pair");
        }
        match &mut self.inner {
            Inner::Mtk1(m) => {
                m.header.memory.insert(key, val);
            }
            Inner::Mtk2(m) => {
                m.save_memory(key, val);
            }
        }
        Ok(())
    }

    pub fn translate(&self, input: &str, use_memory: bool) -> Result<Output, &'static str> {
        match &self.inner {
            Inner::Mtk1(m) => m.translate(input, use_memory),
            Inner::Mtk2(m) => m.translate(input, use_memory),
        }
    }
}

impl Mtk1Model {
    fn encode(&self, text: &str) -> Result<Vec<usize>, &'static str> {
        let mut ids = vec![];
        let mut buf = String::from("▁");
        let prefix_len = buf.len();
        for word in text.split_whitespace() {
            buf.truncate(prefix_len);
            buf.push_str(word);
            let mut rem = buf.as_str();
            while !rem.is_empty() {
                let mut end = rem.len().min(self.longest);
                loop {
                    while end > 0 && !rem.is_char_boundary(end) {
                        end -= 1;
                    }
                    if end == 0 {
                        return Err("Unsupported character");
                    }
                    if let Some(id) = self.vocab.get(&rem[..end]) {
                        ids.push(*id);
                        rem = &rem[end..];
                        break;
                    }
                    end -= 1;
                }
                if ids.len() >= self.header.limit {
                    return Err("Split");
                }
            }
        }
        ids.push(2);
        Ok(ids)
    }
    pub fn translate(&self, input: &str, use_memory: bool) -> Result<Output, &'static str> {
        let source = normalize(input);
        if source.is_empty() {
            return Err("Empty input");
        }
        if source.contains(['▣', '▁']) {
            return Err("Unsupported character");
        }
        if use_memory {
            let plain = source.trim_end_matches(['.', '?', '!']);
            if let Some(t) = self
                .header
                .memory
                .get(&source)
                .or_else(|| self.header.memory.get(plain))
            {
                if mayek(t) {
                    let mut text = t.clone();
                    if !text.ends_with(['꯫', '.', '?', '!']) && plain != source {
                        text.push_str(&source[plain.len()..].replace('.', "꯫"));
                    }
                    return Ok(Output {
                        text,
                        method: "memory",
                    });
                }
            }
        }
        if use_memory && source.starts_with("where ") {
            if let Some(text) = location_question(source.trim_end_matches(['.', '?', '!'])) {
                return Ok(Output {
                    text,
                    method: "grammar",
                });
            }
        }
        if !source.chars().any(|c| c.is_ascii_alphabetic()) {
            if source
                .chars()
                .all(|c| c.is_whitespace() || c.is_ascii_punctuation() || c.is_ascii_digit())
            {
                return Ok(Output {
                    text: input.to_string(),
                    method: "literal",
                });
            }
            return Err("English text required");
        }
        let (masked, nums) = mask_numbers(&source);
        let ids = self.encode(&masked)?;
        let tokens = self.net.decode(&ids, self.header.limit)?;
        let mut text = tokens
            .iter()
            .map(|id| self.header.tgt[*id].as_str())
            .collect::<String>()
            .replace('▁', " ")
            .trim()
            .to_string();
        if text.matches('▣').count() != nums.len() || text.chars().any(|c| c.is_numeric()) {
            return Err("Check numbers");
        }
        for n in nums {
            text = text.replacen('▣', &n, 1);
        }
        if !mayek(&text) {
            return Err("Invalid output");
        }
        let words: Vec<_> = text.split_whitespace().collect();
        if words.windows(4).any(|w| w.iter().all(|v| *v == w[0])) {
            return Err("Repeated output");
        }
        Ok(Output {
            text,
            method: "model",
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn location_questions_keep_their_meaning() {
        for (en, draft) in [
            ("where are you", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?"),
            ("where r u", "ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?"),
            ("where are you from", "ꯅꯪ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?"),
            ("where are you all going now", "ꯅꯈꯣꯏ ꯍꯧꯖꯤꯛ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?"),
        ] {
            assert_eq!(location_question(en).as_deref(), Some(draft));
        }
        for en in [
            "where are you going tomorrow",
            "where is he not allowed",
            "where are she",
            "where are you working",
        ] {
            assert!(location_question(en).is_none());
        }
    }
    #[test]
    fn preserve_numeric_spans() {
        assert_eq!(
            mask_numbers("on 12/09/23, at 11:00. 1,024.56"),
            (
                "on ▣, at ▣. ▣".into(),
                vec!["12/09/23".to_owned(), "11:00".into(), "1,024.56".into()]
            )
        );
    }
    #[test]
    fn script_filter() {
        assert!(mayek("ꯃꯤ 123꯫"));
        for s in ["ꯃꯤ বাংলা", "ꯃꯤ a", "", "123", "ꯃꯤ▣"] {
            assert!(!mayek(s));
        }
    }
    #[test]
    fn reject_corrupt_packages() {
        for x in [
            b"MTK1".as_slice(),
            b"MTK1\xff\xff\xff\xff",
            b"MTK1\x02\0\0\0{}",
        ] {
            assert!(Model::load(x).is_err());
        }
    }
}
