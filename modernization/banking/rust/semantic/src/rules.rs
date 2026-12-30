//! Business rules as pure functions (BR-xxx ids from docs/banking/REQUIREMENTS.md).
use crate::domain::{Account, SysCtl, Transaction};
use crate::money::Money;
use crate::text::{collate, numeric};
use std::cmp::Ordering;
use std::collections::HashSet;

const FEE: Money = Money(25_000_000);
const MAX_AMOUNT: Money = Money(50_000_000_000);
const MAX_ATM_WITHDRAWAL: Money = Money(1_000_000_000);
const DAYS: [u32; 12] = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

pub fn reason_text(code: &str) -> &'static str {
    match code {
        "V01" => "TRANSACTION ID BLANK",
        "V02" => "WRONG OR INVALID DATE",
        "V03" => "INVALID TYPE",
        "V04" => "INVALID ACCOUNT",
        "V05" => "INVALID TO-ACCOUNT",
        "V06" => "INVALID AMOUNT",
        "V07" => "INVALID CHANNEL OR LIMIT",
        "V08" => "DUPLICATE TRANSACTION ID",
        "P01" => "ACCOUNT NOT FOUND",
        "P02" => "ACCOUNT NOT ACTIVE",
        "P03" => "INSUFFICIENT FUNDS",
        _ => "UNKNOWN REASON",
    }
}

fn leap(y: u32) -> bool {
    y.is_multiple_of(4) && (!y.is_multiple_of(100) || y.is_multiple_of(400))
}

/// (valid, month end) of a business date YYYYMMDD; year 0000 follows the Gregorian rule.
pub fn business_date(date: &str) -> (bool, bool) {
    if date.len() != 8 || !numeric(date) {
        return (false, false);
    }
    let (year, month, day): (u32, u32, u32) =
        (date[..4].parse().unwrap(), date[4..6].parse().unwrap(), date[6..].parse().unwrap());
    if !(1..=12).contains(&month) || day < 1 {
        return (false, false);
    }
    let last = if month == 2 && leap(year) { 29 } else { DAYS[month as usize - 1] };
    (day <= last, day == last)
}

pub const NO_SYSCTL: &str = "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND";

/// BR-O06: interest done, reconciled, exceptions printed and, at month end, statements passed.
fn day_complete(date: &str, ctl: &SysCtl) -> bool {
    ctl.stage == "INTDONE"
        && ctl.reconciled == "Y"
        && ctl.exceptions == "Y"
        && (!business_date(date).1 || ctl.statements == "Y")
}

/// BR-O07: month YYYYMM of the next day: that of the last completed date or, after its end, the next one.
fn month_due(last: &str) -> String {
    let (year, month): (u32, u32) = (last[..4].parse().unwrap(), last[4..6].parse().unwrap());
    match (business_date(last).1, month) {
        (true, 12) => format!("{:04}01", year + 1),
        (true, _) => format!("{year:04}{:02}", month + 1),
        _ => format!("{year:04}{month:02}"),
    }
}

/// BR-O02..O07 guards: empty when allowed, else the reason.
pub fn operations_refusal(function: &str, date: &str, ctl: &SysCtl) -> &'static str {
    if ctl.last.trim().is_empty() {
        return NO_SYSCTL;
    }
    match function {
        "VALIDATE" | "BACKUP" if !ctl.open.trim().is_empty() => "A DAY IS IN PROGRESS: RESTART OR COMMIT IT",
        "VALIDATE" | "BACKUP" if collate(date, &ctl.last) != Ordering::Greater => "NOT AFTER LAST COMPLETED DATE",
        "VALIDATE" | "BACKUP" if ctl.last != "00000000" && !date.starts_with(&month_due(&ctl.last)) => {
            "A MONTH END WOULD BE SKIPPED: SEE BR-O07"
        }
        "VALIDATE" | "BACKUP" | "RELOAD" => "",
        _ if ctl.open.trim().is_empty() || ctl.open != date => "DATE IS NOT THE DAY IN PROGRESS",
        "RESTART" => "",
        "POST" if ctl.stage == "OPENED" => "",
        "INTEREST" if ctl.stage == "POSTED" => "",
        "POST" | "INTEREST" => "OUT OF ORDER OR ALREADY RUN: SEE BR-O05",
        "COMMIT" if day_complete(date, ctl) => "",
        "COMMIT" => "DAY IS NOT COMPLETE: SEE BR-O06",
        "STATEMNT" if business_date(date).1 && ctl.stage == "INTDONE" && ctl.statements.trim().is_empty() => "",
        "STATEMNT" => "NOT MONTH END, EARLY OR ALREADY RUN: BR-O06",
        "RECON" | "RECONOK" | "EXCEPTOK" if ctl.stage == "INTDONE" => "",
        "RECON" | "RECONOK" | "EXCEPTOK" => "INTEREST NOT DONE",
        _ => "UNKNOWN FUNCTION",
    }
}

fn account_no(s: &str) -> bool {
    numeric(s) && s.bytes().any(|c| c != b'0')
}

/// BR-V01..V07: the first failing rule's reason code, empty when valid.
pub fn validation_reason(t: &Transaction, date: &str) -> &'static str {
    let amount = t.amount();
    let to_ok = if t.kind() == "XFR" {
        account_no(t.to_account()) && t.to_account() != t.account()
    } else {
        t.to_account().trim().is_empty()
    };
    if t.id().trim().is_empty() {
        "V01"
    } else if !numeric(t.date()) || t.date() != date {
        "V02"
    } else if !["DEP", "WDL", "XFR"].contains(&t.kind()) {
        "V03"
    } else if !account_no(t.account()) {
        "V04"
    } else if !to_ok {
        "V05"
    } else if !numeric(t.amount_text()) || amount.is_zero() || amount > MAX_AMOUNT {
        "V06"
    } else if !["BR", "AT", "ON"].contains(&t.channel())
        || (t.channel() == "AT" && t.kind() == "WDL" && amount > MAX_ATM_WITHDRAWAL)
    {
        "V07"
    } else {
        ""
    }
}

/// BR-V08: every later occurrence of a transaction id is a duplicate.
pub fn mark_duplicates(transactions: &mut [Transaction]) {
    let mut seen = HashSet::new();
    for t in transactions {
        t.duplicate = !seen.insert(t.id().to_string());
    }
}

/// BR-P03: funds a debit may use; savings accounts have no overdraft limit.
pub fn available(a: &Account) -> Money {
    if a.kind == "S" { a.balance } else { a.balance + a.overdraft_limit }
}

/// BR-P01..P04: both accounts of a transfer are checked before either is updated.
pub fn posting_reason(t: &Transaction, main: Option<&Account>, to: Option<&Account>) -> &'static str {
    let transfer = t.kind() == "XFR";
    let Some(main) = main else { return "P01" };
    if transfer && to.is_none() {
        return "P01";
    }
    if !main.active() || (transfer && !to.unwrap().active()) {
        return "P02";
    }
    if t.kind() == "DEP" {
        return "";
    }
    if t.amount() > available(main) { "P03" } else { "" }
}

/// BR-P05: a debit taking a current account from >= 0 to < 0 costs 25.00, once per day.
pub fn overdraft_fee(a: &Account, old_balance: Money, date: &str) -> Money {
    let crossed = old_balance >= Money::ZERO && a.balance < Money::ZERO;
    if a.kind == "C" && crossed && a.fee_date != date { FEE } else { Money::ZERO }
}

pub struct Interest {
    pub credit: Money,
    pub debit: Money,
    pub remainder: Money,
    pub accrued: bool,
}

/// BR-I01..I03 on one account (R1 daily accrual, R2 capitalisation at month end).
pub fn apply_interest(a: &mut Account, month_end: bool) -> Interest {
    let mut out = Interest { credit: Money::ZERO, debit: Money::ZERO, remainder: Money::ZERO, accrued: false };
    if !a.active() {
        return out;
    }
    if a.kind == "S" && a.balance > Money::ZERO {
        a.accrued_credit += a.balance.daily_interest(a.credit_rate);
        out.accrued = true;
    }
    if a.kind == "C" && a.balance < Money::ZERO {
        a.accrued_debit += (-a.balance).daily_interest(a.overdraft_rate);
        out.accrued = true;
    }
    if month_end {
        out.credit = a.accrued_credit.cents();
        out.debit = a.accrued_debit.cents();
        out.remainder = a.accrued_credit - out.credit + a.accrued_debit - out.debit;
        a.balance += out.credit - out.debit;
        a.accrued_credit = Money::ZERO;
        a.accrued_debit = Money::ZERO;
    }
    out
}
