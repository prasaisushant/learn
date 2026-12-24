using System.Security.Claims;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.Diagnostics.HealthChecks;

var builder = WebApplication.CreateBuilder(args);
var config = builder.Configuration;
var copy = Environment.MachineName;

// The login cookie. The keys that protect it go to a folder, if one is set.
builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme).AddCookie();
var protection = builder.Services.AddDataProtection().SetApplicationName("desk");
if (config["Keys:Folder"] is { Length: > 0 } folder)
    protection.PersistKeysToFileSystem(new DirectoryInfo(folder));

// Ready only if the folder for the receipts can be used.
var receipts = config["Receipts:Folder"] ?? "/tmp";
builder.Services.AddHealthChecks().AddCheck("receipts", () =>
    Directory.Exists(receipts) ? HealthCheckResult.Healthy() : HealthCheckResult.Unhealthy());

var app = builder.Build();
app.UseAuthentication();

app.MapGet("/login", async (HttpContext http, string name) =>
{
    var identity = new ClaimsIdentity([new Claim(ClaimTypes.Name, name)], CookieAuthenticationDefaults.AuthenticationScheme);
    await http.SignInAsync(new ClaimsPrincipal(identity));
    return $"{copy}: welcome, {name}\n";
});
app.MapGet("/", (HttpContext http) =>
    http.User.Identity is { IsAuthenticated: true, Name: var name }
        ? $"{copy}: hello {name}\n"
        : $"{copy}: please log in again\n");
app.MapGet("/where", (HttpContext http) =>
    $"{copy}: scheme {http.Request.Scheme}, client {http.Connection.RemoteIpAddress}\n");

// Keeps every order for ever: a memory leak.
var orders = new List<byte[]>();
app.MapGet("/order", (int mb) =>
{
    for (var i = 0; i < mb; i++) orders.Add(new byte[1024 * 1024]);
    return $"{orders.Count} orders in memory\n";
});
app.MapGet("/memory", () =>
{
    var gc = GC.GetGCMemoryInfo();
    return $"limit for the heap {gc.TotalAvailableMemoryBytes / 1048576} MB, server GC {System.Runtime.GCSettings.IsServerGC}, CPUs {Environment.ProcessorCount}\n";
});
// Blocks a thread while it waits. This is wrong on purpose.
app.MapGet("/print", () =>
{
    Printer.Print().Wait();
    return "printed\n";
});

app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false });
app.MapHealthChecks("/health/ready");
app.Run();

static class Printer
{
    public static async Task Print() => await Task.Delay(5000);
}
