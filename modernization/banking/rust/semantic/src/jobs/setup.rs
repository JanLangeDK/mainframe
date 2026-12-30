//! BKINIT (empty datasets), BKLOADM (masters from load cards) and the test-only BKFIXV.
use super::{Args, Outcome, listings, record_check};
use crate::domain::{Account, Customer, Entry, SysCtl, Transaction};
use crate::money::{Money, Rate};
use crate::store::{Key, Masters};
use crate::text::{collate, numeric};
use std::cmp::Ordering;

pub fn init(a: &Args) -> Outcome {
    a.store.add_generation::<Entry>("hist", &[]); // day 0
    a.store.write("sysctl", &[SysCtl { last: "00000000".into(), ..Default::default() }]);
    a.store.write::<Transaction>("valid", &[]);
    a.store.write::<Transaction>("valrej", &[]);
    a.store.delete(&["valctl"]);
    Outcome::default()
}

/// Test only: WORK.VALID becomes the one given transaction.
pub fn replace_valid(a: &Args) -> Outcome {
    let cards = a.cards("TRANSACTIONS").into_iter();
    a.store.write("valid", &cards.map(|c| Transaction::new(c, 1)).collect::<Vec<_>>());
    Outcome::default()
}

/// ACCTLOAD card -> account, None when a money or rate field is not numeric.
fn load_account(c: &str) -> Option<Account> {
    let f = [&c[21..34], &c[34..43], &c[43..48], &c[48..53], &c[53..62], &c[62..71]];
    if !f.iter().all(|x| numeric(x)) {
        return None;
    }
    let magnitude = Money::from_digits(f[0], 2);
    let balance = if &c[20..21] == "-" { -magnitude } else { magnitude };
    Some(Account {
        no: c[..10].into(),
        customer: c[10..18].into(),
        kind: c[18..19].into(),
        status: c[19..20].into(),
        balance,
        overdraft_limit: Money::from_digits(f[1], 2),
        credit_rate: Rate(f[2].parse().unwrap()),
        overdraft_rate: Rate(f[3].parse().unwrap()),
        accrued_credit: Money::from_digits(f[4], 6),
        accrued_debit: Money::from_digits(f[5], 6),
        statement_opening: balance,
        last_activity: c[71..79].trim_end().into(),
        fee_date: String::new(),
    })
}

fn not_after(a: &str, prev: Option<&str>) -> bool {
    prev.is_some_and(|p| collate(a, p) != Ordering::Greater)
}

fn load_accounts(mut cards: Vec<String>, errors: &mut Vec<String>) -> Masters<Account> {
    cards.sort_by(|x, y| collate(&x[..10], &y[..10]));
    let (mut out, mut prev) = (Masters::new(), None);
    for c in &cards {
        let no = &c[..10];
        if not_after(no, prev.as_deref()) {
            errors.push(format!("BKLOAD ACCOUNT OUT OF SEQUENCE {no}"));
        } else if let Some(acct) = load_account(c) {
            out.insert(Key(no.into()), acct);
        } else {
            errors.push(format!("BKLOAD ACCOUNT NOT NUMERIC {no}"));
        }
        prev = Some(no.to_string());
    }
    out
}

fn load_customers(mut cards: Vec<String>, errors: &mut Vec<String>) -> Masters<Customer> {
    cards.sort_by(|x, y| {
        collate(&x[1..9], &y[1..9]).then(collate(&x[..1], &y[..1])).then(collate(&x[9..10], &y[9..10]))
    });
    let (mut out, mut prev): (Masters<Customer>, Option<String>) = (Masters::new(), None);
    for c in &cards {
        let id = &c[1..9];
        let line = c.as_bytes()[9];
        if c.starts_with('1') {
            if not_after(id, prev.as_deref()) {
                errors.push(format!("BKLOAD CUSTOMER OUT OF SEQUENCE {id}"));
            }
            let name = c[10..40].trim_end().into();
            out.insert(Key(id.into()), Customer { id: id.into(), status: c[9..10].into(), name, address: Default::default() });
            prev = Some(id.to_string());
        } else if c.starts_with('2') && prev.as_deref() == Some(id) && (b'1'..=b'3').contains(&line) {
            out.get_mut(&Key(id.into())).unwrap().address[(line - b'1') as usize] = c[10..40].trim_end().into();
        } else {
            errors.push(format!("BKLOAD BAD CUSTOMER CARD {}", &c[..9]));
        }
    }
    out
}

pub fn load_masters(a: &Args) -> Outcome {
    let mut out = Outcome::default();
    record_check(a, &mut out, "RELOAD", |c| c.reconciled.clear()); // new masters were never reconciled
    if out.rc != 0 {
        out.not_executed = ["SRTACC", "SRTCUS", "LOAD", "DEFINE", "DUMP"].map(String::from).to_vec();
        return out;
    }
    let mut errors = vec![];
    let accounts = load_accounts(a.cards("ACCOUNTS"), &mut errors);
    let customers = load_customers(a.cards("CUSTOMERS"), &mut errors);
    if !errors.is_empty() {
        return Outcome { rc: 12, log: errors, not_executed: vec!["DEFINE".into(), "DUMP".into()], ..Default::default() };
    }
    a.store.save_accounts(&accounts);
    a.store.save_customers(&customers);
    Outcome { lines: listings::dump_lines(&a.store), ..Default::default() }
}
