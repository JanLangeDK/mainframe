"""Persistent data in one directory of JSON files (one file per dataset; generation groups as lists)."""
import json
import typing
from dataclasses import asdict, fields, is_dataclass
from decimal import Decimal
from pathlib import Path

from domain import Account, Control, Customer, Entry, SysCtl, Transaction, ebcdic

GENERATIONS = {"hist": 40, "acctbk": 5, "custbk": 5}  # generations kept per group (oldest dropped)


def encode(value):
    if is_dataclass(value):
        return {k: encode(v) for k, v in asdict(value).items()}
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return [encode(v) for v in value]
    if isinstance(value, dict):
        return {k: encode(v) for k, v in value.items()}
    return value


def decode(cls, data: dict):
    hints = typing.get_type_hints(cls)
    out = {}
    for f in fields(cls):
        v, t = data[f.name], hints[f.name]
        out[f.name] = Decimal(v) if t is Decimal else [Decimal(x) for x in v] if t == list[Decimal] else v
    return cls(**out)


class Store:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

    def path(self, name: str) -> Path:
        return self.root / f"{name}.json"

    def exists(self, name: str) -> bool:
        return self.path(name).exists()

    def read(self, name: str, default=None):
        p = self.path(name)
        return json.loads(p.read_text()) if p.exists() else default

    def write(self, name: str, value) -> None:
        self.path(name).write_text(json.dumps(encode(value), indent=0) + "\n")

    def delete(self, *names: str) -> None:
        for n in names:
            self.path(n).unlink(missing_ok=True)

    # typed datasets
    def accounts(self) -> dict[str, Account]:
        return {a["no"]: decode(Account, a) for a in self.read("accounts", [])}

    def save_accounts(self, accounts: dict[str, Account]) -> None:
        self.write("accounts", [accounts[k] for k in sorted(accounts, key=ebcdic)])

    def customers(self) -> dict[str, Customer]:
        return {c["id"]: decode(Customer, c) for c in self.read("customers", [])}

    def save_customers(self, customers: dict[str, Customer]) -> None:
        self.write("customers", [customers[k] for k in sorted(customers, key=ebcdic)])

    def sysctl(self) -> SysCtl:
        data = self.read("sysctl")
        return decode(SysCtl, {"stage": ""} | data) if data else SysCtl()

    def transactions(self, name: str) -> list[Transaction]:
        return [decode(Transaction, t) for t in self.read(name, [])]

    def entries(self, name: str) -> list[Entry]:
        return [decode(Entry, e) for e in self.read(name, [])]

    def control(self, name: str) -> Control | None:
        data = self.read(name)
        return decode(Control, data) if data else None

    def generations(self, group: str) -> list:
        return self.read(f"gdg-{group}", [])

    def history_generations(self) -> list[list[Entry]]:
        """The history generation group, oldest first."""
        return [[decode(Entry, e) for e in gen] for gen in self.generations("hist")]

    def newest_backup(self, group: str, cls: type) -> list:
        return [decode(cls, x) for x in self.generations(group)[-1]]

    def add_generation(self, group: str, records: list) -> None:
        gens = self.generations(group) + [encode(records)]
        self.write(f"gdg-{group}", gens[-GENERATIONS[group]:])
