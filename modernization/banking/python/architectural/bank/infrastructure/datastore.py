"""File-backed datasets with a unit of work: a job's changes become visible together when it completes.

Datasets are JSON files in the data directory; a generation group is a list of generations (oldest first)
bounded by its limit (HIST 40, ACCTBK 5, CUSTBK 5).
"""
import json
import os
from pathlib import Path

from ..domain import collation
from ..domain.model import Account, Controls, Customer, DayState, Movement, Request
from .codec import from_json, to_json

LIMITS = {"history": 40, "account-backups": 5, "customer-backups": 5}
_DELETED = object()


class DataStore:
    def __init__(self, root: Path):
        self.root = root
        self.pending: dict[str, object] = {}
        root.mkdir(parents=True, exist_ok=True)

    # ---------- unit of work ----------
    def _path(self, name: str) -> Path:
        return self.root / f"{name}.json"

    def _get(self, name: str, default):
        if name in self.pending:
            value = self.pending[name]
            return default if value is _DELETED else value
        p = self._path(name)
        return json.loads(p.read_text()) if p.exists() else default

    def _put(self, name: str, value) -> None:
        self.pending[name] = value

    def commit(self) -> None:
        for name, value in self.pending.items():
            p = self._path(name)
            if value is _DELETED:
                p.unlink(missing_ok=True)
                continue
            tmp = p.with_suffix(".tmp")
            tmp.write_text(json.dumps(value, indent=0) + "\n")
            os.replace(tmp, p)
        self.pending.clear()

    # ---------- masters ----------
    def accounts(self) -> dict[str, Account]:
        return {a["no"]: from_json(Account, a) for a in self._get("accounts", [])}

    def save_accounts(self, accounts: dict[str, Account]) -> None:
        self._put("accounts", [to_json(accounts[k]) for k in sorted(accounts, key=collation.key)])

    def customers(self) -> dict[str, Customer]:
        return {c["id"]: from_json(Customer, c) for c in self._get("customers", [])}

    def save_customers(self, customers: dict[str, Customer]) -> None:
        self._put("customers", [to_json(customers[k]) for k in sorted(customers, key=collation.key)])

    # ---------- operations state and control totals ----------
    def day_state(self) -> DayState:
        data = self._get("day-state", None)
        return from_json(DayState, data) if data else DayState()

    def save_day_state(self, state: DayState) -> None:
        self._put("day-state", to_json(state))

    def controls(self, job: str) -> Controls | None:
        data = self._get(f"controls-{job}", None)
        return from_json(Controls, data) if data else None

    def save_controls(self, c: Controls) -> None:
        self._put(f"controls-{c.job}", to_json(c))

    def delete_controls(self, job: str) -> None:
        self._put(f"controls-{job}", _DELETED)

    # ---------- work datasets of the day ----------
    def requests(self, name: str) -> list[Request]:
        return [from_json(Request, r) for r in self._get(name, [])]

    def save_requests(self, name: str, requests: list[Request]) -> None:
        self._put(name, [to_json(r) for r in requests])

    def day_history(self) -> list[Movement]:
        return [from_json(Movement, m) for m in self._get("day-history", [])]

    def save_day_history(self, movements: list[Movement]) -> None:
        self._put("day-history", [to_json(m) for m in movements])

    # ---------- generation groups ----------
    def _generations(self, group: str) -> list[list[dict]]:
        return self._get(group, [])

    def create_group(self, group: str) -> None:
        self._put(group, [])

    def add_generation(self, group: str, records: list) -> None:
        gens = self._generations(group) + [[to_json(r) for r in records]]
        self._put(group, gens[-LIMITS[group]:])

    def history(self, generation: int | None = None) -> list[Movement]:
        """One generation (0 newest, -1 the one before) or, for None, every generation newest first."""
        gens = self._generations("history")
        chosen = [gens[generation - 1]] if generation is not None else list(reversed(gens))
        return [from_json(Movement, m) for g in chosen for m in g]

    def newest_backup(self) -> tuple[list[Account], list[Customer]]:
        return ([from_json(Account, a) for a in self._generations("account-backups")[-1]],
                [from_json(Customer, c) for c in self._generations("customer-backups")[-1]])
