// FindCustomer and ShowAccount.
namespace Bank.Online;

public sealed partial class OnlineBank
{
    const int LatestRequests = 5;

    /// <summary>By the beginning of the name, or by a number of exactly eight digits; only accounts the user may see.</summary>
    public Task<Answer<SearchResult>> FindCustomer(string user, string text) => Read(s =>
    {
        if (s.Rights(user) is not { } rights) return Say<SearchResult>(Outcome.NoAccess);
        text = text.Trim();
        var customers = Batch(s).Customers();
        bool byNumber = text.Length == 8 && Text.Numeric(text);
        bool Fits(Account a) => byNumber ? a.Customer == text
            : customers.TryGetValue(a.Customer, out var c) && c.Name.StartsWith(text, StringComparison.OrdinalIgnoreCase);
        var lines = s.ShownAccounts().Where(a => text != "" && rights.MaySee(a.No) && Fits(a))
            .Select(a => new AccountLine(a.No, a.Customer, customers.GetValueOrDefault(a.Customer)?.Name ?? "", Words.AccountType(a.Type), Words.AccountStatus(a.Status)))
            .ToList();
        if (lines.Count == 0) return Say<SearchResult>(Outcome.NoCustomer);
        var ids = lines.Select(l => l.Customer).Distinct().ToList();
        var one = ids.Count == 1 ? customers.GetValueOrDefault(ids[0]) : null;
        return new(Outcome.Found, new(one is null ? null : new(one.Id, one.Name, Words.CustomerStatus(one.Status), [.. one.Address.Where(l => l != "")]), lines));
    });

    /// <summary>The published balance with its day; waiting requests of everyone in the totals, listed only those the user may see.</summary>
    public Task<Answer<AccountView>> ShowAccount(string user, string account) => Read(s =>
    {
        if (s.Rights(user) is not { } rights) return Say<AccountView>(Outcome.NoAccess);
        if (!rights.MaySee(account)) return Say<AccountView>(Outcome.AccountNotAuthorized);
        if (s.Shown(account) is not { } a) return Say<AccountView>(Outcome.AccountNotFound);
        var current = s.Requests.Values.Where(r => r.Current && (r.TakesFrom(account) || r.PaysInto(account))).ToList();
        Pending Total(Func<Request, bool> side) => new(current.Where(r => r.Waiting && side(r)).Sum(r => r.Amount), current.Count(r => r.Waiting && side(r)));
        return new(Outcome.Shown, new(a.No, a.Customer, Words.AccountType(a.Type), Words.AccountStatus(a.Status), a.Balance, a.OverdraftLimit, a.LastActivity,
            s.ShownDay(), Total(r => r.TakesFrom(account)), Total(r => r.PaysInto(account)), [.. current.Where(rights.MaySee).TakeLast(LatestRequests)]));
    });
}
