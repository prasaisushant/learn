---
title: Java basics for operations
description: JVM, JDK and JRE, jar files and the class path, Java versions, and how Maven and Gradle build a project.
sidebar:
  order: 4
---

*Tested with Java 25 (Eclipse Temurin), Maven 3.9 and Gradle 9.9 in Docker.*

```story
The stock system of the airport café: 200 files, a folder `src/main/java`, and a file `pom.xml` with 400 lines.
You build it. It works. You copy the finished file to the server and start it. "Listening on 8080." Wonderful. You write to Mira: "It runs."
Then the first person opens the page, and gets an error. The program **started** without a problem, and yet something is missing.
```

```guess
? A Java program needs a library, and the library is not there. When do you notice it?
- When you build the program
- When the program starts
+ When the program uses the library for the first time, perhaps hours later
! Java loads each part only when it is needed. A program can start, say "listening", and fail at the first request. So "it started" proves less in Java than in other languages.
```

## The basics first

Java programs do not talk to the computer directly. Between them stands a program that
plays the computer: the **JVM**, the Java virtual machine.

Think of a musician who cannot read your handwriting, only printed notes. Somebody
prints your song once. From then on, every musician in the world can play it, on any
instrument. In Java, the printed notes are called **bytecode**, and the musician is the
JVM.

```scene
title From the source code to the CPU
s file 0,0.5 "Orders.java" "source code"
c gear 33,0.5 "javac" "compiler"
b parcel 66,0.5 "orders.jar" "bytecode"
j run 100,0.5 "JVM" "the program java"
u chip 100,2 "CPU"
step A developer writes text into `.java` files. | | hi s
step The compiler `javac` translates them into bytecode, the `.class` files. Many of them are packed into one `.jar`. | s>c>b "build" blue | hi b
step The same `.jar` runs on Linux, Windows and Mac, on Intel and ARM. | | hi b
step The JVM reads the bytecode and carries it out. First slowly, step by step. | b>j "java -jar" green | hi j
step The **JIT compiler** (*just in time*) counts which parts are used often, and translates these into fast machine code. This takes some minutes, and is called **warm-up**. | j>u "faster and faster" orange | hi u
```

So for a Java program, two things travel to the server: the `.jar` files, and a JVM that is
new enough for them.

```cards
box | JDK | *Java Development Kit.* The JVM, the compiler and all tools for looking inside. For building and for repair
run | JRE | *Java Runtime Environment.* The JVM and the standard library. For running
file | JAR | *Java archive.* A zip file with bytecode
```

:::tip[First visit?]
Read about [the class path](#the-class-path-where-java-looks) and do steps 1 to 5 of the [lab](#demo-lab). In step 3 you meet the puzzle from the story.
:::

## Why this matters

A bank moves a service to a new server. The build is green, the service starts, the
health check says "ok". At 6 p.m. the evening report runs for the first time, and stops
with `NoClassDefFoundError`. One library was in another folder.

People who know Java only as "that thing with the long errors" start to search in the code.
People who know the class path find it in a minute, because the error says exactly
what is missing. This page teaches you to read it.

## Objectives

After this page you can:

- explain JVM, JRE, JDK, bytecode and jar in your own words
- choose a Java version and a distribution, and know until when they are supported
- build a project with Maven and with Gradle, and find the result
- start a program with and without a fat jar, and explain the class path
- read a stack trace from the right end
- repair the four typical start errors of Java

## Prerequisites

- [From code to a running service](/programming/deploying/01-from-code-to-service/)
- [Container images](/programming/deploying/02-container-images/)

## Mental model

```mermaid
flowchart LR
  subgraph Build["Build: JDK + Maven or Gradle"]
    S["src/main/java"] --> J["javac"]
    D["libraries from<br/>Maven Central"] --> J
    J --> A["orders.jar"]
  end
  subgraph Run["Run: JRE"]
    A --> C["class path:<br/>orders.jar + lib/*.jar"]
    D2["the same libraries"] --> C
    C --> V(("JVM"))
  end
```

The libraries appear **twice**: once for the build, and once at run time. If the second
half is forgotten, the build is green and the program is broken.

## In depth

### The words around Java

The names are confusing, because one language has many families:

| Name | What it is |
| --- | --- |
| **Java** | The language, and the standard library |
| **JVM** | The program that runs bytecode. It does not know which language it came from |
| **Kotlin, Scala, Groovy, Clojure** | Other languages that produce the same bytecode. For you, they are run in the same way |
| **OpenJDK** | The free project in which Java is developed |
| **Temurin, Corretto, Zulu, Red Hat, Oracle JDK** | **Distributions**: the same source code, built and maintained by different organisations, as with Linux |
| **Java SE** | The normal Java |
| **Jakarta EE** (earlier Java EE) | Standards for large applications, used by servers such as Tomcat and WildFly |
| **HotSpot** | The usual JVM inside of OpenJDK. A well-known other one is OpenJ9 |
| **GraalVM** | A JDK that can also make machine code in advance |

**JavaScript** has nothing to do with Java, except the first four letters.

**Which distribution?** The source code is the same, all pass the same tests, and your jars run on each of them. So decide by other things: how long are there updates, how fast do security repairs come, is there a base image for your processor, do you need paid support, and does your cloud already use one (Corretto comes from Amazon, for example)?

**Take care with Oracle JDK.** It has its own licence. Depending on version and date, a company must pay for its use or for updates. If you find it on old servers: make a list, take Temurin or another free one **of the same major version**, test, and exchange it step by step.

### Which version?

A new Java comes every six months, in March and September. Every two years, one of them
gets **long-term support** (LTS). Companies use nearly only these. The others get updates for only six months, until the next version appears. With them, you would have to make a big update twice a year.

| Version | From | Temurin gives updates until at least |
| --- | --- | --- |
| 8 | 2014 | December 2032 |
| 11 | 2018 | January 2032 |
| 17 | 2021 | January 2029 |
| 21 | 2023 | September 2031 |
| 25 | 2025 | September 2033 |

(As of December 2026. The next LTS version is planned to be 29, in 2027.)

Did you notice that 8 and 11 live **longer** than 17? This is no typing mistake. So many companies still have programs for the two old ones that the work on updates goes on for them. The dates say "at least", and they are often moved to a later day.

Three rules:

1. **New Java runs old jars.** A jar for 17 normally runs on 25. The other direction never works.
2. A jar carries the version number of its build: 52 is Java 8, 55 is 11, 61 is 17, 65 is 21, 69 is 25. That is the Java version plus 44.
3. A jump over many versions can still break an old program, because internal parts were locked or removed. The largest steps are 8 to 11 and 11 to 17. Typical signs are `InaccessibleObjectException` and `NoClassDefFoundError: javax/xml/bind`. Newer versions of the libraries are the usual repair.

**`javax.xml.bind` is gone.** Until Java 10, some large libraries (JAXB, JAX-WS) were part of Java. Since 11, the developers must add them like any other library: `jakarta.xml.bind-api` and `jaxb-runtime`, both in version **2.3**. From 3.0 on, the names inside begin with `jakarta`, and old code does not find them.

**Before you raise the version**, look at these four places:

| What changes | How you see it | What to do |
| --- | --- | --- |
| Old options are gone | `Unrecognized VM option 'UseConcMarkSweepGC'`, and Java does not start at all | Test your real options with the new image first: `java YOUR_OPTIONS -version` |
| Internal parts are locked | `InaccessibleObjectException: ... module java.base does not "opens java.lang"` | A newer library. As first aid, open the door with the names from the message: `--add-opens java.base/java.lang=ALL-UNNAMED` |
| Since Java 18, text files are read as UTF-8 | `�` instead of `é` in old files from Windows | On the old Windows server, `-Dfile.encoding=COMPAT` for now. In a Linux container, it does **not** help. Convert the files: `iconv -f WINDOWS-1252 -t UTF-8 old.txt > new.txt`. Later name the character set in the code |
| A library was built for a newer Java than yours | `UnsupportedClassVersionError` | Look at the number of a class: `javap -v Orders.class \| grep major`. The highest number of all libraries decides |
| Lombok, a helper that works **inside** of the compiler, is too old for the new JDK | `NoSuchFieldError` in `com.sun.tools.javac` during the build | A newer Lombok. The source code is fine |
| Somebody used unfinished parts of the language | `Preview features are not enabled`, or a class number that ends with `.65535` | Start with `--enable-preview` on **exactly** the same version. Not for production |

For developers who build **for** an older Java, there is one right switch: `--release 17` (in Maven `maven.compiler.release`). The older pair `-source` and `-target` changes only the number in the file. The program can then still use methods that the old Java does not have, and fails there with `NoSuchMethodError`.

**Several versions on one machine?** `java -version` shows which one the shell finds. The variable
`JAVA_HOME` is the folder of the JDK, and Maven, Gradle and Tomcat use **this** one. If
both differ, you get puzzles. In containers there is only one, so the question is gone.

### What is in a jar

A `.jar` is a zip file. `jar tf FILE` lists what is inside (`t` for *table*, `f` for *file*).

| Entry | Meaning |
| --- | --- |
| `cafe/Orders.class` | The bytecode of one class. The folder is the **package**, here `cafe` |
| `META-INF/MANIFEST.MF` | A small text file about the jar |
| `Main-Class: cafe.Orders` in the manifest | Where to begin with `java -jar` |

A **class** is one building block of a Java program, normally one source file. Its full name
is package plus class, with dots: `cafe.Orders`. In errors you often see it with slashes: `cafe/Orders`.

There are three sorts of jars that you may get from a team:

```boxes
title Three ways to deliver a Java program
row thin jar
seg your code | 4 KB | green
seg libraries | must lie beside it | orange
row fat jar (uber jar)
seg your code + all libraries | one file, java -jar | green
row war
seg your code + libraries | needs a server such as Tomcat | blue
```

**Packing everything into one file has two traps.** Some files exist in many jars under the same name, and only one of them can win:

- The files in `META-INF/services` say which class does a certain job, for example "I am the driver for PostgreSQL". If one is overwritten, you get `No suitable driver`, although the class is there. The build must **merge** these files (`ServicesResourceTransformer` in Maven, `mergeServiceFiles` in Gradle).
- `Invalid signature file digest`: a signed library was unpacked and packed again, so its signature is wrong. Leave out `META-INF/*.SF`, `*.RSA` and `*.DSA`.

A **fat jar** is comfortable: one file, one command. Its disadvantage in images: one changed line gives a
new layer with **all** libraries. A thin jar with a `lib` folder gives a layer of a few
kilobytes. [Java applications](/programming/deploying/05-java-applications/) shows how Spring Boot combines both.

### The class path: where Java looks

The **class path** is the list of places in which Java searches for classes. It is like
`PATH` for the shell, with the same separator `:` on Linux (on Windows it is `;`).

```bash norun
java -cp "orders.jar:lib/*" cafe.Orders
```

| Part | Meaning |
| --- | --- |
| `-cp` | The class path follows (long form: `--class-path`) |
| `orders.jar` | Look into this jar |
| `lib/*` | Look into **all jars** of the folder `lib`. This star is filled in by Java, so protect it from the shell with quotes |
| `cafe.Orders` | Start here |

With `java -jar orders.jar`, the option `-cp` is **ignored**. Only what stands in the
manifest of this jar counts. Many people lose an hour with this.

**The order of the words matters too:**

```boxes
title Who reads which word?
row java
seg -Xmx512m -Dlevel=debug | for the JVM | blue
seg -jar orders.jar | the program | green
seg --port 9000 -Xmx1g | for the program | orange
```

Everything **after** the name of the jar goes to the program. So the `-Xmx1g` at the end has no effect at all. `-Dname=value` sets a **system property**, a setting that the program can read, similar to an environment variable.

```scene
title A class is searched when it is needed
p run 0,0.6 "Program" "handles a request"
a box 50,0 "orders.jar"
b folder 50,1.6 "lib/" "gson.jar"
e bad 100,0.6 "Error"
step The program starts and opens its port. It has not used the library Gson yet, so nobody misses it. | | hi p
step The first request arrives, and the program needs the class `Gson`. | p>a "Gson?" blue | hi a
step It is not in the first place, so Java looks at the next. | p>b "Gson?" blue | hi b
step If it is in no place of the list: `NoClassDefFoundError`. The process itself goes on running. | p>e "not found" red | hi e
```

Two errors sound alike:

- `ClassNotFoundException`: the program asked for a class **by its name** as a text, and it is not there. Often your main class, or a **driver** for a database: a library that speaks the language of one database, for example PostgreSQL.
- `NoClassDefFoundError`: the class was there during the build and is missing now.
- `NoClassDefFoundError: Could not initialize class X`: a trap. The class **is** there, but its start code failed when it was used first. Since Java 17, the real reason stands below it, at `Caused by: java.lang.ExceptionInInitializerError`. In older versions, it stands only once in the log, much earlier. Often it is a missing setting, file or library of the system.

A third one, `NoSuchMethodError`, means: the class is there, but in **another version** than in the
build. Two versions of one library are on the class path, and the first one wins. `mvn dependency:tree`
shows who brought which.

**How do two versions come in?** Library A wants `gson 2.8`, and library B wants `gson 2.15`. Only one can be used, and the build tools decide differently:

- **Maven** takes the one that is **nearest** to your project in the tree. If both are equally near, the first one in the file wins. It is not always the newer one!
- **Gradle** takes the **newest** one. `gradle dependencyInsight --dependency gson` explains why.

The developers can fix the version in a section `dependencyManagement`, or leave one out with an `exclusion`. If you copy jars into `lib/` by hand, nobody decides. Then the order of `lib/*` counts, which can differ from server to server. `-Xlog:class+load` shows from which jar each class really came.

A **BOM** (*bill of materials*) is a `pom.xml` that contains nothing but a list of versions that fit together. Spring Boot has one. A project that imports it names its libraries without a version, and an update is one changed line.

### Maven

Maven reads the file `pom.xml` (*project object model*). It has strong opinions about where
things are, and that is good for you, because all Maven projects look alike:

```tree
title The folders of a Maven project
folder orders/
  file pom.xml | the description
  folder src/main/java | the program
  folder src/main/resources | settings and other files, packed into the jar
  folder src/test/java | the tests, not packed
  folder target/ | the result. Never commit it
    parcel orders-1.4.0.jar | artifactId-version.jar
    parcel orders-1.4.0-sources.jar | only in some projects: source text for developers
```

Three names identify each project and each library in the world, together called
**coordinates**: `groupId` (who), `artifactId` (what) and `version`.

```xml
<dependency>
  <groupId>com.google.code.gson</groupId>
  <artifactId>gson</artifactId>
  <version>2.15.0</version>
</dependency>
```

A `<scope>` can say when a library is needed: `compile` (always, the default), `test` (only for
tests), `runtime` (not for compiling, for example a database driver) or `provided` (the server
brings it, for example Tomcat).

Maven works in **phases**. If you ask for one, all earlier ones run too:

```mermaid
flowchart LR
  a[validate] --> b[compile] --> c[test] --> d[package] --> e[verify] --> f[install] --> g[deploy]
```

Here is what one `mvn package` does with our project:

```scene
title One command, five steps
c cloud 0,0.5 "Maven Central" "libraries"
s file 25,1.8 "src/" "your code"
m gear 50,0.5 "Maven" "reads pom.xml"
t eye 75,1.8 "Tests"
j parcel 100,0.5 "target/" "orders-1.4.0.jar"
step It reads `pom.xml`: which libraries, which Java, which name? | | hi m
step It downloads what is missing into `~/.m2`. The next time, this step is quick. | c>m "gson.jar" blue | hi c
step It compiles the code into bytecode. | s>m "javac" blue | hi s
step It runs the tests. If one fails, everything ends here. | m>t "run" orange | hi t
step It packs the bytecode into a jar. Done. | m>j "pack" green | hi j
```

| Command | What it does |
| --- | --- |
| `mvn package` | Compile, test, and make the jar in `target/`. This is the one that you need |
| `mvn verify` | The same, plus slower tests. Common in pipelines. Test classes with a name such as `StockIT` run only here, and only if the plugin *Failsafe* is in the `pom.xml` |
| `mvn install` | Also copies the result into the folder `~/.m2` of **your computer**, for your other projects |
| `mvn deploy` | Uploads the jar to a registry for **libraries**. It does not deploy to a server! |
| `mvn clean package` | Deletes `target/` first |
| `mvn dependency:tree` | Shows all libraries and who brought them |

**What is the word with the colon?** Maven itself can do nearly nothing. **Plugins** do the work, and each task of a plugin is called a **goal**. `dependency:tree` means "from the plugin `dependency`, run the goal `tree`". A phase such as `package` is only a list of goals. You may write several phases and goals in one command, and Maven does them from left to right.

For daily work, these three options are enough: `-B`, `-ntp` and `-DskipTests`. The others are here so that you can look them up:

| Option | Meaning |
| --- | --- |
| `-B` | *Batch mode*, no questions and no colours, for pipelines |
| `-ntp` | *No transfer progress*, shorter logs |
| `-DskipTests` | Compiles the tests but does not run them. (`-Dmaven.test.skip=true` does not even compile them) |
| `-q` / `-X` | Quiet / very talkative |
| `-P NAME` | Switches on a **profile**, a named variation in `pom.xml` |
| `-pl MODULE -am` | Builds one module of a larger project, and what it needs. With `-amd` also the modules that depend on it |
| `-o` | *Offline*, uses only what is already downloaded |

Downloads go to `~/.m2/repository`. The file `~/.m2/settings.xml` holds the addresses and passwords
of private registries (Nexus, Artifactory, GitHub Packages). It belongs to the build
machine, never into Git.

These things go wrong with it again and again:

- **`401 Unauthorized` although the password is right.** Each `<server>` in this file has an `<id>`. It must be **exactly** the id of the repository, which stands in the error message, for example `acme-releases`. Otherwise Maven does not send the login at all.
- **It worked yesterday, and today the library is "not found", also after the repair.** Maven remembers failed downloads: `This failure was cached in the local repository`. `mvn -U` makes it ask again.
- **`Could not find artifact ... in central`:** Maven has asked only the public server. Your company registry is missing in this file. Often it is about the **parent**: a `pom.xml` can inherit versions and settings from another one (`<parent>`), and this one must be downloaded too.
- **In a pipeline**, the file is at another place: `mvn -s settings.xml package`. Let the password in it come from a variable: `<password>${env.REPO_PASSWORD}</password>`.
- **Behind a proxy**, Java and Maven ignore `HTTP_PROXY` and `HTTPS_PROXY`. Maven has its own `<proxies>` in `settings.xml`. For any Java program it is `-Dhttps.proxyHost=proxy.example.com -Dhttps.proxyPort=3128`.

**Tests that die with 137:** Maven starts a second JVM for the tests. `MAVEN_OPTS` sets the heap of Maven only. The one of the tests is `argLine` in the settings of the plugin `surefire`. Both together must fit into the memory of the build container.

**A dangerous version:** a version that ends with `-SNAPSHOT` means "still in work". Today's
`1.5.0-SNAPSHOT` can be another file than yesterday's. Never release with one.

The other way round, a registry for releases refuses a second upload of the same number (400 or 409). This is right. Take a new number.

### Gradle

Gradle does the same with a program instead of a description. The file is
`build.gradle` (language Groovy) or `build.gradle.kts` (language Kotlin). It is more flexible and usually faster,
because it repeats only what has changed. Android uses it.

A file `gradle/libs.versions.toml` is a central list of all libraries and versions. If it exists, raise the version **there**, and not in `build.gradle`.

| | Maven | Gradle |
| --- | --- | --- |
| File | `pom.xml` | `build.gradle(.kts)`, `settings.gradle(.kts)` |
| Build | `mvn package` | `gradle build` |
| Result | `target/` | `build/libs/` |
| Download folder | `~/.m2` | `~/.gradle` |
| Skip tests | `-DskipTests` | `-x test` (leaves out this task) |
| Show libraries | `mvn dependency:tree` | `gradle dependencies` |
| Background process | No | Yes, the **daemon**. In pipelines often switched off with `--no-daemon` |

In the output of Gradle, `UP-TO-DATE` behind a task means "nothing has changed, I do nothing", and `FROM-CACHE` means "I have taken the finished result from the cache".

`FROM-CACHE` can be wrong: Gradle knows only the inputs that the build script has *declared*. If it reads a variable without declaring it, you get the old result. `gradle build --rerun-tasks --no-build-cache` shows if this is the reason.

**Two jars in one folder.** With Spring Boot, `build/libs/` holds `shop-1.0.jar`, which you want, and `shop-1.0-plain.jar`, which has only your own classes and cannot start alone. So `COPY build/libs/*.jar app.jar` finds two files and fails. Write the full name, or let the developers switch off the task `jar`.

**`Unsupported class file major version 69`** at the very beginning of a build is a message about Gradle, not about your code. Each Gradle can run only on Java versions that it knows. Raise the version of Gradle, or run it with an older JDK.

**`Cannot find a Java installation on your machine matching ...`** The project asks for a certain JDK for compiling (a *toolchain*), independent of the one that runs Gradle. Install this version in the build image.

### The wrapper: always the right build tool

Many projects contain the scripts `mvnw` or `gradlew`. They download exactly the version of
Maven or Gradle that the project wants, and then run it. **If a wrapper is there, use it**:
`./mvnw package` or `./gradlew build`.

The version stands in `.mvn/wrapper/maven-wrapper.properties` or `gradle/wrapper/gradle-wrapper.properties`. Both files can hold a
checksum (`distributionSha256Sum`), so that nobody can give you a changed tool. If it says
`Permission denied`, the script has lost its execute permission: `git update-index --chmod=+x gradlew` repairs it in Git.

Our order project has a wrapper. In the lab, you will see it bring its own Maven.

All files of the wrapper belong into Git, also the small `gradle/wrapper/gradle-wrapper.jar`. A rule `*.jar` in `.gitignore` often leaves it out, and then `gradlew` says `Unable to access jarfile .../gradle-wrapper.jar` (older ones: `Could not find or load main class org.gradle.wrapper.GradleWrapperMain`). In a closed network, change the line `distributionUrl` to your own server. The jar is a program too, so check it: for GitHub there is the action `gradle/actions/wrapper-validation`.

### A good image

```dockerfile
FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -q dependency:go-offline
COPY src ./src
RUN mvn -q package dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=target/lib

FROM eclipse-temurin:25-jre
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /src/target/lib ./lib
COPY --from=build /src/target/orders-1.4.0.jar ./orders.jar
USER 10001
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75"
CMD ["java", "-cp", "orders.jar:lib/*", "cafe.Orders"]
```

What is special for Java:

- `dependency:go-offline` downloads libraries and Maven's own parts, before the source code is copied. This is the cache trick from the lesson on images.
- `dependency:copy-dependencies` puts the libraries into a folder. `-DincludeScope=runtime` leaves out those for tests.
- The libraries are copied **before** the program, so they get their own layer.
- `JAVA_TOOL_OPTIONS` is read by each JVM. It prints the line `Picked up JAVA_TOOL_OPTIONS: ...` at the start. That is a note, not an error. If the same option also stands in the command, the **command wins**. And "each JVM" means the tools too: `keytool` or `jcmd` in this container read the variable as well.
- `JAVA_OPTS` is **not** read by Java. Only some start scripts use it, for example the one of Tomcat. With `ENTRYPOINT ["java", ...]`, it does nothing, without any message.
- The JRE image has no compiler and no `jcmd`. For repair, you need the tools of the JDK. [Java troubleshooting](/programming/deploying/06-java-troubleshooting/) shows how to get them into a running container.

**Even smaller:** the standard library of Java is cut into about 70 parts, called **modules**. `java.base` is always needed, `java.sql` talks to databases, `java.desktop` draws windows. A service needs only a few.
The tool `jdeps` finds out which ones, and `jlink` builds a JRE with only these. For our order service, the JRE went down from 192 MB to 47 MB:

```bash norun
jdeps --ignore-missing-deps --print-module-deps --multi-release 25 -cp "lib/*" orders.jar
jlink --add-modules java.base,java.sql,jdk.httpserver --strip-debug --no-header-files --no-man-pages --compress zip-6 --output /opt/jre
```

| Part | Meaning |
| --- | --- |
| `--print-module-deps` | Print only the list of modules, in the form that `--add-modules` wants |
| `--ignore-missing-deps` | Go on if a library mentions a class that is not there |
| `--multi-release 25` | Some jars hold variants for several Java versions. Look at the one for 25. (They lie in `META-INF/versions/25`, and an older Java simply ignores them) |
| `--strip-debug`, `--no-header-files`, `--no-man-pages` | Leave out debug information, headers and manuals |
| `--compress zip-6` | Pack the rest, level 6 of 9 |
| `--output /opt/jre` | The folder for the new JRE |

This replaces the last stage of the Dockerfile. The base image needs no Java any more, because we bring our own:

```dockerfile
FROM eclipse-temurin:25-jdk AS jre
RUN jlink --add-modules java.base,java.sql,jdk.httpserver --strip-debug --no-header-files --no-man-pages --compress zip-6 --output /opt/jre

FROM debian:13-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=jre /opt/jre /opt/jre
COPY --from=build /src/target/lib ./lib
COPY --from=build /src/target/orders-1.4.0.jar ./orders.jar
USER 10001
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75"
CMD ["/opt/jre/bin/java", "-cp", "orders.jar:lib/*", "cafe.Orders"]
```

We built it: the image has 195 MB instead of 476 MB, and it answers. The danger:
`jdeps` does not see classes that are loaded by name. So test the result well.

**PDF or Excel files from Java** need three packages of the system that small images do not have: `fontconfig`, `libfreetype6` and a font such as `fonts-dejavu-core`.

### Reading a stack trace

When something fails, Java prints which method called which. This is a **stack trace**. It is
long, but only three places count:

```text title="Example"
Exception in thread "main" org.example.StartupException: cannot start orders
	at cafe.Main.start(Main.java:41)
	at cafe.Main.main(Main.java:12)
Caused by: java.sql.SQLException: cannot open connection
	at org.example.pool.Pool.get(Pool.java:88)
	... 2 more
Caused by: java.net.ConnectException: Connection refused
	at java.base/sun.nio.ch.Net.connect0(Native Method)
	... 3 more
```

1. **The last `Caused by:`** is the real reason: `Connection refused`. The upper ones only say what became of it.
2. **The next line of your own project** says where in your program. Look below the last `Caused by:` first. Here, there is none: only Java itself (`java.base/...`). So go **up**, block by block, until you find your own name. The first block has `cafe.Main.start(Main.java:41)`. In line 41 of `Main.java`, the program opened the connection.
3. The very first line says what the user saw.

```boxes
title The three places, in the order in which you read them
row 3. top
seg cannot start orders | what the user saw | gray
row 2. your line
seg cafe.Main.start(Main.java:41) | where in your program | blue
row 1. last Caused by
seg Connection refused | the real reason | red
```

`... 3 more` means: the last three lines are the same as in the block above. Nothing important is hidden there.

**An exception without any line `at ...`?** If the same exception comes thousands of times, Java leaves out the trace to save time. Search the log for the first ones, where it is complete, or start with `-XX:-OmitStackTraceInFastThrow`.

## Worked example

**Problem:** a jar arrives by e-mail with the words "please run this". `java -jar report.jar` says
`no main manifest attribute, in report.jar`.

1. The message means: the manifest has no `Main-Class`. Java does not know where to begin.
2. We look inside: `jar tf report.jar`. There is `cafe/Report.class`, `cafe/Report$Line.class` and a `META-INF`. The `$` marks a class **inside** of another one, so `cafe.Report` is the candidate.
3. We name it ourselves: `java -cp report.jar cafe.Report`.
4. Now: `NoClassDefFoundError: com/google/gson/Gson`. The class path lacks the library Gson. It is a thin jar, and the sender forgot the folder with the libraries.
5. The best answer is not to search for a `gson.jar` on the internet. Ask for a fat jar, or for the project, and build it. Otherwise you do not know which version belongs to it.

Two errors, and both told us exactly what they wanted.

## Demo lab

Files are in
[`labs/programming/deploying/04-java-basics`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/04-java-basics).

```bash norun
cd ~/learn/labs/programming/deploying/04-java-basics
./setup.sh
```

**1. Compile one file by hand.** This happens only here, so that you have seen it once:

```bash
docker run --rm -v "$PWD/hello:/src" -w /src eclipse-temurin:25-jdk javac Hello.java
ls hello
docker run --rm -v "$PWD/hello:/src" -w /src eclipse-temurin:25-jre java Hello
```

```text
Hello.class
Hello.java
Good morning from Java 25
```

`javac` made `Hello.class`. The second container has only a JRE, and it is enough. Notice that you write `java Hello`, the name of the **class**, without `.class`.

**2. Build a real project with Maven.** The volume `lab-m2` keeps the downloads for the next time:

```bash
docker run --rm -v lab-m2:/root/.m2 -v "$PWD/orders:/src" -w /src maven:3.9-eclipse-temurin-25 mvn -q clean package
ls -l orders/target/*.jar | awk '{print $5, $9}'
docker run --rm -v "$PWD/orders/target:/app" eclipse-temurin:25-jdk jar tf /app/orders-1.4.0.jar
```

```text
4541 orders/target/orders-1.4.0.jar
META-INF/
META-INF/MANIFEST.MF
cafe/
META-INF/maven/
META-INF/maven/cafe/
META-INF/maven/cafe/orders/
cafe/Orders$Order.class
cafe/Orders.class
META-INF/maven/cafe/orders/pom.xml
META-INF/maven/cafe/orders/pom.properties
```

A thin jar: only our own classes. No Gson.

The file `pom.properties` is a small treasure. It holds the name and the version of the project, so you can ask an unknown jar who it is:

```bash
docker run --rm -v "$PWD/orders/target:/app" eclipse-temurin:25-jdk sh -c 'cd /tmp && jar xf /app/orders-1.4.0.jar && cat META-INF/maven/cafe/orders/pom.properties'
```

```text
artifactId=orders
groupId=cafe
version=1.4.0
```

`jar xf` unpacks a jar (`x` for *extract*).

**3. Start it anyway.**

```bash
docker run -d --name orders -p 8090:8080 -v "$PWD/orders/target:/app" eclipse-temurin:25-jre java -jar /app/orders-1.4.0.jar
sleep 2
docker logs orders
curl -s http://localhost:8090/
docker logs orders 2>&1 | grep -A1 Error
```

```text
e03af99e666a7a82e0979484b4b57d69e3b61f8680f2098e78b5c34c0d73d11f
orders listening on 8080, Java 25
internal error
java.lang.NoClassDefFoundError: com/google/gson/Gson
	at cafe.Orders.json(Orders.java:12)
```

This is the puzzle of the story. The start was fine. Only the first request needed the library.

**4. Give it the libraries.** Maven copies them into a folder, and we start with a class path:

```bash
docker run --rm -v lab-m2:/root/.m2 -v "$PWD/orders:/src" -w /src maven:3.9-eclipse-temurin-25 mvn -q dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=target/lib
ls orders/target/lib
docker rm -f orders
docker run -d --name orders -p 8090:8080 -v "$PWD/orders/target:/app" -w /app eclipse-temurin:25-jre java -cp "orders-1.4.0.jar:lib/*" cafe.Orders
sleep 2
curl -s http://localhost:8090/
```

```text
error_prone_annotations-2.50.0.jar
gson-2.15.0.jar
orders
d68b3b2e7bb47c1092ee93253347e8bbcd8f8a227381fefb124d794c7fe9a627
[{"id":1,"item":"coffee","price":3.5},{"id":2,"item":"cake","price":4.2}]
```

We asked for one library and got two. The second one is a **transitive** dependency. Who brought it?

```bash
docker run --rm -v lab-m2:/root/.m2 -v "$PWD/orders:/src" -w /src maven:3.9-eclipse-temurin-25 mvn -B dependency:tree | grep -A2 'cafe:orders:jar'
```

```text
[INFO] cafe:orders:jar:1.4.0
[INFO] +- com.google.code.gson:gson:jar:2.15.0:compile
[INFO] |  \- com.google.errorprone:error_prone_annotations:jar:2.50.0:compile
```

Read one line in five fields:

```boxes
title com.google.code.gson:gson:jar:2.15.0:compile
row field
seg com.google.code.gson | groupId: who | blue
seg gson | artifactId: what | green
seg jar | the type | gray
seg 2.15.0 | the version | orange
seg compile | the scope: when | gray
```

The signs `+-`, `|` and `\-` draw a tree. What stands further to the right was brought by the line above it. So Gson brought `error_prone_annotations`.

**5. Or put everything into one file.** The project has a profile `fat` for it:

```bash
docker run --rm -v lab-m2:/root/.m2 -v "$PWD/orders:/src" -w /src maven:3.9-eclipse-temurin-25 mvn -q clean package -Pfat 2>/dev/null
ls -l orders/target/*.jar | awk '{print $5, $9}'
docker rm -f orders
docker run -d --name orders -p 8090:8080 -v "$PWD/orders/target:/app" eclipse-temurin:25-jre java -jar /app/orders-1.4.0.jar
sleep 2
curl -s http://localhost:8090/
```

```text
338007 orders/target/orders-1.4.0.jar
4541 orders/target/original-orders-1.4.0.jar
orders
70cc9bcdc908923929035ba869ec3823cd030689736adb9ed6040dd6aa2b659a
[{"id":1,"item":"coffee","price":3.5},{"id":2,"item":"cake","price":4.2}]
```

The file has grown, `java -jar` is enough, and it works. The plugin has kept the thin jar from before under the name `original-...`. You deliver the one **without** `original-`.

**Now with the wrapper.** This image has a JDK, but no Maven. The script `mvnw` brings the version that the project wants:

```bash
docker run --rm -v lab-m2:/root/.m2 -v "$PWD/orders:/src" -w /src eclipse-temurin:25-jdk ./mvnw -v | head -2
```

```text
Apache Maven 3.9.16 (2bdd9fddda4b155ebf8000e807eb73fd829a51d5)
Maven home: /root/.m2/wrapper/dists/apache-maven-3.9.16/56ba1f9f
write /dev/stdout: broken pipe
```

**6. The same project with Gradle.** The folder also has a `build.gradle`:

```bash
docker run --rm -v lab-gradle:/home/gradle/.gradle -v "$PWD/orders:/src" -w /src gradle:9-jdk25 gradle -q build
ls orders/build/libs orders/build/distributions
```

```text
orders/build/distributions:
orders-1.4.0.tar
orders-1.4.0.zip

orders/build/libs:
orders-1.4.0.jar
```

The plugin `application` also makes archives with all libraries and a start script.

**7. Build the image and use it.**

```bash
docker build -q -t orders orders
docker rm -f orders
docker run -d --name orders -m 512m -p 8090:8080 orders
sleep 2
curl -s http://localhost:8090/
docker logs orders
```

```text
sha256:ce8bc0b47369e2db6871c27345c36123962f119792fce2aff3cde2c3a8aa102a
orders
3e23fc5f2c5641a2145a861a117a341c2d18fcaed5698584314145597abdafd5
[{"id":1,"item":"coffee","price":3.5},{"id":2,"item":"cake","price":4.2}]
Picked up JAVA_TOOL_OPTIONS: -XX:MaxRAMPercentage=75
orders listening on 8080, Java 25
```

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between a JDK and a JRE?
2. What does `mvn deploy` do, and what does it **not** do?
3. Which part of a stack trace do you read first?

**Apply**

4. A jar says `class file version 65.0`. Which Java does it need at least?
5. Write the command that starts the class `cafe.Report` from `report.jar`, with all jars of the folder `/opt/libs`.
6. A project has the files `gradlew`, `build.gradle.kts` and `src`. How do you build it without running the tests, and where is the result?

**Troubleshoot**

7. `java -cp "lib/*" -jar app.jar` still says `NoClassDefFoundError`, although the library is in `lib`. Why?
8. After an update of one library, the log says `NoSuchMethodError`. Which command helps, and what do you look for?
9. `./mvnw: Permission denied` in the pipeline, but it works on the laptop with Windows. What is the reason?

**Design**

10. Thin jar or fat jar in an image? Give reasons.
11. A team still uses Java 8. It gets security updates. Why would you still plan to move?
12. Should the pipeline run `mvn package` or `mvn install`? Why?

<details>
<summary>Solutions</summary>

1. The JDK has the compiler and the diagnosis tools in addition. The JRE only runs programs.
2. It uploads the artifact to a registry for libraries. It does not bring anything to a server.
3. The last `Caused by:`, then the first line of your own project below it. If there is none, go up to the next one.
4. 65 minus 44 is 21.
5. `java -cp "report.jar:/opt/libs/*" cafe.Report`
6. `./gradlew build -x test`. The result is in `build/libs/`.
7. With `-jar`, Java ignores `-cp`. Use `java -cp "app.jar:lib/*" MAINCLASS`.
8. `mvn dependency:tree` or `gradle dependencies`. Look for the library of the missing method: two parts of the program want different versions of it.
9. Windows has no execute permission, so Git stored the file without it. `git update-index --chmod=+x mvnw`, and commit.
10. Thin with a `lib` folder, if you build images: the libraries stay in their own layer, and an update sends only a few kilobytes. A fat jar, if you copy files by hand.
11. New versions of frameworks and libraries need 17 or 21, so the project gets no updates for **them**. It also becomes harder to find people, and newer versions are faster in containers.
12. `mvn package` or `mvn verify`. `install` only copies the result to the local folder of the build machine, which is thrown away. It can even hide errors, if an old copy lies there.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "We cleaned up the Dockerfile. The image is built without
errors, but the order service on port 8091 is dead."

There are three faults in `broken/Dockerfile`. Repair one, build, start, and read the next message:

```bash norun
docker rm -f broken
docker build -q -t orders:broken broken
docker run -d --name broken -p 8091:8080 orders:broken
sleep 2; curl -s http://localhost:8091/; docker logs broken
```

<details>
<summary>Solution</summary>

1. `ClassNotFoundException: cafe.Order`, "could not find or load main class". The name in `CMD` is wrong. `jar tf` shows `cafe/Orders.class`, so it must be `cafe.Orders`.
2. `UnsupportedClassVersionError ... class file version 65.0 ... up to 61.0`. The project is built for Java 21 (65), and the image has Java 17 (61). Take `eclipse-temurin:25-jre`, or at least 21.
3. Now it starts, but `curl` gets `internal error`, and the log says `NoClassDefFoundError: com/google/gson/Gson`. The libraries were copied to `./libs`, and the class path says `lib/*`. Java does not complain about a folder that does not exist. Correct the target of `COPY`.

The third fault is the dangerous one, because the container stays "Up". Only a real request finds it. So let your pipeline send one.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the JVM run?
- Java source code
+ Bytecode
- Only programs written in Java
! Kotlin and Scala produce bytecode too.

? A jar was built for Java 21. On which version does it run?
- Only on 21
+ On 21 and normally on newer ones
- On 21 and older ones
! New runs old. Never the other way round.

? Type the Maven command that compiles, tests and makes the jar.
= mvn package
= ./mvnw package
! The result is in `target/`.

? Where does Gradle put the finished jar?
- `target/`
+ `build/libs/`
- `dist/`
! `target/` is Maven.

? Type the option of `java` that sets the class path, in its short form.
= -cp
! `-classpath` and `--class-path` are the long forms.

? The program starts, and the first request ends with `NoClassDefFoundError`. What is missing?
- A database
+ A library on the class path
- Memory
! Java loads classes only when they are needed.

? What happens with `-cp` if you also use `-jar`?
+ It is ignored
- Both are combined
- Java stops with an error
! With `-jar`, only the manifest of the jar counts.

? Type the first class file version number that Java 17 can no longer run. (Version plus 44.)
= 62
! Java 17 runs up to 61. 62 is Java 18.

? What does a version such as `2.0.0-SNAPSHOT` mean?
- A very stable version
+ Still in work, the content can change under the same name
- A copy of the database
! Never release with a snapshot.

? Which line of a stack trace names the real reason?
- The first one
+ The last `Caused by:`
- The longest one
! The upper ones say what became of it.
```

## Common mistakes

- **Looking only at the start.** In Java, send one real request after each deployment.
- **Combining `-jar` with `-cp`.**
- **Taking the JDK image for production**, "to be safe". It is larger and gives an attacker a compiler.
- **Using the Maven of the machine** although the project has a wrapper.
- **Copying single jars from the internet** until the error is gone.

## In production

- **Slow start:** a JVM needs seconds to start and minutes to get fast. In Kubernetes, use a startup probe, and do not judge the speed in the first minutes.
- **Updates of Java** come in January, April, July and October. Rebuild your images then, even if your code did not change.
- **Private registry:** companies put Nexus or Artifactory between the build and Maven Central. It keeps a copy, so a build still works when the internet does not.

## The same idea in other languages

The class path is for Java what `sys.path` is for [Python](/programming/python/11-modules-and-packages/) and `node_modules` is for Node.js: the places where libraries are searched at run time. Go and Rust put all libraries into the program during the build, so this kind of error cannot happen there.

## Oral questions

1. *What happens when you type `java -jar app.jar`?* Strong answer: the JVM starts, reads the manifest, finds the main class, loads classes when needed, interprets bytecode and compiles the busy parts. ([The basics first](#the-basics-first))
2. *Explain the class path and its typical errors.* Strong answer: the list of places, `-cp`, the star, `-jar` ignores it, and three errors with their meaning. ([The class path](#the-class-path-where-java-looks))
3. *How do you choose a Java version?* Strong answer: LTS, what the framework supports, the end of support, new runs old. ([Which version?](#which-version))
4. *What is the wrapper good for?* Strong answer: everybody builds with the same tool version, no installation, checksum. ([The wrapper](#the-wrapper-always-the-right-build-tool))
5. *How do you make a Java image small and fast to deliver?* Strong answer: JRE instead of JDK, libraries in their own layer, perhaps `jlink`, cache for downloads. ([A good image](#a-good-image))

## Cheat sheet

| Task | Command |
| --- | --- |
| Which Java? | `java -version`, `echo $JAVA_HOME` |
| Build | `./mvnw -B package`, `./gradlew build` |
| Without tests | `-DskipTests`, `-x test` |
| Libraries and their origin | `mvn dependency:tree`, `gradle dependencies` |
| What is in the jar? | `jar tf FILE.jar` |
| Start a thin jar | `java -cp "app.jar:lib/*" package.Class` |
| Start a fat jar | `java -jar app.jar` |

| Error | First thought |
| --- | --- |
| `UnsupportedClassVersionError` | Java on the server is too old |
| `no main manifest attribute` | Name the class yourself with `-cp`, or build a fat jar |
| `ClassNotFoundException` | Wrong name, or a driver is missing |
| `NoClassDefFoundError` | A library is missing at run time |
| `NoSuchMethodError` | Two versions of one library |

## Primary sources

- [The `java` command](https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html)
- [Eclipse Temurin: support](https://adoptium.net/support)
- [Maven: build lifecycle](https://maven.apache.org/guides/introduction/introduction-to-the-lifecycle.html) and [dependency scopes](https://maven.apache.org/guides/introduction/introduction-to-dependency-mechanism.html)
- [Maven Wrapper](https://maven.apache.org/wrapper/)
- [Gradle: securing the build tool](https://docs.gradle.org/current/userguide/securing_build_tool.html)

```next
The order service answers, and you know why it did not before. Class path, version and wrapper have no secrets left.
But nobody writes a Java service like this one, with bare hands. The stock system starts with a giant logo made of letters, prints 40 lines, and opens a port that you have never configured. Who decided that?
/programming/deploying/05-java-applications/ | Spring Boot, Tomcat and Quarkus
```
