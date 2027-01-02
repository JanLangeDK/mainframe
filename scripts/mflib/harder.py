"""Second calculation of the harder task of plan 33 (evaluation/process/harder). `broken` names the one rule that is read wrongly."""
from decimal import ROUND_HALF_UP, Decimal

CENT, LOW, HIGH = Decimal("0.01"), Decimal("0.0005"), Decimal("0.0012")


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, ROUND_HALF_UP)


def balances(case: dict, late: bool) -> list[Decimal]:
    """The balance that counts for each of the 30 days. `late`: a movement counts only from the next day on."""
    return [Decimal(case["opening"]) + sum(Decimal(a) for day, a in case["movements"] if day + late <= today) for today in range(1, 31)]


def month(case: dict, broken: str) -> tuple[Decimal, int]:
    """Interest before the half for students and before rounding, and how often the account went beyond its limit."""
    limit, low_only = Decimal(case["limit"]), case["payment_plan"] and broken != "D4"
    agreed = limit > 0 or broken == "D7"
    beyond = lambda b: agreed and (-b >= limit if broken == "S4" else -b > limit)
    was_beyond = beyond(Decimal(case["opening"])) and broken != "D2"
    interest, times, free = Decimal(0), 0, 0 if broken == "S3" else 5
    for b in balances(case, broken == "S1"):
        times += beyond(b) and not was_beyond
        was_beyond = beyond(b)
        if b >= 0:
            continue
        if free and (not was_beyond or broken == "D1"):
            free -= 1
            continue
        part, rate = max(Decimal(0), -b - limit) if agreed else Decimal(0), LOW if low_only else HIGH
        day = -b * rate if broken == "S2" and part else (-b - part) * LOW + part * rate
        interest += cents(day) if broken == "S7" else day
    return interest, times


def charge(case: dict, broken: str = "") -> str:
    exact, times = month(case, broken)
    halved = case["type"] in (("STUDENT",) if broken == "D8" else ("STUDENT", "JOINT")) and broken != "S6"
    interest = cents(exact / 2 if halved else exact)
    no_fees = case["payment_plan"] and broken != "D4"
    fees = Decimal("7.50") * (0 if no_fees else times if broken == "S5" else min(times, 3))
    looked_at = (interest if broken == "D6" else cents(exact)) + (fees if broken == "D3" else 0)
    if looked_at < 1 or (broken == "S8" and looked_at == 1):
        interest = Decimal(0)  # read as D3, fees are never under 1.00 either
    total = interest + fees
    return str((total if broken == "D5" else min(total, Decimal("30.00"))).quantize(CENT))


def answers(cases: list[dict], broken: str = "") -> dict:
    return {c["id"]: charge(c["input"], broken) for c in cases}
