//! Persistent data: one tab-separated text file per dataset; a generation group is numbered files, oldest first.
use crate::domain::{Account, Control, Customer, Entry, SysCtl, Transaction};
use crate::money::{Money, Rate};
use crate::text::collate;
use std::cmp::Ordering;
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};

/// A master key ordered in the mainframe collating sequence.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Key(pub String);

impl Ord for Key {
    fn cmp(&self, o: &Self) -> Ordering {
        collate(&self.0, &o.0)
    }
}

impl PartialOrd for Key {
    fn partial_cmp(&self, o: &Self) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}

pub type Masters<T> = BTreeMap<Key, T>;

/// A record stored as one tab-separated line.
pub trait Record: Sized {
    fn fields(&self) -> Vec<String>;
    fn parse(f: &[&str]) -> Self;
}

fn m(s: &str) -> Money {
    Money(s.parse().unwrap())
}

impl Record for Account {
    fn fields(&self) -> Vec<String> {
        vec![
            self.no.clone(),
            self.customer.clone(),
            self.kind.clone(),
            self.status.clone(),
            self.balance.0.to_string(),
            self.overdraft_limit.0.to_string(),
            self.credit_rate.0.to_string(),
            self.overdraft_rate.0.to_string(),
            self.accrued_credit.0.to_string(),
            self.accrued_debit.0.to_string(),
            self.statement_opening.0.to_string(),
            self.last_activity.clone(),
            self.fee_date.clone(),
        ]
    }
    fn parse(f: &[&str]) -> Self {
        Account {
            no: f[0].into(),
            customer: f[1].into(),
            kind: f[2].into(),
            status: f[3].into(),
            balance: m(f[4]),
            overdraft_limit: m(f[5]),
            credit_rate: Rate(f[6].parse().unwrap()),
            overdraft_rate: Rate(f[7].parse().unwrap()),
            accrued_credit: m(f[8]),
            accrued_debit: m(f[9]),
            statement_opening: m(f[10]),
            last_activity: f[11].into(),
            fee_date: f[12].into(),
        }
    }
}

impl Record for Customer {
    fn fields(&self) -> Vec<String> {
        let mut v = vec![self.id.clone(), self.status.clone(), self.name.clone()];
        v.extend(self.address.iter().cloned());
        v
    }
    fn parse(f: &[&str]) -> Self {
        Customer {
            id: f[0].into(),
            status: f[1].into(),
            name: f[2].into(),
            address: [f[3].into(), f[4].into(), f[5].into()],
        }
    }
}

impl Record for Transaction {
    fn fields(&self) -> Vec<String> {
        vec![self.card.clone(), self.seq.to_string(), self.duplicate.to_string(), self.reason.clone()]
    }
    fn parse(f: &[&str]) -> Self {
        Transaction { card: f[0].into(), seq: f[1].parse().unwrap(), duplicate: f[2] == "true", reason: f[3].into() }
    }
}

impl Record for Entry {
    fn fields(&self) -> Vec<String> {
        vec![
            self.date.clone(),
            self.account.clone(),
            self.seq.to_string(),
            self.kind.clone(),
            self.amount.0.to_string(),
            self.balance.0.to_string(),
            self.tran_id.clone(),
            self.narrative.clone(),
            self.leg.clone(),
        ]
    }
    fn parse(f: &[&str]) -> Self {
        Entry {
            date: f[0].into(),
            account: f[1].into(),
            seq: f[2].parse().unwrap(),
            kind: f[3].into(),
            amount: m(f[4]),
            balance: m(f[5]),
            tran_id: f[6].into(),
            narrative: f[7].into(),
            leg: f[8].into(),
        }
    }
}

impl Record for Control {
    fn fields(&self) -> Vec<String> {
        let mut v = vec![self.job.clone(), self.date.clone()];
        v.extend(self.counts.iter().map(|c| c.to_string()));
        v.extend(self.amounts.iter().chain([&self.remainder]).map(|a| a.0.to_string()));
        v
    }
    fn parse(f: &[&str]) -> Self {
        let c = |i: usize| f[i].parse().unwrap();
        Control {
            job: f[0].into(),
            date: f[1].into(),
            counts: [c(2), c(3), c(4), c(5)],
            amounts: [m(f[6]), m(f[7])],
            remainder: m(f[8]),
        }
    }
}

impl Record for SysCtl {
    fn fields(&self) -> Vec<String> {
        [&self.last, &self.open, &self.stage, &self.reconciled, &self.statements, &self.exceptions].map(String::clone).to_vec()
    }
    fn parse(f: &[&str]) -> Self {
        let optional = |i: usize| f.get(i).copied().unwrap_or_default().to_string(); // blank in older control records
        SysCtl {
            last: f[0].into(),
            open: f[1].into(),
            stage: optional(2),
            reconciled: optional(3),
            statements: optional(4),
            exceptions: optional(5),
        }
    }
}

fn limit(group: &str) -> usize {
    if group == "hist" { 40 } else { 5 }
}

pub struct Store {
    root: PathBuf,
}

impl Store {
    pub fn new(root: PathBuf) -> Store {
        fs::create_dir_all(&root).unwrap();
        Store { root }
    }

    fn path(&self, name: &str) -> PathBuf {
        self.root.join(format!("{name}.tsv"))
    }

    fn read_file<T: Record>(path: &Path) -> Vec<T> {
        fs::read_to_string(path)
            .map(|text| text.lines().map(|l| T::parse(&l.split('\t').collect::<Vec<_>>())).collect())
            .unwrap_or_default()
    }

    fn write_file<T: Record>(path: &Path, records: &[T]) {
        let text: String = records.iter().map(|r| r.fields().join("\t") + "\n").collect();
        fs::write(path, text).unwrap();
    }

    pub fn read<T: Record>(&self, name: &str) -> Vec<T> {
        Self::read_file(&self.path(name))
    }

    pub fn write<T: Record>(&self, name: &str, records: &[T]) {
        Self::write_file(&self.path(name), records);
    }

    pub fn first<T: Record + Default>(&self, name: &str) -> T {
        self.read(name).into_iter().next().unwrap_or_default()
    }

    pub fn delete(&self, names: &[&str]) {
        for n in names {
            let _ = fs::remove_file(self.path(n));
        }
    }

    pub fn accounts(&self) -> Masters<Account> {
        self.read::<Account>("accounts").into_iter().map(|a| (Key(a.no.clone()), a)).collect()
    }

    pub fn save_accounts(&self, m: &Masters<Account>) {
        self.write("accounts", &m.values().cloned().collect::<Vec<_>>());
    }

    pub fn customers(&self) -> Masters<Customer> {
        self.read::<Customer>("customers").into_iter().map(|c| (Key(c.id.clone()), c)).collect()
    }

    pub fn save_customers(&self, m: &Masters<Customer>) {
        self.write("customers", &m.values().cloned().collect::<Vec<_>>());
    }

    fn generation_files(&self, group: &str) -> Vec<PathBuf> {
        let prefix = format!("gdg-{group}.G");
        let mut files: Vec<PathBuf> = fs::read_dir(&self.root)
            .unwrap()
            .map(|e| e.unwrap().path())
            .filter(|p| p.file_name().unwrap().to_string_lossy().starts_with(&prefix))
            .collect();
        files.sort();
        files
    }

    /// The generations of a group, oldest first.
    pub fn generations<T: Record>(&self, group: &str) -> Vec<Vec<T>> {
        self.generation_files(group).iter().map(|p| Self::read_file(p)).collect()
    }

    /// Writes the next generation (newest number + 1) and rolls off the oldest beyond the group limit.
    pub fn add_generation<T: Record>(&self, group: &str, records: &[T]) {
        let next = self.generation_files(group).last().map_or(0, |p| generation_number(p)) + 1;
        Self::write_file(&self.root.join(format!("gdg-{group}.G{next:04}.tsv")), records);
        let files = self.generation_files(group);
        let excess = files.len().saturating_sub(limit(group));
        for old in &files[..excess] {
            fs::remove_file(old).unwrap();
        }
    }
}

/// The NNNN of a gdg-GROUP.GNNNN.tsv file.
fn generation_number(path: &Path) -> u32 {
    let stem = path.file_stem().unwrap().to_string_lossy();
    stem[stem.len() - 4..].parse().unwrap()
}
