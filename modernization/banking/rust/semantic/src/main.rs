//! Banking batch jobs, Rust semantic modernization. Contract: modernization/banking/CONTRACT.md.
//! Usage: bank JOB --data DIR [--date YYYYMMDD] [--set KEY=VALUE]... [--file KEY=PATH]...
mod domain;
mod jobs;
mod money;
mod report;
mod rules;
mod store;
mod text;

use std::collections::HashMap;
use std::io::Write;
use std::path::PathBuf;
use std::process::ExitCode;

fn key_value(s: &str) -> (String, String) {
    let (k, v) = s.split_once('=').unwrap_or((s, ""));
    (k.to_string(), v.to_string())
}

fn main() -> ExitCode {
    let argv: Vec<String> = std::env::args().skip(1).collect();
    let (mut data, mut date, mut sets, mut files) = (String::new(), String::new(), HashMap::new(), HashMap::new());
    for pair in argv[1..].chunks(2) {
        let value = pair.get(1).cloned().unwrap_or_default();
        match pair[0].as_str() {
            "--data" => data = value,
            "--date" => date = value,
            "--set" => {
                let (k, v) = key_value(&value);
                sets.insert(k, v);
            }
            "--file" => {
                let (k, path) = key_value(&value);
                let lines = std::fs::read_to_string(&path).map(|t| t.lines().map(String::from).collect()).unwrap_or_default();
                files.insert(k, lines);
            }
            other => {
                eprintln!("unknown option {other}");
                return ExitCode::from(5);
            }
        }
    }
    let args = jobs::Args { store: store::Store::new(PathBuf::from(data)), date, sets, files };
    let Some(out) = jobs::run(&argv[0], &args) else {
        eprintln!("unknown job {}", argv[0]);
        return ExitCode::from(5);
    };
    for l in &out.log {
        eprintln!("{l}");
    }
    for c in &out.abends {
        eprintln!("ABEND {c}");
    }
    for s in &out.not_executed {
        eprintln!("NOT EXECUTED {s}");
    }
    if !out.lines.is_empty() {
        let mut stdout = std::io::stdout().lock();
        stdout.write_all((out.lines.join("\n") + "\n").as_bytes()).unwrap();
    }
    ExitCode::from(out.rc as u8)
}
