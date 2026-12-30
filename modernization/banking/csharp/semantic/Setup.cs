// BKINIT (empty datasets), BKLOADM (masters from load cards) and the test-only BKFIXV.
namespace Bank;

public static class Setup
{
    public static Result Init(JobArgs j)
    {
        foreach (var group in Store.Limits.Keys) j.Store.Write("gdg-" + group, new List<List<Entry>>());
        j.Store.AddGeneration("hist", new List<Entry>());   // day 0
        j.Store.Write("sysctl", new SysCtl(Last: "00000000"));
        j.Store.Write("valid", new List<Transaction>());
        j.Store.Write("valrej", new List<Transaction>());
        j.Store.Delete("valctl");
        return new Result();
    }

    /// <summary>Test only: WORK.VALID becomes the one given transaction.</summary>
    public static Result ReplaceValid(JobArgs j)
    {
        j.Store.Write("valid", new List<Transaction> { new() { Card = j.Cards("TRANSACTIONS").Single(), Seq = 1 } });
        return new Result();
    }

    /// <summary>ACCTLOAD card -> account, null when a money field is not numeric.</summary>
    static Account? LoadAccount(string c)
    {
        string[] f = [c[21..34], c[34..43], c[43..48], c[48..53], c[53..62], c[62..71]];
        if (!f.All(Text.Numeric)) return null;
        var v = f.Select(decimal.Parse).ToArray();
        decimal balance = (c[20] == '-' ? -v[0] : v[0]) / 100m;
        return new Account
        {
            No = c[..10], Customer = c[10..18], Type = c[18..19], Status = c[19..20], Balance = balance,
            OverdraftLimit = v[1] / 100m, CreditRate = v[2] / 100000m, OverdraftRate = v[3] / 100000m,
            AccruedCredit = v[4] / 1000000m, AccruedDebit = v[5] / 1000000m, StatementOpening = balance,
            LastActivity = c[71..79].TrimEnd(),
        };
    }

    static Dictionary<string, Account> LoadAccounts(List<string> cards, Result res)
    {
        var accounts = new Dictionary<string, Account>();
        string? prev = null;
        foreach (var c in cards.OrderBy(x => x[..10], Text.Collation))
        {
            var a = LoadAccount(c);
            if (prev is not null && Text.Compare(c[..10], prev) <= 0) Error(res, $"BKLOAD ACCOUNT OUT OF SEQUENCE {c[..10]}");
            else if (a is null) Error(res, $"BKLOAD ACCOUNT NOT NUMERIC {c[..10]}");
            else accounts[a.No] = a;
            prev = c[..10];
        }
        return accounts;
    }

    static Dictionary<string, Customer> LoadCustomers(List<string> cards, Result res)
    {
        var customers = new Dictionary<string, Customer>();
        Customer? current = null;
        string? prev = null;
        var sorted = cards.OrderBy(x => x[1..9], Text.Collation).ThenBy(x => x[..1], Text.Collation)
            .ThenBy(x => x[9..10], Text.Collation);
        foreach (var c in sorted)
        {
            string id = c[1..9];
            if (c[0] == '1')
            {
                if (prev is not null && Text.Compare(id, prev) <= 0) Error(res, $"BKLOAD CUSTOMER OUT OF SEQUENCE {id}");
                current = customers[id] = new Customer { Id = id, Status = c[9..10], Name = c[10..40].TrimEnd() };
                prev = id;
            }
            else if (c[0] == '2' && id == prev && c[9] is '1' or '2' or '3') current!.Address[c[9] - '1'] = c[10..40].TrimEnd();
            else Error(res, $"BKLOAD BAD CUSTOMER CARD {c[..9]}");
        }
        return customers;
    }

    static void Error(Result res, string message)
    {
        res.Log.Add(message);
        res.Rc = 12;
    }

    public static Result LoadMasters(JobArgs j)
    {
        var res = new Result();
        Jobs.RecordCheck(j, res, "RELOAD", c => c with { Reconciled = "" });   // new masters were never reconciled
        if (res.Rc != 0)
        {
            res.NotExecuted.AddRange(["SRTACC", "SRTCUS", "LOAD", "DEFINE", "DUMP"]);
            return res;
        }
        var accounts = LoadAccounts(j.Cards("ACCOUNTS"), res);
        var customers = LoadCustomers(j.Cards("CUSTOMERS"), res);
        if (res.Rc != 0)
        {
            res.NotExecuted.AddRange(["DEFINE", "DUMP"]);
            return res;
        }
        j.Store.SaveAccounts(accounts);
        j.Store.SaveCustomers(customers);
        res.Lines.AddRange(Listings.DumpLines(j.Store));
        return res;
    }
}
