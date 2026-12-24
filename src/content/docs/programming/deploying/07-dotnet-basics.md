---
title: .NET basics for operations
description: The .NET family explained, old Framework against modern .NET, versions and support, building, publishing, and the images for it.
sidebar:
  order: 7
---

*Tested with .NET SDK 10.0.405 and runtime 10.0.16 in Docker 29.10 on Linux.*

```story
The harbour café used Windows for everything. Its cash desk is a folder with files that end in `.dll`, a file `web.config`, and a yellow note: "Needs IIS".
"So we need a Windows server," says Lena, and opens a page with licence prices.
You look into one of the files. There is a line: `"tfm": "net10.0"`. You smile. "Close that page," you say.
```

```guess
? A web application is written in C# with .NET 10. Where can it run?
- Only on Windows with IIS
- On Windows, and with tricks on Linux
+ On Linux, Windows and macOS, and in a Linux container
! This changed in 2016. Before that, .NET was a part of Windows. Today most new .NET services run in Linux containers. But the old kind still exists, has nearly the same name, and does need Windows. This page shows how to tell them apart.
```

## The basics first

**.NET** (say "dot net") is a platform by Microsoft for running programs. **C#** (say "C sharp") is the
language that most of them are written in. It works much like Java:

```scene
title From C# to the CPU
s file 0,0.5 "Program.cs" "source code, C#"
c gear 33,0.5 "Compiler" "dotnet publish"
b parcel 66,0.5 "till.dll" "bytecode, called IL"
r run 100,0.5 "Runtime" "dotnet"
u chip 100,2 "CPU"
step The compiler translates C# into bytecode. In .NET, it is called **IL** (*intermediate language*). | s>c>b "publish" blue | hi b
step The result is a file with the ending `.dll`, on Linux too. It is **not** a Windows library in the old sense. | | hi b
step The runtime loads it. The command is `dotnet till.dll`. | b>r "dotnet till.dll" green | hi r
step A JIT compiler translates the busy parts into machine code, while the program runs. | r>u "machine code" orange | hi u
```

If you know Java, you already know half of .NET:

| Java | .NET |
| --- | --- |
| JVM | Runtime (CLR) |
| `.jar` | `.dll`, called an **assembly** |
| JDK / JRE | SDK / Runtime |
| Maven Central | NuGet (nuget.org) |
| `pom.xml` | `till.csproj` |
| `mvn package` | `dotnet publish` |
| Spring Boot | ASP.NET Core |
| Tomcat inside | Kestrel inside |

:::tip[First visit?]
The table [Which .NET is it?](#which-net-is-it) is the most important one on this page. Read it, then do steps 1 to 5 of the [lab](#demo-lab).
:::

## Why this matters

A company plans to move 30 applications to Kubernetes. Somebody writes "all .NET" into the
list. After three months, 22 are done. The other eight cannot be moved at all: they are .NET **Framework**, which
runs only on Windows, and some use techniques that do not exist any more in modern .NET. They need a new
program, not a new Dockerfile.

One look at one line in each project would have shown it on the first day.

## Objectives

After this page you can:

- say whether an application needs Windows or runs on Linux
- choose between SDK, ASP.NET and runtime images
- build and publish a project, and explain each file in the result
- explain framework-dependent, self-contained, single-file and native AOT
- plan updates with the support dates of .NET
- repair the four typical start errors of .NET

## Prerequisites

- [From code to a running service](/programming/deploying/01-from-code-to-service/)
- [Container images](/programming/deploying/02-container-images/)

## Mental model

```mermaid
flowchart TB
  A["Your program: till.dll"] --> B["ASP.NET Core<br/>web server, web pages"]
  B --> C[".NET runtime<br/>garbage collector, JIT, base library"]
  C --> D["Linux: C library, ICU, OpenSSL"]
  E["Your program: a tool or a job"] --> C
```

There are **two** runtimes, one on top of the other. A web application needs both. A command-line program
needs only the lower one. The images follow the same picture.

## In depth

### Which .NET is it?

The names are a mess, because Microsoft changed them several times:

```boxes
title The family of .NET
row Windows only
seg .NET Framework | 1.0 to 4.8.1, since 2002 | red
row every system
seg .NET Core | 1.0 to 3.1, 2016 to 2019 | orange
seg .NET | 5, 6, 7, 8, 9, 10, 11, since 2020 | green
```

So **.NET Framework 4.8 is older than .NET 5**, and it is another product. "Core" disappeared from the name of the platform, but the web part is still called ASP.NET **Core**.

Look at the project, or at the finished folder:

| You see | It is | Runs on |
| --- | --- | --- |
| `<TargetFramework>net10.0</TargetFramework>` in the `.csproj` | Modern .NET | Linux, Windows, macOS |
| `net8.0-windows` | Modern .NET with Windows windows (WinForms, WPF) | Windows |
| `netcoreapp3.1` | .NET Core, out of support | Linux, but plan an update |
| `net48`, `net472`, or `<TargetFrameworkVersion>v4.8` | **.NET Framework** | Windows only |
| `netstandard2.0` | A library that both can use | Not a program |
| A file `NAME.runtimeconfig.json` in the folder | Modern .NET | Look at `tfm` in it |
| `Global.asax`, `packages.config`, `.aspx` files | .NET Framework | Windows with IIS |
| `web.config` alone | **Says nothing.** Modern .NET creates one too, for the case that somebody uses IIS | |

**IIS** (*Internet Information Services*) is the web server of Windows, what nginx is on Linux.

**Can the old application move to Linux?** Look for these parts:

| Part | What it is | How you see it | The way |
| --- | --- | --- | --- |
| **Web Forms** | Web pages in the style of 2002 | Files with `.aspx` | No successor. Must be written again |
| **.NET Remoting** | Programs that call each other over the network, very old | `System.Runtime.Remoting` in the code | No successor. Must be written again |
| **WCF server** | A service with XML messages (SOAP) | Files with `.svc`, `system.serviceModel` in `web.config` | **CoreWCF**, which Microsoft supports. It covers only a part, so the developers must check it |
| Everything else | Libraries, MVC pages, Web API | | Can be converted, and there are tools that help |

**The trap: it compiles, but fails on Linux.** Some parts of Windows exist as a library for modern .NET: the registry, the event log, WMI, `System.Drawing`. The build is green. On Linux, the first call throws `PlatformNotSupportedException`. Two things find such places early: the warning `CA1416` in the build, and tests that run **in the Linux container**. Settings from the registry become environment variables.

`System.Drawing` is a special case, because it once worked on Linux with the package `libgdiplus`. Since .NET 7 it refuses completely, and installing the package does not help. The developers take a library for all systems (SkiaSharp, ImageSharp), or this service stays on Windows.

**.NET Framework is not dead**, but look at the version. 4.7 to 4.8.1 are supported as long as the Windows version. 4.6.2 ends on January 12, 2027, and 3.5 SP1 on January 9, 2029. 4.6.1 and older have already ended.

If such an application must go into a container, it needs
**Windows containers**: images of several gigabytes (`mcr.microsoft.com/dotnet/framework/aspnet`), on Windows hosts. The Windows version of the image must fit the one of the host: an image for `ltsc2022` runs on Windows Server 2022. An image that is **newer** than the host does not start. An older one can run, sometimes only with a small virtual machine around it (*Hyper-V isolation*). The same version on both sides is the safe choice. Kubernetes can have Windows nodes for this, and the pod asks for one with `nodeSelector: {kubernetes.io/os: windows}`.

**The languages:** C# is the main one. **F#** and **Visual Basic** make the same bytecode and are deployed in the same way.

**The names of the parts:**

| Name | What it is | What it means for you |
| --- | --- | --- |
| ASP.NET Core | Web applications and web APIs | A service with a port |
| Minimal API, MVC, Razor Pages | Styles of writing with ASP.NET Core | No difference |
| **Blazor Server** | Web pages, each click goes over an open connection to the server | A WebSocket for each user. The proxy must allow it, and a user must stay on the same copy |
| **Blazor WebAssembly** | The program runs in the browser | Static files, as with [React](/programming/deploying/11-react/) |
| SignalR | Messages in real time | WebSockets, needs a shared channel for several copies, for example Redis |
| Worker Service | A program in the background | No port, no HTTP check |
| Entity Framework Core | Access to databases | Database changes ("migrations") |
| MAUI, WPF, WinForms | Programs with windows, for phones and PCs | Not your servers |

**How do you check a worker that has no port?** A process that is "Up" may do nothing. There are two ways. The loop of the program writes the time into a file after each round, and the check looks whether this file is younger than two minutes. Or the developers add a tiny health address. In both cases, also set an alarm on the length of the queue: this is what the customers feel.

### Versions and support

A new .NET comes every November. Even numbers get **long-term support** (LTS) for three years, odd numbers (STS) for two.

| Version | From | Supported until |
| --- | --- | --- |
| .NET 8 (LTS), .NET 9 | 2023, 2024 | November 10, 2026. **Ended** |
| .NET 10 (LTS) | November 2025 | November 14, 2028 |
| .NET 11 (STS) | November 2026 | November 14, 2028 |

(As of December 2026.)

Two rules differ from Java:

1. **A program for 8.0 does not start on 10 by itself.** It looks for the same main version. Change `TargetFramework` and build again. As an exception, `DOTNET_ROLL_FORWARD=Major` allows the jump, and then you must test well.
   The old .NET Framework is different. There, 4.8 **replaces** 4.7.2 for all applications of the server at once. The modern versions lie side by side: installing 10 does not touch a program for 8.
2. **Small updates happen by themselves.** A program built with 10.0.0 takes the newest 10.0.x that is installed. So a new base image is enough for a security update of the runtime.

**What can break at a large update?** Parts that were removed. The best known is `BinaryFormatter`, gone since .NET 9, because reading such data could run foreign code. The code may still compile. Also think of data that lies somewhere in the old form, in a cache or in files. During the update, old and new copies must both be able to read it.

### The project and the build

```tree
title The files of a .NET project
folder till/
  file till.csproj | the project: version, libraries
  file Program.cs | the program begins here
  file appsettings.json | settings
  folder bin/ | results of the build, never commit
  folder obj/ | temporary files, never commit
```

In the folder `Properties` you may find a `launchSettings.json` with ports and variables. It counts only on the computer of the developer, for `dotnet run` and Visual Studio. The published program does not read it, so it says **nothing** about production.

**Which project is the service?** Look at the first lines of each `.csproj`:

| You see | It is |
| --- | --- |
| `Sdk="Microsoft.NET.Sdk.Web"` | A web application |
| `Sdk="Microsoft.NET.Sdk.Worker"` | A program that works in the background, without a port |
| `<OutputType>Exe</OutputType>` | A normal program |
| None of them | A library |
| `Microsoft.NET.Test.Sdk`, `xunit` | Tests |

Several projects together form a **solution**, a file with the ending `.sln` or `.slnx`. A library in the `.csproj` looks like this:

```xml
<PackageReference Include="Npgsql" Version="10.0.0" />
```

| Command | What it does |
| --- | --- |
| `dotnet restore` | Downloads the libraries from NuGet |
| `dotnet build` | Compiles, for developers |
| `dotnet test` | Runs the tests |
| `dotnet publish -c Release -o out` | Collects **everything that must go to the server** in the folder `out` |
| `dotnet run` | Builds and starts. Only for developers |

**Deliver the result of `publish`, not of `build`.** The folder of `build` may lack libraries or web files.

**Publish one project, not the whole solution:** `dotnet publish src/Shop.Api/Shop.Api.csproj`. The projects that it needs (`<ProjectReference>`) are built by themselves, and the tests stay out.

**A file is missing after `publish`,** for example a template for mails. `publish` takes only what the project knows. With `dotnet run`, nobody notices it, because there the source folder is used. The repair in the `.csproj`: `<Content Include="Templates/**" CopyToPublishDirectory="PreserveNewest" />`.

| Option | Meaning |
| --- | --- |
| `-c Release` | *Configuration.* `Release` is optimised, `Debug` is slower. `publish` takes `Release` by itself since .NET 8, but write it anyway. `build` and `test` still take `Debug`. So `dotnet test --no-build` needs the same `-c Release` as the build before |
| `-o out` | *Output* folder |
| `--no-restore` | Libraries are already there |
| `-r linux-x64` | For this system and processor. Others: `linux-arm64`, `linux-musl-x64` (Alpine), `win-x64` |
| `--self-contained` | Bring the runtime along |
| `-p:NAME=VALUE` | Set a **property** of the project, the same as `<NAME>VALUE</NAME>` in the `.csproj`. Useful: `-p:Version=2.7.1 -p:SourceRevisionId=COMMIT` writes version and commit into the program. Without it, every DLL says 1.0.0.0 |

**`NETSDK1047: Assets file ... doesn't have a target for 'net10.0/linux-arm64'`:** `restore` and `publish` must know the same target. Give `-r linux-arm64` to both, or leave out `--no-restore`.

**`NETSDK1129`:** the project has `<TargetFrameworks>net8.0;net10.0</TargetFrameworks>`, two targets at once. Then you must choose: `-f net10.0`, the same as in the image.

**Lock file:** it is not on by default. With `<RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>` in the project, NuGet writes `packages.lock.json`, and the pipeline uses
`dotnet restore --locked-mode`. Private registries and their names stand in `nuget.config`.

An old project with a file `packages.config` is another world: `dotnet restore` **ignores** the file without a word. It needs `nuget restore` and MSBuild on Windows, until the developers change it to `PackageReference`.

A published package number can never be exchanged. `dotnet nuget push --skip-duplicate` is green even if the number was there before and **nothing** was uploaded. A repair needs a new number.

**`global.json`** fixes the version of the **SDK**. If the build machine has another one, the message is `A compatible .NET SDK was not found`. Either install
the wanted one or correct the file. The option `rollForward` in it says how strict it is. The third number has hundreds: 10.0.1xx and 10.0.2xx are two *bands*. `latestPatch` stays in the same band, `latestFeature` also takes the next one. A new band can bring new warnings.

**SDK and program may have different versions**, but only in one direction. The SDK 10 can also build a program for .NET 8. The SDK 8 cannot build one for .NET 10, and says `NETSDK1045`. Then take the newer SDK image.

**A build fails, and nobody has changed anything.** `dotnet restore` compares all libraries with a list of known security holes. Findings are warnings with the numbers `NU1901` to `NU1904`. If the project treats warnings as errors, a new entry in this list stops an old build. `dotnet nuget why till.csproj NAME` shows who brings the library. Then update that one, or name the repaired version directly in the project. Don't switch off the whole check.

**`NU1605: Detected package downgrade`:** the project names a version directly, and another library needs a newer one. The direct one wins. If you silence the warning, the program later ends with `MissingMethodException`. Raise the direct version.

### What is in the published folder?

| File | Purpose |
| --- | --- |
| `till.dll` | The program as bytecode |
| `till` | A small Linux starter. `./till` does the same as `dotnet till.dll` |
| `till.runtimeconfig.json` | **Which runtime it needs.** The best file for your questions |
| `till.deps.json` | The list of libraries |
| `till.pdb` | Names and line numbers for error messages. Keep it, it contains no secrets |
| `appsettings.json` | Default settings |
| `web.config` | Only for IIS on Windows |
| `wwwroot/` | Pictures and scripts for the browser, if there are any |
| `till.staticwebassets.endpoints.json` | The list of these pictures and scripts. Here it is empty |

### Four ways to deliver

```boxes
title The same small web application, delivered in four ways
row framework-dependent
seg your code | 136 KB | green
seg runtime | must be on the server | orange
row self-contained
seg your code + runtime | 106 MB, 335 files | blue
row single file
seg everything in one file | 97 MB | blue
row native AOT
seg machine code, no JIT | about 10 to 20 MB | green
seg limits | not every library works | orange
```

(The first three are measured in our lab. The size for native AOT is a typical value, not from our lab.)

| Way | Option of `publish` | Good for |
| --- | --- | --- |
| Framework-dependent | None, the default | **Containers.** The runtime is in the base image and is shared |
| Self-contained | `-r linux-x64 --self-contained` | Servers without .NET |
| Single file | also `-p:PublishSingleFile=true` | Tools that somebody copies by hand |
| Native AOT | `-p:PublishAot=true` | Fast start, functions, small tools |

**Single file is only packing.** All files are in one, but it is still bytecode for one system. Without `--self-contained`, it still needs an installed runtime.

If C libraries are packed too, the program unpacks them into a folder at each start. With a read-only file system this fails. Then give it a writable folder: `DOTNET_BUNDLE_EXTRACT_BASE_DIR=/tmp`.

**The catch of native AOT: trimming.** To make the program small, the build throws away code that seems to be unused. If the program looks for a class **by its name** only when it runs, the build cannot see it, and the class is gone. This happens with JSON and with plugins. The tests of the developers do not find it, because they run with the normal build. So take the warnings `IL2...` and `IL3...` seriously, and test the finished program.

**The catch of self-contained:** security updates of the runtime are now your work. The program brings its own runtime, so you must build and deliver it again for each update.

### Which image?

| Image (`mcr.microsoft.com/dotnet/...`) | Contains | For | Size on our machine |
| --- | --- | --- | --- |
| `sdk:10.0` | Everything for building | Build stage | 1.32 GB |
| `aspnet:10.0` | Both runtimes | Web applications | 342 MB |
| `runtime:10.0` | Only the lower runtime | Tools, workers without web | 301 MB |
| `runtime-deps:10.0` | Only Linux libraries | Self-contained and AOT | |
| `aspnet:10.0-noble-chiseled` | Both runtimes, no shell, no package manager | Web, with less for an attacker | 182 MB |

The tag without an addition is Ubuntu 24.04 ("noble") for .NET 10. There are also `-alpine` variants (musl) and `-azurelinux` variants.

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY till.csproj .
RUN dotnet restore
COPY . .
RUN dotnet publish -c Release --no-restore -o /out

FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY --from=build /out .
USER $APP_UID
EXPOSE 8080
ENTRYPOINT ["dotnet", "till.dll"]
```

- `COPY till.csproj` first, then `restore`: the cache trick. With several projects, copy all `.csproj` files, **each into its own folder**. `COPY src/*/*.csproj ./` puts them all flat into one, and the solution does not find them. Write one `COPY` line for each, or `COPY --parents src/*/*.csproj ./`. Also copy these, if they exist: `Directory.Build.props` (common settings of all projects), `Directory.Packages.props` (common versions), `nuget.config`, `global.json` and `packages.lock.json`. Without them, `restore` works with other values than the build.
- `$APP_UID` is a variable of the base image with the number 1654. The user exists, but you must switch to it yourself.
- Since .NET 8, the images listen on port **8080**. Before, it was 80. Old guides and old Kubernetes files still have 80, and then nothing answers.
- **The name of the `.dll` is case-sensitive on Linux.** `Till.dll` and `till.dll` are two files. On the Windows laptop of the developer, both work. The same with folders: `data\templates` is no path on Linux, but a strange file name with a `\` in it. The developers use `/` or `Path.Combine`.

### ICU: the small images and the languages of the world

How do you write ten euros fifty? `10,50 €` in Germany, `€10.50` in Ireland. The rules for all countries are in a library called **ICU**. The small images leave it
out to save space, and switch .NET into **invariant mode**: it then knows only one neutral style.

This gives two faults:

- In a small image such as `chiseled` or Alpine: `CultureNotFoundException: Only the invariant culture is supported`, or, worse, silently wrong formats and sorting.
- In a self-contained program on a slim Linux: `Couldn't find a valid ICU package installed on the system`.

Solutions: the normal image, or the `-extra` variant of the small one (`10.0-noble-chiseled-extra`), or install `libicu` (`icu-libs` on Alpine, and set `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=false`). If the program shows no texts to people, invariant mode is fine.

**Which country is it, if nobody says it?** On Windows, .NET takes the region of the server, on Linux the variable `LANG`. In a container there is mostly none, and prices suddenly have a dot and the strange sign `¤` instead of `€`. Setting `LANG` helps for now. The right repair is in the program: it should name the country itself, as our cash desk does with `de-DE`.

**Empty boxes in a PDF?** The small images have no fonts, and mostly no error appears. Install `fontconfig` and `fonts-dejavu-core` in the last stage, and look at a finished PDF from the image.

### Reading a .NET error

```text title="Example"
Unhandled exception. System.InvalidOperationException: Cannot start the till
 ---> System.Net.Sockets.SocketException (111): Connection refused
   at Npgsql.Internal.NpgsqlConnector.Connect(NpgsqlTimeout timeout)
   --- End of inner exception stack trace ---
   at Program.<Main>$(String[] args) in /src/Program.cs:line 14
```

- The reason is after the **last `--->`**, the *inner exception*. In Java this was `Caused by:`.
- The first `at` line with a file of your project shows the place: `/src/Program.cs:line 14`. This works only if the `.pdb` file is there.
- An unhandled exception ends the process with SIGABRT. On a normal Linux, this is exit code **134**. As process 1 in a container, it is **139**, for the reason from [lesson 3](/programming/deploying/03-running-well/). We tested both.
- `Stack overflow.` in the log, with the same line hundreds of times: a function calls itself without an end. .NET cannot catch this, so the whole process ends, with all its requests. More memory does not help. Go back to the version before, and look for the input that starts it.

## Worked example

**Problem:** you get only the published folder of an application, without the source code. What does it need?

```text title="till.runtimeconfig.json (shortened)"
{
  "runtimeOptions": {
    "tfm": "net10.0",
    "frameworks": [
      { "name": "Microsoft.NETCore.App", "version": "10.0.0" },
      { "name": "Microsoft.AspNetCore.App", "version": "10.0.0" }
    ]
  }
}
```

1. `tfm` (*target framework moniker*) is `net10.0`: modern .NET, runs on Linux.
2. The list has `Microsoft.AspNetCore.App`: a web application. So the image is `aspnet:10.0`. If only `Microsoft.NETCore.App` stood there, `runtime:10.0` would be enough.
3. If the list is called `includedFrameworks` instead, it is self-contained and needs only `runtime-deps`.
4. The start command is `dotnet till.dll`. The right `.dll` is the one with the same name as the `runtimeconfig.json`.
5. The settings: `appsettings.json` lists what can be set.

No source code, no Windows, five answers.

## Demo lab

Files are in
[`labs/programming/deploying/07-dotnet-basics`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/07-dotnet-basics).

```bash norun
cd ~/learn/labs/programming/deploying/07-dotnet-basics
./setup.sh
```

**1. Which .NET is it?**

```bash
cat till/till.csproj
```

```text
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>

</Project>
```

`net10.0`, and `Microsoft.NET.Sdk.Web` means a web application. `Nullable` and `ImplicitUsings` are only for the compiler. They mean nothing for the deployment.

**2. Publish it.** The volume `lab-nuget` keeps downloads. The tool writes its results into the folder `out`:

```bash
docker run --rm -v lab-nuget:/root/.nuget -v "$PWD:/src" -w /src/till mcr.microsoft.com/dotnet/sdk:10.0 dotnet publish -c Release -o /src/out/plain
ls out/plain
du -sh out/plain
```

```text
  Determining projects to restore...
  Restored /src/till/till.csproj (in 65 ms).
  till -> /src/till/bin/Release/net10.0/till.dll
  till -> /src/out/plain/
appsettings.json
till
till.deps.json
till.dll
till.pdb
till.runtimeconfig.json
till.staticwebassets.endpoints.json
web.config
136K	out/plain
```

**3. Start it with the wrong image.** `runtime` has only the lower one of the two runtimes:

```bash
docker run --rm -v "$PWD/out/plain:/app" mcr.microsoft.com/dotnet/runtime:10.0 dotnet /app/till.dll 2>&1 | head -7
```

```text
You must install or update .NET to run this application.

App: /app/till.dll
Architecture: x64
Framework: 'Microsoft.AspNetCore.App', version '10.0.0' (x64)
.NET location: /usr/share/dotnet/
```

The message names exactly what is missing: `Microsoft.AspNetCore.App`.

**4. Build the real image and start it.** First, look at the settings that we can change:

```bash
cat till/appsettings.json
```

```text
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "Till": {
    "Branch": "branch not set"
  }
}
```

`Branch` lies **inside** of `Till`. In the name of a variable, two underscores stand for this step inwards: `Till` + `__` + `Branch`. The variable wins over the file:

```bash
docker build -q -t till-net till
docker run -d --name till-net -p 8100:8080 -e Till__Branch=harbour till-net
sleep 2
curl -s http://localhost:8100/
curl -s http://localhost:8100/info
docker logs till-net
```

```text
sha256:46155afe6c141e7a74236b150ba6a0df75d83c9dae8e0072a0b18f1afcbbd39f
ed78530eb3476370662949858e599af2af0142b85eeaad6269a56c9549cbfda9
harbour: 3 coffees cost 10,50 €
.NET 10.0.16 on Ubuntu 24.04.5 LTS
info: Microsoft.Hosting.Lifetime[14]
      Now listening on: http://0.0.0.0:8080
info: Microsoft.Hosting.Lifetime[0]
      Application started. Press Ctrl+C to shut down.
info: Microsoft.Hosting.Lifetime[0]
      Hosting environment: Production
info: Microsoft.Hosting.Lifetime[0]
      Content root path: /app
```

A cash desk "for Windows", on Linux.

A log entry of .NET has two lines. The first one holds the level (`info`), the part of the program that speaks, and in brackets the number of the event. The text is in the second line. `Content root path` is the folder in which the program looks for `appsettings.json`.

**5. Take the smaller image.** `Dockerfile.chiseled` differs only in the base image:

```bash
docker build -q -t till-net:chiseled -f till/Dockerfile.chiseled till
docker images till-net --format '{{.Tag}} {{.Size}}'
docker rm -f till-net
docker run -d --name till-net -p 8100:8080 -e Till__Branch=harbour till-net:chiseled
sleep 2
curl -s http://localhost:8100/info
curl -s -w 'status %{http_code}\n' http://localhost:8100/
docker logs till-net 2>&1 | grep -A1 Exception: | cut -c1-140
```

```text
sha256:e0273c08be64c3789f5df8b32eab68474d8922b898563c899d27789e195168ad
chiseled 182MB
latest 342MB
till-net
c67ed6749a2a8b4a8bc520cce074a6e53150a279bd1c98b81c5f19c2ebaca540
.NET 10.0.16 on Ubuntu 24.04.5 LTS
status 500
      System.Globalization.CultureNotFoundException: Only the invariant culture is supported in globalization-invariant mode. See https://ak
      de-de is an invalid culture identifier.
```

Nearly half the size. `/info` works, but prices do not: this image has no rules for languages. A health check would have been green.

**6. Bring the runtime along.** Self-contained, on a Debian that has no .NET:

```bash
docker run --rm -v lab-nuget:/root/.nuget -v "$PWD:/src" -w /src/till mcr.microsoft.com/dotnet/sdk:10.0 dotnet publish -c Release -r linux-x64 --self-contained -o /src/out/self > /dev/null
du -sh out/self
ls out/self | wc -l
docker run --rm -v "$PWD/out/self:/app" debian:13-slim /app/till 2>&1 | head -2 | cut -c1-150
```

```text
106M	out/self
335
Process terminated.
Couldn't find a valid ICU package installed on the system. Please install libicu (or icu-libs) using your package manager and try again. Alternatively
```

The runtime is there, but this slim Linux has no ICU. With invariant mode it starts:

```bash
docker rm -f till-net
docker run -d --name till-net -p 8100:8080 -e DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 -e ASPNETCORE_HTTP_PORTS=8080 -v "$PWD/out/self:/app" -w /app debian:13-slim ./till
sleep 2
curl -s http://localhost:8100/info
```

```text
till-net
048d447c9bea90766b8a60a018799e8823b0e3bbfd0d91196ebbfb4871eef01a
.NET 10.0.16 on Debian GNU/Linux 13 (trixie)
```

`ASPNETCORE_HTTP_PORTS` was not needed before, because the Microsoft images set it. Without it, the program would listen on `localhost:5000`.

**7. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between .NET Framework 4.8 and .NET 10?
2. Which image do you take for a web application, and which one for a program without web?
3. What does `dotnet publish` do that `dotnet build` does not?

**Apply**

4. For each project, say whether it can run in a Linux container: `net48`, `net10.0`, `net8.0-windows`, `netcoreapp3.1`.
5. Write the `publish` command for a self-contained program on an ARM server.
6. An application has the setting `"Mail": { "Server": { "Port": 25 } }`. Write the environment variable for it.

**Troubleshoot**

7. A container worked with .NET 6. After the update to .NET 10, the Service in Kubernetes gets no answer. The log says `Now listening on: http://[::]:8080`. What has changed?
8. The build says `Requested SDK version: 9.0.100`, `A compatible .NET SDK was not found`. Which file do you open?
9. `dotnet Shop.dll` works on the laptop. In the container: `The application 'Shop.dll' does not exist`. `ls` shows `shop.dll`. Explain it.

**Design**

10. Self-contained or framework-dependent for 25 services in containers? Why?
11. The manager wants all .NET applications on Linux by summer. What do you look at first, and which groups do you make?
12. Should the company update to each new .NET version, or only to the even ones?

<details>
<summary>Solutions</summary>

1. The first one is the old product, a part of Windows. The second one is the modern, open one for all systems.
2. `aspnet` and `runtime`.
3. It collects everything that the server needs in one folder: program, libraries, settings, web files.
4. No. Yes. No, it needs Windows windows. Yes, but it gets no security updates any more.
5. `dotnet publish -c Release -r linux-arm64 --self-contained -o out`
6. `Mail__Server__Port=25`
7. Since .NET 8, the images listen on 8080 instead of 80. Change the port in the Deployment and the Service, or set `ASPNETCORE_HTTP_PORTS=80`.
8. `global.json`. Install this SDK or correct the version in the file.
9. Linux distinguishes capital and small letters in file names, Windows does not. Write the name as it is.
10. Framework-dependent. The runtime is shared in the base image, the images differ only by some kilobytes, and an update of the base image updates all.
11. `TargetFramework` of every project. Groups: modern .NET, ready to move. .NET Framework without special parts, can be converted. WCF servers, check CoreWCF. .NET Framework with Web Forms, needs a rewrite or stays on Windows.
12. Even ones are enough: one large update every two years, with three years of support. Both ways are fine, but there must be a plan before the end of support.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "I took a smaller image, because somebody said that this is
better. Now the cash desk on port 8102 is dead."

There are two faults in `broken/Dockerfile`, and one in the `docker run` command. The right answer is `market: 3 coffees cost 10,50 €`.

```bash norun
docker rm -f broken
docker build -q -t till-net:broken broken
docker run -d --name broken -p 8102:8080 -e Till_Branch=market till-net:broken
sleep 2; curl -s http://localhost:8102/; docker logs broken
```

<details>
<summary>Solution</summary>

1. `The application 'Till.dll' does not exist or is not a managed .dll or .exe`. The file is called `till.dll`. Correct the `ENTRYPOINT`.
2. `You must install or update .NET to run this application`, `Framework: 'Microsoft.AspNetCore.App'`. The image `runtime` lacks the web part. Take `aspnet:10.0`.
3. Now it answers, but `branch not set`. The variable needs **two** underscores: `Till__Branch=market`. .NET does not warn about unknown names.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which line in a project means "Windows only"?
- `net10.0`
+ `net48`
- `netcoreapp3.1`
! `net48` is .NET Framework 4.8.

? Type the image name after `mcr.microsoft.com/dotnet/` for running a web application (without the tag).
= aspnet
! `runtime` lacks the web part, and `sdk` is for building.

? A folder contains a `web.config`. What does this prove?
- It needs IIS
- It is .NET Framework
+ Nothing
! Modern .NET writes this file too. Look at `runtimeconfig.json`.

? On which port do the Microsoft images listen since .NET 8? Type it.
= 8080
! Before, it was 80.

? Which command makes the folder for the server?
- `dotnet run`
- `dotnet build`
+ `dotnet publish`
! `run` and `build` are for developers.

? A program was built for .NET 8. The server has only .NET 10. What happens by default?
+ It does not start
- It starts normally
- It downloads .NET 8
! It looks for the same main version. Java behaves differently here.

? What is the disadvantage of a self-contained program?
- It runs only on Windows
+ You must build it again for each security update of the runtime
- It is slower
! The runtime is inside of it, so the server cannot update it.

? Type the variable for the setting `Till:Branch`.
= Till__Branch
~ TILL__BRANCH
! Two underscores for one level.

? `CultureNotFoundException` after the change to a smaller image. What is missing?
+ ICU, the rules for languages and countries
- The database
- The user
! Take the normal image or the `-extra` variant.

? Which file tells you the needed runtime, if you have only the published folder?
+ `till.runtimeconfig.json`
- `till.pdb`
- `appsettings.json`
! Look at `tfm` and the list of frameworks.
```

## Common mistakes

- **Writing ".NET" into a list without the version.** Framework and modern .NET are two worlds.
- **Taking the SDK image for production.** 1.3 GB, with a compiler.
- **Changing to a small image without testing texts, dates and prices.**
- **`latest`** as the tag. A new main version arrives each November.
- **Port 80** from an old guide.

## In production

- **Security updates** come on the second Tuesday of most months. Rebuild your images then.
- **Windows is still there** in many companies. For IIS, modern .NET needs the *ASP.NET Core Hosting Bundle* on the server. There, `web.config` really has a purpose.
- **Azure App Service** and Azure Functions run .NET without a Dockerfile. The version that is set there must match the `TargetFramework`.

## The same idea in other languages

Two images, one large for building and one small for running, are the same as JDK and JRE in [Java](/programming/deploying/04-java-basics/). A self-contained program is .NET's answer to [Go](/programming/go/) and Rust, where this is the normal case. The trouble with ICU has a relative in [Python](/programming/python/): slim images without time zones and languages.

## Oral questions

1. *Can this .NET application run on Linux?* Strong answer: look at `TargetFramework`, names of the versions, the parts that have no successor. ([Which .NET is it?](#which-net-is-it))
2. *Explain SDK, runtime and ASP.NET Core runtime.* Strong answer: build against run, two layers, and which image fits. ([Which image?](#which-image))
3. *How do you deliver .NET in containers?* Strong answer: framework-dependent, multi-stage, `restore` before the code, normal user, port 8080. ([Which image?](#which-image))
4. *What changes with a self-contained program?* Strong answer: size, no .NET on the server, updates are yours. ([Four ways to deliver](#four-ways-to-deliver))
5. *How do you plan .NET updates?* Strong answer: November, even versions, three years, base image for small updates, build again for large ones. ([Versions and support](#versions-and-support))

## Cheat sheet

| Task | Command |
| --- | --- |
| Which versions are installed? | `dotnet --info`, `dotnet --list-runtimes`, `dotnet --list-sdks` |
| Build for the server | `dotnet publish -c Release -o out` |
| With its own runtime | `-r linux-x64 --self-contained` |
| Start | `dotnet NAME.dll` |
| Obey the lock file | `dotnet restore --locked-mode` |
| Set a value | `Section__Key=value` |

| Error | First thought |
| --- | --- |
| `You must install or update .NET` | Wrong image or wrong version |
| `The application '...' does not exist` | Name of the `.dll`, capital letters |
| `Couldn't find a valid ICU package` | Slim Linux, invariant mode or `libicu` |
| `A compatible .NET SDK was not found` | `global.json` |

## Primary sources

- [.NET support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-core) and [.NET Framework support policy](https://dotnet.microsoft.com/platform/support/policy/dotnet-framework)
- [`dotnet publish`](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-publish)
- [.NET application publishing overview](https://learn.microsoft.com/en-us/dotnet/core/deploying/)
- [.NET container images](https://learn.microsoft.com/en-us/dotnet/core/docker/container-images)
- [Globalization invariant mode](https://github.com/dotnet/runtime/blob/main/docs/design/features/globalization-invariant-mode.md)

```next
The cash desk runs on Linux, and Lena has closed the page with the licence prices.
On Monday, the other program of the harbour café, the reservation desk, gets a second copy, because it is so busy. Since then, every second click throws the staff out: "Please log in again." One copy: everything fine. Two copies: chaos. What do the two not know about each other?
/programming/deploying/08-dotnet-production/ | ASP.NET Core in production
```
