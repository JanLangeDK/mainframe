//! Detail checks of the reconciliation: every account (BR-R05) and every transaction (BR-R06) by itself. Expected
//! movements come from the validated input and the posting rejects only, never from history or master.
use crate::domain::{Account, Entry, INTEREST_SEQ, Transaction};
use crate::money::Money;
use crate::rules;
use crate::store::{Key, Masters};
use std::collections::{BTreeSet, VecDeque};

#[derive(Clone, Copy, PartialEq)]
enum Kind {
    Movement(&'static str),
    Rejected,
    /// A reject that is no valid transaction.
    Stray,
}

/// A movement that should exist, or a reject.
#[derive(Clone)]
struct Expected {
    account: String,
    seq: u32,
    leg: &'static str,
    kind: Kind,
    amount: Money,
    tran_id: String,
    reason: String,
    /// The transaction concerns this account only.
    single: bool,
}

pub struct AccountError {
    pub account: String,
    pub expected: Money,
    pub found: Money,
}

pub struct MovementError {
    /// MISSING, EXTRA, DIFFERS, REJECT or RULE
    pub kind: &'static str,
    pub account: String,
    pub seq: u32,
    pub tran_id: String,
}

#[derive(Default)]
pub struct Findings {
    pub accounts: Vec<AccountError>,
    pub movements: Vec<MovementError>,
}

impl Findings {
    pub fn clean(&self) -> bool {
        self.accounts.is_empty() && self.movements.is_empty()
    }

    fn wanted(&mut self, kind: &'static str, w: &Expected) {
        self.movements.push(MovementError { kind, account: w.account.clone(), seq: w.seq, tran_id: w.tran_id.clone() });
    }

    fn extra(&mut self, e: Entry) {
        self.movements.push(MovementError { kind: "EXTRA", account: e.account, seq: e.seq, tran_id: e.tran_id });
    }
}

fn expected(t: &Transaction, account: &str, leg: &'static str, kind: Kind, amount: Money) -> Expected {
    let (tran_id, reason, single) = (t.id().into(), t.reason.clone(), t.kind() != "XFR");
    Expected { account: account.into(), seq: t.seq, leg, kind, amount, tran_id, reason, single }
}

fn main_amount(t: &Transaction) -> Money {
    if t.kind() == "DEP" { t.amount() } else { -t.amount() }
}

/// The movements of a posted transaction, without the fee.
fn legs(t: &Transaction) -> Vec<Expected> {
    let main = |kind| expected(t, t.account(), "1", Kind::Movement(kind), main_amount(t));
    match t.kind() {
        "DEP" => vec![main("DEP")],
        "WDL" => vec![main("WDL")],
        _ => vec![main("XFO"), expected(t, t.to_account(), "2", Kind::Movement("XFI"), t.amount())],
    }
}

fn rejected(t: &Transaction) -> Expected {
    expected(t, t.account(), "1", Kind::Rejected, main_amount(t))
}

/// Leg 0 comes before a movement of the same account.
fn stray(t: &Transaction) -> Expected {
    expected(t, t.account(), "0", Kind::Stray, main_amount(t))
}

/// Merge by sequence, one to one: a valid transaction is either rejected (same card) or has its legs.
fn expected_movements(valid: &[Transaction], rejects: &[Transaction]) -> Vec<Expected> {
    let mut waiting = rejects.iter().peekable();
    let mut out = vec![];
    for t in valid {
        while let Some(r) = waiting.next_if(|r| r.seq < t.seq || (r.seq == t.seq && r.card != t.card)) {
            out.push(stray(r));
        }
        match waiting.next_if(|r| r.seq == t.seq) {
            Some(r) => out.push(rejected(r)),
            None => out.extend(legs(t)),
        }
    }
    out.extend(waiting.map(stray));
    out
}

/// Account to its records in sequence and leg order.
fn by_account<T>(mut records: Vec<T>, account: impl Fn(&T) -> &str, place: impl Fn(&T) -> (u32, &str)) -> Masters<VecDeque<T>> {
    records.sort_by(|a, b| place(a).cmp(&place(b)));
    let mut groups: Masters<VecDeque<T>> = Masters::new();
    for r in records {
        groups.entry(Key(account(&r).into())).or_default().push_back(r);
    }
    groups
}

/// Errors in account, then sequence order.
pub fn check(
    date: &str,
    backup: Vec<Account>,
    masters: &Masters<Account>,
    valid: &[Transaction],
    rejects: &[Transaction],
    hist: Vec<Entry>,
) -> Findings {
    let mut found = Findings::default();
    let mut before: Masters<Account> = backup.into_iter().map(|a| (Key(a.no.clone()), a)).collect();
    let mut wanted = by_account(expected_movements(valid, rejects), |w| &w.account, |w| (w.seq, w.leg));
    let mut history = by_account(hist, |e| &e.account, |e| (e.seq, &e.leg));
    let keys: BTreeSet<Key> =
        before.keys().chain(masters.keys()).chain(wanted.keys()).chain(history.keys()).cloned().collect();
    for key in keys {
        let (back, mast) = (before.remove(&key), masters.get(&key));
        let (steps, entries) = (wanted.remove(&key).unwrap_or_default(), history.remove(&key).unwrap_or_default());
        if let (Some(account), Some(master)) = (&back, mast) {
            AccountCheck { account: account.clone(), history: entries, date, found: &mut found }.run(&steps, master);
        } else {
            unknown(&key.0, back.as_ref(), mast, &steps, &mut found);
            entries.into_iter().for_each(|e| found.extra(e));
        }
    }
    found
}

/// In only one of backup and master: an error. In neither: only P01 rejects are right.
fn unknown(no: &str, back: Option<&Account>, mast: Option<&Account>, wanted: &VecDeque<Expected>, found: &mut Findings) {
    let balance = |a: Option<&Account>| a.map_or(Money::ZERO, |a| a.balance);
    if back.is_some() || mast.is_some() {
        found.accounts.push(AccountError { account: no.into(), expected: balance(back), found: balance(mast) });
    }
    for w in wanted.iter().filter(|w| w.kind != Kind::Rejected || w.reason != "P01") {
        found.wanted(if matches!(w.kind, Kind::Movement(_)) { "MISSING" } else { "REJECT" }, w);
    }
}

/// Follows one account from the backup through its expected movements, fees and interest.
struct AccountCheck<'a> {
    account: Account,
    history: VecDeque<Entry>,
    date: &'a str,
    found: &'a mut Findings,
}

impl AccountCheck<'_> {
    fn run(mut self, wanted: &VecDeque<Expected>, master: &Account) {
        for want in wanted {
            match want.kind {
                Kind::Movement(_) => self.apply(want),
                _ => self.check_reject(want),
            }
        }
        self.interest();
        self.history.drain(..).for_each(|e| self.found.extra(e));
        let state = |a: &Account| (a.balance, a.accrued_credit, a.accrued_debit);
        if state(&self.account) != state(master) {
            let a = self.account;
            self.found.accounts.push(AccountError { account: a.no, expected: a.balance, found: master.balance });
        }
    }

    fn check_reject(&mut self, want: &Expected) {
        if want.kind == Kind::Stray || !self.reason_holds(want) {
            self.found.wanted("REJECT", want);
        }
    }

    /// BR-P03; a credit needs no funds.
    fn has_funds(&self, amount: Money) -> bool {
        amount >= Money::ZERO || -amount <= rules::available(&self.account)
    }

    /// P01 and P02 of a transfer may concern the other account: not checked.
    fn reason_holds(&self, want: &Expected) -> bool {
        match want.reason.as_str() {
            "P01" => !want.single,
            "P02" => !want.single || !self.account.active(),
            "P03" => !self.has_funds(want.amount),
            _ => false,
        }
    }

    fn apply(&mut self, want: &Expected) {
        let old = self.account.balance;
        self.expect(want, self.account.active() && self.has_funds(want.amount));
        let fee = if want.amount < Money::ZERO { rules::overdraft_fee(&self.account, old, self.date) } else { Money::ZERO };
        if !fee.is_zero() {
            self.account.fee_date = self.date.into();
            self.expect(&Expected { leg: "3", kind: Kind::Movement("FEE"), amount: -fee, ..want.clone() }, true);
        }
    }

    /// BR-I01..I03: the accruals, and at month end the two movements.
    fn interest(&mut self) {
        let old = self.account.balance;
        let i = rules::apply_interest(&mut self.account, rules::business_date(self.date).1);
        self.account.balance = old;
        if !i.credit.is_zero() {
            self.expect_interest("1", "INT", i.credit);
        }
        if !i.debit.is_zero() {
            self.expect_interest("2", "ODI", -i.debit);
        }
    }

    fn expect_interest(&mut self, leg: &'static str, kind: &'static str, amount: Money) {
        let (account, kind) = (self.account.no.clone(), Kind::Movement(kind));
        let tran_id = "INTEREST".into();
        let want = Expected { account, seq: INTEREST_SEQ, leg, kind, amount, tran_id, reason: String::new(), single: true };
        self.expect(&want, true);
    }

    /// Applies the movement and finds it in the history; what stands before it there does not belong.
    /// Not allowed: it was posted against BR-P02 or BR-P03.
    fn expect(&mut self, want: &Expected, allowed: bool) {
        self.account.balance += want.amount;
        while self.next_place().is_some_and(|p| p < (want.seq, want.leg)) {
            let e = self.history.pop_front().unwrap();
            self.found.extra(e);
        }
        if self.next_place() != Some((want.seq, want.leg)) {
            self.found.wanted("MISSING", want);
            return;
        }
        let e = self.history.pop_front().unwrap();
        if !self.same(&e, want) {
            self.found.wanted("DIFFERS", want);
        } else if !allowed {
            self.found.wanted("RULE", want);
        }
    }

    fn next_place(&self) -> Option<(u32, &str)> {
        self.history.front().map(|e| (e.seq, e.leg.as_str()))
    }

    fn same(&self, e: &Entry, want: &Expected) -> bool {
        e.date == self.date
            && matches!(want.kind, Kind::Movement(k) if k == e.kind)
            && e.amount == want.amount
            && e.tran_id == want.tran_id
            && e.balance == self.account.balance
    }
}
