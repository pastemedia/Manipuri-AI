//! Copy-in/copy-out & chunked zero-OOM streaming ABI. One worker owns each WebAssembly instance.
use crate::{Model, MAX_ASSETS};
use serde_json::json;
use std::cell::RefCell;

#[derive(Default)]
struct State {
    data: Vec<u8>,
    model: Option<Model>,
}
thread_local! { static STATE:RefCell<State>=RefCell::new(State::default()); }

#[no_mangle]
pub extern "C" fn reserve(len: usize) -> *mut u8 {
    if len > MAX_ASSETS {
        return std::ptr::null_mut();
    }
    STATE.with_borrow_mut(|s| {
        s.data.resize(len, 0);
        s.data.as_mut_ptr()
    })
}

#[no_mangle]
pub extern "C" fn alloc_model(total_len: usize) -> usize {
    if total_len == 0 || total_len > MAX_ASSETS {
        return 0;
    }
    STATE.with_borrow_mut(|s| {
        s.model = None;
        s.data = Vec::new();
        if s.data.try_reserve_exact(total_len).is_err() {
            return 0;
        }
        s.data.resize(total_len, 0);
        1
    })
}

#[no_mangle]
pub extern "C" fn write_chunk(offset: usize, len: usize) -> *mut u8 {
    STATE.with_borrow_mut(|s| {
        let Some(end) = offset.checked_add(len) else {
            return std::ptr::null_mut();
        };
        if end > s.data.len() {
            return std::ptr::null_mut();
        }
        unsafe { s.data.as_mut_ptr().add(offset) }
    })
}

#[no_mangle]
pub extern "C" fn process(mode: u32) -> usize {
    STATE.with_borrow_mut(|s| {
        let result = if mode == 0 {
            s.model = None;
            let raw = std::mem::take(&mut s.data);
            Model::load_owned(raw).map(|m| {
                let info = json!({"id":m.fingerprint});
                s.model = Some(m);
                info
            })
        } else if mode == 3 {
            std::str::from_utf8(&s.data)
                .map_err(|_| "Invalid UTF-8")
                .and_then(|pair| {
                    let (en, mni) = pair.split_once('\t').ok_or("Expected tab-separated pair")?;
                    let model = s.model.as_mut().ok_or("No model")?;
                    model.save_memory(en, mni)?;
                    Ok(json!({"saved": true}))
                })
        } else {
            std::str::from_utf8(&s.data)
                .map_err(|_| "Invalid UTF-8")
                .and_then(|text| {
                    let model = s.model.as_ref().ok_or("No model")?;
                    model.translate(text, mode == 1).map(|out| json!(out))
                })
        };
        s.data = result
            .unwrap_or_else(|e| json!({"error":e}))
            .to_string()
            .into_bytes();
        s.data.len()
    })
}

#[no_mangle]
pub extern "C" fn response() -> *const u8 {
    STATE.with_borrow(|s| s.data.as_ptr())
}
