//! Banking entities (docs/banking/REQUIREMENTS.md section 1) and the 80-column input cards (section 3).
use crate::money::{Money, Rate};
use crate::text::numeric;

#[derive(Clone, Debug)]
pub struct Account {
    pub no: String,
    pub customer: String,
    pub kind: String,
    pub status: String,
    pub balance: Money,
    pub overdraft_limit: Money,
    pub credit_rate: Rate,
    pub overdraft_rate: Rate,
    pub accrued_credit: Money,
    pub accrued_debit: Money,
    pub statement_opening: Money,
    pub last_activity: String,
    pub fee_date: String,
}

impl Account {
    pub fn active(&self) -> bool {
        self.status == "A"
    }
}

#[derive(Clone, Debug)]
pub struct Customer {
    pub id: String,
    pub status: String,
    pub name: String,
    pub address: [String; 3],
}

/// One input card with its input sequence number, duplicate mark and reject reason.
#[derive(Clone, Debug)]
pub struct Transaction {
    pub card: String,
    pub seq: u32,
    pub duplicate: bool,
    pub reason: String,
}

impl Transaction {
    pub fn new(card: String, seq: u32) -> Self {
        Transaction { card, seq, duplicate: false, reason: String::new() }
    }
    fn col(&self, from: usize, to: usize) -> &str {
        &self.card[from..to]
    }
    pub fn id(&self) -> &str {
        self.col(0, 12)
    }
    pub fn date(&self) -> &str {
        self.col(12, 20)
    }
    pub fn kind(&self) -> &str {
        self.col(20, 23)
    }
    pub fn account(&self) -> &str {
        self.col(23, 33)
    }
    pub fn to_account(&self) -> &str {
        self.col(33, 43)
    }
    pub fn amount_text(&self) -> &str {
        self.col(43, 54)
    }
    pub fn channel(&self) -> &str {
        self.col(54, 56)
    }
    pub fn narrative(&self) -> &str {
        self.col(56, 80)
    }
    pub fn amount(&self) -> Money {
        if numeric(self.amount_text()) { Money::from_digits(self.amount_text(), 2) } else { Money::ZERO }
    }
}

pub const INTEREST_SEQ: u32 = 999_999;

/// One posted movement (history record).
#[derive(Clone, Debug)]
pub struct Entry {
    pub date: String,
    pub account: String,
    pub seq: u32,
    pub kind: String,
    pub amount: Money,
    pub balance: Money,
    pub tran_id: String,
    pub narrative: String,
    pub leg: String,
}

impl Entry {
    pub fn interest(&self) -> bool {
        self.seq == INTEREST_SEQ
    }
}

/// Count and money totals of a set of history entries.
pub struct Flow {
    pub count: usize,
    pub credits: Money,
    pub debits: Money,
}

impl Flow {
    pub fn of<'a>(entries: impl IntoIterator<Item = &'a Entry>) -> Flow {
        let mut f = Flow { count: 0, credits: Money::ZERO, debits: Money::ZERO };
        for e in entries {
            f.count += 1;
            if e.amount > Money::ZERO { f.credits += e.amount } else { f.debits -= e.amount }
        }
        f
    }

    /// The control record agrees with these totals (history records, credits, debits).
    pub fn matches(&self, c: &Control) -> bool {
        c.counts[2] == self.count && c.amounts == [self.credits, self.debits]
    }
}

/// Control totals a job leaves for reconciliation.
#[derive(Clone, Debug, Default)]
pub struct Control {
    pub job: String,
    pub date: String,
    pub counts: [usize; 4],
    pub amounts: [Money; 2],
    pub remainder: Money,
}

/// Operations state: last completed business date and the day in progress (blank: none) with its stage (BR-O05) and
/// the marks of its checks (BR-O06): reconciled Y, statements S (started) or Y (passed), exceptions Y.
#[derive(Clone, Debug, Default)]
pub struct SysCtl {
    pub last: String,
    pub open: String,
    pub stage: String,
    pub reconciled: String,
    pub statements: String,
    pub exceptions: String,
}
