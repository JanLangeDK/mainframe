using Bank.Online;

namespace Bank.Web;

/// <summary>Where the application listens and keeps its data. Only the options --port (5080) and --data (a folder of the user) decide it, no environment and no settings file.</summary>
public static class Hosting
{
    const int UsualPort = 5080;

    /// <summary>Only the loopback addresses, whatever URLS says, and only requests that name them (no other site can point its name here).</summary>
    public static void AddLocalBank(this WebApplicationBuilder builder, string[] args)
    {
        var options = new ConfigurationBuilder().AddCommandLine(args).Build();
        int port = options.GetValue("port", UsualPort);
        builder.WebHost.ConfigureKestrel(kestrel =>
        {
            kestrel.Configure();    // forgets addresses from the settings
            kestrel.Limits.MaxRequestBodySize = 64 * 1024;    // forms only
            kestrel.ListenLocalhost(port);
        });
        builder.Configuration["AllowedHosts"] = "localhost;127.0.0.1;[::1]";
        builder.Services.AddSingleton<IStateStore>(new StateFile(options.GetValue("data", StateFile.UsualFolder)!));
        builder.Services.AddSingleton<OnlineBank>();
    }

    /// <summary>First start: the start data beside the program. Later starts find their data.</summary>
    public static Task CreateBank(this WebApplication app) =>
        app.Services.GetRequiredService<OnlineBank>().Create(OnlineBank.Seed);
}
