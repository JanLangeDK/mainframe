// Banking entities (docs/banking/REQUIREMENTS.md section 1) and the 80-column input cards (section 3).
using System.Text;

namespace Bank;

public static class Text
{
    static readonly Encoding Ebcdic = CodePage();

    static Encoding CodePage()
    {
        Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
        return Encoding.GetEncoding(37);
    }

    /// <summary>Mainframe collating sequence: letters sort before digits.</summary>
    public static int Compare(string a, string b) =>
        ((ReadOnlySpan<byte>)Ebcdic.GetBytes(a)).SequenceCompareTo(Ebcdic.GetBytes(b));

    public static readonly IComparer<string> Collation = Comparer<string>.Create(Compare);

    /// <summary>COBOL class test NUMERIC: every character a digit.</summary>
    public static bool Numeric(string s) => s.Length > 0 && s.All(char.IsAsciiDigit);

    public static string Card(string line) => Pad(line, 80);

    public static string Pad(string s, int width) => (s.Length > width ? s[..width] : s).PadRight(width);
}

public sealed class Account
{
    public required string No { get; init; }
    public required string Customer { get; init; }
    public required string Type { get; init; }
    public required string Status { get; init; }
    public decimal Balance { get; set; }
    public decimal OverdraftLimit { get; init; }
    public decimal CreditRate { get; init; }
    public decimal OverdraftRate { get; init; }
    public decimal AccruedCredit { get; set; }
    public decimal AccruedDebit { get; set; }
    public decimal StatementOpening { get; set; }
    public string LastActivity { get; set; } = "";
    public string FeeDate { get; set; } = "";
}

public sealed class Customer
{
    public required string Id { get; init; }
    public string Status { get; init; } = "";
    public required string Name { get; init; }
    public string[] Address { get; init; } = ["", "", ""];
}

/// <summary>One input card with its input sequence number, duplicate mark and reject reason.</summary>
public sealed class Transaction
{
    public required string Card { get; init; }
    public int Seq { get; init; }
    public bool Duplicate { get; set; }
    public string Reason { get; set; } = "";

    public string Id => Card[..12];
    public string Date => Card[12..20];
    public string Type => Card[20..23];
    public string Account => Card[23..33];
    public string ToAccount => Card[33..43];
    public string AmountText => Card[43..54];
    public decimal Amount => Text.Numeric(AmountText) ? decimal.Parse(AmountText) / 100m : 0m;
    public string Channel => Card[54..56];
    public string Narrative => Card[56..80];
}

/// <summary>One posted movement (history record).</summary>
public sealed record Entry(string Date, string Account, int Seq, string Type, decimal Amount, decimal Balance,
    string TranId, string Narrative, string Leg)
{
    public const int InterestSeq = 999999;
    public bool IsInterest => Seq == InterestSeq;
}

/// <summary>Control totals a job leaves for reconciliation.</summary>
public sealed record Control(string Job, string Date, int[] Counts, decimal[] Amounts, decimal Remainder = 0m)
{
    public static readonly Control Empty = new("", "", [0, 0, 0, 0], [0m, 0m]);
}

/// <summary>Operations state: last completed business date and the day in progress (blank: none) with its stage (BR-O05) and
/// the marks of its checks (BR-O06): Reconciled Y, Statements S (started) or Y (passed), Exceptions Y.</summary>
public sealed record SysCtl(string Last = "", string Open = "", string Stage = "", string Reconciled = "",
    string Statements = "", string Exceptions = "")
{
    /// <summary>The day in progress at a new stage; its checks are forgotten.</summary>
    public SysCtl At(string stage) => new(Last, Open, stage);
}
