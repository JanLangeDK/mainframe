using System.Globalization;
using Bank.Online;

namespace Bank.Web;

/// <summary>Values and outcomes as a person reads them.</summary>
public static class Say
{
    public static string Money(decimal value) => value.ToString("#,##0.00", CultureInfo.InvariantCulture);

    /// <summary>20260131 as 2026-01-31.</summary>
    public static string Day(string? day) => day is { Length: 8 } ? $"{day[..4]}-{day[4..6]}-{day[6..]}" : "none yet";

    public static string Status(RequestStatus status) => status switch
    {
        RequestStatus.Unused => "Not recorded", RequestStatus.Pending => "Pending", RequestStatus.InBatch => "In batch",
        RequestStatus.Posted => "Posted", _ => "Rejected",
    };

    public static string Movement(string type) => type switch
    {
        "DEP" => "Deposit", "WDL" => "Withdrawal", "XFO" => "Transfer out", "XFI" => "Transfer in", "XFR" => "Transfer", "FEE" => "Overdraft fee",
        "INT" => "Interest", "ODI" => "Overdraft interest", _ => type,
    };

    public static string Reason(string code) =>
        Rules.ReasonText.TryGetValue(code, out var text) ? $"{code} {text.ToLowerInvariant()}" : code;

    public static string Outcome(Outcome outcome) => outcome switch
    {
        Online.Outcome.NoAccess => "You are not on the access list of this bank.",
        Online.Outcome.NoCustomer => "No customer found. Type the beginning of the name, or a customer number of eight digits.",
        Online.Outcome.AccountNotAuthorized => "This account does not exist or is not one of yours.",
        Online.Outcome.AccountNotFound => "This account does not exist.",
        Online.Outcome.None => "Nothing to show.",
        Online.Outcome.NeverIssued => "This number was never given out.",
        Online.Outcome.BelongsToAnotherUser => "This request belongs to another user.",
        Online.Outcome.Expired => "This number was never used and has expired.",
        Online.Outcome.NotRecorded => "Nothing is recorded under this number.",
        _ => Words.Of(outcome).Replace('_', ' '),
    };
}
