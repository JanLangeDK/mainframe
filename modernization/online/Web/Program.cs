// The online bank as a local web application: this computer only, synthetic data only. Start: README.md.
using Bank.Online;
using Bank.Web;

var builder = WebApplication.CreateBuilder(args);
builder.AddLocalBank();
var app = builder.Build();
await app.CreateBank();

app.MapGet("/health", async (OnlineBank bank) => await bank.Ready() ? Results.Ok(new { status = "ok" }) : Results.StatusCode(StatusCodes.Status503ServiceUnavailable));

await app.RunAsync();
