//! The daily cycle: BKVAL, BKBKUP, BKPOST, BKINT, BKCOMIT and BKREST.
use super::{Args, Outcome, refusal, refused};
use crate::domain::{Account, Control, Customer, Entry, Flow, INTEREST_SEQ, SysCtl, Transaction};
use crate::money::Money;
use crate::report::{counted, line, money, remainder};
use crate::rules;
use crate::store::{Key, Masters};
use crate::text::pad;

pub fn validate(a: &Args) -> Outcome {
    let ctl: SysCtl = a.store.first("sysctl");
    let reason =
        if !rules::business_date(&a.date).0 { "INVALID BUSINESS DATE" } else { rules::operations_refusal("VALIDATE", &a.date, &ctl) };
    if !reason.is_empty() {
        let lines = vec![
            line(&["BKVAL REFUSED: ", reason]),
            line(&["DATE ", &pad(&a.date, 8), " LAST COMPLETED ", &pad(&ctl.last, 8), " IN PROGRESS ", &pad(&ctl.open, 8)]),
        ];
        return Outcome { rc: 16, lines, ..Default::default() };
    }
    let mut all: Vec<Transaction> =
        a.cards("TRANSACTIONS").into_iter().enumerate().map(|(i, c)| Transaction::new(c, i as u32 + 1)).collect();
    rules::mark_duplicates(&mut all);
    for t in &mut all {
        let code = rules::validation_reason(t, &a.date);
        t.reason = if code.is_empty() && t.duplicate { "V08" } else { code }.to_string();
    }
    let read = all.len();
    let (valid, rejects): (Vec<_>, Vec<_>) = all.into_iter().partition(|t| t.reason.is_empty());
    let amount: Money = valid.iter().map(Transaction::amount).sum();
    a.store.write("valid", &valid);
    a.store.write("valrej", &rejects);
    let ctl = Control {
        job: "BKVAL".into(),
        date: a.date.clone(),
        counts: [read, valid.len(), rejects.len(), 0],
        amounts: [amount, Money::ZERO],
        remainder: Money::ZERO,
    };
    a.store.write("valctl", &[ctl]);
    let lines = vec![
        line(&["BKVAL VALIDATION  BUSINESS DATE ", &pad(&a.date, 8)]),
        counted("RECORDS READ", read),
        counted("VALID", valid.len()),
        counted("REJECTED", rejects.len()),
        money("VALID AMOUNT", amount),
    ];
    Outcome { lines, ..Default::default() }
}

pub fn backup(a: &Args) -> Outcome {
    let ctl: SysCtl = a.store.first("sysctl");
    if let Some(r) = refusal(a, "BACKUP", &ctl, &["BACKUP", "OPEN"]) {
        return r;
    }
    if a.store.first::<Control>("valctl").date != a.date {
        return refused(a, "BACKUP", &ctl, "LAST GOOD VALIDATION IS NOT OF THIS DATE", &["BACKUP", "OPEN"]);
    }
    a.store.add_generation("acctbk", &a.store.accounts().into_values().collect::<Vec<_>>());
    a.store.add_generation("custbk", &a.store.customers().into_values().collect::<Vec<_>>());
    record_stage(a, &ctl, "OPENED");
    Outcome { log: vec![format!("BKCTL OPEN {} OK", a.date)], ..Default::default() }
}

/// Records how far the day in progress is (BR-O05); a new stage forgets its checks (BR-O06).
fn record_stage(a: &Args, ctl: &SysCtl, stage: &str) {
    let day = SysCtl { last: ctl.last.clone(), open: a.date.clone(), stage: stage.into(), ..Default::default() };
    a.store.write("sysctl", &[day]);
}

/// Records a history dataset holds for SPACE=(TRK,(p,s)): 15 secondary extents, 190 records a track.
fn history_capacity(space: &str) -> usize {
    let inner = space.trim_start_matches("(TRK,(").trim_end_matches("))");
    let (p, s) = inner.split_once(',').expect("SPACE (TRK,(p,s))");
    (p.parse::<usize>().unwrap() + 15 * s.parse::<usize>().unwrap()) * 190
}

/// BR-P01..P06 over the day's valid transactions, in input order.
struct Posting {
    accounts: Masters<Account>,
    date: String,
    capacity: usize,
    history: Vec<Entry>,
    rejects: Vec<Transaction>,
    posted: usize,
    fees: usize,
}

struct OutOfSpace;

impl Posting {
    fn record(&mut self, t: &Transaction, no: &str, kind: &str, amount: Money, leg: &str) -> Result<(), OutOfSpace> {
        if self.history.len() == self.capacity {
            return Err(OutOfSpace);
        }
        let balance = self.accounts[&Key(no.into())].balance;
        self.history.push(Entry {
            date: self.date.clone(),
            account: no.into(),
            seq: t.seq,
            kind: kind.into(),
            amount,
            balance,
            tran_id: t.id().into(),
            narrative: t.narrative().into(),
            leg: leg.into(),
        });
        Ok(())
    }

    fn post(&mut self, mut t: Transaction) -> Result<(), OutOfSpace> {
        let transfer = t.kind() == "XFR";
        let (main_key, to_key) = (Key(t.account().into()), Key(t.to_account().into()));
        let to = if transfer { self.accounts.get(&to_key) } else { None };
        t.reason = rules::posting_reason(&t, self.accounts.get(&main_key), to).to_string();
        if !t.reason.is_empty() {
            self.rejects.push(t);
            return Ok(());
        }
        self.posted += 1;
        let movement = if t.kind() == "DEP" { t.amount() } else { -t.amount() };
        let main = self.accounts.get_mut(&main_key).unwrap();
        let old = main.balance;
        main.balance += movement;
        main.last_activity = self.date.clone();
        let fee = if t.kind() == "DEP" { Money::ZERO } else { rules::overdraft_fee(main, old, &self.date) };
        let no = main.no.clone();
        self.record(&t, &no, if transfer { "XFO" } else { t.kind() }, movement, "1")?;
        if !fee.is_zero() {
            self.fees += 1;
            let main = self.accounts.get_mut(&main_key).unwrap();
            main.balance -= fee;
            main.fee_date = self.date.clone();
            self.record(&t, &no, "FEE", -fee, "3")?;
        }
        if transfer {
            let to = self.accounts.get_mut(&to_key).unwrap();
            to.balance += t.amount();
            to.last_activity = self.date.clone();
            self.record(&t, t.to_account(), "XFI", t.amount(), "2")?;
        }
        Ok(())
    }
}

pub fn post(a: &Args) -> Outcome {
    let day: SysCtl = a.store.first("sysctl");
    if let Some(r) = refusal(a, "POST", &day, &["CLEAN", "POST", "DONE"]) {
        return r;
    }
    record_stage(a, &day, "POSTING");
    a.store.delete(&["hist", "postrej", "postctl"]);
    let space = a.sets.get("HISTSPC").map_or("(TRK,(30,30))", String::as_str);
    let mut p = Posting {
        accounts: a.store.accounts(),
        date: a.date.clone(),
        capacity: history_capacity(space),
        history: vec![],
        rejects: vec![],
        posted: 0,
        fees: 0,
    };
    let completed = a.store.read::<Transaction>("valid").into_iter().try_for_each(|t| p.post(t)).is_ok();
    a.store.write("hist", &p.history); // after an abend the partial work files remain; masters unchanged
    a.store.write("postrej", &p.rejects);
    if !completed {
        return Outcome { abends: vec!["POST:SD37".into()], not_executed: vec!["DONE".into()], ..Default::default() };
    }
    a.store.save_accounts(&p.accounts);
    let flow = Flow::of(&p.history);
    let ctl = Control {
        job: "BKPOST".into(),
        date: a.date.clone(),
        counts: [p.posted, p.rejects.len(), p.history.len(), p.fees],
        amounts: [flow.credits, flow.debits],
        remainder: Money::ZERO,
    };
    a.store.write("postctl", &[ctl]);
    record_stage(a, &day, "POSTED");
    let lines = vec![
        line(&["BKPOST POSTING    BUSINESS DATE ", &pad(&a.date, 8)]),
        counted("POSTED", p.posted),
        counted("REJECTED", p.rejects.len()),
        counted("HISTORY RECORDS", p.history.len()),
        counted("OVERDRAFT FEES", p.fees),
        money("CREDITS", flow.credits),
        money("DEBITS", flow.debits),
    ];
    Outcome { lines, ..Default::default() }
}

fn interest_entry(date: &str, a: &Account, kind: &str, amount: Money, balance: Money, text: &str, leg: &str) -> Entry {
    Entry {
        date: date.into(),
        account: a.no.clone(),
        seq: INTEREST_SEQ,
        kind: kind.into(),
        amount,
        balance,
        tran_id: "INTEREST".into(),
        narrative: text.into(),
        leg: leg.into(),
    }
}

pub fn interest(a: &Args) -> Outcome {
    let day: SysCtl = a.store.first("sysctl");
    if let Some(r) = refusal(a, "INTEREST", &day, &["CLEAN", "INT", "DONE"]) {
        return r;
    }
    record_stage(a, &day, "INTEREST");
    a.store.delete(&["intctl"]);
    let (valid, month_end) = rules::business_date(&a.date);
    if !valid {
        return Outcome {
            rc: 16,
            lines: vec!["BKINT REFUSED: INVALID BUSINESS DATE".into()],
            not_executed: vec!["DONE".into()],
            ..Default::default()
        };
    }
    let mut accounts = a.store.accounts();
    let mut entries = vec![];
    let (mut accrued, mut credits, mut debits, mut remainders) = (0, Money::ZERO, Money::ZERO, Money::ZERO);
    for acct in accounts.values_mut() {
        let i = rules::apply_interest(acct, month_end);
        accrued += usize::from(i.accrued);
        credits += i.credit;
        debits += i.debit;
        remainders += i.remainder;
        if !i.credit.is_zero() {
            entries.push(interest_entry(&a.date, acct, "INT", i.credit, acct.balance + i.debit, "CREDIT INTEREST", "1"));
        }
        if !i.debit.is_zero() {
            entries.push(interest_entry(&a.date, acct, "ODI", -i.debit, acct.balance, "OVERDRAFT INTEREST", "2"));
        }
        if !i.credit.is_zero() || !i.debit.is_zero() {
            acct.last_activity = a.date.clone();
        }
    }
    a.store.save_accounts(&accounts);
    let mut hist: Vec<Entry> = a.store.read("hist");
    hist.extend_from_slice(&entries);
    a.store.write("hist", &hist);
    let ctl = Control {
        job: "BKINT".into(),
        date: a.date.clone(),
        counts: [accounts.len(), accrued, entries.len(), 0],
        amounts: [credits, debits],
        remainder: remainders,
    };
    a.store.write("intctl", &[ctl]);
    record_stage(a, &day, "INTDONE");
    let lines = vec![
        line(&["BKINT INTEREST    BUSINESS DATE ", &pad(&a.date, 8), "  MONTH END ", if month_end { "Y" } else { "N" }]),
        counted("ACCOUNTS READ", accounts.len()),
        counted("ACCRUED", accrued),
        counted("HISTORY RECORDS", entries.len()),
        money("CREDIT INTEREST", credits),
        money("DEBIT INTEREST", debits),
        remainder("DISCARDED SUB-CENT", remainders),
    ];
    Outcome { lines, ..Default::default() }
}

pub fn commit(a: &Args) -> Outcome {
    if let Some(r) = refusal(a, "COMMIT", &a.store.first("sysctl"), &["COMMIT"]) {
        return r;
    }
    let hist: Vec<Entry> = a.store.read("hist");
    if hist.len() > history_capacity(a.sets.get("COMTSPC").map_or("(TRK,(30,30))", String::as_str)) {
        return Outcome { abends: vec!["COMMIT:SD37".into()], ..Default::default() };
    }
    a.store.add_generation("hist", &hist);
    a.store.write("sysctl", &[SysCtl { last: a.date.clone(), ..Default::default() }]);
    Outcome { log: vec![format!("BKCOMIT {} HISTORY RECORDS {:07}", a.date, hist.len())], ..Default::default() }
}

pub fn restart(a: &Args) -> Outcome {
    let day: SysCtl = a.store.first("sysctl");
    if let Some(r) = refusal(a, "RESTART", &day, &["RESTORE", "REOPEN"]) {
        return r;
    }
    record_stage(a, &day, "RESTORE");
    let mut accounts = a.store.accounts();
    for x in a.store.generations::<Account>("acctbk").pop().unwrap_or_default() {
        accounts.insert(Key(x.no.clone()), x);
    }
    let mut customers = a.store.customers();
    for x in a.store.generations::<Customer>("custbk").pop().unwrap_or_default() {
        customers.insert(Key(x.id.clone()), x);
    }
    a.store.save_accounts(&accounts);
    a.store.save_customers(&customers);
    record_stage(a, &day, "OPENED");
    Outcome::default()
}
