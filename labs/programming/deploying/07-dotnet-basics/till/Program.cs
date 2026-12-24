using System.Globalization;
using System.Runtime.InteropServices;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/", (IConfiguration config) =>
{
    var culture = CultureInfo.GetCultureInfo(config["Till:Culture"] ?? "de-DE");
    return $"{config["Till:Branch"]}: 3 coffees cost {(3 * 3.5m).ToString("C", culture)}\n";
});
app.MapGet("/info", () => $"{RuntimeInformation.FrameworkDescription} on {RuntimeInformation.OSDescription}\n");

app.Run();
