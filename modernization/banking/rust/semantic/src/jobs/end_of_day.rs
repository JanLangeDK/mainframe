//! End of day: BKREC reconciliation (BR-R01..R04) and BKEXC exceptions report.
use super::{Args, Outcome};
use crate::domain::{Account, Control, Entry, Flow, Transaction};
use crate::money::Money;
use crate::report::{COUNT, check, edit_count, line, money, remainder};
use crate::rules::reason_text;
use crate::text::{collate, pad};

pub fn reconcile(a: &Args) -> Outcome {
    let s = &a.store;
    let before: Money = s.generations::<Account>("acctbk").pop().unwrap_or_default().iter().map(|x| x.balance).sum();
    let after: Money = s.accounts().values().map(|x| x.balance).sum();
    let hist: Vec<Entry> = s.read("hist");
    let hp = Flow::of(hist.iter().filter(|e| !e.interest()));
    let hi = Flow::of(hist.iter().filter(|e| e.interest()));
    let (val, post, intr): (Control, Control, Control) = (s.first("valctl"), s.first("postctl"), s.first("intctl"));
    let checks = [
        ("BR-R01 BALANCES", after == before + hp.credits + hi.credits - hp.debits - hi.debits),
        (
            "BR-R02 RECORD COUNTS",
            val.counts[0] == val.counts[1] + val.counts[2] && val.counts[1] == post.counts[0] + post.counts[1],
        ),
        (
            "BR-R03 CONTROL TOTALS",
            [&val, &post, &intr].iter().all(|c| c.date == a.date) && hp.matches(&post) && hi.matches(&intr),
        ),
    ];
    let mut lines = vec![
        line(&["BKREC RECONCILE   BUSINESS DATE ", &pad(&a.date, 8)]),
        money("BALANCES BEFORE", before),
        money("CREDITS", hp.credits + hi.credits),
        money("DEBITS", hp.debits + hi.debits),
        money("BALANCES AFTER", after),
    ];
    lines.extend(checks.iter().map(|(label, ok)| check(label, *ok)));
    lines.push(remainder("BR-R04 DISCARDED", intr.remainder));
    Outcome { rc: if checks.iter().all(|c| c.1) { 0 } else { 8 }, lines, ..Default::default() }
}

pub fn exceptions(a: &Args) -> Outcome {
    let mut rejects: Vec<Transaction> = a.store.read("valrej");
    rejects.extend(a.store.read::<Transaction>("postrej"));
    rejects.sort_by(|x, y| collate(&x.reason, &y.reason).then(collate(x.id(), y.id())).then(x.seq.cmp(&y.seq)));
    let mut lines = vec![line(&["BKEXC EXCEPTIONS  BUSINESS DATE ", &pad(&a.date, 8)])];
    for group in rejects.chunk_by(|x, y| x.reason == y.reason) {
        let reason = &group[0].reason;
        let text = pad(reason_text(reason), 25);
        lines.extend(group.iter().map(|t| line(&[reason, " ", &text, " ", &format!("{:06}", t.seq), " ", &t.card])));
        lines.push(line(&["TOTAL ", reason, " ", &text, &edit_count(group.len(), COUNT)]));
    }
    lines.push(line(&[&pad("TOTAL EXCEPTIONS", 35), &edit_count(rejects.len(), COUNT)]));
    Outcome { lines, ..Default::default() }
}
