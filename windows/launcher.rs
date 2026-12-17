#![windows_subsystem = "windows"]

use std::{
    env,
    io::{self, Read, Write},
    net::{TcpListener, TcpStream},
    path::PathBuf,
    process::Command,
    sync::{
        atomic::{AtomicU64, Ordering},
        Arc,
    },
    thread,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

static PAGE: &[u8] = include_bytes!(env!("MAYEK_PAGE"));
static MODEL: &[u8] = include_bytes!(env!("MAYEK_MODEL"));
const STAMP: &[u8] = b"MAYEK-STUDIO-0.3.0-B2";

fn now_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs()
}

fn find_browser() -> io::Result<PathBuf> {
    for var in ["ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"] {
        if let Some(dir) = env::var_os(var) {
            for rel in [
                r"Microsoft\Edge\Application\msedge.exe",
                r"Google\Chrome\Application\chrome.exe",
            ] {
                let exe = PathBuf::from(&dir).join(rel);
                if exe.is_file() {
                    return Ok(exe);
                }
            }
        }
    }
    Err(io::ErrorKind::NotFound.into())
}

fn already_running(port: u16) -> bool {
    let Ok(mut s) = TcpStream::connect_timeout(
        &format!("127.0.0.1:{port}").parse().unwrap(),
        Duration::from_millis(180),
    ) else {
        return false;
    };
    let _ = s.set_read_timeout(Some(Duration::from_millis(250)));
    if s.write_all(b"GET /ping HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
        .is_err()
    {
        return false;
    }
    let mut resp = Vec::new();
    let _ = s.read_to_end(&mut resp);
    resp.windows(STAMP.len()).any(|w| w == STAMP)
}

fn query_param(query: &str, key: &str) -> Option<usize> {
    for kv in query.split('&') {
        if let Some((k, v)) = kv.split_once('=') {
            if k == key {
                return v.parse::<usize>().ok();
            }
        }
    }
    None
}

fn send_resp(stream: &mut TcpStream, ctype: &str, body: &[u8]) {
    let hdr = format!(
        "HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\nContent-Length: {}\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n",
        body.len()
    );
    let _ = stream.write_all(hdr.as_bytes());
    let _ = stream.write_all(body);
}

fn handle(mut stream: TcpStream) {
    let _ = stream.set_read_timeout(Some(Duration::from_secs(5)));
    let mut buf = [0u8; 2048];
    let Ok(n) = stream.read(&mut buf) else {
        return;
    };
    if n == 0 {
        return;
    }
    let req = String::from_utf8_lossy(&buf[..n]);
    let full = req
        .lines()
        .next()
        .and_then(|l| l.split_whitespace().nth(1))
        .unwrap_or("/");
    let (clean, query) = full.split_once('?').unwrap_or((full, ""));
    match clean {
        "/" | "/index.html" => send_resp(&mut stream, "text/html; charset=utf-8", PAGE),
        "/ping" => send_resp(&mut stream, "text/plain; charset=utf-8", STAMP),
        "/model.meta" => {
            let meta = format!("{{\"size\":{}}}", MODEL.len());
            send_resp(&mut stream, "application/json; charset=utf-8", meta.as_bytes());
        }
        "/model.chunk" => {
            let off = query_param(query, "off").unwrap_or(0);
            let len = query_param(query, "len").unwrap_or(0);
            if off < MODEL.len() {
                let end = MODEL.len().min(off.saturating_add(len));
                send_resp(&mut stream, "application/octet-stream", &MODEL[off..end]);
            } else {
                send_resp(&mut stream, "application/octet-stream", &[]);
            }
        }
        "/model.bin" => send_resp(&mut stream, "application/octet-stream", MODEL),
        _ => {
            let _ = stream.write_all(
                b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
            );
        }
    }
}

fn main() -> io::Result<()> {
    let browser = find_browser()?;
    let mut listener = None;
    let mut chosen_port = 55620u16;
    for port in 55620..=55628 {
        if already_running(port) {
            Command::new(&browser)
                .arg(format!("--app=http://127.0.0.1:{port}/"))
                .spawn()?;
            return Ok(());
        }
        if let Ok(l) = TcpListener::bind(("127.0.0.1", port)) {
            chosen_port = port;
            listener = Some(l);
            break;
        }
    }
    let listener = match listener {
        Some(l) => l,
        None => {
            let l = TcpListener::bind(("127.0.0.1", 0))?;
            chosen_port = l.local_addr()?.port();
            l
        }
    };
    listener.set_nonblocking(true)?;
    Command::new(&browser)
        .arg(format!("--app=http://127.0.0.1:{chosen_port}/"))
        .spawn()?;

    let last_active = Arc::new(AtomicU64::new(now_secs()));
    loop {
        match listener.accept() {
            Ok((stream, _)) => {
                last_active.store(now_secs(), Ordering::Relaxed);
                thread::spawn(move || handle(stream));
            }
            Err(ref e) if e.kind() == io::ErrorKind::WouldBlock => {
                if now_secs().saturating_sub(last_active.load(Ordering::Relaxed)) > 1800 {
                    break;
                }
                thread::sleep(Duration::from_millis(30));
            }
            Err(_) => break,
        }
    }
    Ok(())
}
