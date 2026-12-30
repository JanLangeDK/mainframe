// SubmitRequest and FindRequest: a number is reserved first, and holds at most one request.
using System.Globalization;
using System.Text.RegularExpressions;

namespace Bank.Online;

public sealed partial class OnlineBank
{
    /// <summary>As many characters as the batch keeps of a text.</summary>
    public const int MaxText = 24;

    /// <summary>Reserves a number for a request of this type; nothing is recorded.</summary>
    public Task<Answer<Request>> NewRequest(string user, RequestType type) => Change((s, keep) =>
    {
        if (s.Rights(user) is null) return Say<Request>(Outcome.NoAccess);
        var request = new Request($"ON{++s.LastNumber:D10}", type, user, s.ShownDay());
        s.Requests[request.Number] = request;
        keep();
        return new(Outcome.Issued, request);
    });

    /// <summary>Current requests the user may see, newest first.</summary>
    public Task<Answer<List<Request>>> ListRequests(string user, RequestStatus? status = null) => Read(s => s.Rights(user) is { } rights
        ? new(Outcome.Shown, [.. s.Requests.Values.Reverse().Where(r => r.Current && rights.MaySee(r) && (status is null || r.Status == status))])
        : Say<List<Request>>(Outcome.NoAccess));

    public Task<Answer<Request>> FindRequest(string user, string number) => Read(s => Open(s, user, number));

    static Answer<Request> Open(State s, string user, string number)
    {
        if (s.Rights(user) is not { } rights) return Say<Request>(Outcome.NoAccess);
        if (!s.Requests.TryGetValue(number, out var r)) return Say<Request>(Outcome.NeverIssued);
        if (!rights.MaySee(r)) return Say<Request>(Outcome.BelongsToAnotherUser);
        if (r.Status != RequestStatus.Unused) return new(Outcome.Found, r);
        return r.Archived ? Say<Request>(Outcome.Expired) : new(Outcome.NotRecorded, r);
    }

    /// <summary>What SubmitRequest would answer now; an acceptable request comes back as it would be recorded. Records nothing.</summary>
    public Task<Answer<Request>> CheckRequest(string user, string number, Draft draft) => Read(s => Judge(s, user, number, draft));

    /// <summary>Records the request under its number; sent again it is recognised, whatever happened to the first answer.</summary>
    public Task<Answer<Request>> SubmitRequest(string user, string number, Draft draft) => Change((s, keep) =>
    {
        var judged = Judge(s, user, number, draft);
        if (judged.Outcome != Outcome.Checked) return judged;
        var recorded = judged.Data! with { RecordedBy = user, RecordedAt = DateTimeOffset.Now };
        s.Requests[number] = recorded;
        keep();
        return new(Outcome.Recorded, recorded);
    });

    static Answer<Request> Judge(State s, string user, string number, Draft draft)
    {
        var open = Open(s, user, number);
        if (open.Data is not { } held) return open;
        draft = new(draft.Account.Trim(), draft.Amount.Trim(), held.Type == RequestType.Transfer ? draft.To.Trim() : "", draft.Text.Trim());
        if (Refuse(s, s.Rights(user)!, held.Type, draft, out var amount) is { } refusal) return new(refusal, held.Status == RequestStatus.Unused ? held : null);
        if (held.Status != RequestStatus.Unused)
        {
            bool same = (held.Account, held.To, held.Amount, held.Text) == (draft.Account, draft.To, amount, draft.Text);
            return new(same ? Outcome.AlreadyRecorded : Outcome.NumberUsedForAnotherRequest, held);
        }
        return new(Outcome.Checked, held with { Status = RequestStatus.Pending, Account = draft.Account, To = draft.To, Amount = amount, Text = draft.Text });
    }

    /// <summary>The first check that fails; funds are decided by the batch, not here.</summary>
    static Outcome? Refuse(State s, AccessEntry rights, RequestType type, Draft d, out decimal amount)
    {
        bool transfer = type == RequestType.Transfer;
        amount = 0;
        if (!AccountNumber().IsMatch(d.Account)) return Outcome.AccountInvalid;
        if (transfer && !AccountNumber().IsMatch(d.To)) return Outcome.ToAccountInvalid;
        if (transfer && d.To == d.Account) return Outcome.SameAccount;
        if (!Amount().IsMatch(d.Amount)) return Outcome.AmountInvalid;
        if (!decimal.TryParse(d.Amount, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out amount) || amount > Rules.MaxAmount)
            return Outcome.AmountTooLarge;
        if (amount == 0) return Outcome.AmountNotPositive;
        if (d.Text.Length > MaxText || d.Text.Any(c => char.IsControl(c) || char.IsSurrogate(c))) return Outcome.TextInvalid;
        if (!rights.MaySee(d.Account)) return Outcome.AccountNotAuthorized;
        if (s.Shown(d.Account) is not { } from) return Outcome.AccountNotFound;
        if (from.Status != "A") return Outcome.AccountNotActive;
        if (!transfer) return null;
        return s.Shown(d.To) switch { null => Outcome.ToAccountNotFound, { Status: not "A" } => Outcome.ToAccountNotActive, _ => null };
    }

    [GeneratedRegex(@"^[0-9]{10}\z")]
    private static partial Regex AccountNumber();

    [GeneratedRegex(@"^[0-9]+(\.[0-9]{0,2})?\z")]
    private static partial Regex Amount();
}
