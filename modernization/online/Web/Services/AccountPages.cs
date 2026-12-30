using System.Security.Claims;
using Bank.Online;
using Bank.Web.Pages;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Bank.Web;

/// <summary>Search, one account and its history. Each asks one use case and shows the answer.</summary>
public static class AccountPages
{
    public static async Task<RazorComponentResult> Search(OnlineBank bank, ClaimsPrincipal user, string? q) =>
        new RazorComponentResult<SearchPage>(new { Text = q ?? "", Answer = string.IsNullOrWhiteSpace(q) ? null : await bank.FindCustomer(user.UserName(), q) });

    public static async Task<RazorComponentResult> Show(OnlineBank bank, ClaimsPrincipal user, string account) =>
        new RazorComponentResult<AccountPage>(new { Account = account, Answer = await bank.ShowAccount(user.UserName(), account) });

    /// <summary>from: a day, 2026-01-31; the history from that day back.</summary>
    public static async Task<RazorComponentResult> History(OnlineBank bank, ClaimsPrincipal user, string account, string? from, int page = 1) => Typed.Day(from, out var day)
        ? new RazorComponentResult<HistoryPage>(new { Account = account, From = from ?? "", Page = page, Answer = await bank.ShowHistory(user.UserName(), account, day) })
        : Typed.Wrong();

    /// <summary>month: 2026-12, or nothing for the newest.</summary>
    public static async Task<RazorComponentResult> Statement(OnlineBank bank, ClaimsPrincipal user, string account, string? month) => Typed.Month(month, out var upTo)
        ? new RazorComponentResult<StatementPage>(new { Account = account, Month = month ?? "", Answer = await bank.ShowStatement(user.UserName(), account, upTo) })
        : Typed.Wrong();
}
