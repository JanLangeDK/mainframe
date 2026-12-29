//! BKDUMP (masters) and BKHLIST (history).
use super::{Args, Outcome};
use crate::domain::Entry;
use crate::report::{edit, edit_rate, line};
use crate::store::Store;
use crate::text::pad;

pub fn dump_lines(s: &Store) -> Vec<String> {
    let mut out = vec![];
    for a in s.accounts().values() {
        out.push(line(&[
            &a.no, " ", &a.customer, " ", &a.kind, &a.status, " ", &edit(a.balance, "+9(11).99"), " ",
            &edit(a.overdraft_limit, "9(7).99"), " ", &edit_rate(a.credit_rate, ".9(5)"), " ",
            &edit_rate(a.overdraft_rate, ".9(5)"), " ", &pad(&a.last_activity, 8), " ", &a.fee_date,
        ]));
        out.push(line(&[
            &a.no, " ACR ", &edit(a.accrued_credit, "+9(9).9(6)"), " ", &edit(a.accrued_debit, "+9(9).9(6)"), " ",
            &edit(a.statement_opening, "+9(11).99"),
        ]));
    }
    for c in s.customers().values() {
        out.push(line(&[&c.id, " ", &c.status, " ", &c.name]));
        out.extend(c.address.iter().map(|x| line(&[&c.id, "   ", x])));
    }
    out
}

pub fn dump(a: &Args) -> Outcome {
    Outcome { lines: dump_lines(&a.store), ..Default::default() }
}

pub fn history(a: &Args) -> Outcome {
    let which = a.sets["HIST"].as_str();
    let entries: Vec<Entry> = if which == "WORK.HIST" {
        a.store.read("hist")
    } else {
        let mut gens = a.store.generations::<Entry>("hist");
        match which.strip_prefix("HIST(").and_then(|x| x.strip_suffix(')')) {
            Some(n) => gens.swap_remove((gens.len() as i64 - 1 + n.parse::<i64>().unwrap()) as usize),
            None => gens.into_iter().rev().flatten().collect(),
        }
    };
    let lines = entries
        .iter()
        .map(|e| {
            line(&[
                &e.date, " ", &format!("{:06}", e.seq), " ", &e.leg, " ", &e.account, " ", &e.kind, " ",
                &edit(e.amount, "+9(9).99"), " ", &edit(e.balance, "+9(11).99"), " ", &pad(&e.tran_id, 12), " ",
                &e.narrative,
            ])
        })
        .collect();
    Outcome { lines, ..Default::default() }
}
