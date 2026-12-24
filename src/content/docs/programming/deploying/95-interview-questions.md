---
title: Interview questions
description: "47 questions from interviews for DevOps, platform and system jobs about running applications in Java, .NET, JavaScript, PHP and other languages, each with a short answer, the details, and the next question."
sidebar:
  label: Interview questions
  order: 95
---

These 47 questions are typical when a company searches for somebody who builds, deploys and repairs the applications of other people. They repeat the whole course, so they are also a good last test.

**How to use this page:**

1. Read only the question. **Say your answer aloud**, in about 30 seconds.
2. Open the block and compare with the **short answer**. Other words are fine. The facts must be there.
3. **Go deeper** shows what makes a good answer a strong one, and links to the page that explains it.
4. **They may ask next** is the usual second question, with a short answer in brackets.

Take five to eight questions at a time, not all of them. After the last one, begin again with those that were difficult.

**Basic** is for a first job. **Intermediate** is for people who do this each day. **Advanced** is for people who are called when nobody else knows.

**Three rules for the interview:**

- **You are not a Java developer, and nobody expects it.** Say it calmly: "I do not write Java, but I know what it needs to run." Then show it.
- **Think aloud.** With a fault, the way counts more than the result. Say what you test, and what each answer would tell you.
- **"I do not know" is allowed.** Say how you would find out. For an unknown language, this is even the right answer.

## What every service needs

A picture to draw while you speak:
```cards
terminal | Machine code | Go, Rust, C. Last stage: nearly nothing
box | Bytecode | Java, .NET. Last stage: a runtime
file | Source code | Python, PHP, Ruby, Node.js. Last stage: interpreter and packages
```

<details>
<summary><strong>Basic</strong> · What do you look at first when you get an unknown repository?</summary>

**Short answer.** The names of the files in the top folder. The manifest, such as `pom.xml` or `package.json`, tells me the language and the packages. The lock file tells me the exact versions. Then I read the Dockerfile and the pipeline, because they show the build that really worked.

**Go deeper.** Five questions are enough: which versions, how is it built, what must be there at run time, how does it start and on which port, how does it get its settings. Say that you do not trust the README alone. [From code to a running service](/programming/deploying/01-from-code-to-service/).

**They may ask next.** "And if there is no lock file?" (Then two builds can give two results. I create one with the versions that run today, and put it into Git.)

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a compiled and an interpreted language, and why do you care?</summary>

**Short answer.** A compiled language such as Go, Rust or C becomes machine code. On the server, I need only the file, but for the right processor and C library. With bytecode, as in Java and .NET, I need a runtime. With an interpreter, as in Python, PHP or Ruby, I need the interpreter and all packages on the server.

**Go deeper.** From the family follow the last stage of the image, the kind of errors and the tools. Mention that the borders are soft: Node.js compiles at run time, .NET and Java can also make machine code. [Three families](/programming/deploying/01-from-code-to-service/#three-families-of-languages-and-the-browser).

**They may ask next.** "Where does TypeScript belong?" (It is translated into JavaScript during the build. At run time, it is Node.js.)

</details>

<details>
<summary><strong>Basic</strong> · What is a multi-stage build?</summary>

**Short answer.** A Dockerfile with several `FROM` lines. The first stages have the compiler and build the program. The last one takes only the result. So the image is small and has fewer holes.

**Go deeper.** Numbers help: a Go or C program can shrink from more than 1 GB to some MB. Also say that secrets and sources from the first stage do not reach the last image, but can still be in the build cache. [Container images](/programming/deploying/02-container-images/).

**They may ask next.** "Why do you copy the lock file before the source?" (The step that installs the packages stays in the cache as long as the lock file is the same.)

</details>

<details>
<summary><strong>Intermediate</strong> · Your build takes ten minutes, although you changed only one line. Why?</summary>

**Short answer.** Probably the order in the Dockerfile. If `COPY . .` comes before the installation of the packages, each change of the source makes the installation run again. I copy manifest and lock file first, install, and then copy the rest.

**Go deeper.** Second reason: the runner is new and empty, so there is no cache at all. Then the cache must come from the registry, with `mode=max`. Third: a missing `.dockerignore`, so that changes in `.git` or logs count too. [Fast builds](/programming/deploying/17-pipelines/#fast-builds-on-an-empty-runner).

**They may ask next.** "How do you find out which one it is?" (`docker build --progress plain` and look for the first line that is not `CACHED`.)

</details>

<details>
<summary><strong>Intermediate</strong> · A container says "no such file or directory", but the file is there. What is wrong?</summary>

**Short answer.** The file that is missing is not the program, but the loader that it needs. Typically, the program was built with glibc on Debian and runs on Alpine, which has musl. Or a script has a first line with an interpreter that is not in the image, or Windows line endings.

**Go deeper.** Show the proof: `file PROGRAM` prints the interpreter, `ldd PROGRAM` the missing libraries. Repair: build and run on the same base, or link statically. [glibc and musl](/programming/deploying/02-container-images/#glibc-and-musl-the-missing-file-that-is-there).

**They may ask next.** "And `exec format error`?" (Another processor, for example built on an ARM laptop for an x86 server.)

</details>

<details>
<summary><strong>Intermediate</strong> · What do the exit codes 0, 1, 137 and 143 tell you?</summary>

**Short answer.** 0 is a normal end. 1 is an error that the program itself has reported, so I read the log. 137 is 128 plus 9, SIGKILL: mostly the memory limit, or the time for stopping was over. 143 is 128 plus 15, SIGTERM: somebody asked it to stop.

**Go deeper.** With 137, look at `OOMKilled` to separate the two reasons. A service with exit code 0 in a restart loop is also a fault: a service must not end. [Exit codes](/programming/deploying/03-running-well/#exit-codes-the-last-word-of-a-program).

**They may ask next.** "And 139?" (Segmentation fault, 128 plus 11. A crash in machine code.)

</details>

<details>
<summary><strong>Intermediate</strong> · <code>docker stop</code> needs ten seconds each time. Why, and is this bad?</summary>

**Short answer.** The program does not react to SIGTERM, and after ten seconds it is killed. Often a shell is process 1 and does not pass on the signal, or the program itself is process 1 and has no handler for it. It is bad, because open requests are lost at each update.

**Go deeper.** Repair: the exec form `CMD ["node","server.js"]`, or `exec` in the script, and a handler in the program. Process 1 has no default reaction to signals. [A clean stop](/programming/deploying/03-running-well/#a-clean-stop).

**They may ask next.** "Does `--init` help?" (It passes signals on, but the program must still finish its work itself.)

</details>

<details>
<summary><strong>Intermediate</strong> · A container is killed with 137, but the heap is limited to less than the container. How can this be?</summary>

**Short answer.** The heap is only one part. There are also the stacks of the threads, the compiled code, buffers outside of the heap and libraries. The limit of the container counts everything.

**Go deeper.** So give the heap about 70 to 75 percent, not 100. For Java, native memory tracking shows the parts. For Node.js, compare `rss` with `heapUsed`. [How each runtime sets the size of its heap](/programming/deploying/03-running-well/#how-each-runtime-sets-the-size-of-its-heap).

**They may ask next.** "How do you find a leak outside of the heap?" (Watch `rss` grow while the heap stays the same, then look at buffers, native libraries, or the allocator.)

</details>

<details>
<summary><strong>Advanced</strong> · Explain what happens if you set a CPU limit that is too small.</summary>

**Short answer.** The process is not killed, but paused. In each period of 100 milliseconds, it may use only its share, and then it waits. Answers become slow, and the CPU graph does not look full.

**Go deeper.** Runtimes with many threads suffer most: with a limit of 2 CPUs, the share is 200 ms of work in each 100 ms. Eight threads together use it up after 25 ms, and then all of them stand still for 75 ms. The proof is `nr_throttled` in `cpu.stat` of the cgroup. The start of Java programs becomes very slow, and probes kill them. [CPU](/programming/deploying/03-running-well/#cpu-requests-are-paused-not-refused).

**They may ask next.** "Do you set CPU limits?" (Requests always, limits only with a reason. For memory both.)

</details>

## Java and .NET

The picture for every question about memory:
```boxes
title A Java program in a container with 1 GiB
row full heap
seg heap | too small: OutOfMemoryError, the program says it | orange
seg other | threads, code, buffers | blue
row full container
seg heap | allowed to be large | green
seg other | no room left: 137, nobody says anything | red
```

<details>
<summary><strong>Basic</strong> · What is the difference between JDK, JRE and JVM?</summary>

**Short answer.** The JVM runs the bytecode. The JRE is the JVM with the standard library, so everything for running. The JDK also has the compiler and tools. I build with a JDK image and run with a JRE image.

**Go deeper.** Mention that the JDK also has the tools for diagnosis, such as `jcmd`. In a JRE image, they are missing, so plan how to look inside in an emergency. [Java basics](/programming/deploying/04-java-basics/).

**They may ask next.** "Which versions are LTS?" (8, 11, 17, 21 and 25.)

</details>

<details>
<summary><strong>Basic</strong> · What does <code>UnsupportedClassVersionError</code> mean?</summary>

**Short answer.** The program was compiled for a newer Java than the one that is running it. The number in the message shows it: class file version 65 is Java 21, 69 is Java 25. I take a newer runtime, or compile with `--release` for the old one.

**Go deeper.** The number minus 44 is the Java version. The other direction, old program on new Java, usually works. [Java basics](/programming/deploying/04-java-basics/).

**They may ask next.** "What do you check in the container?" (`java -version` in the last stage. Often only the build stage was updated.)

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between a <code>.war</code> and an executable <code>.jar</code>?</summary>

**Short answer.** A `.war` needs an application server such as Tomcat, which can hold several applications. An executable `.jar` brings its server inside, so `java -jar` is enough. In containers, the `.jar` is usual: one program, one container.

**Go deeper.** For a `.war` in a container: one per image, in `webapps/ROOT.war`. Trap: Tomcat 10 and newer uses `jakarta.*` instead of `javax.*`, so old applications need a conversion, or Tomcat 9, whose support ends on March 31, 2027. [Java applications](/programming/deploying/05-java-applications/).

**They may ask next.** "Why do we split a Spring Boot jar into layers?" (Libraries seldom change. So only the small layer with own code is sent again.)

</details>

<details>
<summary><strong>Intermediate</strong> · How do you set the memory of a Java service in a container?</summary>

**Short answer.** With `-XX:MaxRAMPercentage`, about 70 to 75, so the heap follows the limit of the container. Without it, the heap is only a quarter of the limit. The rest is for threads, metaspace and buffers.

**Go deeper.** Give it through `JAVA_TOOL_OPTIONS`, then the start command stays the same. Add `-XX:+ExitOnOutOfMemoryError` and a path for the heap dump, on a volume. [Java troubleshooting](/programming/deploying/06-java-troubleshooting/).

**They may ask next.** "The service is at 95 percent memory. Is this a leak?" (Not necessarily. The JVM keeps what it has. I look at the heap after a full garbage collection.)

</details>

<details>
<summary><strong>Advanced</strong> · A Java service has stopped answering, but the process runs. What do you do?</summary>

**Short answer.** First the CPU: high or low. Then three thread dumps with some seconds between them, with `jcmd 1 Thread.print`. If all worker threads stand in the same place, for example waiting for a database connection, I have the reason. Only then I restart.

**Go deeper.** With high CPU, look at the garbage collection too: a heap that is nearly full collects all the time. A deadlock is written at the end of the dump. [Java troubleshooting](/programming/deploying/06-java-troubleshooting/).

**They may ask next.** "All threads wait for the connection pool. What now?" (Who holds the connections? Long queries, missing time limits, or connections that are not given back.)

</details>

<details>
<summary><strong>Advanced</strong> · When would you use GraalVM native images, and what do they cost?</summary>

**Short answer.** When the start time or the memory is important: functions in the cloud, command-line tools, many small services. They start in milliseconds and need a fraction of the memory. The price: long builds that need much memory, no adaptation at run time (the JVM makes busy code faster while it runs), and trouble with reflection (the program looks for classes by their name while it runs).

**Go deeper.** Mention the alternatives: class data sharing and the AOT cache of new Java versions make the normal JVM start faster without these costs. [Java applications](/programming/deploying/05-java-applications/).

**They may ask next.** "What else changes for you?" (It is a machine code program now: right processor, right C library, and `jcmd` mostly does not help.)

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between .NET Framework and .NET?</summary>

**Short answer.** .NET Framework, up to 4.8.1, is the old one, only for Windows, and part of the system. .NET, formerly .NET Core, runs on Linux too, comes each November, and several versions can be installed side by side. New projects use .NET.

**Go deeper.** Look at `TargetFramework`: `net48` means Windows, IIS or Windows containers, `net10.0` runs in Linux containers. [.NET basics](/programming/deploying/07-dotnet-basics/).

**They may ask next.** "Can you put a `net48` application into a Linux container?" (No. Windows container, or first move the application to modern .NET.)

</details>

<details>
<summary><strong>Intermediate</strong> · An ASP.NET Core application works on the laptop. In the container, users are logged out after each update. Why?</summary>

**Short answer.** The keys for the cookies, the data protection keys, are in the file system of the container. A new container makes new keys and cannot read the old cookies. The keys must be in a common place, such as a volume, Redis or a key vault.

**Go deeper.** With several copies, it is worse: the login fails at every second click. There is a warning in the log at the start. The same thing exists in Next.js, Rails and Laravel with their secret keys. [ASP.NET Core in production](/programming/deploying/08-dotnet-production/).

**They may ask next.** "How do you override a setting from `appsettings.json`?" (With a variable, two underscores for each level: `ConnectionStrings__Default`.)

</details>

<details>
<summary><strong>Intermediate</strong> · Behind the proxy, an application creates links with <code>http://</code> instead of <code>https://</code>. What is missing?</summary>

**Short answer.** TLS ends at the proxy, and the application only sees HTTP. The proxy must send `X-Forwarded-Proto`, and the application must be told to believe it, but only from this proxy.

**Go deeper.** In ASP.NET Core it is the forwarded headers middleware, in Spring `server.forward-headers-strategy`, in Express `trust proxy`, in Laravel `TrustProxies`, in Django `SECURE_PROXY_SSL_HEADER`. Another symptom is an endless redirect. [ASP.NET Core in production](/programming/deploying/08-dotnet-production/).

**They may ask next.** "Why not trust everybody?" (Then each guest can write a false address or protocol into the header.)

</details>

## JavaScript and the web

<details>
<summary><strong>Basic</strong> · What is the difference between <code>npm install</code> and <code>npm ci</code>?</summary>

**Short answer.** `npm install` may change the lock file and takes what fits. `npm ci` deletes `node_modules`, installs exactly the lock file, and stops if it does not fit to `package.json`. In pipelines and images, always `npm ci`.

**Go deeper.** With pnpm, it is `--frozen-lockfile`, with modern Yarn `--immutable`. [Node.js basics](/programming/deploying/09-nodejs-basics/).

**They may ask next.** "What are install scripts, and why are they dangerous?" (Packages can run commands during the installation. New versions of npm block them until you allow them.)

</details>

<details>
<summary><strong>Intermediate</strong> · Why does one slow function in Node.js stop all users?</summary>

**Short answer.** Node.js runs your JavaScript in one thread, the event loop. While it calculates, it cannot take any other request. Waiting for a database is no problem, since this happens outside.

**Go deeper.** Proof: the delay of the event loop, or a CPU profile. Repair: a worker thread, an own service, or the asynchronous version of a function. More CPU for the container does not help. [Node.js in production](/programming/deploying/10-nodejs-production/).

**They may ask next.** "What do you do with four CPUs?" (Four processes or four pods.)

</details>

<details>
<summary><strong>Basic</strong> · How do you deploy a React application?</summary>

**Short answer.** The build makes a folder with HTML, JavaScript and CSS. There is no Node.js in production. I put the folder on a web server, a bucket or a CDN. All unknown addresses must return `index.html`, because the browser does the routing.

**Go deeper.** Then the caching: files with a hash in the name for one year, `index.html` with `no-cache`. [React and other frontends](/programming/deploying/11-react/).

**They may ask next.** "A user has a white page after the update. Why?" (An old `index.html` asks for files that do not exist any more. Keep old files for some days.)

</details>

<details>
<summary><strong>Intermediate</strong> · Where do the settings of a React application come from?</summary>

**Short answer.** They are written into the JavaScript during the build. So one build fits only one stage. If I want one image for all, I load a small file such as `config.js` at the start, which is written when the container starts.

**Go deeper.** And everything in it is public. A secret in a variable with `VITE_` or `NEXT_PUBLIC_` can be read by each visitor. [React](/programming/deploying/11-react/).

**They may ask next.** "How do you check if a key is in the build?" (`grep` in the folder `dist`.)

</details>

<details>
<summary><strong>Intermediate</strong> · What is different when you deploy Next.js?</summary>

**Short answer.** It is a server and a frontend in one. Pages can be made during the build, at each request, or be renewed from time to time. I use the standalone output: a small folder with a `server.js`, plus the folders `public` and `.next/static`, which must be copied extra.

**Go deeper.** With several copies, think of the common cache, the same build number and the same key for server actions. [Next.js](/programming/deploying/12-nextjs/).

**They may ask next.** "The page has no style after the deployment. What did you forget?" (To copy `.next/static`.)

</details>

<details>
<summary><strong>Advanced</strong> · The memory of a Node.js service grows until it is killed. How do you find the reason?</summary>

**Short answer.** First see which part grows: `heapUsed` is in JavaScript, only `rss` is outside, for example buffers. For the heap, I take two snapshots with some time between them and compare which objects have become more, and who holds them.

**Go deeper.** The snapshot itself needs a lot of memory and stops the process. So on one copy, without guests. Usual suspects: a cache without a limit, event listeners, a growing global list. [Node.js in production](/programming/deploying/10-nodejs-production/).

**They may ask next.** "What do you do until it is repaired?" (A limit, an alarm, more copies, a planned restart. And I write down that this is no solution.)

</details>

## PHP, Ruby, C and others

<details>
<summary><strong>Basic</strong> · How does PHP run behind nginx?</summary>

**Short answer.** nginx takes the request. Files such as pictures it sends itself. For PHP, it asks PHP-FPM over FastCGI, normally on port 9000. PHP-FPM has a number of worker processes, and each one does one request at a time.

**Go deeper.** 502 means nginx does not reach PHP-FPM. `File not found` means the path in `SCRIPT_FILENAME` is different in both containers. [PHP](/programming/deploying/13-php/).

**They may ask next.** "How many workers do you set?" (Memory for PHP divided by the memory of one worker, with a reserve.)

</details>

<details>
<summary><strong>Intermediate</strong> · You have changed a PHP file on the server, and nothing happens. Why?</summary>

**Short answer.** OPcache keeps the translated program in memory. In production, it often does not check if the file has changed (`validate_timestamps=0`). So PHP-FPM must be reloaded. In containers, a new version is a new image anyway.

**Go deeper.** Say why it is set like this: speed, and all files change at the same moment. [PHP](/programming/deploying/13-php/).

**They may ask next.** "How do you update a server without containers?" (New folder, switch a symbolic link, reload. The way of tools such as Deployer.)

</details>

<details>
<summary><strong>Intermediate</strong> · What is the <code>RAILS_MASTER_KEY</code>?</summary>

**Short answer.** Rails keeps secrets encrypted in `credentials.yml.enc`, in Git. The key opens this file. It is not in Git, and comes to the server as a variable from the secret store.

**Go deeper.** A wrong key is not always noticed at the start, but only at the first access. If the key is lost, the secrets are lost, and each one must be made new. [Ruby](/programming/deploying/14-ruby/).

**They may ask next.** "Does the build of the assets need it?" (No, there is `SECRET_KEY_BASE_DUMMY=1`.)

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>error while loading shared libraries</code> mean, and how do you find the library?</summary>

**Short answer.** The program starts, but the loader does not find a `.so` file. `ldd PROGRAM` lists all, with "not found" at the missing one. I install the package, or I tell the loader the folder with `ldconfig`.

**Go deeper.** The current folder is not searched. `LD_LIBRARY_PATH` is good for a test, not for production. Different from it: `GLIBC_2.38 not found` means the system is older than the one of the build. [C and C++](/programming/deploying/15-c-and-cpp/).

**They may ask next.** "Where should you build then?" (On the oldest system that must be supported, or in the same image as the last stage.)

</details>

<details>
<summary><strong>Advanced</strong> · A C++ service crashes once a day with 139. How do you proceed?</summary>

**Short answer.** I need a core dump and the debug symbols of exactly this build. I allow core files, see where the kernel writes them, and open the dump with `gdb`. `bt` shows the line. If it is in memory that was already destroyed, a build with AddressSanitizer in the test helps more.

**Go deeper.** Keep the symbols of each release, with the build ID, a number in the program and in the file with the names that shows that both belong together. Without them, the dump only shows numbers. [C and C++](/programming/deploying/15-c-and-cpp/).

**They may ask next.** "Where do core files go in Kubernetes?" (`core_pattern` belongs to the server, not to the container. So it must be set there.)

</details>

<details>
<summary><strong>Advanced</strong> · You must take over a program in a language that nobody here knows. What is your plan?</summary>

**Short answer.** Same version first, then changes. I find the family from the files, take the build from the old pipeline, put it into an image with the old versions, and compare it with the running one. Then I write down the five answers, and add a health check, limits and an alarm. Updates come after this.

**Go deeper.** Also talk about people: who may help, how long will it be needed, is replacing it cheaper. [Field guide](/programming/deploying/16-more-languages/).

**They may ask next.** "And if there is no source at all?" (Copy the program with everything that it opens, `strace` shows it. Then isolate it well.)

</details>

## Pipelines

<details>
<summary><strong>Basic</strong> · What is the difference between continuous integration, delivery and deployment?</summary>

**Short answer.** Integration: each commit is built and tested. Delivery: after it, a version is always ready, and a person decides when it goes out. Deployment: it goes out by itself when all tests are good.

**Go deeper.** Say which one you had, and why. Not every product needs the last step. [Pipelines](/programming/deploying/17-pipelines/).

**They may ask next.** "What must be there before you dare the last one?" (Good tests, health checks, a fast way back, alarms.)

</details>

<details>
<summary><strong>Intermediate</strong> · Why should you build only once?</summary>

**Short answer.** Because two builds of one commit can be different: base images, packages and tools change. So I build one image, test it, and bring exactly this image to production, by its digest. What differs between the stages comes from outside.

**Go deeper.** The exception are browser programs with settings inside. [Build once](/programming/deploying/17-pipelines/#build-once-carry-it-everywhere).

**They may ask next.** "How do you go back?" (Deploy the old digest. No build.)

</details>

<details>
<summary><strong>Intermediate</strong> · How do you give a pipeline access to the cloud without a stored password?</summary>

**Short answer.** With OIDC. The pipeline gets a signed identity from GitHub or GitLab, which says repository, branch and environment. The cloud trusts this signer and gives a login for some minutes, only for the role that I have set.

**Go deeper.** The trust must be narrow: only this repository **and** this branch or environment. Otherwise each repository of the organisation can use the role. [A pipeline that cannot be misused](/programming/deploying/17-pipelines/#a-pipeline-that-cannot-be-misused).

**They may ask next.** "What else do you do against stolen actions?" (Pin the full commit hash, few rights, no secrets for pull requests from forks.)

</details>

<details>
<summary><strong>Intermediate</strong> · The scanner finds 180 holes in your image. What do you do?</summary>

**Short answer.** I sort: serious, repairable, and really used. First I take a newer or smaller base image, this removes most of them. Then I update the direct packages. For the rest, I write exceptions with a reason and a date. The pipeline stops only for serious ones with a repair.

**Go deeper.** And I scan running images each night, because new holes become known without any change on our side. [Scans](/programming/deploying/17-pipelines/#scans-and-what-to-do-with-them).

**They may ask next.** "What is an SBOM good for?" (On the day of a new hole, I know in minutes which images contain the package.)

</details>

<details>
<summary><strong>Advanced</strong> · The pipeline is green, but production has the old version. Name possible reasons.</summary>

**Short answer.** The tag `latest` was not pulled again. The deployment step only gave an order, and nobody checked the result. The new version did not become healthy, and the old one is still running. An error was hidden, for example by a pipe without `pipefail`. Or the change is there, but a cache shows the old page.

**Go deeper.** First I ask the program itself: an address that shows the commit. Then I compare the digest. [Pipelines](/programming/deploying/17-pipelines/).

**They may ask next.** "How do you prevent it?" (Deploy by digest, wait for the health check, a smoke test that compares the commit.)

</details>

## Kubernetes for applications

The picture for an update:
```scene
title One pod goes
k crown 0,1 "Kubernetes"
s switch 60,0 "Service"
p server 60,2 "Old pod"
g person 100,1 "Guests"
step Two messages go out at the same time. | k>s "send nobody" blue ; k>p "stop" orange | hi k
step `preStop` keeps the door open until the first message has arrived everywhere. | s>g "other pods" green | hi p
step Then SIGTERM, the open requests are finished, and the pod ends. | p>g "last answers" green | hi p
```

<details>
<summary><strong>Basic</strong> · What do readiness and liveness probes do?</summary>

**Short answer.** Readiness decides if a pod gets requests. If it fails, the pod keeps running, but gets no guests. Liveness decides if a container is still alive. If it fails, it is restarted. For slow starts there is also the startup probe.

**Go deeper.** The most important rule: liveness never asks the database. [Probes](/programming/deploying/18-kubernetes/#probes-that-do-not-harm).

**They may ask next.** "What happens without a readiness probe?" (The pod gets requests as soon as the process runs, also if the program is still loading.)

</details>

<details>
<summary><strong>Intermediate</strong> · How do you update a service without losing requests?</summary>

**Short answer.** A real readiness probe, `maxUnavailable: 0`, and a clean stop: a short `preStop` pause, since the network learns of the end a little later than the pod. Then the program finishes its open requests after SIGTERM, within the grace period. And the database must fit to both versions.

**Go deeper.** Tell the reason for the pause exactly: SIGTERM and the removal from the Service start at the same time. [When a pod goes](/programming/deploying/18-kubernetes/#when-a-pod-goes).

**They may ask next.** "Is it then really zero?" (Nearly. The caller must still be able to repeat, so requests should be idempotent.)

</details>

<details>
<summary><strong>Intermediate</strong> · A pod is in <code>CrashLoopBackOff</code>. How do you proceed?</summary>

**Short answer.** `kubectl describe pod` for the exit code, the reason and the events. Then `kubectl logs --previous` for the last words of the container that died. The exit code tells the direction: 1 is the program, 137 memory, 143 or 0 with failed probes means that Kubernetes asked it to go.

**Go deeper.** "BackOff" is only the pause between the tries, not the fault. [Reading the state](/programming/deploying/18-kubernetes/#reading-the-state-of-a-pod).

**They may ask next.** "The log is empty. What now?" (Start the image with another command, or make a copy of the pod with `kubectl debug --copy-to`, and start the program by hand.)

</details>

<details>
<summary><strong>Intermediate</strong> · What are requests and limits, and how do you find good values?</summary>

**Short answer.** The request is reserved and decides where the pod can go. The limit is the maximum. I measure under real load for some days, set the memory request near the usual use, the limit with a reserve above the peak, and tell the runtime about the limit.

**Go deeper.** For CPU: request about the average under load. A limit slows down without a message. [Memory and CPU](/programming/deploying/18-kubernetes/#memory-and-cpu).

**They may ask next.** "What happens on a full server?" (Kubernetes throws pods out, first those that use more than their request.)

</details>

<details>
<summary><strong>Advanced</strong> · How do you rename a column while the service keeps running?</summary>

**Short answer.** In steps that both the old and the new version can live with: add the new column, deploy a version that writes both, copy the old values, deploy a version that only uses the new one, and later remove the old column. This is called expand and contract.

**Go deeper.** Add the details: short locks with `lock_timeout`, copy in small pieces, the migration as its own job. After "contract", going back is not possible. [Database changes](/programming/deploying/18-kubernetes/#database-changes-with-two-versions).

**They may ask next.** "Why not in the start command?" (Several pods start together, and a probe could kill one in the middle.)

</details>

<details>
<summary><strong>Advanced</strong> · After more pods were added, the whole system became slower. How can this be?</summary>

**Short answer.** More pods can press harder on something that does not grow with them, mostly the database: more connections, more locks. Pool size times pods can be over its limit. Or the pods have cold caches, or share one slow disk.

**Go deeper.** Find the narrow place first, then add copies there. A connection pooler such as PgBouncer can help. [Kubernetes for applications](/programming/deploying/18-kubernetes/).

**They may ask next.** "How do you see it?" (Waiting time for a connection in the pool, number of active sessions, and response time against the number of pods.)

</details>

## Troubleshooting

Four classes, and the first look for each:
```cards
gear | It calculates | CPU high. Profiler of the language
clock | It waits | CPU low. ss, /proc, strace: for whom?
bad | It is gone | Exit code, last lines of the log
question | It works | Then the fault is on the way: port, address, proxy, DNS
```

<details>
<summary><strong>Basic</strong> · A user says "the page is slow". What do you ask first?</summary>

**Short answer.** Since when, for whom, and which page. Then I try to see it myself, with one command that I can repeat at the end. And I ask what was changed at that time.

**Go deeper.** Divide the time: DNS, connection, TLS, first byte, rest. `curl -w` shows it. [Repair an unknown service](/programming/deploying/19-unknown-service/).

**They may ask next.** "It is slow only for one user of ten." (Probably one of several copies. I ask each one directly.)

</details>

<details>
<summary><strong>Intermediate</strong> · The CPU is at 2 percent, but each answer needs four seconds. What do you think?</summary>

**Short answer.** The program waits. I search for whom: open connections with `ss`, a thread dump of the language, or `strace -T`. Constant numbers point to a time limit, for example of DNS.

**Go deeper.** Typical: a dead name server, a full connection pool, a lock in the database, another service without a time limit. [For whom does it wait?](/programming/deploying/19-unknown-service/#for-whom-does-it-wait).

**They may ask next.** "And if the CPU is at 100 percent?" (Then it calculates. A profiler or several thread dumps show where.)

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between "connection refused" and "connection timed out"?</summary>

**Short answer.** Refused comes at once: the machine answers, but nobody listens on this port. Timed out: no answer at all, so a firewall, a wrong address, or a dead machine.

**Go deeper.** In containers, refused is often a program that listens on `127.0.0.1`, or `localhost` in the settings, which is the container itself. [Repair an unknown service](/programming/deploying/19-unknown-service/).

**They may ask next.** "What is `No route to host`?" (The network says that it cannot reach this address, for example because nobody in the local network has it.)

</details>

<details>
<summary><strong>Intermediate</strong> · "Too many open files". What does it mean, and what do you do?</summary>

**Short answer.** A process may only have a certain number of files and connections open. I count them in `/proc/PID/fd` and look at what they are. If they are all the same, the program does not close something, and this is a leak. If they are real guests, I raise the limit.

**Go deeper.** As first help, a higher limit or a restart. The repair is in the program. [Repair an unknown service](/programming/deploying/19-unknown-service/).

**They may ask next.** "Where do you set the limit?" (`LimitNOFILE` in systemd, `--ulimit nofile` in Docker, `ulimit -n` in a shell.)

</details>

<details>
<summary><strong>Advanced</strong> · There is no shell in the container, and the program has no log. How do you look inside?</summary>

**Short answer.** With a second container that shares processes and network, or `kubectl debug`. Then `/proc/1` shows files, settings and limits, `ss` the connections, and `strace` what it asks the kernel. `docker cp` works from outside.

**Go deeper.** Speak about the risk: strace slows down and shows data, so short, filtered, and on one copy. [Containers without a shell](/programming/deploying/19-unknown-service/#containers-without-a-shell).

**They may ask next.** "And after it has ended?" (Copy the program out and start it under observation, with the same files and settings.)

</details>

<details>
<summary><strong>Advanced</strong> · Tell me about a fault that you have found.</summary>

**Short answer.** I use the order: what the users saw, how I made it visible, my guesses and tests, the real reason, the repair, and what we changed so that it does not come again. Two minutes, with one number before and after.

**Go deeper.** Prepare two real stories. If you have none from work, take one from a lab and **say that it is from a lab**. The way is what counts. Never blame a colleague in it. [The eight steps](/programming/deploying/19-unknown-service/#the-eight-steps).

**They may ask next.** "What would you do differently today?" (Have an honest answer ready. It is the real question.)

</details>

```next
You have answered them all aloud, also those that you did not like.
But many companies do not only ask. They give you a laptop, a broken service and thirty minutes.
/programming/deploying/96-interview-tasks/ | Interview tasks
```
