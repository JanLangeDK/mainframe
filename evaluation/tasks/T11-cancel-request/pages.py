"""Hidden page cases of T11 (CR-8)."""
import re
from pathlib import Path

import dotnetbank
import webclient

PORT = 15088
NAMES = ["CR-8 the button cancels", "CR-8 a forged form cancels nothing", "CR-8 no button when it is too late"]


def cases(folder: Path) -> dict[str, bool]:
    bank = dotnetbank.DotnetBank.__new__(dotnetbank.DotnetBank)
    bank.reset(folder)
    send = lambda ref: bank.perform({"as": "teller", "do": "submit", "ref": ref, "type": "deposit", "account": "0000001001", "amount": "5.00"})["number"]
    old = send("R1")
    bank.perform({"as": "operator", "do": "day", "date": "20261202"})
    first, second = send("R2"), send("R3")
    with webclient.Host(folder, PORT):
        teller = webclient.Browser(PORT)
        teller.sign_in("teller")
        button = lambda number: re.search(rf'action="/requests/{number}/cancel"', teller.get(f"/requests/{number}").html) is not None
        offered = button(first)
        page = teller.post(f"/requests/{first}/cancel", teller.get(f"/requests/{first}"))
        results = [offered and page.outcome == "cancelled" and page.codes.get("status") == "cancelled",
                   teller.fetch(f"/requests/{second}/cancel", b"x=1").status == 400 and teller.get(f"/requests/{second}").codes.get("status") == "pending",
                   offered and not button(old) and not button(first)]
    bank.close()
    return dict(zip(NAMES, results))
