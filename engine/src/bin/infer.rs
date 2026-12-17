use mayek::Model;
use serde_json::json;
use std::io::{self, BufRead};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args()
        .nth(1)
        .ok_or("infer MODEL [--neural] < lines.txt")?;
    let model = Model::load_owned(std::fs::read(path)?)?;
    let memory = !std::env::args().any(|a| a == "--neural");
    for line in io::stdin().lock().lines() {
        let result = match model.translate(&line?, memory) {
            Ok(o) => json!(o),
            Err(e) => json!({"error":e}),
        };
        println!("{result}");
    }
    Ok(())
}
