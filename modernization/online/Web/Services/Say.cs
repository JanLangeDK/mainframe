using System.Globalization;
using Bank.Online;

namespace Bank.Web;

/// <summary>Values and outcomes as a person reads them.</summary>
public static class Say
{
    public static string Money(decimal value) => value.ToString("#,##0.00", CultureInfo.InvariantCulture);

    /// <summary>20260131 as 2026-01-31.</summary>
    public static string Day(string? day) => day is { Length: 8 } ? $"{day[..4]}-{day[4..6]}-{day[6..]}" : "none yet";

    public static string Stage(string? stage) => stage switch
    {
        "opened" => "Opened, nothing posted", "posting_stopped" => "Posting not finished", "posted" => "Posted, interest to come", "interest_stopped" => "Interest not finished",
        "ready_to_close" => "Interest done, checks and closing to come", "restore_stopped" => "Going back to the start of the day", _ => "",
    };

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

    /// <summary>What went well, or null.</summary>
    public static string? Good(Outcome outcome) => outcome switch
    {
        Online.Outcome.Checked => "Ready to record. Funds are decided on the business day.",
        Online.Outcome.Recorded => "Recorded. The balance changes when the business day is posted.",
        Online.Outcome.AlreadyRecorded => "This request is already recorded. Nothing was recorded a second time.",
        _ => null,
    };

    public static string Outcome(Outcome outcome) => outcome switch
    {
        Online.Outcome.AccountInvalid => "The account number has ten digits.",
        Online.Outcome.ToAccountInvalid => "The number of the account to pay into has ten digits.",
        Online.Outcome.SameAccount => "The two accounts must differ.",
        Online.Outcome.AccountNotActive => "This account is not active.",
        Online.Outcome.ToAccountNotFound => "The account to pay into does not exist.",
        Online.Outcome.ToAccountNotActive => "The account to pay into is not active.",
        Online.Outcome.AmountInvalid => "Type the amount with digits and at most two decimals, such as 100.50.",
        Online.Outcome.AmountNotPositive => "The amount must be more than zero.",
        Online.Outcome.AmountTooLarge => $"The largest amount is {Money(Rules.MaxAmount)}.",
        Online.Outcome.TextInvalid => $"The text has at most {OnlineBank.MaxText} letters, digits or signs.",
        Online.Outcome.NumberUsedForAnotherRequest => "Not recorded: this number already holds the request below.",
        Online.Outcome.SupervisorOnly => "Only a supervisor may see this.",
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
