"""Expected BKEXC report: rejects (reason, seq, card) sorted by reason, transaction id, sequence (BR-E01)."""
from itertools import groupby

TEXT = {"V01": "TRANSACTION ID BLANK", "V02": "WRONG OR INVALID DATE", "V03": "INVALID TYPE",
        "V04": "INVALID ACCOUNT", "V05": "INVALID TO-ACCOUNT", "V06": "INVALID AMOUNT",
        "V07": "INVALID CHANNEL OR LIMIT", "V08": "DUPLICATE TRANSACTION ID", "P01": "ACCOUNT NOT FOUND",
        "P02": "ACCOUNT NOT ACTIVE", "P03": "INSUFFICIENT FUNDS"}


def report(day, rejects):
    """rejects: (reason, seq, card) with card the 80-column input record."""
    rows = sorted(rejects, key=lambda r: (r[0], r[2][:12].ljust(12), r[1]))
    lines = [f"BKEXC EXCEPTIONS  BUSINESS DATE {day}"]
    for reason, group in groupby(rows, key=lambda r: r[0]):
        group = list(group)
        lines += [f"{reason} {TEXT[reason]:<25} {seq:06d} {card}".rstrip() for _, seq, card in group]
        lines.append(f"TOTAL {reason} {TEXT[reason]:<25}{len(group):>9,}")
    return "\n".join(lines + ["TOTAL EXCEPTIONS".ljust(35) + f"{len(rows):>9,}"]) + "\n"
