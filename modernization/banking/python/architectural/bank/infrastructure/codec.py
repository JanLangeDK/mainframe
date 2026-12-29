"""Dataclass <-> JSON-ready dict, Decimals kept exact as strings."""
import dataclasses
import typing
from decimal import Decimal
from functools import cache


@cache
def _decimal_fields(cls) -> frozenset[str]:
    hints = typing.get_type_hints(cls)
    return frozenset(n for n, t in hints.items() if t is Decimal or t == list[Decimal])


def to_json(obj) -> dict:
    out = dataclasses.asdict(obj)
    for name in _decimal_fields(type(obj)):
        v = out[name]
        out[name] = [str(x) for x in v] if isinstance(v, list) else str(v)
    return out


def from_json(cls, data: dict):
    data = dict(data)
    for name in _decimal_fields(cls):
        v = data[name]
        data[name] = [Decimal(x) for x in v] if isinstance(v, list) else Decimal(v)
    return cls(**data)
