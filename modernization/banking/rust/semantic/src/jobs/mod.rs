//! The batch jobs: same inputs, datasets, reports and return codes as the legacy JCL jobs (CONTRACT.md).
mod daily;
mod end_of_day;
mod listings;
mod setup;
mod statements;

use crate::domain::SysCtl;
use crate::rules;
use crate::store::Store;
use crate::text::card;
use std::collections::HashMap;

#[derive(Default)]
pub struct Outcome {
    pub rc: i32,
    pub lines: Vec<String>,
    pub abends: Vec<String>,
    pub not_executed: Vec<String>,
    pub log: Vec<String>,
}

pub struct Args {
    pub store: Store,
    pub date: String,
    pub sets: HashMap<String, String>,
    pub files: HashMap<String, Vec<String>>,
}

impl Args {
    pub fn cards(&self, name: &str) -> Vec<String> {
        self.files.get(name).map(|v| v.iter().map(|l| card(l)).collect()).unwrap_or_default()
    }
}

/// The operations guard of a job: a refusal (RC 16, later steps skipped), or None when allowed.
fn refusal(a: &Args, function: &str, ctl: &SysCtl, skipped: &[&str]) -> Option<Outcome> {
    let reason = rules::operations_refusal(function, &a.date, ctl);
    if reason.is_empty() {
        return None;
    }
    Some(Outcome {
        rc: 16,
        not_executed: skipped.iter().map(|s| s.to_string()).collect(),
        log: vec![
            format!("BKCTL {function} {} REFUSED: {reason}", a.date),
            format!("BKCTL LAST COMPLETED {} IN PROGRESS {} {}", ctl.last, ctl.open, ctl.stage),
        ],
        ..Default::default()
    })
}

pub fn run(job: &str, a: &Args) -> Option<Outcome> {
    Some(match job {
        "BKINIT" => setup::init(a),
        "BKLOADM" => setup::load_masters(a),
        "BKVAL" => daily::validate(a),
        "BKBKUP" => daily::backup(a),
        "BKPOST" => daily::post(a),
        "BKINT" => daily::interest(a),
        "BKREC" => end_of_day::reconcile(a),
        "BKSTM" => statements::run(a),
        "BKEXC" => end_of_day::exceptions(a),
        "BKCOMIT" => daily::commit(a),
        "BKREST" => daily::restart(a),
        "BKDUMP" => listings::dump(a),
        "BKHLIST" => listings::history(a),
        _ => return None,
    })
}
