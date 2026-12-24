---
title: Java applications in production
description: Spring Boot settings, profiles, health checks and database pools, war files on Tomcat, and what Quarkus and native images change.
sidebar:
  order: 5
---

*Tested with Spring Boot 4.2.0, Java 25, Tomcat 11 and PostgreSQL 18 in Docker.*

```story
The stock system starts with a logo made of letters and opens port 8080. You have not configured any port. You have not installed a web server either.
Then it stops: `Failed to configure a DataSource`. "What is a DataSource?" asks Lena. "And why does it know that we want one?"
Good question. Somebody has thought ahead for the developer. A lot.
```

```guess
? A service has 12 copies. Each copy keeps 10 open connections to PostgreSQL, the usual default. PostgreSQL allows 100 connections by default. What happens?
- PostgreSQL shares the connections fairly
+ Some copies fail with `too many clients already`, although nobody uses the service
- The service gets slower
! 12 times 10 is 120. The connections are kept open even when there is nothing to do. Adding more copies to make a service faster can break the database for everybody.
```

## The basics first

In the [last lesson](/programming/deploying/04-java-basics/), the developer wrote everything alone: open a port, read a setting, make JSON.
Nobody works like this in a company. They use a **framework**, and in the Java world this is
mostly **Spring Boot**.

Think of a furnished flat. You get the key, and there are a bed, a table and a lamp. You can
exchange the lamp, but you need not. Spring Boot is a furnished flat for web services: a web
server, logging, database access, health checks. All of it is there, with sensible defaults.

```scene
title What Spring Boot does before your first line of code runs
j parcel 0,0.6 "stock.jar" "code + libraries"
b gear 45,0.6 "Spring Boot" "looks around"
w server 100,0 "Web server" "Tomcat, inside"
d db 100,1.6 "Database pool" "10 connections"
e list 45,1.9 "Settings" "from outside"
step You start one file: `java -jar stock.jar`. | j>b "start" blue | hi b
step Spring Boot looks which libraries are there. "I see the web library. So he wants a web server." It starts one on port 8080. | b>w "8080" green | hi w
step "I see the library for databases. So he wants a connection." It searches for the address in the settings. | e>b "address?" orange | hi b,e
step If there is an address, it opens ten connections. If there is none, **it stops**. | b>d "connect" green | hi d
```

This looking around is called **auto-configuration**. So a library in the project is not only code. It can change what the program
does at the start and what it needs. That explains the error in the story: the project contains the
database library, and nobody has said where the database is.

:::tip[First visit?]
Read [Settings from outside](#settings-from-outside), then do steps 1 to 4 of the [lab](#demo-lab). Tomcat and native images can wait until you meet them.
:::

## Why this matters

Two teams have the same service in the same version. For one, a short pause of the database costs
ten seconds. For the other one, it costs the whole evening: their health check asks the database,
Kubernetes restarts all 20 copies, each opens 10 connections at the same moment, and the
database, just awake again, falls over.

The difference is two lines of settings. The developers will not know them, because on their
laptop there is one copy and no Kubernetes. This is your part.

## Objectives

After this page you can:

- configure a Spring Boot service from outside, without a new build
- explain which setting wins if there are several
- use the health addresses correctly
- calculate the connections to a database
- build an image with good layers for Spring Boot
- deploy a `.war` file on Tomcat
- say what Quarkus, Micronaut and native images are good for

## Prerequisites

- [Java basics](/programming/deploying/04-java-basics/)
- [Memory, CPU and a clean stop](/programming/deploying/03-running-well/)
- Helpful: what a [reverse proxy](/networking/26-http/) does

## Mental model

```mermaid
flowchart LR
  P["Reverse proxy<br/>TLS, host names"] --> T
  subgraph JVM["One JVM process"]
    T["Embedded Tomcat<br/>up to 200 threads"] --> A["Your code"]
    A --> H["Pool (HikariCP)<br/>10 connections"]
    M["Actuator<br/>health, metrics"]
  end
  H --> D[("PostgreSQL")]
  K["Kubernetes, Prometheus"] --> M
```

The web server is **inside** of the program. In the old way, it was the other way round: the
program was inside of the server, as a `.war` file.

Look at the two numbers. 200 requests can be worked on at the same time, but only 10 can talk to the
database. The other 190 stand in line for a connection. Most "the service is slow" stories
happen in this line.

## In depth

### Settings from outside

Inside of the jar is a file `application.properties` or `application.yml` with defaults. Both have the same
content in different styles:

```yaml title="application.yml"
server:
  port: 8080
spring:
  datasource:
    url: jdbc:postgresql://db:5432/stock
```

```ini title="application.properties"
server.port=8080
spring.datasource.url=jdbc:postgresql://db:5432/stock
```

The address of the database is the setting that you will change most often. It has five parts:

```boxes
title jdbc:postgresql://db:5432/stock
row part
seg jdbc | the way in which Java talks to databases | gray
seg postgresql | which kind of database | blue
seg db | the host: a name in DNS, or of a container | orange
seg 5432 | the port | green
seg stock | the name of the database on this server | blue
```

You never open the jar to change them. You **cover** them from outside. If a setting exists
in several places, the higher one in this list wins:

```boxes
title Who wins? From strong to weak
row 1
seg command line | --server.port=9000 | red
row 2
seg environment variable | SERVER_PORT=9000 | orange
row 3
seg file outside of the jar | ./config/application.yml | blue
row 4
seg profile file in the jar | application-prod.yml | green
row 5
seg normal file in the jar | application.yml | gray
```

To give a file from outside, use `SPRING_CONFIG_ADDITIONAL_LOCATION=/config/`. It **adds** to the normal places. The similar `SPRING_CONFIG_LOCATION` **replaces** them, and then the file in the jar is not read any more.

**From a setting to a variable.** The rule is simple: dots become underscores, hyphens
disappear, and everything is in capital letters.

| Setting | Environment variable |
| --- | --- |
| `server.port` | `SERVER_PORT` |
| `spring.datasource.url` | `SPRING_DATASOURCE_URL` |
| `cafe.max-orders` | `CAFE_MAXORDERS` |
| `cafe.branches[0]` | `CAFE_BRANCHES_0` |

**An unknown name is not an error.** If you write `SPRING_DATASOURCE_ULR`, Spring Boot ignores it
without a word. So if a setting has no effect, check the spelling first.

In a settings file, `${DB_URL:localhost}` means: the variable `DB_URL`, or `localhost` if it does not exist. Such a default hides a forgotten setting. Without it, the start fails with `Could not resolve placeholder`, and this is better.

**A profile** is a named set of settings. `SPRING_PROFILES_ACTIVE=prod` loads `application-prod.yml` in
addition. One of the first lines of the log, after the large logo, says which one is active: `The following 1 profile is active: "prod"`. Search it with `docker logs NAME | grep profile`. Good teams use profiles for
**behaviour**, such as the format of the log, and environment variables for **addresses and passwords**.

**Secrets as files.** Kubernetes can mount a secret as a folder in which each file is one value.
`SPRING_CONFIG_IMPORT=configtree:/etc/secrets/` reads it: a file with the name `spring.datasource.password` becomes this setting.

### The settings you need most

| Setting | Meaning | Default |
| --- | --- | --- |
| `server.port` | Port of the service | 8080 |
| `server.address` | Address to listen on | All |
| `server.servlet.context-path` | A prefix for all addresses, such as `/stock` | None |
| `server.forward-headers-strategy` | Trust `X-Forwarded-*` from a proxy: `native` (Tomcat does it, take this one) or `framework` (Spring does it) | Off, except on some known platforms |
| `server.shutdown` | `graceful` or `immediate` | `graceful` since 3.4 |
| `spring.lifecycle.timeout-per-shutdown-phase` | Longest wait at the stop | 30 s |
| `spring.datasource.hikari.maximum-pool-size` | Connections per copy | 10 |
| `spring.datasource.hikari.connection-timeout` | How long a request waits for a connection | 30 s |
| `management.endpoints.web.exposure.include` | Which Actuator addresses are open | Only `health` |
| `management.server.port` | A separate port for Actuator | Same as `server.port` |
| `logging.level.root` | How much is logged | `INFO` |
| `logging.level.com.bluecup` | The same for one part of the program. The most exact name wins. As a variable: `LOGGING_LEVEL_COM_BLUECUP=DEBUG` | Like `root` |
| `spring.servlet.multipart.max-file-size` | Largest uploaded file. Beside it `max-request-size` for the whole request (10 MB). The proxy in front has its own limit | 1 MB |
| `server.max-http-request-header-size` | Largest header. **400 only for single users** is often this: their cookie or login token is too large | 8 KB |
| `server.servlet.session.timeout` | How long a session stays in memory | 30 min |
| `logging.structured.format.console` | JSON logs: `ecs` for Elastic, `logstash` for Logstash and most others, `gelf` for Graylog | Off |

The levels, from serious to talkative, are `ERROR`, `WARN`, `INFO`, `DEBUG`, `TRACE`. A level lets itself and everything more serious through.

**The clean stop covers only web requests.** Tasks that the program does in the background (`@Async`) are cut off. `spring.task.execution.shutdown.await-termination=true` and `...await-termination-period=30s` let them finish. What must never be lost belongs into a queue or a table.

**HTTPS directly in the service:** since 3.1, Spring Boot reads normal PEM files (*SSL bundles*), so nobody must build a key store. With `reload-on-update` (since 3.2), a renewed certificate works without a restart:

```yaml
spring:
  ssl:
    bundle:
      pem:
        web:
          reload-on-update: true
          keystore:
            certificate: /tls/tls.crt
            private-key: /tls/tls.key
server:
  ssl:
    bundle: web
```

**Behind a reverse proxy**, the service sees only the proxy. It then thinks that the page was asked for with
`http`, not `https`, and builds wrong links, or redirects in a circle. `server.forward-headers-strategy=native` tells it to believe the
headers of the proxy. Use it only if really all requests come through the proxy, because anybody could write
these headers.

### Actuator: windows into the service

The library **Actuator** adds addresses for operations below `/actuator`:

| Address | Shows |
| --- | --- |
| `/actuator/health` | Everything together: database, disk, and so on |
| `/actuator/health/liveness` | Only: is the program itself alive? |
| `/actuator/health/readiness` | Can it take requests? |
| `/actuator/prometheus` | Metrics, if the library `micrometer-registry-prometheus` is there |
| `/actuator/env`, `/heapdump`, `/threaddump` | Settings, memory, threads. **Never open these to the internet**. `/env` also names the **source** of each value, so you see which file or variable has won |

**A useful one at night:** `/actuator/loggers` changes how much is logged, **without a restart**. It must be opened first (`management.endpoints.web.exposure.include=health,loggers` and `management.endpoint.loggers.access=unrestricted`), on an inner port. Then you ask for one package, change it, and set it back later:

```bash norun
curl -s http://localhost:9001/actuator/loggers/org.springframework.web
curl -s -X POST -H 'Content-Type: application/json' -d '{"configuredLevel":"DEBUG"}' http://localhost:9001/actuator/loggers/org.springframework.web
```

`-X POST` sends instead of asking, `-H` adds a header that says "this is JSON", and `-d` is the content. The change counts only for **this one copy**, and it is gone after a restart. To set it back, send `null` instead of `"DEBUG"`.

**Too many metrics.** Each combination of labels is a line of its own in Prometheus. A label with the address `/customers/4711/orders` makes one line for each customer, and one day Prometheus falls over. The label must hold the pattern, `/customers/{id}/orders`. Spring does this by itself, but metrics that a team writes on its own often do not. A `sample_limit` in Prometheus protects you from it.

The two questions that you ask Prometheus first. A counter only grows, so you always ask for its speed with `rate`:

```text
share of errors in percent
sum(rate(http_server_requests_seconds_count{status=~"5.."}[5m]))
  / sum(rate(http_server_requests_seconds_count[5m])) * 100

time in which 95 percent of the requests are finished
histogram_quantile(0.95, sum by (le) (rate(http_server_requests_seconds_bucket[5m])))
```

| Part | Meaning |
| --- | --- |
| `[5m]` | Over the last five minutes |
| `status=~"5.."` | All codes that begin with 5. A dot stands for any one character |
| `..._bucket` | Counts how many requests were faster than a limit |
| `le` | *Less or equal*, this limit |
| `histogram_quantile(0.95, ...)` | Calculates from these counters the time that 95 percent stay below |

The second one needs the setting `management.metrics.distribution.percentiles-histogram.http.server.requests=true`. It puts all copies together correctly. The average of the 95 percent values of three pods is a number without a meaning.

`/heapdump` gives the caller the complete memory, with all passwords and customers in it. By default, only `health` is open.
Many attacks on Java services begin with a team that wrote `include=*`.

**Which address for which check?** In our lab, we stopped the database and asked all three:

| Address | Answer | Time |
| --- | --- | --- |
| `/actuator/health` | `DOWN`, status 503 | **30 seconds** |
| `/actuator/health/liveness` | `UP`, status 200 | 16 milliseconds |
| `/actuator/health/readiness` | `UP`, status 200 | 4 milliseconds |

If `/actuator/health` is the liveness check, a short fault of the database restarts all copies. And
because it waits 30 seconds for a connection, a check with a timeout of one second fails even
earlier. **Use `/health/liveness` and `/health/readiness` for Kubernetes**, and the full address for
people and monitoring. Since Spring Boot 4.0, both are always open. Version 3 opens them by itself only in Kubernetes. Elsewhere it needs
`management.endpoint.health.probes.enabled=true`.

**The trap of the second port.** If Actuator has its own port, it also has its own threads. Then the health check is green, while on the main port 200 guests wait and nobody is served. With `management.endpoint.health.probes.add-additional-paths=true`, the two checks also answer on the **main** port, as `/livez` and `/readyz`. Ask them there.

### The connection pool

Opening a connection to a database is slow, so the service keeps some open and lends them to requests.
This is a **pool**. The one in Spring Boot is called HikariCP.

```scene
title Three guests, two spoons
r person 0,0 "Request 1"
s person 0,1 "Request 2"
t person 0,2 "Request 3"
p box 50,1 "Pool" "2 connections"
d db 100,1 "Database"
step Request 1 borrows a connection, asks, and gives it back. | r>p>d "borrow" green | hi r
step Request 2 does the same at the same time. | s>p>d "borrow" green | hi s
step For request 3 there is none left. It waits. | t>p "wait" orange | hi t
step After 30 seconds of waiting it gives up: `Connection is not available, request timed out`. The database itself may be bored at this moment. | p>t "timeout" red | hi t
```

This error means: **all connections were lent out**. The reason is mostly one slow query, or code that
calls another slow service while it holds a connection. A larger pool only hides it.

There is also a pool that blocks **itself**: each request holds one connection and asks for a second one. If ten requests do it at once, all ten connections are lent, and all ten wait for an eleventh. In the database you see sessions with `idle in transaction`. A larger pool helps for today. The repair is: one connection per request.

**Calls to other services have a pool too.** The common library Apache HttpClient 5 allows only 5 connections to the same address and 25 in total. The partner is fast, but your calls wait in your own house. Both numbers must fit the number of parallel requests.

**The calculation that somebody must do:** copies × pool size, for all services together, must stay below
`max_connections` of the database, with some reserve for you. During a rolling update, old and new copies
run at the same time, so count more copies than usual. If the number gets too high, make the pools smaller, or put a
**PgBouncer** between them, a program that shares few connections among many clients.

**What changes with PgBouncer?** In its usual mode, *transaction*, a client gets a real connection for only one transaction. The next one may run on another connection. So everything that lives longer than a transaction breaks: `SET`, temporary tables, `LISTEN`, and locks for a whole session. Tools that change tables should therefore connect directly to the database. If it is too small, its command `SHOW POOLS` shows clients in the column `cl_waiting`.

:::caution[PgBouncer and Java]
After five uses, the PostgreSQL driver of Java stores a query **in the connection** (*prepared statement*). In the mode *transaction*, the next call meets another connection, and you see `prepared statement "S_3" already exists` or `does not exist`, only sometimes, only under load. Three repairs, one is enough: `prepareThreshold=0` in the JDBC address, or PgBouncer 1.21 or newer with `max_prepared_statements` above 0, or the mode *session*. Rails has the same trouble. There, it is `prepared_statements: false` in `database.yml`.
:::

**The database moves to another server.** In a cluster of databases, one is the **primary**, which may write. If it fails, another takes over. The pool does not notice it: its open connections still lead to the old server, which may now only read. The log says `cannot execute INSERT in a read-only transaction`. First aid is a restart of the copies, one after the other. For the next time, set these:

| Setting | What it does |
| --- | --- |
| `targetServerType=primary` in the JDBC address, with all servers in it | The driver looks for the server that may write |
| `spring.datasource.hikari.max-lifetime` | Connections are replaced after this time (30 minutes by default) |
| `spring.datasource.hikari.keepalive-time` | Tests quiet connections now and then |
| `connectTimeout`, `socketTimeout` in the JDBC address | Do not wait forever for a server that is gone. After `socketTimeout`, the database may still work on the query. Its own limit is `statement_timeout` |
| `networkaddress.cache.ttl` in the file `$JAVA_HOME/conf/security/java.security`. With `-D`, it has **no** effect. The option for the command line is `-Dsun.net.inetaddr.ttl=5` | How many seconds Java remembers an address from DNS |
| `spring.datasource.hikari.leak-detection-threshold=60000` | Writes a warning with the place in the code if a connection is lent for more than 60 seconds. It does not take it back |

**Copies for reading** (*read replicas*) are always a little behind, and more when it is busy. A guest changes the address, looks at the page again, and sees the old one. In PostgreSQL, `select now() - pg_last_xact_replay_timestamp()` on the copy shows how much. (If nobody writes on the primary, this number grows too, although nothing is missing.) The usual remedy: whoever has just written, reads from the primary for some seconds.

### Database changes at the start

The tables must fit the program. Most Java teams use **Flyway** or **Liquibase**. Both keep numbered change files
in the jar, such as `V7__add_expiry_date.sql`, and run the new ones at the start. A table in the database notes
what has been done, and a lock makes sure that only one copy does it.

What you should know about it:

- A long change makes a long start. The liveness check must not interrupt it, so use a startup probe.
- If a copy is killed in the middle, Liquibase may leave its lock behind. The next start then says `Waiting for changelog lock`. The lock is a row in the table `databasechangeloglock`. Release it only when you are sure that no change is running.
- **A half-finished change.** `Detected failed migration to version 12`. PostgreSQL takes a failed file back completely. **MySQL and MariaDB cannot**: each `ALTER TABLE` counts at once. Look which lines of the file have run, finish or remove them by hand, then `flyway repair` deletes the failed entry, and you start again. So: one change in each file.
- **Never change a file that has already run**, not even a comment in it. Flyway notes a checksum of each file, and stops with `Migration checksum mismatch`. Restore the old file, and write a new one with the next number.
- **Flyway on a database that already exists** stops with `Found non-empty schema(s) ... but no schema history table`. This protects you from creating everything again. Tell it once which version the present state is: `flyway baseline -baselineVersion=1`. Put the present structure into the repository as `V1`. The old database then skips it, and a new, empty one is built with it.
- `Detected resolved migration not applied`: somebody merged a file with a **lower** number after a higher one had run. Give it a new number, higher than all others, just before the merge. Timestamps as numbers only avoid that two people take the **same** number. They do not avoid this fault.
- **`spring.jpa.hibernate.ddl-auto=update`** lets the program change tables by itself, without a version and without a way back. `create` even deletes the data. In production, only `validate` or `none`.
- During an update, the old program meets the new tables. So a column is first added, and removed only in a **later** release. [Kubernetes for applications](/programming/deploying/18-kubernetes/) shows this step by step.

### An image with good layers

The jar of Spring Boot is a fat jar, and it can unpack itself in layers:

```dockerfile
FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -q dependency:go-offline
COPY src ./src
RUN mvn -q package
RUN java -Djarmode=tools -jar target/stock.jar extract --layers --destination out

FROM eclipse-temurin:25-jre
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /src/out/dependencies/ ./
COPY --from=build /src/out/spring-boot-loader/ ./
COPY --from=build /src/out/snapshot-dependencies/ ./
COPY --from=build /src/out/application/ ./
USER 10001
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75 -XX:+ExitOnOutOfMemoryError"
EXPOSE 8080
CMD ["java", "-jar", "stock.jar"]
```

The four folders, from "changes rarely" to "changes often":

| Folder | What is in it |
| --- | --- |
| `dependencies` | The libraries |
| `spring-boot-loader` | Empty here. It is for the helper that reads jars inside of a jar, and we no longer need it: the libraries are now normal files in `lib` |
| `snapshot-dependencies` | Libraries that are still in work, with `-SNAPSHOT` in the version. Mostly empty |
| `application` | Your own classes and settings |

`-Djarmode=tools` starts a helper inside of the jar instead of the program. `extract --layers` sorts the content
by how often it changes, and `--destination` names the folder. The `COPY` lines go from "rarely" to "often". In our lab, the
libraries are 25 MB in one layer, and your own code 16 kB in the last one.

**You will also meet the other form:** `extract --layers --launcher`. It makes no `stock.jar`, but a folder with single classes, and the start is `java org.springframework.boot.loader.launch.JarLauncher`. Both forms are good, but do not mix them.

A Spring Boot jar must not be packed again with `zip`. The libraries in it must lie there **uncompressed**, or it does not start.

`-XX:+ExitOnOutOfMemoryError` ends the process when the heap is full. Without it, a Java program can go on half dead:
one thread has died, the port is open, and nothing works.

**A writable `/tmp`:** Tomcat unpacks things there, and the JVM puts small files there with which `jcmd` finds it. So a container with a read-only file system needs a writable `/tmp`: `--read-only --tmpfs /tmp`, or an `emptyDir` in Kubernetes.

**Faster start (optional):** at each start, the JVM reads and checks thousands of classes. It can save the result in a file and use it at the next start. The older form is called **CDS** (*class data sharing*), the newer one, since Java 24, **AOT cache** (*ahead of time*). The file is made by one training run during the image build:

```dockerfile
RUN java -XX:AOTCacheOutput=stock.aot -Dspring.context.exit=onRefresh -Dspring.sql.init.mode=never -jar stock.jar; test -s stock.aot
CMD ["java", "-XX:AOTCache=stock.aot", "-jar", "stock.jar"]
```

`spring.context.exit=onRefresh` ends the program as soon as everything is loaded, and the second `-D` keeps our service away from the database, which does not exist during the build. The folder must belong to the user of the container. We measured a start of 2.5 seconds without the file and 1.6 seconds with it, for 67 MB more in the image. The file works only with **exactly** the same Java, the same jar and nearly the same options. Otherwise Java ignores it. So always make it in the image in which it is used.

`AOTCacheOutput` needs Java 25. Java 24 needs two separate runs for it.

### War files and Tomcat

Older applications, and some that you buy, come as a `.war` (*web application archive*). It has no `main` and
cannot start alone. A **servlet container** such as Tomcat, Jetty or WildFly loads it. A **servlet** is a Java class that answers web requests. It is like a cook without a restaurant: the container has the doors, the tables and the waiters, and calls the cook for each order.

```tree
title The folders of Tomcat
folder /usr/local/tomcat
  folder bin | start scripts, catalina.sh
  folder conf
    file server.xml | ports, connections
    file context.xml | databases for all applications
  folder lib | libraries for all, for example database drivers
  folder logs
  folder webapps | put the .war here
    parcel legacy.war
    folder legacy | Tomcat unpacks it by itself
```

- **What lies in a `.war`:** `WEB-INF/classes` (own classes and settings), `WEB-INF/lib` (libraries), `WEB-INF/web.xml`. Only `WEB-INF` and `META-INF` are protected. **Everything else can be loaded by any browser**, also a file `passwords.txt`.

- **The name of the file is the address.** `legacy.war` answers below `/legacy`. A file `ROOT.war` answers at `/`.
- **Settings of the JVM** go into the variable `CATALINA_OPTS`. On a server without containers, write it into `bin/setenv.sh`. Tomcat reads this file by itself, and an update does not overwrite it.
- **In a container, start with `catalina.sh run`.** `startup.sh` puts Tomcat into the background and ends. Then process 1 has ended, and the container stops with code 0.
- **`javax` or `jakarta`?** In 2020, a package was renamed from `javax.servlet` to `jakarta.servlet`. Tomcat 9 and older know only the old name, Tomcat 10 and newer only the new one. An old application on a new Tomcat starts and answers 404 everywhere, or shows `NoClassDefFoundError: javax/servlet/...`. Convert it with the migration tool of Tomcat. Tomcat 9 still runs it as it is, but only as a short answer: the support for Tomcat 9 ends on 31 March 2027.
- **One application per Tomcat.** Several in one are possible, but then one with a memory problem kills all.
- **Remove the example applications** and never open the manager application to the internet. With the manager, one uploads and starts applications. Whoever gets in, runs any program on your server.

A modern way is a small image: `FROM tomcat:11-jre25-temurin` and `COPY legacy.war /usr/local/tomcat/webapps/ROOT.war`.

**And an `.ear`?** This is a large package for a full **application server**, such as WebLogic, WebSphere or JBoss. Tomcat cannot run it. Such a server gives the program much more than a web server: connections to databases under fixed names (**JNDI**), queues (**JMS**), users and roles, sessions shared between servers, and all settings that somebody has clicked in its web page. Before you move such an application, write down all of these. Each one must come from somewhere else afterwards.

A Spring Boot application can be built as `.war` too. It is a choice of the team. The jar is simpler to run.

### Quarkus, Micronaut and native images

Spring Boot does its looking around at **each start**. Quarkus and Micronaut do most of it **during the build**. They start
faster and need less memory. You recognise Quarkus in the `pom.xml` (`io.quarkus`) and by its result:

| | Spring Boot | Quarkus |
| --- | --- | --- |
| Result | `target/NAME.jar` | The **folder** `target/quarkus-app/`, copy all of it |
| Start | `java -jar NAME.jar` | `java -jar quarkus-app/quarkus-run.jar` |
| Settings | `application.properties` / `.yml` | The same file name, `QUARKUS_HTTP_PORT` as variable |
| Health | `/actuator/health/liveness` | `/q/health/live`, with the extension `smallrye-health` |
| Metrics | `/actuator/prometheus` | `/q/metrics` |

Three things in Quarkus surprise people:

- **Some settings are fixed during the build**, for example the kind of database (`quarkus.datasource.db-kind`). A variable at the start does not change them, and there is only a warning. The address and the port can be changed at the start. The documentation marks the fixed ones with a lock.
- **Profiles** are chosen with `QUARKUS_PROFILE`, and values for one profile have a prefix in the same file: `%prod.quarkus.log.level=WARN`. A packaged application takes `prod` by itself.
- **Few threads for all.** Quarkus often works on a few threads that must never wait. If one slow call to the database stops everybody, the developers have forgotten the mark `@Blocking`.

**Native image:** GraalVM can translate the whole program into machine code during the build. The result is a normal Linux
program without a JVM.

```boxes
title The price of a native image
row you win
seg start | milliseconds instead of seconds | green
seg memory | a fraction | green
row you pay
seg build | minutes, and gigabytes of memory | red
seg top speed | no warm-up, often lower | orange
seg surprises | classes loaded by name must be registered | orange
```

Tools that attach themselves to a JVM do not work with it, for example an agent for tracing (`-javaagent`). Tracing must be built in.

Three more differences: it does not read `JAVA_TOOL_OPTIONS`, so give the limit to the program itself (`./app -Xmx512m`). Its list of trusted certificates comes from the build, so a new company certificate needs a new build or `-Djavax.net.ssl.trustStore=`. And it cannot take a heap dump in the normal way.

It fits functions that start for one request, and command-line tools. For a service that runs for weeks, the normal
JVM is mostly the better choice.

### Threads and virtual threads

The embedded Tomcat works on up to 200 requests at the same time, one thread for each
(`server.tomcat.threads.max`). If all wait for something slow, the 201st request must wait too.
Since Java 21, there are **virtual threads**, which cost nearly nothing: `spring.threads.virtual.enabled=true`. The
limit of 200 is then gone, and the next narrow place, usually the pool or a partner service, gets all the pressure. So set limits there. Also, the usual thread dump of the [next lesson](/programming/deploying/06-java-troubleshooting/) does not show virtual threads. For them, there is `jcmd 1 Thread.dump_to_file -format=json /tmp/threads.json`.

## Worked example

**Problem:** a new Spring Boot service does not start. The log has 90 lines. Where do you look?

1. Search for the box **`APPLICATION FAILED TO START`**. Spring Boot explains the common errors in plain English, with `Description:` and `Action:`.
2. In our case:

   ```text title="Example"
   Description:

   Failed to configure a DataSource: 'url' attribute is not specified and no embedded datasource could be configured.
   ```

3. Translate it: "The database library is there, but `spring.datasource.url` is missing."
4. Was it set? Look at the variables: `docker inspect -f '{{.Config.Env}}' stock`. There is `DATASOURCE_URL`, but Spring Boot expects `SPRING_DATASOURCE_URL`.
5. There is no such box? Then take the last `Caused by:`, as in the last lesson.

| Text in the log | Reason |
| --- | --- |
| `Failed to configure a DataSource` | The address of the database is missing |
| `Connection to localhost:5432 refused` | It searches the database in **its own** container |
| `UnknownHostException: db` | The name is wrong, or both are in different Docker networks |
| `SocketTimeoutException: Read timed out` | The connection is good, but the answer took too long. The partner is slow |
| `SocketTimeoutException: Connect timed out` | No answer at all: firewall or wrong address |
| `password authentication failed` | Wrong password or user |
| `Port 8080 was already in use` | Another program has the port |
| `Could not resolve placeholder 'cafe.branch'` | A setting without a default is missing |
| `Schema validation: missing table` | The database changes did not run |
| `relation "orders" does not exist`, but you see the table | You look at another place than the program. Ask in its connection: `select current_database(), inet_server_addr()` and `show search_path` |
| `permission denied for table orders` | The login is right, but this user may not read the table. Often another user has made it, the one of the migration. The owner gives the right with `GRANT` |
| `... form a cycle` | Two parts of the program need each other. Since Spring Boot 2.6, the start stops. First aid: `spring.main.allow-circular-references=true` |
| `ClientAbortException: Broken pipe` | The guest has left before the answer was finished. Usually harmless |

## Demo lab

Files are in
[`labs/programming/deploying/05-java-applications`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/05-java-applications).

```bash norun
cd ~/learn/labs/programming/deploying/05-java-applications
./setup.sh
```

`setup.sh` builds the image `stock`, creates a Docker network `cafe`, and starts a PostgreSQL with the name `db` in it. Containers in the same network find each other by name.

**1. Start without any settings.**

```bash
docker run --rm --network cafe stock 2>&1 | grep -A4 -E 'FAILED|Description'
```

```text
APPLICATION FAILED TO START
***************************

Description:

Failed to configure a DataSource: 'url' attribute is not specified and no embedded datasource could be configured.

Reason: Failed to determine a suitable driver class
```

**2. Give it the settings.** They are in the file `stock.env`, one per line, and `--env-file` reads it:

```bash
cat stock.env
docker run -d --name stock --network cafe -m 512m -p 8092:8080 --env-file stock.env stock
sleep 8
curl -s http://localhost:8092/; echo
docker logs stock 2>&1 | grep -oE 'Tomcat started.*|No active profile.*|Started Stock.*'
```

```text
SPRING_DATASOURCE_URL=jdbc:postgresql://db:5432/stock
SPRING_DATASOURCE_USERNAME=postgres
SPRING_DATASOURCE_PASSWORD=lab
CAFE_BRANCH=airport
e82b0d1f715c046073b990477ea06122ebe9c0d76449db2ed06260eb07ff4bad
{"items":[{"name":"beans","kg":42},{"name":"sugar","kg":7}],"branch":"airport"}
No active profile set, falling back to 1 default profile: "default"
Tomcat started on port 8080 (http) with context path '/'
Started StockApplication in 2.224 seconds (process running for 2.459)
```

`2.224` is the time of the application, `2.459` the time since the start of the JVM. For the startup probe, the second one counts.

`CAFE_BRANCH` covered the default in the jar. The tables were created at the start from a file in the jar.

**3. Which setting wins?** We give the branch a second time, on the command line. Everything after the name of the image is the command:

```bash
docker rm -f stock
docker run -d --name stock --network cafe -m 512m -p 8092:8080 --env-file stock.env stock java -jar stock.jar --cafe.branch=harbour
sleep 8
curl -s http://localhost:8092/; echo
```

```text
stock
fbcd81b1388f13da6cd0606f768edf4858def36983c7d23d3d6c9c26088da6e4
{"items":[{"name":"beans","kg":42},{"name":"sugar","kg":7}],"branch":"harbour"}
```

The command line is stronger than the environment variable.

**4. Switch on the profile `prod`.** In this project, it removes the logo and writes JSON:

```bash
docker rm -f stock
docker run -d --name stock --network cafe -m 512m -p 8092:8080 --env-file stock.env -e SPRING_PROFILES_ACTIVE=prod stock
sleep 8
docker logs stock 2>&1 | sed -n 2,3p | cut -c1-230
```

```text
stock
ab606ddab49f102d561f375e05ac1d5a1fbea0ac03985f7f13a9ed6217b45c7b
{"@timestamp":"2026-12-24T09:12:18.865891618Z","log":{"level":"INFO","logger":"cafe.StockApplication"},"process":{"pid":1,"thread":{"name":"main"}},"service":{"name":"stock","version":"2.0.0"},"message":"Starting StockApplication 
{"@timestamp":"2026-12-24T09:12:18.878941198Z","log":{"level":"INFO","logger":"cafe.StockApplication"},"process":{"pid":1,"thread":{"name":"main"}},"service":{"name":"stock","version":"2.0.0"},"message":"The following 1 profile is
```

**5. Take the database away.** `-w` prints the status and the time in seconds:

```bash
docker stop db
for a in health health/liveness health/readiness; do
  curl -s -o /dev/null -w "$a %{http_code} %{time_total}\n" http://localhost:8092/actuator/$a
done
docker start db
```

```text
db
health 503 30.141877
health/liveness 200 0.016145
health/readiness 200 0.004302
db
```

The first answer took half a minute. Imagine this as the liveness check of 20 copies.

**6. How many connections does one quiet copy hold?** We ask PostgreSQL itself:

```bash
sleep 5
curl -s -o /dev/null http://localhost:8092/
sleep 3
docker exec db psql -U postgres -tc "select count(*) from pg_stat_activity where application_name like 'PostgreSQL JDBC%'"
docker exec db psql -U postgres -tc "show max_connections"
```

```text
    10

 100
```

`psql` is the client of PostgreSQL. `-U` is the user, `-t` prints only the values, and `-c` runs one command.

**7. An old application in Tomcat.** Build the `.war` and put it into the folder `webapps`:

```bash
docker run --rm -v lab-m2:/root/.m2 -v "$PWD/legacy:/src" -w /src maven:3.9-eclipse-temurin-25 mvn -q package
docker run -d --name tomcat -p 8093:8080 -v "$PWD/legacy/target/legacy.war:/usr/local/tomcat/webapps/legacy.war" tomcat:11-jre25-temurin
sleep 4
curl -s http://localhost:8093/legacy/hello
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8093/hello
```

```text
03c00f465acd114a4effbcf662eee7277c9e49aa3e932c5942c7e81a01286cc8
legacy supplier list, running in Apache Tomcat/11.0.30
404
```

The name of the file became part of the address. Without it: 404.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What is auto-configuration?
2. An environment variable, the file in the jar and the command line all set the port. Which one wins?
3. Which Actuator addresses should never be open to the internet?

**Apply**

4. Write the environment variables for `server.servlet.context-path=/stock`, `spring.datasource.hikari.maximum-pool-size=5` and `logging.level.root=WARN`.
5. PostgreSQL allows 200 connections. Three services run with 6, 4 and 10 copies. Each pool has 10. Is it enough? What about a rolling update?
6. Write a Dockerfile that serves `shop.war` at the address `/` with Tomcat 11.

**Troubleshoot**

7. The log says `Connection to localhost:5432 refused`. The database runs, and you can reach it from your computer. What is wrong?
8. Users are sent from `https://shop.example` to `http://shop.example` and back, without end. The service is behind nginx. Which setting is missing?
9. After an update from Tomcat 9 to 10, an application answers 404 for every address. Its log is quiet. What do you suspect?

**Design**

10. The team wants a liveness check on `/actuator/health`. What do you suggest?
11. `Connection is not available, request timed out after 30000ms` appears each evening. The team wants to raise the pool to 100. What do you do first?
12. When would you agree to a native image?

<details>
<summary>Solutions</summary>

1. Spring Boot looks which libraries are in the project, and sets up fitting parts with defaults, for example a web server or a pool.
2. The command line, then the environment variable, then the file in the jar.
3. `env`, `heapdump`, `threaddump`, and best everything except `health`. Use a separate management port.
4. `SERVER_SERVLET_CONTEXTPATH=/stock`, `SPRING_DATASOURCE_HIKARI_MAXIMUMPOOLSIZE=5`, `LOGGING_LEVEL_ROOT=WARN`.
5. 20 copies × 10 = 200. That is already the limit, without any reserve for you. In a rolling update, more copies run, and some fail. Make the pools smaller, or use a PgBouncer.
6. ```dockerfile
   FROM tomcat:11-jre25-temurin
   COPY shop.war /usr/local/tomcat/webapps/ROOT.war
   ```

7. In a container, `localhost` is the container itself. Use the name of the database container or its host name.
8. `server.forward-headers-strategy=native`, and nginx must send `X-Forwarded-Proto`. The service thinks that the request came with `http`.
9. The application uses the old `javax.servlet` names. Tomcat 10 knows only `jakarta.servlet` and finds nothing to serve. Convert the application with the migration tool, or use Tomcat 9 for the short time until its support ends in March 2027.
10. `/actuator/health/liveness` for liveness and `/actuator/health/readiness` for readiness. The full address contains the database.
11. Find out who holds the connections: slow queries in the database, or code that waits for something else at this time. A pool of 100 per copy can overload the database for all.
12. For short-lived programs, such as functions or command-line tools, or if many copies must start in a moment. The team must be ready for long builds and more tests.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "I only moved the settings into a new file, `broken.env`. Now
the stock service on port 8094 is dead. And when I get it to run for a moment, it shows the
wrong branch. It should say `airport`."

Correct `broken.env` and start again after each repair:

```bash norun
docker rm -f broken
docker run -d --name broken --network cafe -m 512m -p 8094:8080 --env-file broken.env stock
sleep 8; curl -s http://localhost:8094/; docker logs broken 2>&1 | grep -E 'FAILED|Caused by|Started'
```

<details>
<summary>Solution</summary>

1. The log contains `Connection to localhost:5432 refused`. The database is in another container with the name `db`. So: `jdbc:postgresql://db:5432/stock`.
2. Now the log says `Started StockApplication`, but `curl` gets no answer. The container is up, and the port is forwarded. `SERVER_ADDRESS=127.0.0.1` makes the service listen only inside of its container. Remove this line. The log does not mention the address, so you find it only by reading the settings.
3. It answers, but with `nobody has set the branch`. The variable is written `CAFE-BRANCH`, with a hyphen. Spring Boot expects `CAFE_BRANCH`, and it does not warn about unknown names.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where is the web server of a normal Spring Boot service?
- In a separate container
+ Inside of the jar
- It is part of the JVM
! It is a library, mostly Tomcat, and it is started by the program.

? Type the environment variable for the setting `server.port`.
= SERVER_PORT
! Dots become underscores, all in capital letters.

? A variable has a typing mistake in its name. What does Spring Boot do?
- It stops with an error
- It writes a warning
+ Nothing, it ignores it
! Check the spelling first, if a setting has no effect.

? Which address belongs into a liveness check?
- `/actuator/health`
+ `/actuator/health/liveness`
- `/actuator/env`
! The full health address contains the database.

? 8 copies, each with a pool of 10. How many connections does the database see, even at night? Type the number.
= 80
! The pool keeps them open.

? `Connection is not available, request timed out`. What is the direct reason?
- The database is switched off
+ All connections of the pool are lent out
- The password is wrong
! Look for slow queries, or for code that holds a connection while it waits.

? Type the name of the file that Tomcat serves at the address `/`.
= ROOT.war
! The name of the war is the address, and `ROOT` is the exception for `/`.

? An old application uses `javax.servlet`. Which Tomcat fits?
+ Tomcat 9
- Tomcat 10
- Tomcat 11
! From 10 on, the name is `jakarta.servlet`.

? What does Quarkus do differently from Spring Boot?
- It needs no JVM at all
+ It does much of the preparation during the build
- It is written in another language
! That gives a faster start. Without a JVM it runs only as a native image.

? Which setting makes a Java process end when its heap is full?
+ `-XX:+ExitOnOutOfMemoryError`
- `-XX:MaxRAMPercentage=75`
- `server.shutdown=graceful`
! Otherwise it may go on half dead.
```

## Common mistakes

- **`management.endpoints.web.exposure.include=*`** on a public port.
- **Building a jar per environment** instead of using variables.
- **The database in the liveness check.**
- **More copies without looking at the connections.**
- **Copying only `quarkus-run.jar`** and not the whole folder.

## In production

- **Startup probe:** our small service was ready after 3 seconds with a whole CPU. With a limit of a quarter CPU, the same start can take ten times as long. Measure with the limits of production.
- **Heap and copies:** two copies with 1 GiB each are mostly better than one with 2 GiB, because one can fail or be updated.
- **From Spring Boot 2 to 3:** version 3 needs Java 17 or newer and the new `jakarta` names. Do it in two steps that you can test alone: first raise Java, because 2.7 also runs on 17, and only then the framework.
  Three things fail **without a message**: settings with new names (`spring.redis.host` is now `spring.data.redis.host`, and the default `localhost` is taken), addresses with a slash at the end (`/orders/` now gives 404), and names of metrics on your dashboards. The library `spring-boot-properties-migrator`, added for a short time, prints the old settings at the start.
- **Versions:** a Spring Boot version gets free updates for a bit more than a year. Support for 3.5 ended in June 2026, and for 4.0 it ends in December 2026. Put this date into your list of services.

## The same idea in other languages

Settings by variables, a pool, health addresses and a clean stop exist everywhere. In ASP.NET Core the separator in variables is `__`. In [Go](/programming/go/32-databases/), the pool is a part of the standard library and has **no upper limit** by default. In [Python](/programming/python/27-databases/) and Ruby, each worker process has a pool of its own, so the multiplication has one more factor.

## Oral questions

1. *How do you configure a Spring Boot service in Kubernetes?* Strong answer: same image everywhere, variables from ConfigMap and Secret, the naming rule, precedence, profiles for behaviour. ([Settings from outside](#settings-from-outside))
2. *A database fault restarted all your services. How do you prevent it?* Strong answer: separate liveness and readiness, no database in liveness, timeouts. ([Actuator](#actuator-windows-into-the-service))
3. *How large should a connection pool be?* Strong answer: small, copies times pool against the limit of the database, look at slow queries first. ([The connection pool](#the-connection-pool))
4. *Jar or war?* Strong answer: who contains the server, image, one application per process, old software. ([War files and Tomcat](#war-files-and-tomcat))
5. *What does a native image give, and what does it cost?* Strong answer: start and memory against build time, top speed and surprises with classes loaded by name. ([Quarkus, Micronaut and native images](#quarkus-micronaut-and-native-images))

## Cheat sheet

| Task | How |
| --- | --- |
| Set the port | `SERVER_PORT=9000` |
| Set the database | `SPRING_DATASOURCE_URL`, `_USERNAME`, `_PASSWORD` |
| Choose a profile | `SPRING_PROFILES_ACTIVE=prod` |
| Pool size | `SPRING_DATASOURCE_HIKARI_MAXIMUMPOOLSIZE=5` |
| More log | `LOGGING_LEVEL_ROOT=DEBUG` (for a short time) |
| JSON log | `LOGGING_STRUCTURED_FORMAT_CONSOLE=ecs` |
| Behind a proxy | `SERVER_FORWARDHEADERSSTRATEGY=native` |
| Why does it not start? | Search `APPLICATION FAILED TO START`, then the last `Caused by:` |

## Primary sources

- [Spring Boot: externalized configuration](https://docs.spring.io/spring-boot/reference/features/external-config.html)
- [Spring Boot: Actuator endpoints and probes](https://docs.spring.io/spring-boot/reference/actuator/endpoints.html)
- [Spring Boot: efficient container images](https://docs.spring.io/spring-boot/reference/packaging/container-images/efficient-images.html)
- [HikariCP: about pool sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing)
- [Apache Tomcat 11](https://tomcat.apache.org/tomcat-11.0-doc/index.html) and the [migration tool for Jakarta EE](https://github.com/apache/tomcat-jakartaee-migration)
- [Quarkus: container first](https://quarkus.io/container-first/) and [GraalVM Native Image](https://www.graalvm.org/latest/reference-manual/native-image/)

```next
The stock system runs, with the right database, the right branch and honest health checks.
Three weeks later, at 11 p.m.: it is up, the port is open, the liveness check is green, and no page loads. Nothing in the log. A restart helps, for exactly two days. What is it doing in there?
/programming/deploying/06-java-troubleshooting/ | Look inside a running JVM
```
