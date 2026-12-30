// What goes in and out of the online bank. Words and rules: modernization/online/CONTRACT.md.
namespace Bank.Online;

/// <summary>The answers of the contract; written in snake_case where they leave the program.</summary>
public enum Outcome
{
    Found, NoCustomer, Shown, None, Issued, Checked, Recorded, AlreadyRecorded, NumberUsedForAnotherRequest, NotRecorded, Expired, NeverIssued,
    BelongsToAnotherUser, NoAccess, SupervisorOnly, AccountNotAuthorized, AccountInvalid, AccountNotFound, AccountNotActive,
    ToAccountInvalid, ToAccountNotFound, ToAccountNotActive, SameAccount, AmountInvalid, AmountNotPositive, AmountTooLarge, TextInvalid,
    Completed, Refused, Stopped,
}

/// <summary>An outcome and, only when the user may see it, the data.</summary>
public sealed record Answer<T>(Outcome Outcome, T? Data = null) where T : class;

public enum Role { Teller, Supervisor }

public sealed record AccessEntry(string User, Role Role, List<string> Accounts)
{
    public bool Supervisor => Role == Role.Supervisor;
    public bool MaySee(string account) => Supervisor || Accounts.Contains(account);
    public bool MaySee(Request r) => Supervisor || r.Owner == User;
}

public enum RequestType { Transfer, Deposit, Withdrawal }

public enum RequestStatus { Unused, Pending, InBatch, Posted, Rejected }

/// <summary>What a user types; amounts are text because the rules judge the text.</summary>
public sealed record Draft(string Account, string Amount, string To = "", string Text = "");

/// <summary>A number and, once recorded, the one request it holds.</summary>
public sealed record Request(string Number, RequestType Type, string Owner, string? ShownDay)
{
    public RequestStatus Status { get; init; }
    public string Account { get; init; } = "";
    public string To { get; init; } = "";
    public decimal Amount { get; init; }
    public string Text { get; init; } = "";
    public string RecordedBy { get; init; } = "";
    public DateTimeOffset? RecordedAt { get; init; }
    public string? Day { get; init; }
    public string? Reason { get; init; }
    public bool Archived { get; init; }

    public bool Waiting => Status is RequestStatus.Pending or RequestStatus.InBatch;
    public bool Current => !Archived && Status != RequestStatus.Unused;
    public bool TakesFrom(string account) => Type != RequestType.Deposit && Account == account;
    public bool PaysInto(string account) => (Type == RequestType.Deposit ? Account : To) == account;
}

public sealed record CustomerDetail(string Id, string Name, string Status, List<string> Address);

public sealed record AccountLine(string Account, string Customer, string Name, string Type, string Status);

public sealed record SearchResult(CustomerDetail? Customer, List<AccountLine> Accounts);

public sealed record Pending(decimal Amount, int Count);

public sealed record AccountView(string Account, string Customer, string Type, string Status, decimal Balance, decimal Limit, string LastActive,
    string? AsOf, Pending Out, Pending In, List<Request> Latest);

/// <summary>A line of the history: a posted movement with its balance, or a rejected request with its reason.</summary>
public sealed record Movement(string Date, string Type, string Number, string Text, decimal Amount, decimal? Balance, string? Reason);

public sealed record StatementView(string Month, string Account, string Customer, string Name, List<string> Address, decimal Opening,
    List<Movement> Movements, decimal Closing);

public sealed record Rejected(string Number, int Seq, string Reason, string Type, string Account, decimal Amount);

public sealed record BatchStatus(string? LastCompleted, string? ShownDay, string? InProgress, string? Stage, bool? Reconciled,
    bool? Exceptions, bool? Statements);

/// <summary>Reason of a refusal, or the job at which the day stopped.</summary>
public sealed record DayNote(string Text);
