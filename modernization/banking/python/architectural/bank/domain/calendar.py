"""Business dates YYYYMMDD (BR-O01): any calendar day; year 0000 follows the Gregorian leap rule."""
from dataclasses import dataclass

DAYS_IN_MONTH = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


@dataclass(frozen=True)
class BusinessDate:
    text: str

    @property
    def valid(self) -> bool:
        t = self.text
        if len(t) != 8 or not t.isascii() or not t.isdigit():
            return False
        month, day = int(t[4:6]), int(t[6:8])
        return 1 <= month <= 12 and 1 <= day <= self.last_day(month)

    @property
    def month_end(self) -> bool:
        return self.valid and int(self.text[6:8]) == self.last_day(int(self.text[4:6]))

    @property
    def month(self) -> str:
        return self.text[:6]

    @property
    def month_due(self) -> str:
        """Month of the business day after this one: the same month or, after its end, the next (BR-O07)."""
        year, month = int(self.text[:4]), int(self.text[4:6])
        if self.month_end:
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        return f"{year:04d}{month:02d}"

    def last_day(self, month: int) -> int:
        return 29 if month == 2 and is_leap(int(self.text[:4])) else DAYS_IN_MONTH[month - 1]
