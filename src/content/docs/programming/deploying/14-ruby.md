---
title: Ruby
description: Bundler, gems with native parts, Puma with processes and threads, Rails with its master key, assets, host checks and background jobs.
sidebar:
  order: 14
  label: Ruby and Rails
---

*Tested with Ruby 4.0.10, Rails 8.1.4 and Puma 8.2 in Docker 29.10.*

```story
The last small café takes reservations with a program in Ruby. Captain Ruben wrote it himself, and then bought a boat.
The program starts, thinks for a second, and says: "Missing encryption key to decrypt file with. **Ask your team for your master key.**"
"We are the team," says Lena. She writes to the captain. After nine days, a postcard arrives, with a picture of Bergen. On the back, in blue ink, stand 32 letters and numbers.
```

```guess
? One Ruby process has 4 threads and a machine with 4 CPUs. Four guests each start a calculation of half a second. When is everything ready?
- After half a second
+ After about two seconds
- Never
! Ruby lets only **one** thread of a process calculate at a time. The threads help with waiting, not with calculating. For more CPUs, you need more processes. Python has the same rule in its usual version.
```

## The basics first

**Ruby** is a language that wants to be pleasant for people. Most Ruby on servers is **Ruby on Rails**, a framework for web applications with a clear order: everything has its usual place. This helps you: if you know one Rails application, you know where to look in the next one.

The other names that you need:

```cards
parcel | Gem | A Ruby library
list | Bundler | The package manager: `Gemfile`, `Gemfile.lock`
server | Puma | The web server inside of the application
key | Master key | Opens the file with all other secrets
```

And one picture explains the performance of Ruby:

```scene
title One microphone for each process
t1 person 0,0 "Thread 1"
t2 person 0,2 "Thread 2"
g key 45,1 "GVL" "one microphone"
c chip 100,0 "CPU"
d db 100,2 "Database"
step To calculate, a thread needs the lock of the process, the **GVL** (*global VM lock*). Think of a microphone: only one can speak. | t1>g>c "calculates" blue | hi t1
step Thread 2 wants to calculate too, and must wait, even if three CPUs are free. | t2>g "waits" orange | hi t2
step When thread 1 asks the database, it puts the microphone down while it waits. | t1>d "question" green | hi d
step Now thread 2 may calculate. | t2>g>c "calculates" blue | hi t2
```

**Threads for waiting, processes for calculating.** All settings of Puma follow from this sentence.

:::tip[First visit?]
Do steps 1 to 4 of the [lab](#demo-lab). Then read [the master key](#the-master-key-and-its-file), because this is the usual reason why a Rails application does not start.
:::

## Why this matters

A company takes over a shop in Rails. Everything is in the repository: the code, the Dockerfile, even the passwords, encrypted. Only the key is missing. The old agency has closed, the laptop is sold. All passwords, for payments, mail and storage, must be made new, and nobody knows which ones there are.

A file `config/master.key` with 32 characters was worth two weeks of work. The lesson is not about Ruby: **ask for the keys on the first day.**

## Objectives

After this page you can:

- install gems in the right way, and solve problems with native ones
- explain and set processes and threads of Puma
- handle the master key and the secret key base
- write an image for a Rails application
- prepare assets, the database and background jobs
- explain a 403 with "Blocked host"

## Prerequisites

- [Container images](/programming/deploying/02-container-images/)
- [Running it well](/programming/deploying/03-running-well/)

## Mental model

```mermaid
flowchart LR
  N["Proxy"] --> M["Puma master"]
  M --> W1["Process 1<br/>3 threads"]
  M --> W2["Process 2<br/>3 threads"]
  W1 --> D[("Database")]
  W2 --> D
  W1 -->|"send mail later"| Q[("Queue<br/>database or Redis")]
  Q --> J["Job process<br/>Solid Queue or Sidekiq"]
```

A Rails application is usually **two** services from **one** image: the web part and the jobs. If you forget the second one, pages work, but no mail ever leaves the house.

## In depth

### Versions

| Version | State in December 2026 |
| --- | --- |
| Ruby 4.0 | Current, since December 2025 |
| Ruby 3.4 | Normal updates |
| Ruby 3.3 | Only security, expected until March 2027 |
| Ruby 3.2 and older | Ended |
| Rails 8.1 | Security updates until October 2027 |
| Rails 8.0 | Only security, until January 31, 2027 |
| Rails 7.2 and older | Ended |

A new Ruby appears each year **on December 25**. A project names its version in `.ruby-version` or in the `Gemfile`. If it does not fit: `Your Ruby version is 3.4.8, but your Gemfile specifies >= 4.0`.

**`cannot load such file -- csv`** after an update of Ruby: some parts of Ruby move out of it and become normal gems. The developers add `gem "csv"` to the `Gemfile`. The version before already warns.

**Older than 3.1?** Such a Ruby does not fit to the OpenSSL 3 of a current Debian. Put it on its own old image first (`ruby:2.6`), behind a wall, and update after that.

**A large update of Rails** goes in small steps, one version after the other: 7.1, 7.2, 8.0, 8.1. `bin/rails app:update` shows what changes in the settings. Some new behaviour is switched on only with `config.load_defaults 8.1`. Do this as a step of its own, because the form of cookies and cache can change with it. Old and new copies run side by side during an update, and both must be able to read them. Each Rails also wants certain Ruby versions. So look at the pair before each step, and change only one of the two at a time. Large teams keep a second `Gemfile` with the new version, and the pipeline tests both.

### Bundler and gems

| Command | What it does |
| --- | --- |
| `bundle install` | Installs the gems. By default, it may change `Gemfile.lock` |
| `bundle exec NAME` | Runs a program **with the versions of the lock file**. Without it, you may get another version, or "command not found" |
| `bundle outdated` | Shows newer versions |
| `bundle update --conservative NAME` | Raises only this one gem and writes the new version into `Gemfile.lock`. Only at the developer, never in an image |
| `bundle audit check --update` | Compares the lock file with a list of known weaknesses (the gem `bundler-audit`) |

In an image, Bundler gets its orders from variables:

| Variable | Meaning |
| --- | --- |
| `BUNDLE_DEPLOYMENT=1` | Obey the lock file, or stop. Like `npm ci` |
| `BUNDLE_WITHOUT=development` | Without the tools for developers. Several: `development:test` |
| `BUNDLE_PATH=/gems` | Where to install |

If you leave `BUNDLE_PATH` out, the place depends on the other variables: with `BUNDLE_DEPLOYMENT=1` it is `vendor/bundle` in your folder, without it `/usr/local/bundle` in the official image. So always set `BUNDLE_PATH`, and copy exactly this folder into the last stage.

**These variables must also be set at run time.** Otherwise, Bundler searches in another place and says `Could not find rails-8.1.4 in locally installed gems`.

**Native gems** have a part in C, for example `bcrypt`, `pg` (PostgreSQL) and `nokogiri`. Some bring finished files for your system. The others are compiled during the installation, and then you need a compiler:

- `Failed to build gem native extension`: there is no compiler, or a header file is missing. Use the image `ruby:4.0` for the build, not `-slim`. For `pg`, also `libpq-dev`.
- At run time, the library itself must be there: `libpq5` for `pg`.
- `Your bundle only supports platforms ["arm64-darwin"]`: the lock file was made on a Mac. Repair: `bundle lock --add-platform x86_64-linux`.

### Puma: processes and threads

| Setting (usual names in Rails) | Meaning | Default |
| --- | --- | --- |
| `RAILS_MAX_THREADS` | Threads in each process | 3 |
| `WEB_CONCURRENCY` | Number of processes | 1 or none |
| `PORT` | Port | 3000 |

These names come from `config/puma.rb`, so look there whether they are used.

- **Processes:** about one for each CPU that the container may use.
- **Threads:** 3 to 5. More only helps programs that wait a lot, and costs time for all others.
- **Memory:** a middle-sized Rails process needs 200 to 500 MB. They share a part of it, because Puma loads the program first and then divides itself (`preload_app!`). One trap: a connection that was opened **before** the division is then used by all processes at once, and their answers get mixed up. Rails takes care of the database. Other connections, for example to Redis, must be opened anew in each process (`before_worker_boot` in `config/puma.rb`).
- **A restart on a normal server:** SIGUSR1 replaces one process after the other, so nobody waits. This does not work together with `preload_app!`. SIGUSR2 loads everything anew, and the guests wait for that time. In Kubernetes you need neither, because new pods come.
- **`Terminating timed out worker`** in the log: a Puma process has not reported to its master for 60 seconds, because it could not run any Ruby code. Reasons: too little CPU (*throttled*), no memory, or a C library that does not let go. This is **not** a limit for long requests. For these, set time limits at the database and at each HTTP call, and take the gem `rack-timeout` as the last net.
- **Connections to the database:** processes × threads × containers. With 2 × 3 × 5, these are 30.

**Memory that grows slowly** is often not a leak, but holes in the memory (*fragmentation*) by the C library. The part of the C library that hands out memory is called the **allocator**. The usual remedy is another allocator, **jemalloc**:

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends libjemalloc2
ENV LD_PRELOAD=/usr/lib/x86_64-linux-gnu/libjemalloc.so.2
```

`LD_PRELOAD` says: load this library first, and use its functions. (On ARM, the folder is `aarch64-linux-gnu`.) The Dockerfile that Rails writes does this already. If the path is wrong, the program starts anyway, without jemalloc. So check it: `docker exec NAME grep -m1 jemalloc /proc/1/maps`. A simpler remedy is the variable `MALLOC_ARENA_MAX=2`. And if the memory climbs in the first hours and then stays at one level, it is no leak at all.

**YJIT** is a JIT compiler inside of Ruby. Rails switches it on in production by itself. It makes the program 15 to 30 percent faster and needs some more memory.

### The master key and its file

Rails keeps secrets **encrypted in the repository**:

```scene
title One key, one box
f file 0,1 "credentials.yml.enc" "in Git, encrypted"
k key 50,0 "master.key" "never in Git"
e gear 50,2 "RAILS_MASTER_KEY" "in production"
r run 100,1 "Rails" "opens the box"
step The file with the passwords is in Git. This is allowed, because nobody can read it. | f>r "encrypted" blue | hi f
step The developer has the key in the file `config/master.key`. `.gitignore` keeps it out of Git. | k>r "key" green | hi k
step On the server, you give the key as a variable. | e>r "key" green | hi e
```

| Situation | What you see |
| --- | --- |
| No key | It does not start. The message is ``Missing `secret_key_base` for 'production' environment``. If the developers have set `config.require_master_key = true`, as in our lab, it is `Missing encryption key to decrypt file with` |
| **Wrong key** | `InvalidMessage`. A usual Rails application does not start. A very small one, as in our lab, starts, and the first request gives error 500 |
| Key lost | Nobody can open the file again. Make a new one, see below |

Show or change the content: `bin/rails credentials:edit`.

**The key is lost for ever. What now?**

1. Write down **what** was in the box. The code tells you: `grep -rn 'credentials' app config lib` shows each name that somebody asks for.
2. Look first whether the old version is still running. If so, nothing is lost: `docker exec NAME printenv RAILS_MASTER_KEY` shows the key. If not, get new passwords and keys from each provider: database, mail, payment. **Leave the old ones valid** until the new version runs (after step 6), and only then switch them off.
3. On a computer with the project, put the old box away: `mv config/credentials.yml.enc /tmp/`.
4. Make a new box. The command needs an editor, and `EDITOR` names it. If there is no key, it makes a new one in `config/master.key`:

   ```bash norun
   EDITOR=nano bin/rails credentials:edit
   ```

5. Write the new values into it, save, and commit only the file with `.enc`.
6. Put the new key into the secret store of the company, and give it to production as `RAILS_MASTER_KEY`. All users must log in again, because the `secret_key_base` is new too.

In the box is also the **`secret_key_base`**. Rails protects the cookies with it. It must be the same in all copies. If it changes, everybody is logged out. An application without a credentials file wants it as `SECRET_KEY_BASE`.

**For the build** (`assets:precompile`), Rails would also ask for the key. Do not give it. `SECRET_KEY_BASE_DUMMY=1` is made for this: Rails takes a throw-away value.

### What a Rails application needs

```scene
title One image, four moments
b parcel 0,1 "Build" "assets:precompile"
d gear 33,1 "Once" "db:prepare"
w server 70,0 "Web" "puma"
j server 70,2 "Jobs" "bin/jobs"
q db 100,1 "Database"
step **In the build,** styles and scripts become finished files. No key and no database are needed. | | hi b
step **Before the new version starts,** one container changes the tables and ends. | b>d "same image" blue ; d>q "changes" orange | hi d
step **The web part** starts from the same image. | b>w "same image" blue ; w>q "" green | hi w
step **The jobs** start from the same image too, with another command. This is the one that people forget. | b>j "same image" blue ; j>q "" green | hi j
```

| Step | Command | When |
| --- | --- | --- |
| Build styles, scripts and pictures | `SECRET_KEY_BASE_DUMMY=1 bin/rails assets:precompile` | In the build |
| Prepare the database | `bin/rails db:prepare` | Before the new version starts. Creates it, or runs the open migrations |
| Web | `bin/rails server`, or `bundle exec puma` | Always |
| Jobs | `bin/jobs` (Solid Queue), or `bundle exec sidekiq` | Always, as an own service |

**Does the build need Node.js?** Look into the project. With *import maps* and *Propshaft*: no. With a `package.json`, or with the gems `terser` or `uglifier`: yes, but only in the build stage.

:::danger[db:schema:load is not a migration]
`bin/rails db:schema:load` makes all tables **new** from `db/schema.rb`. This is quick for an empty database, and it deletes the data of a filled one. `db:migrate` runs only the open changes. Rails refuses the dangerous commands in production with `ProtectedEnvironmentsError`. Then check where you are connected, and do not switch this protection off.
:::

Our lab application is too small for this: it has no database, no jobs and no styles. For a usual one, these lines come into the build stage, after `bundle install`, and the result goes into the last stage:

```dockerfile
COPY . .
RUN SECRET_KEY_BASE_DUMMY=1 bin/rails assets:precompile

FROM ruby:4.0-slim
# ... as in the lab ...
COPY --from=build /app /app
```

And then the same image is started three times:

```bash norun
docker run --rm --env-file prod.env shop bin/rails db:prepare
docker run -d --name web --env-file prod.env -p 3000:3000 shop
docker run -d --name jobs --env-file prod.env shop bin/jobs
```

- `RAILS_ENV=production` must be set. The default is `development`.
- **The finished files** lie in `public/assets`, with a hash in each name, so browsers may keep them for a year. Somebody must hand them out: Puma itself, nginx or a CDN. Pages without any style mean that nobody does it. Older Rails needs `RAILS_SERVE_STATIC_FILES=1`.
- **It works in development and fails at the start in production:** in production, Rails loads **all** files at the start. If the name of a file does not fit the class in it, there is a `Zeitwerk::NameError`. `bin/rails zeitwerk:check` in the pipeline finds it early.
- **Several copies start at the same time?** Rails puts a lock on the database, so the migrations run only once. The others do not wait. They stop with `ConcurrentMigrationError` and must be started again. It is better to have an own step for it.
- **A column goes away.** Rails learns the columns of each table at the start. So a running process can still name a column that no line of the code uses. Three releases: first `self.ignored_columns += ["nickname"]` in the model, for web **and** jobs. The next one deletes the column. A later one removes the line.
- **An index on a large table** locks it, and nobody can write for minutes. In PostgreSQL, Rails can build it beside the normal work: `disable_ddl_transaction!` in the migration, and `add_index :orders, :customer_id, algorithm: :concurrently`. If this breaks off, a broken index stays behind, and must be deleted first.
- **`bin/docker-entrypoint`**: Rails makes a Dockerfile and this script by itself. It runs `db:prepare` when the server starts. The Dockerfile of Rails 8 also starts `bin/thrust` before Puma: a small proxy on port 80 that compresses and caches files. Behind an ingress and a CDN you can leave it out.
- **`tmp/cache` of Bootsnap:** translated Ruby files for a quicker start. Fill it in the build with `bundle exec bootsnap precompile app/ lib/`. An empty volume over `tmp` hides it again.
- **The health check** is `/up`. It only says "the program has started", nothing about the database.
- **Solid Queue, Solid Cache, Solid Cable:** since Rails 8, jobs, cache and messages can live in the database. So a new application may have no Redis at all. That is one system less to run, and a job is saved together with the data that it belongs to. Sidekiq with Redis can do many more jobs per second.

### Host names and HTTPS

Rails can check the name in the address. This protects against requests with a false name, which could otherwise get into links and mails. If `config.hosts` is set and the name is not in it, the answer is **403**, with `Blocked host` in the log. This happens with a new domain name, and with health checks that use the IP address.

`config.force_ssl = true` sends every HTTP request to HTTPS. Behind a proxy that ends HTTPS, Rails must believe it, or you get an **endless circle**: "too many redirects". The proxy sends `X-Forwarded-Proto: https`, or the developers set `config.assume_ssl = true`.

### Other ways to run Ruby

| You see | It is |
| --- | --- |
| `config.ru` and no folder `config/` | A small application, for example with **Sinatra**. `config.ru` is the common start file of all Ruby web programs |
| Unicorn, Passenger | Older web servers. Unicorn has only processes, one request for each |
| Capistrano (`Capfile`) | The old way: copies releases over SSH, and switches a link. `releases/` has one folder for each version, `current` is the link, `shared/` has logs, uploads and settings |
| **Kamal** (`config/deploy.yml`) | The new way from the makers of Rails: containers on normal servers, over SSH. It starts the new container, asks its health address, and then its proxy switches over. If a whole server dies, nobody moves the containers |
| `Procfile` | The way of Heroku: one line for each service, for example `web:` and `worker:` |

## Worked example

**Problem:** the reservation page is slow at noon. The container has a limit of 4 CPUs. `docker stats` never shows more than 100 percent.

1. **Exactly 100 percent** is suspicious. This is one CPU. The program would like to have more, and cannot.
2. **Why?** The log at the start says `Puma starting in single mode`. So one process, and one microphone.
3. More threads? No. They would wait for the same microphone.
4. You set `WEB_CONCURRENCY=4`, and look at the memory: 280 MB before, 720 MB after. The limit is 1 GB. It fits.
5. Connections: before 1 × 3, now 4 × 3 = 12 for each container. With 3 containers, 36. PostgreSQL allows 100. Good.
6. At noon, the CPU goes up to 310 percent, and the page is fast.

If the CPU had been at 10 percent, the answer would have been another one: then the threads wait for something, and more of them, or a faster database, would help.

**One reason for slow pages comes again and again, in every language: N+1.** The page shows 200 reservations. The program asks for the list once, and then asks 200 times for the name of each guest. Each question takes only one millisecond, so no slow query appears in the log of the database. But in a trace you see a long row of small ones. No larger server helps. The developers load all names with one question (`includes(:guest)` in Rails).

## Demo lab

Files are in
[`labs/programming/deploying/14-ruby`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/14-ruby).

```bash norun
cd ~/learn/labs/programming/deploying/14-ruby
./setup.sh
```

`booking/` is a very small Rails application without a database. `postcard.txt` is the card of the captain.

**1. Read the Dockerfile.** Everything in it is known to you:

```bash
cat booking/Dockerfile
```

```text
FROM ruby:4.0 AS build
WORKDIR /app
ENV BUNDLE_DEPLOYMENT=1 BUNDLE_WITHOUT=development BUNDLE_PATH=/gems
COPY Gemfile Gemfile.lock ./
RUN bundle install

FROM ruby:4.0-slim
WORKDIR /app
ENV RAILS_ENV=production BUNDLE_DEPLOYMENT=1 BUNDLE_WITHOUT=development BUNDLE_PATH=/gems
RUN useradd --create-home rails
COPY --from=build /gems /gems
COPY . .
USER rails
EXPOSE 3000
CMD ["bundle", "exec", "puma", "-C", "config/puma.rb"]
```

**2. Start it without a key, and with a wrong one.**

```bash
docker run --rm booking 2>&1 | grep key
docker run -d --name booking -p 8150:3000 -e RAILS_MASTER_KEY=00000000000000000000000000000000 booking
sleep 4
curl -s -o /dev/null -w 'status %{http_code}\n' http://localhost:8150/
docker logs booking 2>&1 | grep -m1 -o 'ActiveSupport.*'
docker rm -f booking
```

```text
Missing encryption key to decrypt file with. Ask your team for your master key and write it to /app/config/master.key or put it in the ENV['RAILS_MASTER_KEY'].
2086d2edb53ef85941ecd81f938ba359ce8a24111f287320c0ff008ec7e15252
status 500
ActiveSupport::MessageEncryptor::InvalidMessage: AEAD authentication tag verification failed>
booking
```

Without a key, it refuses. With a wrong key, this very small application looks healthy until the first request. A usual, larger one reads its box at the start and stops there with the same `InvalidMessage`.

**3. Read the postcard.** `grep -E` finds the line that has exactly 32 characters of the digits 0 to 9 and the letters a to f:

```bash
KEY=$(grep -E '^[0-9a-f]{32}$' postcard.txt)
docker run -d --name booking -p 8150:3000 -e RAILS_MASTER_KEY=$KEY booking
sleep 4
curl -s http://localhost:8150/
docker logs booking | head -8
```

```text
3fb6c6ec270ec5e40412c3c770851a156f831b2dcc81135c8f83e6debac67dbd
Blue Cup tables, Ruby 4.0.10, Rails 8.1.4.1, owner: Captain Ruben
Puma starting in single mode...
* Puma version: 8.2.1 ("Windows 96")
* Ruby version: ruby 4.0.10 (2026-11-19 revision a704b7cd95) +PRISM [x86_64-linux]
*  Min threads: 3
*  Max threads: 3
*  Environment: production
*          PID: 1
* Listening on http://0.0.0.0:3000
```

The name of the owner was in the encrypted box. In the log, `Min threads` and `Max threads` are the same, so the number of threads is fixed. `+PRISM` is only the name of the part that reads the Ruby text.

**4. One microphone.** `/slow` waits one second, `/work` calculates. `ask.sh` sends several requests at once. First six that wait, with three threads:

```bash
./ask.sh 6 /slow
./ask.sh 1 /work
./ask.sh 4 /work
```

```text
      6 waited in process 1
finished after 2.0 seconds
      1 calculated in process 1
finished after 0.5 seconds
      4 calculated in process 1
finished after 1.7 seconds
```

Waiting works in threes. But four calculations take four times as long as one, although there are three threads and more than one CPU. Now four processes:

```bash
docker rm -f booking
docker run -d --name booking -p 8150:3000 -e RAILS_MASTER_KEY=$KEY -e WEB_CONCURRENCY=4 booking
sleep 4
./ask.sh 4 /work
docker top booking -o pid,rss,args
```

```text
booking
bf998640f4d441510b4bffb70e17fc26914cf5251261f645250cf03dedca052d
      1 calculated in process 12
      1 calculated in process 16
      1 calculated in process 22
      1 calculated in process 8
finished after 0.8 seconds
PID                 RSS                 COMMAND
17023               72084               puma 8.2.1 (tcp://0.0.0.0:3000) [app]
17052               66400               puma: cluster worker 0: 1 [app]
17056               66424               puma: cluster worker 1: 1 [app]
17060               66452               puma: cluster worker 2: 1 [app]
17066               66464               puma: cluster worker 3: 1 [app]
```

Twice as fast on our machine, whose 4 CPUs also had other work.

`docker top` shows the processes, and `-o` chooses the columns. There are **five** lines for four workers: the first one is the master, which only starts and watches the others. The numbers in `PID` are the ones of your computer. Inside of the container, the same processes have small numbers, such as 8 and 12. In `cluster worker 0: 1`, the 0 is the number of the worker, and the 1 is the process number of its master in the container. `RSS` is the memory in KB. A part of it is shared, so the sum is too high.

**5. A blocked host.** The program only accepts the name `booking.example.com`:

```bash
docker rm -f booking
docker run -d --name booking -p 8150:3000 -e RAILS_MASTER_KEY=$KEY -e ALLOWED_HOST=booking.example.com booking
sleep 4
curl -s -o /dev/null -w 'status %{http_code}\n' http://localhost:8150/
curl -s -H 'Host: booking.example.com' http://localhost:8150/
curl -s http://localhost:8150/up
docker logs booking 2>&1 | grep -o 'Blocked.*'
```

```text
booking
6647d9b595570f6cb0c739ca6ef70dd694138801670567ec608128cb5228ef38
status 403
Blue Cup tables, Ruby 4.0.10, Rails 8.1.4.1, owner: Captain Ruben
ok
Blocked hosts: localhost:8150
```

`-H 'Host: ...'` claims another name. The developers have excluded `/up` from the check, so that health checks work over the IP address.

**6. Stop it.**

```bash
docker stop booking
docker logs booking 2>&1 | tail -2
docker inspect -f 'exit code {{.State.ExitCode}}' booking
```

```text
booking
Completed 200 OK in 0ms (Views: 0.3ms | GC: 0.0ms)
- Gracefully stopping, waiting for requests to finish
exit code 143
```

Puma finishes the running requests and then reports 143, "ended by SIGTERM". For Ruby, this is a clean end.

**7. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What is the GVL?
2. What does `bundle exec` do?
3. Which two services does a usual Rails application consist of?

**Apply**

4. A container has 2 CPUs and 1.5 GB. One process needs 350 MB. What do you set for `WEB_CONCURRENCY`?
5. 3 processes, 5 threads, 6 containers. How many connections to the database are possible?
6. Write the command for building the assets without the real key.

**Troubleshoot**

7. `Failed to build gem native extension` in the pipeline. The Dockerfile begins with `FROM ruby:4.0-slim AS build`. What do you change?
8. The page says "too many redirects". Rails is behind a load balancer that ends HTTPS. Explain the circle.
9. All pages work, but nobody gets the mail with the confirmation. What do you check?

**Design**

10. The master key is in a note on the wall. Suggest a better place, and a plan for the day when it gets lost.
11. A team wants `db:prepare` at the start of each of 8 containers. What do you say?
12. You take over an unknown Rails application. Write down the first five things that you ask for or look at.

<details>
<summary>Solutions</summary>

1. A lock in each Ruby process. Only the thread that has it can run Ruby code.
2. It runs a program with exactly the gem versions of `Gemfile.lock`.
3. The web server and the process for background jobs.
4. 2: one for each CPU. Memory would allow 4, but two CPUs can only drive two at a time.
5. 90
6. `SECRET_KEY_BASE_DUMMY=1 bin/rails assets:precompile`
7. `FROM ruby:4.0 AS build`. This image has a compiler. The last stage stays `slim`.
8. The user comes with HTTPS. The load balancer passes it on as HTTP. Rails sees HTTP and sends the user to HTTPS. And again. Solution: `X-Forwarded-Proto: https` from the load balancer, or `config.assume_ssl`.
9. Whether the job process runs (`bin/jobs` or Sidekiq), and whether its queue grows.
10. In the secret store of the company, with a second person who can reach it. Plan: a list of all secrets in the box, and for each one how to make a new one.
11. It works only halfway: the database has a lock, one container makes the changes, and the others may stop with an error and start again. But the start gets slower, the web program needs rights to change tables, and a failed migration stops all copies. Better: an own step before the update.
12. For example: the master key, the versions of Ruby and Rails, the database with its backup, the service for the jobs, `config/puma.rb`, and the last deployment, how it was done and by whom.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "I wanted a smaller image. Now it does not build. And when it builds, the page on port 8151 does not come."

There are three faults, one in `broken/Dockerfile` and two in `broken/start.sh`. It is right when the page shows the name of the owner.

```bash norun
docker build -t booking:broken broken
./broken/start.sh; sleep 4
curl -s -w 'status %{http_code}\n' http://localhost:8151/; docker logs broken 2>&1 | tail -3
```

<details>
<summary>Solution</summary>

1. `Failed to build gem native extension`, and above it, something about a compiler that is missing. The build stage uses `ruby:4.0-slim`. Write `ruby:4.0`. The last stage stays slim, so the image stays small.
2. `Missing encryption key`. A key is there, but the name of the variable is wrong: `RAILS_MASTERKEY` instead of `RAILS_MASTER_KEY`.
3. Status 403, and in the log `Blocked hosts: localhost:8151`. `ALLOWED_HOST` allows only `booking.example.com`. Write `-e ALLOWED_HOST=localhost`, or leave the option out.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A Ruby process with 5 threads calculates. How many CPUs can it use at most for Ruby code? Type the number.
= 1
! The GVL allows one thread at a time.

? For which work do more threads help?
- Calculating
+ Waiting for the database
- Starting the program
! While it waits, a thread gives the lock away.

? Which variable sets the number of processes in most Rails applications? Type it.
= WEB_CONCURRENCY
! `RAILS_MAX_THREADS` is for the threads.

? Rails starts, but the first request gives 500 with `InvalidMessage`. What is wrong?
- The database is missing
+ The master key is the wrong one
- The port is closed
! Without any key, it would not have started.

? May `credentials.yml.enc` be in Git?
+ Yes, it is encrypted
- No, never
! The key `master.key` must not be there.

? `Failed to build gem native extension`. What is usually missing?
- The master key
+ A compiler or a header file
- Memory
! Use the full image in the build stage.

? Type the word that you write before a command, so that the gem versions of the lock file are used (two words).
= bundle exec
! For example `bundle exec puma`.

? The page answers 403, and the log says `Blocked host`. What do you change?
- The password
+ The list of allowed host names
- The number of threads
! `config.hosts`.

? Pages work, but no mails are sent. Which part is probably not running?
- Puma
+ The process for background jobs
- The assets
! `bin/jobs` or Sidekiq.

? What does `SECRET_KEY_BASE_DUMMY=1` do?
+ Lets Rails build assets without the real secret
- Makes cookies safer
- Deletes the key
! Only for the build, never for running.
```

## Common mistakes

- **One process in a container with 4 CPUs.**
- **The master key in the image**, or as a build argument. It stays in the history of the image.
- **Forgetting the job process**, or running an old version of it beside a new web part.
- **A health check without a `Host` name** that Rails accepts.
- **`RAILS_ENV` not set.** Then Rails starts in the mode for developers: slow, and with long error pages.

## In production

- **Logs** should go to the output of the container. New applications do it. In old ones, `RAILS_LOG_TO_STDOUT=1` helps, or the log fills the file `log/production.log`.
- **How long did the guest wait before Rails began?** The proxy writes the time of arrival into the header `X-Request-Start`. The difference is the waiting time for a free thread.
- **Puma has a control port** (`activate_control_app`) with numbers such as `backlog`, the number of waiting requests. This is the best number for an alarm. `pool_capacity` says how many threads are free. At 0, nobody is.
- **`idle in transaction`** in the list of the database (`pg_stat_activity`): the program has begun a change and now does something else, for example it calls the bank. During this time, it holds a connection and locks. The call belongs outside of the transaction. As a net, PostgreSQL can end such sessions: `idle_in_transaction_session_timeout`.
- **Sidekiq** gets SIGTERM and has 25 seconds to finish its jobs. After that, it puts them back into Redis. So give it at least 30 seconds. Its web page shows all jobs with their data, and everybody can delete them there. It has **no login** of its own, so open it only for administrators.
- **A failed job** is not lost. Sidekiq tries it again with longer and longer pauses, 25 times in about three weeks. Then it goes to the *dead* list, from where you can start it by hand. This also means: a job can meet a **newer** program than the one that made it. So developers add a new argument first as optional, and send it only in the next version.
- **Redis for jobs must never throw anything away:** `maxmemory-policy noeviction`. For a cache, the opposite is right (`allkeys-lru`). So use two of them. With one Redis for both, jobs disappear silently when the memory is full.

## The same idea in other languages

- **One lock for each process:** the GIL of [Python](/programming/python/28-threads/) is the same thing, and Gunicorn has the same settings for processes and threads. [Node.js](/programming/deploying/10-nodejs-production/) has one thread from the beginning. [Java](/programming/deploying/04-java-basics/), .NET and [Go](/programming/go/) use all CPUs with one process.
- **A secret that all copies share:** the data protection keys of [.NET](/programming/deploying/08-dotnet-production/), `APP_KEY` of [Laravel](/programming/deploying/13-php/).
- **Compiler in the build stage only:** the same for native modules in [Node.js](/programming/deploying/09-nodejs-basics/) and for packages in Python.

## Oral questions

1. *How do you choose processes and threads for Puma?* Strong answer: the lock, CPUs, memory, database connections. ([Puma](#puma-processes-and-threads))
2. *How does Rails store secrets?* Strong answer: encrypted file in Git, key outside, what happens if it is missing, wrong or lost. ([The master key](#the-master-key-and-its-file))
3. *What belongs to a complete deployment of a Rails application?* Strong answer: assets, database, web, jobs, one image. ([What a Rails application needs](#what-a-rails-application-needs))
4. *A gem does not install in the image. What do you think of?* Strong answer: native part, compiler, headers, platform in the lock file. ([Bundler and gems](#bundler-and-gems))
5. *Where do endless redirects come from?* Strong answer: `force_ssl`, HTTPS ended before, the forwarded header. ([Host names and HTTPS](#host-names-and-https))

## Cheat sheet

| Task | Command |
| --- | --- |
| Install exactly | `BUNDLE_DEPLOYMENT=1 bundle install` |
| Assets | `SECRET_KEY_BASE_DUMMY=1 bin/rails assets:precompile` |
| Database | `bin/rails db:prepare` |
| Which migrations are open? | `bin/rails db:migrate:status` |
| Web | `bundle exec puma -C config/puma.rb` |
| Jobs | `bin/jobs` or `bundle exec sidekiq` |
| Edit secrets | `bin/rails credentials:edit` |
| Health | `GET /up` |

| Sign | First thought |
| --- | --- |
| `Missing encryption key`, or ``Missing `secret_key_base` `` | `RAILS_MASTER_KEY` (or `SECRET_KEY_BASE`) |
| 500 with `InvalidMessage` | Wrong key |
| `Failed to build gem native extension` | Compiler, headers |
| `Could not find ... in locally installed gems` | `BUNDLE_PATH` or `BUNDLE_WITHOUT` differ |
| 403, `Blocked host` | `config.hosts` |
| 100 percent CPU and not more | One process |

## Primary sources

- [Ruby maintenance branches](https://www.ruby-lang.org/en/downloads/branches/)
- [Rails: tuning performance for deployment](https://guides.rubyonrails.org/tuning_performance_for_deployment.html)
- [Rails: security guide, credentials](https://guides.rubyonrails.org/security.html#environmental-security)
- [Puma: deployment](https://puma.io/puma/file.deployment.html)
- [Bundler: how to deploy](https://bundler.io/guides/deploying.html)

```next
The tables can be booked again. Lena has put the key into the secret store, and the postcard on the wall, with the back side to the wall.
Now only one machine is left: the grey box under the counter that weighs the coffee. Its program has no runtime, no package manager, and no lock file. It has one file of 17 KB, and it says: `No such file or directory`. The file is there. You can see it.
/programming/deploying/15-c-and-cpp/ | C and C++
```
