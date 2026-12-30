// Business rules as pure functions (BR-xxx ids from docs/banking/REQUIREMENTS.md).
namespace Bank;

public static class Rules
{
    public const decimal Fee = 25.00m, MaxAmount = 50000.00m, MaxAtmWithdrawal = 1000.00m;
    static readonly string[] Types = ["DEP", "WDL", "XFR"], Channels = ["BR", "AT", "ON"];

    public static readonly Dictionary<string, string> ReasonText = new()
    {
        ["V01"] = "TRANSACTION ID BLANK", ["V02"] = "WRONG OR INVALID DATE", ["V03"] = "INVALID TYPE",
        ["V04"] = "INVALID ACCOUNT", ["V05"] = "INVALID TO-ACCOUNT", ["V06"] = "INVALID AMOUNT",
        ["V07"] = "INVALID CHANNEL OR LIMIT", ["V08"] = "DUPLICATE TRANSACTION ID", ["P01"] = "ACCOUNT NOT FOUND",
        ["P02"] = "ACCOUNT NOT ACTIVE", ["P03"] = "INSUFFICIENT FUNDS",
    };

    static bool Leap(int y) => y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);

    /// <summary>(valid, month end) of a business date YYYYMMDD; year 0000 is allowed (Gregorian rule).</summary>
    public static (bool Valid, bool MonthEnd) BusinessDate(string date)
    {
        if (date.Length != 8 || !Text.Numeric(date)) return (false, false);
        int year = int.Parse(date[..4]), month = int.Parse(date[4..6]), day = int.Parse(date[6..]);
        if (month is < 1 or > 12 || day < 1) return (false, false);
        int last = month == 2 ? (Leap(year) ? 29 : 28) : DateTime.DaysInMonth(2001, month);
        return (day <= last, day == last);
    }

    public const string NoSysCtl = "SYSCTL EMPTY OR DAMAGED: CHECK IT BY HAND";

    /// <summary>BR-O06: interest done, reconciled, exceptions printed and, at month end, statements passed.</summary>
    static bool DayComplete(string date, SysCtl ctl) =>
        ctl.Stage == "INTDONE" && ctl.Reconciled == "Y" && ctl.Exceptions == "Y"
        && (!BusinessDate(date).MonthEnd || ctl.Statements == "Y");

    /// <summary>BR-O07: month YYYYMM of the next day: that of the last completed date or, after its end, the next one.</summary>
    static string MonthDue(string last)
    {
        int year = int.Parse(last[..4]), month = int.Parse(last[4..6]);
        if (BusinessDate(last).MonthEnd) (year, month) = month == 12 ? (year + 1, 1) : (year, month + 1);
        return $"{year:D4}{month:D2}";
    }

    /// <summary>BR-O02..O07 guards: empty when allowed, else the reason.</summary>
    public static string OperationsRefusal(string function, string date, SysCtl ctl)
    {
        if (string.IsNullOrWhiteSpace(ctl.Last)) return NoSysCtl;
        return function switch
        {
            "VALIDATE" or "BACKUP" when !string.IsNullOrWhiteSpace(ctl.Open) => "A DAY IS IN PROGRESS: RESTART OR COMMIT IT",
            "VALIDATE" or "BACKUP" when Text.Compare(date, ctl.Last) <= 0 => "NOT AFTER LAST COMPLETED DATE",
            "VALIDATE" or "BACKUP" when ctl.Last != "00000000" && !date.StartsWith(MonthDue(ctl.Last), StringComparison.Ordinal)
                => "A MONTH END WOULD BE SKIPPED: SEE BR-O07",
            "VALIDATE" or "BACKUP" or "RELOAD" => "",
            _ when string.IsNullOrWhiteSpace(ctl.Open) || ctl.Open != date => "DATE IS NOT THE DAY IN PROGRESS",
            "RESTART" => "",
            "POST" or "INTEREST" => ctl.Stage == (function == "POST" ? "OPENED" : "POSTED")
                ? "" : "OUT OF ORDER OR ALREADY RUN: SEE BR-O05",
            "COMMIT" => DayComplete(date, ctl) ? "" : "DAY IS NOT COMPLETE: SEE BR-O06",
            "STATEMNT" => BusinessDate(date).MonthEnd && ctl.Stage == "INTDONE" && string.IsNullOrWhiteSpace(ctl.Statements)
                ? "" : "NOT MONTH END, EARLY OR ALREADY RUN: BR-O06",
            "RECON" or "RECONOK" or "EXCEPTOK" => ctl.Stage == "INTDONE" ? "" : "INTEREST NOT DONE",
            _ => "UNKNOWN FUNCTION",
        };
    }

    static bool AccountNo(string s) => Text.Numeric(s) && s.Any(c => c != '0');

    /// <summary>BR-V01..V07: the first failing rule's reason code, empty when valid.</summary>
    public static string ValidationReason(Transaction t, string date)
    {
        if (string.IsNullOrWhiteSpace(t.Id)) return "V01";
        if (!Text.Numeric(t.Date) || t.Date != date) return "V02";
        if (!Types.Contains(t.Type)) return "V03";
        if (!AccountNo(t.Account)) return "V04";
        bool toOk = t.Type == "XFR" ? AccountNo(t.ToAccount) && t.ToAccount != t.Account : string.IsNullOrWhiteSpace(t.ToAccount);
        if (!toOk) return "V05";
        if (!Text.Numeric(t.AmountText) || t.Amount == 0 || t.Amount > MaxAmount) return "V06";
        if (!Channels.Contains(t.Channel) || (t.Channel == "AT" && t.Type == "WDL" && t.Amount > MaxAtmWithdrawal))
            return "V07";
        return "";
    }

    /// <summary>BR-V08: every later occurrence of a transaction id is a duplicate.</summary>
    public static void MarkDuplicates(IEnumerable<Transaction> transactions)
    {
        var seen = new HashSet<string>();
        foreach (var t in transactions) t.Duplicate = !seen.Add(t.Id);
    }

    /// <summary>BR-P03: funds a debit may use; savings accounts have no overdraft limit.</summary>
    public static decimal Available(Account a) => a.Type == "S" ? a.Balance : a.Balance + a.OverdraftLimit;

    /// <summary>BR-P01..P04: both accounts of a transfer are checked before either is updated.</summary>
    public static string PostingReason(Transaction t, Account? main, Account? to)
    {
        bool transfer = t.Type == "XFR";
        if (main is null || (transfer && to is null)) return "P01";
        if (main.Status != "A" || (transfer && to!.Status != "A")) return "P02";
        if (t.Type == "DEP") return "";
        return t.Amount > Available(main) ? "P03" : "";
    }

    /// <summary>BR-P05: a debit taking a current account from >= 0 to < 0 costs 25.00, once per day.</summary>
    public static decimal OverdraftFee(Account a, decimal oldBalance, string date) =>
        a.Type == "C" && oldBalance >= 0 && a.Balance < 0 && a.FeeDate != date ? Fee : 0m;

    /// <summary>R1: round_half_up(amount x rate / 365, 6 decimals).</summary>
    public static decimal DailyAccrual(decimal amount, decimal rate) =>
        Math.Round(amount * rate / 365m, 6, MidpointRounding.AwayFromZero);

    /// <summary>R2: round half up to the cent.</summary>
    public static decimal Cents(decimal v) => Math.Round(v, 2, MidpointRounding.AwayFromZero);

    /// <summary>BR-I01..I03 on one account: (credit, debit, discarded remainder, accrued today).</summary>
    public static (decimal Credit, decimal Debit, decimal Remainder, bool Accrued) ApplyInterest(Account a, bool monthEnd)
    {
        if (a.Status != "A") return (0m, 0m, 0m, false);
        bool accrued = false;
        if (a.Type == "S" && a.Balance > 0) { a.AccruedCredit += DailyAccrual(a.Balance, a.CreditRate); accrued = true; }
        if (a.Type == "C" && a.Balance < 0) { a.AccruedDebit += DailyAccrual(-a.Balance, a.OverdraftRate); accrued = true; }
        if (!monthEnd) return (0m, 0m, 0m, accrued);
        decimal credit = Cents(a.AccruedCredit), debit = Cents(a.AccruedDebit);
        decimal remainder = a.AccruedCredit - credit + a.AccruedDebit - debit;
        a.Balance += credit - debit;
        a.AccruedCredit = a.AccruedDebit = 0m;
        return (credit, debit, remainder, accrued);
    }
}
