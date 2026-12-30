//! End of day: BKREC reconciliation (BR-R01..R06) and BKEXC exceptions report.
use super::detail::{self, Findings};
use super::{Args, Outcome, record_check};
use crate::domain::{Account, Control, Entry, Flow, Transaction};
use crate::money::Money;
use crate::report::{COUNT, check, edit_count, errors, line, money, remainder};
use crate::rules::reason_text;
use crate::text::{collate, pad};

pub fn reconcile(a: &Args) -> Outcome {
    let s = &a.store;
    let mut out = Outcome::default();
    record_check(a, &mut out, "RECON", |c| c.reconciled.clear());
    if out.rc != 0 {
        let skipped = ["EXPECT", "EMPTY", "EMPTY2", "SORTEXP", "SORTHIS", "DETAIL", "REC", "DONE"];
        out.not_executed = skipped.map(String::from).to_vec();
        return out;
    }
    let (backup, masters) = (s.generations::<Account>("acctbk").pop().unwrap_or_default(), s.accounts());
    let before: Money = backup.iter().map(|x| x.balance).sum();
    let after: Money = masters.values().map(|x| x.balance).sum();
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
    out.lines = vec![
        line(&["BKREC RECONCILE   BUSINESS DATE ", &pad(&a.date, 8)]),
        money("BALANCES BEFORE", before),
        money("CREDITS", hp.credits + hi.credits),
        money("DEBITS", hp.debits + hi.debits),
        money("BALANCES AFTER", after),
    ];
    out.lines.extend(checks.iter().map(|(label, ok)| check(label, *ok)));
    out.lines.push(remainder("BR-R04 DISCARDED", intr.remainder));
    let found = detail::check(&a.date, backup, &masters, &s.read("valid"), &s.read("postrej"), hist);
    out.lines.extend(finding_lines(&found));
    if checks.iter().all(|c| c.1) && found.clean() {
        record_check(a, &mut out, "RECONOK", |c| c.reconciled = "Y".into());
    } else {
        out.rc = 8;
        out.not_executed = vec!["DONE".into()];
    }
    out
}

/// BR-R05 and BR-R06, printed only when they fail: number of errors and the first one.
fn finding_lines(found: &Findings) -> Vec<String> {
    let mut lines = vec![];
    if let Some(e) = found.accounts.first() {
        let equal = "  BALANCE EQUAL: ACCRUALS DIFFER OR ACCOUNT MISSING";
        let note = if e.expected == e.found { equal } else { "" };
        lines.extend([
            check("BR-R05 ACCOUNTS", false),
            errors("  ACCOUNTS IN ERROR", found.accounts.len()),
            line(&["  FIRST: ACCOUNT ", &e.account, note]),
            money("  EXPECTED BALANCE", e.expected),
            money("  BALANCE FOUND", e.found),
        ]);
    }
    if let Some(e) = found.movements.first() {
        let seq = format!("{:06}", e.seq);
        lines.extend([
            check("BR-R06 TRANSACTIONS", false),
            errors("  MOVEMENTS IN ERROR", found.movements.len()),
            line(&["  FIRST: ", &pad(e.kind, 8), " ACCOUNT ", &e.account, " SEQ ", &seq, " ID ", &e.tran_id]),
        ]);
    }
    lines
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
    let mut out = Outcome { lines, ..Default::default() };
    record_check(a, &mut out, "EXCEPTOK", |c| c.exceptions = "Y".into());
    out
}
