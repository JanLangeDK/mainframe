//! Month end: BKSTM account statements (BR-S01) with the closing balance check (BR-S02).
use super::{Args, Outcome, refusal};
use crate::domain::{Account, Customer, Entry, SysCtl};
use crate::money::Money;
use crate::report::{check, counted, edit, line};
use crate::store::{Key, Masters};
use crate::text::{collate, pad};
use std::collections::BTreeMap;

const BALANCE: &str = "-Z,ZZZ,ZZZ,ZZ9.99";

/// Every history generation plus WORK.HIST, for one month: account -> entries in statement order.
fn month_history(a: &Args, month: &str) -> BTreeMap<Key, Vec<Entry>> {
    let mut all: Vec<Entry> = a.store.generations::<Entry>("hist").into_iter().flatten().collect();
    all.extend(a.store.read::<Entry>("hist"));
    all.retain(|e| e.date.starts_with(month));
    all.sort_by(|x, y| {
        collate(&x.account, &y.account).then(collate(&x.date, &y.date)).then(x.seq.cmp(&y.seq)).then(collate(&x.leg, &y.leg))
    });
    let mut out: BTreeMap<Key, Vec<Entry>> = BTreeMap::new();
    for e in all {
        out.entry(Key(e.account.clone())).or_default().push(e);
    }
    out
}

fn statement(a: &Account, customer: Option<&Customer>, entries: &[Entry], lines: &mut Vec<String>) -> Money {
    let (name, address) = match customer {
        Some(c) => (c.name.as_str(), c.address.clone()),
        None => ("*** CUSTOMER NOT FOUND", Default::default()),
    };
    lines.push(line(&["STATEMENT ACCOUNT ", &a.no, " CUSTOMER ", &a.customer]));
    lines.push(line(&["    ", &pad(name, 30)]));
    lines.extend(address.iter().map(|x| line(&["    ", &pad(x, 30)])));
    let mut running = a.statement_opening;
    lines.push(line(&[&pad("OPENING BALANCE", 74), &edit(running, BALANCE)]));
    for e in entries {
        running += e.amount;
        lines.push(line(&[
            &e.date, " ", &format!("{:06}", e.seq), " ", &e.kind, " ", &pad(&e.tran_id, 12), " ", &pad(&e.narrative, 24),
            " ", &edit(e.amount, "-ZZZ,ZZZ,ZZ9.99"), " ", &edit(running, BALANCE),
        ]));
    }
    lines.push(line(&[&pad("CLOSING BALANCE", 74), &edit(running, BALANCE)]));
    running
}

pub fn run(a: &Args) -> Outcome {
    let mut ctl: SysCtl = a.store.first("sysctl");
    if let Some(r) = refusal(a, "STATEMNT", &ctl, &["INITW", "SORT", "STM", "DONE"]) {
        return r;
    }
    ctl.statements = "S".into();
    a.store.write("sysctl", &[ctl.clone()]);
    let month = &a.date[..6];
    let mut accounts: Masters<Account> = a.store.accounts();
    let customers = a.store.customers();
    let history = month_history(a, month);
    let mut lines = vec![line(&["BKSTM STATEMENTS  PERIOD ", month])];
    let (mut count, mut ok) = (0, true);
    for acct in accounts.values_mut() {
        let entries = history.get(&Key(acct.no.clone())).map_or(&[][..], Vec::as_slice);
        if entries.is_empty() && acct.balance.is_zero() {
            continue;
        }
        count += 1;
        let closing = statement(acct, customers.get(&Key(acct.customer.clone())), entries, &mut lines);
        if closing != acct.balance {
            ok = false;
            lines.push(line(&["*** BR-S02 CLOSING BALANCE DIFFERS FROM MASTER  ", &edit(acct.balance, BALANCE)]));
        }
        lines.push(String::new());
        acct.statement_opening = closing;
    }
    a.store.save_accounts(&accounts);
    lines.push(counted("STATEMENTS", count));
    lines.push(check("BR-S02 CLOSING = MASTER", ok));
    if !ok {
        return Outcome { rc: 8, lines, not_executed: vec!["DONE".into()], ..Default::default() };
    }
    ctl.statements = "Y".into();
    a.store.write("sysctl", &[ctl]);
    Outcome { lines, ..Default::default() }
}
