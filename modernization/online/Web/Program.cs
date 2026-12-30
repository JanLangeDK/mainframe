// The online bank as a local web application: this computer only, synthetic data only. Start: README.md.
using Bank.Online;
using Bank.Web;

var builder = WebApplication.CreateBuilder(["--hostBuilder:reloadConfigOnChange=false", .. args]);    // settings are read once; no file watcher
builder.AddLocalBank(args);
builder.Services.AddSignIn();
var app = builder.Build();
await app.CreateBank();
app.UsePageProtection();

app.MapGet("/health", async (OnlineBank bank) => await bank.Ready() ? Results.Ok(new { status = "ok" }) : Results.StatusCode(StatusCodes.Status503ServiceUnavailable)).AllowAnonymous();
app.MapGet("/style.css", () => Results.File(Path.Combine(AppContext.BaseDirectory, "style.css"), "text/css")).AllowAnonymous();

app.MapGet("/sign-in", SignIn.Form).AllowAnonymous();
app.MapPost("/sign-in", SignIn.Enter).AllowAnonymous();
app.MapPost("/sign-out", (Delegate)SignIn.Leave);

app.MapGet("/", AccountPages.Search);
app.MapGet("/accounts/{account}", AccountPages.Show);
app.MapGet("/accounts/{account}/history", AccountPages.History);
app.MapGet("/accounts/{account}/statement", AccountPages.Statement);
app.MapGet("/requests", RequestPages.List);
app.MapPost("/requests", RequestPages.New);
app.MapGet("/requests/{number}", RequestPages.Show);
app.MapPost("/requests/{number}/check", RequestPages.Check);
app.MapPost("/requests/{number}", RequestPages.Send);

app.MapGet("/reports", ReportPages.Status);
app.MapGet("/reports/exceptions", ReportPages.Exceptions);
app.MapGet("/reports/reconciliation", ReportPages.Reconciliation);

await app.RunAsync();
