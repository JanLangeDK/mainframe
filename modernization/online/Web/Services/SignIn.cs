using System.Security.Claims;
using Bank.Online;
using Bank.Web.Pages;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.AspNetCore.Mvc;

namespace Bank.Web;

/// <summary>Who is at the browser. Choosing a user of the synthetic list identifies, it does not prove anything: there are no passwords (D-042).
/// The cookie holds the name only; what the user may do is asked again by every use case.</summary>
public static class SignIn
{
    public static void AddSignIn(this IServiceCollection services)
    {
        services.AddRazorComponents();
        services.AddDataProtection().UseEphemeralDataProtectionProvider();    // no keys on disk; a restart signs everyone out
        services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme).AddCookie(cookie =>
        {
            cookie.LoginPath = "/sign-in";
            cookie.Cookie.Name = "bank-user";
            cookie.Cookie.SameSite = SameSiteMode.Strict;
        });
        services.AddAuthorizationBuilder().SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build());
    }

    /// <summary>Sign-in for every page, no script and nothing from elsewhere in a page, no copies of pages in the browser.</summary>
    public static void UsePageProtection(this WebApplication app)
    {
        app.Use((context, next) =>
        {
            context.Response.Headers.ContentSecurityPolicy = "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'";
            context.Response.Headers.XContentTypeOptions = "nosniff";
            context.Response.Headers.CacheControl = "no-store";
            return next(context);
        });
        app.UseAuthentication();
        app.UseAuthorization();
        app.UseAntiforgery();
    }

    public static string UserName(this ClaimsPrincipal user) => user.Identity!.Name!;

    public static async Task<RazorComponentResult> Form(OnlineBank bank) =>
        new RazorComponentResult<SignInPage>(new { Users = await bank.Users() });

    public static async Task<Results<RedirectHttpResult, RazorComponentResult>> Enter(HttpContext context, OnlineBank bank, [FromForm] string? user)
    {
        var users = await bank.Users();
        if (!users.Exists(u => u.User == user))
            return new RazorComponentResult<SignInPage>(new { Users = users, Unknown = true }) { StatusCode = StatusCodes.Status400BadRequest };
        var identity = new ClaimsIdentity([new(ClaimTypes.Name, user!)], CookieAuthenticationDefaults.AuthenticationScheme);
        await context.SignInAsync(new(identity));
        return TypedResults.Redirect("/");
    }

    /// <summary>The form is asked for only because that checks where it comes from.</summary>
    public static async Task<RedirectHttpResult> Leave(HttpContext context, IFormCollection _)
    {
        await context.SignOutAsync();
        return TypedResults.Redirect("/sign-in");
    }
}
