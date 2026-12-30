"""The reference for scripts/equivalence.py: the online bank on MVS, in the words of modernization/online/CONTRACT.md.

A step is done as a user does it, on the 3270 screens, or as the operator does it, with the batch jobs. The answer is read from the screen or the job.
"""
import re
from decimal import Decimal

import obank
import onlinetest as o
from mflib import config, jobs

USERS = {"teller": "HERC02", "supervisor": "HERC01"}
OPTIONS = {"transfer": "2", "deposit": "5", "withdrawal": "6"}
OUTCOMES = {"RECORDED. THE NEXT BATCH DAY POSTS IT.": "recorded", "ALREADY RECORDED BEFORE": "already_recorded", "THIS ID HOLDS ANOTHER REQUEST": "number_used_for_another_request",
            "THIS REQUEST IS RECORDED.": "found", "NOT RECORDED YET.": "not_recorded", "BELONGS TO ANOTHER USER": "belongs_to_another_user", "WAS NEVER ISSUED": "never_issued",
            "NEVER USED AND HAS EXPIRED": "expired", "NOT AUTHORIZED FOR ONLINE BANKING": "no_access", "NOT AUTHORIZED FOR THIS ACCOUNT": "account_not_authorized",
            "NOT AUTHORIZED FOR THE FROM ACCOUNT": "account_not_authorized", "TO ACCOUNT NOT FOUND": "to_account_not_found", "TO ACCOUNT IS NOT ACTIVE": "to_account_not_active",
            "ACCOUNT NOT FOUND": "account_not_found", "ACCOUNT IS NOT ACTIVE": "account_not_active", "TO ACCOUNT: TYPE 10 DIGITS": "to_account_invalid", "ACCOUNT: TYPE 10 DIGITS": "account_invalid",
            "FROM AND TO ACCOUNT MUST DIFFER": "same_account", "AMOUNT: TYPE IT LIKE": "amount_invalid", "AMOUNT MUST BE MORE THAN 0": "amount_not_positive",
            "AMOUNT MAY BE AT MOST": "amount_too_large", "ONLY A SUPERVISOR": "supervisor_only", "NO CUSTOMER FOUND": "no_customer", "BALANCES ARE BEING UPDATED": "closed",
            "NO HISTORY.": "none", "NO STATEMENT.": "none", "NO REPORT.": "none"}  # the first that fits: TO ACCOUNT before ACCOUNT
REFUSALS = {"NOT AFTER LAST COMPLETED DATE": "not_after_last_completed", "A MONTH END WOULD BE SKIPPED": "month_end_skipped", "A DAY IS IN PROGRESS": "day_in_progress",
            "RUN OBDONE FOR": "not_published", "NOT THE DAY IN PROGRESS": "not_the_day_in_progress"}
STOPS = {"after_posting": ["OBEXTR", "BKVAL", "BKBKUP", "BKPOST"], "during_interest": ["OBEXTR", "BKVAL", "BKBKUP", "BKPOST"],
         "before_closing": ["OBEXTR", *o.chain.DAILY[:-1]], "before_publishing": ["OBEXTR", *o.chain.DAILY]}
STAGES = {"BACKED UP, NOTHING POSTED YET": "opened", "POSTED, INTEREST NOT YET": "posted", "INTEREST STOPPED HALFWAY": "interest_stopped", "POSTED WITH INTEREST, NOT CLOSED YET": "ready_to_close"}

MARKS = {"YES": True, "NO": False, "-": None}


def money(text: str) -> str:
    """'1,500.00', '- 25.00', '75.00-' -> exact decimal text."""
    digits = re.sub(r"[ ,+-]", "", text)
    return str(Decimal(("-" if "-" in text else "") + digits))


def money_field(screen: str, label: str) -> str | None:
    """The amount behind a label; None when it is blank and the next caption follows."""
    value = field(screen, label)
    return money(value) if re.fullmatch(r"[\d,]+\.\d\d-?", value) else None


def outcome(screen: str) -> str:
    flat = " ".join(screen.split())
    return next((word for text, word in OUTCOMES.items() if text in flat), "")


def field(screen: str, label: str) -> str:
    """The value behind a label such as 'STATUS . . .', up to the next gap of two spaces."""
    found = re.search(rf"^.*?\b{label}[ .]*(?<=[ .])  *([^\s.].*?)(?:  |$)", screen, re.M)
    return found[1].strip() if found else ""


class KicksBank:
    def __init__(self) -> None:
        self.sessions: dict[str, o.online.Session] = {}
        self.refs: dict[str, str] = {}

    # --- what the runner needs ---

    def reset(self) -> None:
        self.refs = {"UNKNOWN": "ON9999999999"}
        if obank.reset(obank.BASE / "accounts.txt", True):
            raise RuntimeError("reset failed")

    def close(self) -> None:
        """End every session: the batch jobs need the files alone."""
        while self.sessions:
            self.sessions.popitem()[1].__exit__(None, None, None)

    def perform(self, step: dict) -> dict:
        who, action = step.pop("as"), step.pop("do")
        if who == "operator":
            self.close()
            return getattr(self, action)(**step)
        if who == "both":
            return getattr(self, action)(**step)
        return getattr(self, action)(self.session(who), **step)

    def session(self, who: str) -> "o.online.Session":
        if who not in self.sessions:
            s = o.online.Session(USERS[who], evidence=o.OUT)
            s.__enter__()
            self.sessions[who] = s
            o.start(s)
        return self.sessions[who]

    def ref(self, number: str) -> str:
        """The name that the case gave to this number; '' where the list shows no number (interest)."""
        if not number.startswith("ON"):
            return ""
        return next((name for name, issued in self.refs.items() if issued == number.strip()), "unknown number")

    @staticmethod
    def back(s, screen: str) -> str:
        """To the menu; `screen` is what was read before."""
        while "MAIN MENU" not in s.screen():
            s.key("PF(3)")
        return screen

    @staticmethod
    def choose(s, option: str, *values: str) -> str:
        """A menu option and its form; the menu itself may refuse."""
        screen = o.menu(s, option)
        if outcome(screen):
            return screen
        s.fill(*values)
        s.key("Enter()")
        return s.snap(f"option-{option}")

    # --- users ---

    def find_customer(self, s, text: str) -> dict:
        screen = self.back(s, self.choose(s, "4", text))
        lines = re.findall(r"^ *\d+ (\d{8}) (.+?) +(\d{10}) (\w+) +(\w+)", screen, re.M)
        one = re.search(r"CUSTOMER (\d{8})  (.+?)  +(\w+)", screen)
        return {"outcome": outcome(screen) or ("found" if lines else "?"), "customer": [one[1], one[2], one[3].lower()] if one else None,
                "address": " ".join(screen.splitlines()[screen[:one.start()].count("\n") + 1].split()) if one else None,
                "accounts": [[account, kind.lower(), status.lower()] for _, _, account, kind, status in lines]}

    def inquiry(self, s, account: str) -> dict:
        screen = self.back(s, self.choose(s, "1", account))
        after = re.search(r"AFTER BUSINESS DAY (\d{8})", screen)
        listed = re.findall(r"^ *(ON\d{10}) +(\S+) +(\S+) +([\d,.]+) +(POSTED|REJECTED|IN BATCH|PENDING)", screen, re.M)
        count = lambda label: int(field(screen, label) or 0)
        return {"outcome": outcome(screen) or "shown", "customer": field(screen, "CUSTOMER") or None, "type": field(screen, "TYPE").lower(), "status": field(screen, "STATUS").lower(),
                "balance": money_field(screen, "POSTED BALANCE"), "limit": money_field(screen, "OVERDRAFT LIMIT"), "last_active": field(screen, "LAST ACTIVE") or None, "as_of": after[1] if after else None,
                "pending_out": [money_field(screen, "PENDING OUT"), count("REQUESTS OUT")], "pending_in": [money_field(screen, "PENDING IN"), count("REQUESTS IN")],
                "latest": [[self.ref(number), money(amount), status.lower().replace(" ", "_")] for number, _, _, amount, status in listed]}

    @staticmethod
    def form(type: str, account: str, amount: str, to: str = "", text: str = "CASE") -> tuple[str, ...]:
        return (account, to, amount, text) if type == "transfer" else (account, amount, text)

    def result(self, screen: str) -> dict:
        """The request as the result screen shows it; from another screen its message and any amount on it, so that nothing shown by mistake is hidden."""
        answer = {"outcome": outcome(screen)}
        if "REQUEST RESULT" not in screen:
            shown = re.search(r"[\d,]+\.\d\d", screen)
            return answer | {"amount": shown[0] if shown else None}
        by = re.search(r"BY (HERC\d\d)", screen)
        owner = re.search(r"BELONGS TO (HERC\d\d)", screen)
        name = {user: who for who, user in USERS.items()}
        source, target = field(screen, "FROM ACCOUNT"), field(screen, "TO ACCOUNT")  # CASH is the other side of a deposit or withdrawal
        return answer | {"type": field(screen, "TYPE").lower(), "amount": money_field(screen, "AMOUNT"), "text": field(screen, "TEXT"),
                         "account": target if source == "CASH" else source, "to": "" if "CASH" in (source, target) else target, "status": field(screen, "STATUS").split(":")[0].lower().replace(" ", "_"),
                         "day": field(screen, "BATCH DAY") or None, "reason": field(screen, "REASON")[:3] or None,
                         "by": name[by[1]], "owner": name[(owner or by)[1]]}

    def issue(self, s, ref: str, type: str) -> dict:
        screen = o.menu(s, OPTIONS[type])
        if not outcome(screen):
            self.refs[ref] = o.request_id(screen)
        return {"outcome": outcome(self.back(s, screen)) or "issued"}

    def submit(self, s, ref: str, type: str, interrupt: str = "", **request: str) -> dict:
        if interrupt:
            status = {"before_recording": "ABOUT TO EXECUTE", "after_recording": "EXECUTION COMPLETE"}[interrupt]
            self.refs[ref] = o.abend_at(s, "-", status, self.form(type, **request), OPTIONS[type])
            self.back(s, "")
            return {"outcome": "no_answer"}
        screen = o.menu(s, OPTIONS[type])
        if outcome(screen):
            return self.result(self.back(s, screen))
        self.refs[ref] = o.request_id(screen)
        return self.enter(s, self.form(type, **request), f"submit-{ref}")

    def finish(self, s, ref: str, type: str, **request: str) -> dict:
        """Submit under a number that exists already."""
        screen = o.menu(s, "3", self.refs[ref])
        if outcome(screen) != "not_recorded":
            return self.result(self.back(s, screen))
        return self.enter(s, self.form(type, **request), f"finish-{ref}")

    def enter(self, s, form: tuple[str, ...], name: str) -> dict:
        s.fill(*form)
        s.key("Enter()")
        return self.result(self.back(s, s.snap(name)))

    def find(self, s, ref: str) -> dict:
        o.menu(s, "3", self.refs[ref])
        return self.result(self.back(s, s.snap(f"find-{ref}")))

    # --- two users at the same moment ---

    def same_number(self, ref: str, type: str, first: dict, second: dict, together: bool = False) -> dict:
        """The teller's number, open on both screens; both submit. together: the order is not known, so the answers come sorted."""
        teller, supervisor = self.session("teller"), self.session("supervisor")
        self.refs[ref] = o.request_id(o.menu(teller, OPTIONS[type]))
        o.menu(supervisor, "3", self.refs[ref])
        teller.fill(*self.form(type, **first))
        supervisor.fill(*self.form(type, **second))
        if together:
            o.run_together(lambda: teller.key("Enter()"), lambda: supervisor.key("Enter()"))
        else:
            teller.key("Enter()")
            supervisor.key("Enter()")
        answers = [outcome(self.back(s, s.snap(f"same-{ref}"))) for s in (teller, supervisor)]
        return {"outcomes": sorted(answers) if together else answers}

    def together(self, type: str, by_teller: list[dict], by_supervisor: list[dict]) -> dict:
        """Both users submit their lists at the same time."""
        answers: list[dict] = []
        numbers: list[str] = []

        def work(who: str, requests: list[dict]) -> None:
            for request in requests:
                name = f"{who}-{request['amount']}"
                answers.append(self.submit(self.sessions[who], name, type, **request))
                numbers.append(self.refs[name])

        self.session("teller"), self.session("supervisor")
        o.run_together(lambda: work("teller", by_teller), lambda: work("supervisor", by_supervisor))
        return {"recorded": sum(a["outcome"] == "recorded" for a in answers), "different_numbers": len(set(numbers))}

    # --- lists ---

    def pages(self, s, account: str, kind: str, day: str = "") -> tuple[str, list[str]]:
        """All lines from the newest day, or from `day`, back."""
        screen = self.choose(s, "7", account, kind, day)
        lines = o.listed(screen) if "OBMHIS" in screen else []  # not the menu, which may refuse
        while "MORE: PF8." in screen:
            screen = s.key("PF(8)")
            lines += o.listed(screen)
        return self.back(s, screen), lines

    def movement(self, line: str) -> list[str]:
        """Date, type, request, amount, balance; for a rejected request its reason in place of the balance."""
        line = f"{line:<78}"
        rejected = re.match(r"REJECTED (\w{3})", line[26:46])
        return [line[:8], line[9:12], self.ref(line[13:25]), money(line[46:61]), f"rejected {rejected[1]}" if rejected else money(line[61:78])]

    def history(self, s, account: str, day: str = "") -> dict:
        screen, lines = self.pages(s, account, "H", day)
        return {"outcome": "shown", "count": len(lines), "movements": [self.movement(line) for line in lines], "texts": [line[26:46].strip() for line in lines]} if lines else {"outcome": outcome(screen)}

    def statement(self, s, account: str, month: str = "") -> dict:
        screen, lines = self.pages(s, account, "S", month)
        if not lines:
            return {"outcome": outcome(screen)}
        end = next(i for i, line in enumerate(lines) if line.startswith("CLOSING BALANCE"))
        opening = next(line for line in lines if line.startswith("OPENING BALANCE"))
        begin = lines.index(opening)
        return {"outcome": "shown", "month": re.search(r"PERIOD (\d{6})", lines[0])[1], "account": lines[0][18:28], "customer": re.search(r"CUSTOMER (\d{8})", lines[0])[1], "address": [line.strip() for line in lines[1:begin] if line.strip()],
                "opening": money(opening[15:]), "movements": [self.movement(line) for line in lines[begin + 1:end]], "closing": money(lines[end][15:])}

    def report(self, s, kind: str, day: str) -> tuple[str, list[str]]:
        """The report of `day` only: the list goes on with earlier days."""
        screen, lines = self.pages(s, "0000001001", kind, day)
        heads = [i for i, line in enumerate(lines) if "BUSINESS DATE" in line] + [len(lines)]
        return screen, lines[:heads[1]] if lines and f"BUSINESS DATE {day}" in lines[0] else []

    def exceptions(self, s, day: str) -> dict:
        screen, lines = self.report(s, "X", day)
        if not lines:
            return {"outcome": outcome(screen)}
        rejected = [re.fullmatch(r"(\w\d\d) .{25}(.{12}) (\d{8}) (\w{3}) (\d{10}) (\d{11})", line) for line in lines]
        return {"outcome": "shown", "total": int(next(line for line in lines if line.startswith("TOTAL EXCEPTIONS")).split()[-1]),
                "rejected": [[r[1], self.ref(r[2]), r[4], r[5], f"{Decimal(r[6]) / 100:.2f}"] for r in rejected if r]}

    def reconciliation(self, s, day: str) -> dict:
        screen, lines = self.report(s, "R", day)
        if not lines:
            return {"outcome": outcome(screen)}
        text = "\n".join(lines)
        return {"outcome": "shown", **{key: money(field(text, label)) for key, label in (("before", "BALANCES BEFORE"), ("credits", "CREDITS"), ("debits", "DEBITS"), ("after", "BALANCES AFTER"),
                                                                                          ("discarded", "BR-R04 DISCARDED"))},
                "checks": re.findall(r"^BR-R0[123] .*?(PASS|FAIL)$", text, re.M)}

    def status(self, s) -> dict:
        screen = o.menu(s, "8")
        self.back(s, s.snap("status"))
        if "BATCH STATUS" not in screen.splitlines()[0]:
            return {"outcome": outcome(screen)}
        day = lambda label: field(screen, label).replace("NONE", "") or None
        return {"outcome": "shown", "last_completed": day("LAST COMPLETED DAY"), "shown_day": day("ONLINE SHOWS DAY"), "open": field(screen, "ONLINE VIEW") == "OPEN",
                "in_progress": day("DAY IN PROGRESS"), "stage": STAGES.get(field(screen, "STAGE")),
                **{key: MARKS.get(field(screen, label).split(":")[0].split(" (")[0], "?") for key, label in (("reconciled", "RECONCILED"), ("exceptions", "EXCEPTIONS REPORTED"), ("statements", "STATEMENTS MADE"))}}

    # --- the operator ---

    @staticmethod
    def answer(code: int) -> dict:
        """completed, refused with its reason, or stopped, from the job that ended last."""
        if not code:
            return {"outcome": "completed"}
        last = max(config.JOBS_DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime if "report" not in p.name else 0).read_text()
        reason = next((word for text, word in REFUSALS.items() if text in last), None)
        return {"outcome": "refused", "reason": reason} if "REFUSED" in last else {"outcome": "stopped"}

    def day(self, date: str, stop: str = "") -> dict:
        if not stop:
            return self.answer(obank.day(date, False))
        for job in STOPS[stop]:
            if (job != "BKSTM" or o.chain.month_end(date)) and obank.run(job, date):
                raise RuntimeError(f"{job} {date} failed before the planned stop")
        if stop == "during_interest":
            self.broken(obank.job_jcl("BKINT", {"DATE": date}), "//INT     EXEC PGM=BKINT")
        return {"outcome": "stopped"}

    @staticmethod
    def broken(jcl: str, step: str) -> None:
        """The job with a program that does not exist in the step: it abends there, after the steps before it have worked."""
        run = jobs.submit_and_wait(jcl.replace(step, step.split("PGM=")[0] + "PGM=OBNOSUCH"), 300)
        name = step[2:].split()[0]
        if not any(abend.startswith(f"{name}:") for abend in run.result.abends):
            raise RuntimeError(f"{step} did not stop")

    def restart(self, date: str) -> dict:
        return self.answer(obank.day(date, True))

    def publish(self, date: str, stop: str = "") -> dict:
        if stop == "halfway":
            self.broken(obank.job_jcl("OBDONE", {"DATE": date}), "//REFRESH EXEC PGM=IDCAMS")
            return {"outcome": "stopped"}
        return self.answer(obank.run("OBDONE", date))

    def archive(self) -> dict:
        return self.answer(obank.run("OBARCH"))

    def access(self, list: str) -> dict:
        return self.answer(obank.run("OBACCES", **({"ACCESS": "HERC01   S"} if list == "supervisor only" else {})))

    def balances(self) -> dict:
        """Every account, from the batch's own dump and not from a screen."""
        return o.balances()
