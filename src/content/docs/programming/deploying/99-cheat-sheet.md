---
title: Cheat sheet
description: All languages of the course on one page. Files, build, start, memory, database changes, errors and commands for looking inside.
sidebar:
  label: Cheat sheet
  order: 99
---

The whole course on one page, for looking up. The reasons are in the lessons.

## Which language is it?

| File | Language | Lock file | Lesson |
| --- | --- | --- | --- |
| `pom.xml` | Java, Maven | None, exact versions in `pom.xml` | [Java basics](/programming/deploying/04-java-basics/) |
| `build.gradle`, `build.gradle.kts` | Java or Kotlin, Gradle | `gradle.lockfile`, if switched on | [Java basics](/programming/deploying/04-java-basics/) |
| `*.csproj`, `*.sln`, `*.slnx` | .NET | `packages.lock.json`, if switched on | [.NET basics](/programming/deploying/07-dotnet-basics/) |
| `package.json` | Node.js, React, Next.js | `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock` | [Node.js basics](/programming/deploying/09-nodejs-basics/) |
| `composer.json` | PHP | `composer.lock` | [PHP](/programming/deploying/13-php/) |
| `Gemfile` | Ruby | `Gemfile.lock` | [Ruby](/programming/deploying/14-ruby/) |
| `Makefile`, `CMakeLists.txt` | C, C++ | Usually none | [C and C++](/programming/deploying/15-c-and-cpp/) |
| `go.mod` | Go | `go.sum` | [Go course](/programming/go/) |
| `Cargo.toml` | Rust | `Cargo.lock` | [Rust course](/programming/rust/) |
| `pyproject.toml`, `requirements.txt` | Python | `uv.lock`, `poetry.lock` | [Python course](/programming/python/) |
| Something else | | | [Field guide](/programming/deploying/16-more-languages/#the-table) |

## Build and start

| Language | Build | Result | Start | Last image |
| --- | --- | --- | --- | --- |
| Java, Maven | `./mvnw -B package` | `target/*.jar` | `java -jar app.jar` | `eclipse-temurin:25-jre` |
| Java, Gradle | `./gradlew build` | `build/libs/*.jar` | `java -jar app.jar` | `eclipse-temurin:25-jre` |
| .NET | `dotnet publish -c Release -o /out` | A folder | `dotnet App.dll` | `mcr.microsoft.com/dotnet/aspnet:10.0` |
| Node.js | `npm ci`, perhaps `npm run build` | Source or `dist/`, with `node_modules` | `node server.js` | `node:24-slim` |
| React, Vue, Angular | `npm ci && npm run build` | A folder with files | A web server | `nginx`, or a bucket |
| Next.js | `npm run build` with `output: 'standalone'` | `.next/standalone`, plus `static` and `public` | `node server.js` | `node:24-slim` |
| PHP | `composer install --no-dev -o` | Source with `vendor/` | `php-fpm` behind nginx | `php:8.5-fpm` |
| Ruby on Rails | `bundle install`, `bin/rails assets:precompile` | Source with gems | `bin/rails server` or `puma` | `ruby:4.0-slim` |
| C, C++ | `cmake -B build && cmake --build build` | A program | The program | Same system as the build |

## Usual ports

| Port | Who |
| --- | --- |
| 8080 | Spring Boot, Tomcat, .NET in the images of Microsoft (since version 8; without the image it is 5000) |
| 3000 | Next.js, Rails, many Node.js programs |
| 9000 | PHP-FPM. It speaks FastCGI and not HTTP, so `curl` gets no answer |
| 8000 | Python (Django, Gunicorn, Uvicorn) |
| 4000 | Phoenix (Elixir) |
| 80 | nginx |

Only the usual ones. The variable `PORT` or the settings can change them. `ss -tlnp` shows the truth.

## Memory in a container

| Language | Setting |
| --- | --- |
| Java | `JAVA_TOOL_OPTIONS=-XX:MaxRAMPercentage=70` |
| .NET | 75% by itself, or `DOTNET_GCHeapHardLimitPercent=46` (hexadecimal, this is 70%) |
| Node.js | `NODE_OPTIONS=--max-old-space-size=MB` |
| PHP | `memory_limit` for each request, `pm.max_children` for the number |
| Ruby | Number of workers × memory of one |
| Go | `GOMEMLIMIT` at about 90% of the limit, for example `450MiB` for 500 MiB |

## Settings that every framework needs in production

| Framework | Must be set |
| --- | --- |
| Spring Boot | `SPRING_PROFILES_ACTIVE`, `SERVER_FORWARD_HEADERS_STRATEGY` behind a proxy |
| ASP.NET Core | `ASPNETCORE_ENVIRONMENT=Production`, `ConnectionStrings__Name`, a common place for the data protection keys |
| Node.js, Express | `NODE_ENV=production`, `trust proxy` behind a proxy |
| Next.js | `HOSTNAME=0.0.0.0`, `PORT`, one encryption key for all copies |
| Laravel | `APP_KEY`, `APP_DEBUG=false`, `APP_ENV=production` |
| Rails | `RAILS_ENV=production`, `RAILS_MASTER_KEY` or `SECRET_KEY_BASE` |
| Phoenix | `SECRET_KEY_BASE`, `PHX_SERVER=true` |

## Database changes

| Framework | Command |
| --- | --- |
| Flyway, Liquibase | At the start of the application, or `flyway migrate` |
| Entity Framework | Migration bundle, or `dotnet ef migrations script --idempotent` |
| Prisma | `npx prisma migrate deploy` |
| Laravel | `php artisan migrate --force` |
| Rails | `bin/rails db:migrate` |

Always once, before the update, and so that the old version can live with it: [expand and contract](/programming/deploying/18-kubernetes/#database-changes-with-two-versions).

## Exit codes

| Code | Meaning | First look |
| --- | --- | --- |
| 0 | Normal end. For a service, a fault too | Who asked it to stop? |
| 1 | Error of the program | The log |
| 126 | Found, but cannot be run | `chmod +x` |
| 127 | Command or library not found | `ldd`, `$PATH`, Windows line endings in a script |
| 134 | The program has ended itself (`abort`) | Node.js: heap limit. .NET: exception that nobody caught |
| 137 | SIGKILL | Memory limit, or stopped too slowly |
| 139 | Segmentation fault. **Also** Node.js and .NET as process 1, where you would expect 134 | Read the log first, then a core dump |
| 143 | SIGTERM | Somebody asked it to stop |

## Errors from A to Z

| Message | Language | Reason |
| --- | --- | --- |
| `Cannot find module` | Node.js | Packages not installed or not copied |
| `Can't locate X/Y.pm in @INC` | Perl | Module `X::Y` missing |
| `Class "X" not found` | PHP | Extension or autoloader missing |
| `ClassNotFoundException`, `NoClassDefFoundError` | Java | Library is not in the class path |
| `Could not find X in locally installed gems` | Ruby | `bundle install` not in this image |
| `could not find driver` | PHP | Extension `pdo_mysql` or `pdo_pgsql` missing |
| `EADDRINUSE` | Node.js and others | Port is already taken |
| `EMFILE`, `Too many open files` | All | Leak, or limit too low |
| `error while loading shared libraries` | C, C++ | `.so` file missing |
| `exec format error` | All | Built for another processor |
| `File not found.` | PHP-FPM | Different paths in nginx and PHP |
| `GLIBC_2.xx not found` | C and all with machine code | System older than the one of the build |
| `JavaScript heap out of memory` | Node.js | Heap limit |
| `no such file or directory`, but it is there | All | glibc and musl, or a wrong first line in a script |
| `NoSuchMethodError` | Java | Two versions of one library |
| `NU1301` | .NET | Package source cannot be reached |
| `OutOfMemoryError: Java heap space` | Java | Heap too small, or a leak |
| `UnsupportedClassVersionError` | Java | Runtime older than the build |
| `You must install or update .NET` | .NET | Wrong or missing runtime |

## Look inside of a running program

| Language | Command |
| --- | --- |
| Java | `jcmd 1 Thread.print`, `jcmd 1 GC.heap_info`, `jcmd 1 GC.heap_dump /tmp/h.hprof` |
| .NET | `dotnet-counters`, `dotnet-stack`, `dotnet-dump` |
| Node.js | `kill -USR1 1` opens the inspector on `127.0.0.1:9229`, `node --cpu-prof` |
| PHP-FPM | Status page (`pm.status_path`), slow log |
| Ruby | `rbspy dump --pid 1` |
| Python | `py-spy dump --pid 1` |
| C, C++ | `gdb -p 1`, `perf top` |
| Everything | `ss -tanp`, `ls -l /proc/1/fd`, `strace -f -T -p 1` |

No shell in the image? Put a box of tools beside it:

```bash norun
docker run --rm -it --pid container:NAME --network container:NAME \
  --cap-add SYS_PTRACE nicolaka/netshoot:v0.15
kubectl debug -it POD --image=nicolaka/netshoot:v0.15 --target=CONTAINER --profile=general
```

## Before it goes to production

1. Image from a build with several stages, normal user, versions fixed, no secrets.
2. Built once, deployed by digest.
3. All settings from outside. Logs to stdout.
4. Memory measured, limited, and known to the runtime.
5. SIGTERM arrives, open requests are finished.
6. Startup, readiness and liveness checks. Liveness never asks the database.
7. Nothing important on the disk or in the memory of one copy.
8. Database changes fit to the version before.
9. Alarm for errors and answer time, seen from outside.
10. The way back is written down **and tested**.
