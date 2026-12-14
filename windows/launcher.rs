#![windows_subsystem = "windows"]

use std::{env, fs, io, path::PathBuf, process::Command};

fn main() -> io::Result<()> {
    let path = env::var_os("LOCALAPPDATA").ok_or(io::ErrorKind::NotFound)?;
    let directory = PathBuf::from(path).join("Pastemedia").join("Mayek");
    fs::create_dir_all(&directory)?;
    let page = directory.join("index.html");
    let content = include_bytes!(env!("MAYEK_PAGE"));
    if fs::read(&page).ok().as_deref() != Some(content.as_slice()) {
        fs::write(&page, content)?;
    }
    let edge = ["ProgramFiles(x86)", "ProgramFiles"]
        .into_iter()
        .filter_map(env::var_os)
        .map(|dir| PathBuf::from(dir).join(r"Microsoft\Edge\Application\msedge.exe"))
        .find(|exe| exe.is_file())
        .ok_or(io::ErrorKind::NotFound)?;
    let url = page
        .to_string_lossy()
        .replace('\\', "/")
        .replace('%', "%25")
        .replace('#', "%23")
        .replace(' ', "%20");
    Command::new(edge)
        .arg(format!("--app=file:///{url}"))
        .spawn()?;
    Ok(())
}
