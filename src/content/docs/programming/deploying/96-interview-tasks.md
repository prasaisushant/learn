---
title: Interview tasks
description: "Ten practical tasks as in a technical interview: write a Dockerfile, read errors, repair Java, PHP, Node.js and nginx, write a pipeline and a Deployment, plan a move. Each with a full solution, six with an automatic test."
sidebar:
  label: Interview tasks
  order: 96
---

*Tested with Docker 29.10. We ran the setup, the test and the solution of tasks 1, 3, 4, 5, 6 and 8. The file of task 9 was accepted by Kubernetes 1.37.4. The workflow of task 7 was not run.*

In many interviews, you do not only talk. You get a broken service or an empty file, and 15 to 45 minutes. Here are ten such tasks. They become harder from top to bottom.

| | Task | Subject | Level | Time |
| --- | --- | --- | --- | --- |
| 1 | Pack an unknown service | Dockerfile, Node.js | Basic | 20 min |
| 2 | Eight errors, eight reasons | All languages | Basic | 10 min |
| 3 | A page on every address | React, nginx | Intermediate | 20 min |
| 4 | The station café says 502 | PHP | Intermediate | 20 min |
| 5 | Killed at the start | Java | Intermediate | 25 min |
| 6 | The lost payment | Signals | Intermediate | 20 min |
| 7 | Write a pipeline | CI/CD | Intermediate | 30 min |
| 8 | Twelve guests at once | Performance | Advanced | 25 min |
| 9 | Write a Deployment | Kubernetes | Advanced | 30 min |
| 10 | Move an old application | Design | Advanced | 45 min |

## How it works

You need Docker and the [lab files](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/96-interview-tasks). The number is the number of the task:

```bash norun
cd ~/learn/labs/programming/deploying/96-interview-tasks
./setup.sh 1
./check.sh 1
./teardown.sh
```

`setup.sh` copies the task into `work/1`, and there you change the files. `check.sh` tests your solution, as often as you like. `teardown.sh` removes everything, also your solutions.

**What counts in an interview?** Speak while you work. Look **before** you change anything. Change **one** thing at a time. And at the end, prove that it works, and name one thing that you would do better with more time.

## Task 1: pack an unknown service

**Goal.** Write a good Dockerfile for a repository that you have never seen.

**Setup.** `./setup.sh 1`

**Your task.** `work/1` contains a small service, and nobody has ever put it into a container. Write a `Dockerfile` and what else belongs to it. Requirements of the company:

- normal user, only what is needed at run time, no tests, no development packages
- nothing secret in the image (look at all files, `ls -a`)
- it stops cleanly
- after a change in the source, the packages are not installed again

**How to check.** `./check.sh 1`

<details>
<summary>Show the solution</summary>

Look first: `package.json` (Node.js 24 or newer, start with `node server.js`, one package, one more for development), a lock file, a folder `test`, and `.env` with a password. In `server.js`, you see `CAFE` as a necessary variable, and a handler for SIGTERM.

`work/1/Dockerfile`:

```dockerfile
FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY server.js ./
USER node
CMD ["node", "server.js"]
```

`work/1/.dockerignore`:

```text
.env
node_modules
```

- `COPY server.js` instead of `COPY . .`: only what you name can get in. The tests and `.env` stay outside.
- The two package files come first, so a change in `server.js` does not touch the installation.
- `CMD` in brackets, with `node` directly. So the signal arrives.
- One stage is enough here, because nothing is compiled.

**What the interviewer wants to see:** you have looked for the settings in the source, and you have mentioned the password in `.env`: it does not belong into the repository either, and it must be changed.

</details>

## Task 2: eight errors, eight reasons

**Goal.** Recognise the language and the reason from one line.

**Your task.** No computer. For each line, say aloud: which language or tool, what is wrong, what do you do first?

1. `Error: Cannot find module 'express'`
2. `java.lang.UnsupportedClassVersionError: ... class file version 69.0 ... up to 65.0`
3. `You must install or update .NET to run this application.`
4. `PHP Fatal error: Uncaught Error: Class "Redis" not found`
5. `exec ./scale: no such file or directory`, and the file is there
6. `Could not find rake-13.3.0 in locally installed gems`
7. `FATAL: password authentication failed for user "app"`
8. `FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory`

<details>
<summary>Show the solution</summary>

| | Language | Reason | First step |
| --- | --- | --- | --- |
| 1 | Node.js | The packages are not in the image, or `node_modules` was not copied to the last stage | `ls node_modules` in the image |
| 2 | Java | Built with Java 25 (69), runs on 21 (65) | Newer runtime in the last stage |
| 3 | .NET | The runtime is missing or has another major version | Read the next lines: they name the wanted and the found version. Often `runtime` instead of `aspnet` was taken as the base image |
| 4 | PHP | The extension `redis` is not installed. It is not a Composer package | `php -m` in the image |
| 5 | C, C++, Rust | The loader is missing: built for glibc, runs on Alpine, or the other way round | `file scale` |
| 6 | Ruby | `bundle install` was not run in this image, or into another folder | `bundle env`, look at `BUNDLE_PATH` |
| 7 | PostgreSQL, **not** the application | Wrong password or user. The network is good, since it has answered | Which Secret does the pod really have? |
| 8 | Node.js | The heap has reached its own limit, exit code 134, or 139 if Node.js is process 1 in the container. It is not the limit of the container (137) | Is it a leak or simply too small? |

**What the interviewer wants to see:** number 7. A good answer also says what is **not** broken.

</details>

## Task 3: a page on every address

**Goal.** Serve a React application correctly.

**Setup.** `./setup.sh 3`. The page is at http://localhost:8203.

**Your task.** In `work/3/dist` is a finished build. The start page works, but a reload at `/menu/cakes` gives an error. Change `nginx.conf`, and start again with `work/3/run.sh`:

- each address of the application shows the page, with the code 200
- a file that is missing in `/assets` gives an honest 404
- files in `/assets` may be cached for one year, and the page itself must always be checked again

**How to check.** `./check.sh 3`

<details>
<summary>Show the solution</summary>

```nginx
server {
  listen 80;
  root /usr/share/nginx/html;

  location / {
    try_files $uri /index.html;
    add_header Cache-Control "no-cache";
  }

  location /assets/ {
    try_files $uri =404;
    add_header Cache-Control "public, max-age=31536000, immutable";
  }
}
```

- `try_files $uri /index.html` takes the file, and if there is none, the page. The JavaScript in it then reads the address.
- `/assets/` has its own rule. Without it, a missing JavaScript file would be answered with HTML and code 200, and the browser would say `Unexpected token '<'`.
- The year is safe, because the name contains a hash. New content has a new name. `no-cache` means "ask first", not "do not store".

**What the interviewer wants to see:** you explain why the 404 for assets is important. See [React and other frontends](/programming/deploying/11-react/).

</details>

## Task 4: the station café says 502

**Goal.** Repair the connection between nginx and PHP-FPM.

**Setup.** `./setup.sh 4`. The page is at http://localhost:8204.

**Your task.** It should say "Tables free: 7". The PHP file is good. Change `nginx.conf` or `compose.yaml` in `work/4`.

**How to check.** `./check.sh 4`

<details>
<summary>Show the solution</summary>

Begin with the log of the web server:

```bash norun
cd work/4
docker compose -p task4 logs web
```

(`-p task4` is the name of the project under which `setup.sh` has started the containers. Without it, Compose uses the name of the folder and finds nothing.)

`connect() failed (111: Connection refused) while connecting to upstream`. nginx calls `127.0.0.1:9000`. But in a container, this is the container itself, and PHP runs in the other one. Its name is `php`:

```nginx
fastcgi_pass php:9000;
```

```bash norun
docker compose -p task4 restart web
```

Now the answer is `File not found.` This is progress: PHP-FPM is reached, but does not find the file. nginx sends the path `/srv/site/index.php`, and in the PHP container, the folder is at `/var/www/html`. Both must be equal. In `compose.yaml`, for `php`:

```yaml
    volumes:
      - ./site:/srv/site:ro
```

```bash norun
docker compose -p task4 up -d
docker compose -p task4 restart web
```

The restart of nginx is needed because it has looked up the address of `php` only once, and the new container can have another one.

**What the interviewer wants to see:** you read the **new** error after the first repair, instead of trying the first repair again.

</details>

## Task 5: killed at the start

**Goal.** Set the memory of a Java service.

**Setup.** `./setup.sh 5`

**Your task.** The service is dead after some seconds. It gets 512 MB, and more is not possible. Change the `Dockerfile` in `work/5` (not `run.sh`), so that it survives 300 orders. If the service gets 1 GB one day, nobody should have to change your file. Start with `work/5/run.sh`.

**How to check.** `./check.sh 5`

<details>
<summary>Show the solution</summary>

`Exited (137)`: killed from outside. The start command wants a heap of 2 GB, in a box of 512 MB, and `AlwaysPreTouch` really uses all of it at the start.

```dockerfile
CMD ["java", "-XX:MaxRAMPercentage=70", "Main"]
```

Now the heap may have about 350 MB, and the rest is for threads, code and buffers. The percentage grows with the limit.

If you remove only the two options, the service also lives, but the heap is a quarter of the limit, 128 MB. The check says no: three quarters of the memory would be paid for and not used.

**What the interviewer wants to see:** you know that heap and memory of the process are not the same. A good addition: `-XX:+ExitOnOutOfMemoryError`, and an alarm for the time of the garbage collection.

</details>

## Task 6: the lost payment

**Goal.** Make a service stop cleanly.

**Setup.** `./setup.sh 6`. The cash desk is at http://localhost:8206. After a change, `work/6/run.sh` builds and starts it again.

**Your task.** A payment needs three seconds. At each update, `docker stop` needs ten seconds, and longer payments are lost. The developer says: "I have a handler for SIGTERM, look into `server.js`!" This is true. Find the reason in `work/6`, without changing `server.js`. The time zone in `start.sh` must stay.

**How to check.** `./check.sh 6`

<details>
<summary>Show the solution</summary>

Who is process 1?

```bash norun
docker top task6
time docker stop task6
```

You see `/bin/sh -c ./start.sh`, then `/bin/sh ./start.sh`, and only then `node server.js`. SIGTERM goes to the first one, and a shell does not pass it on. After ten seconds, everything is killed.

Two changes. In the `Dockerfile`, the form with brackets, without a shell around it:

```dockerfile
CMD ["./start.sh"]
```

In `start.sh`, let node take the place of the shell:

```bash
#!/bin/sh
echo "Starting the cash desk"
export TZ=Europe/Oslo
exec node server.js
```

The last `echo` never comes now, since the shell does not exist any more. So it can go.

Start it again with `work/6/run.sh` and repeat both commands: one process, and the stop takes no longer than an open payment.

**What the interviewer wants to see:** the word `exec`, and that you checked with `docker top` instead of arguing with the developer.

</details>

## Task 7: write a pipeline

**Goal.** From an empty file to a safe pipeline.

**Your task.** Write a workflow for GitHub Actions (or for the system that you know) for a Java service with Maven and a Dockerfile. Requirements:

- each pull request: tests, no access to secrets, no image is pushed
- each commit on `main`: tests, image to `ghcr.io`, deployment to the test stage
- production: the same image, after a person has said yes
- a second run needs less time than the first one

`./deploy.sh STAGE IMAGE` is already in the repository.

<details>
<summary>Show the solution</summary>

```yaml
name: deliver
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: 25
          cache: maven
      - run: ./mvnw -B verify

  image:
    needs: check
    if: github.event_name == 'push'
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    permissions:
      contents: read
      packages: write
    outputs:
      digest: ${{ steps.build.outputs.digest }}
    steps:
      - uses: actions/checkout@v7
      - uses: docker/setup-buildx-action@v4
      - uses: docker/login-action@v4
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - id: build
        uses: docker/build-push-action@v7
        with:
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  test-stage:
    needs: image
    runs-on: [self-hosted, shop]
    environment: test
    concurrency: deploy-test
    permissions: { contents: read, packages: read }
    steps:
      - uses: actions/checkout@v7
      - uses: docker/login-action@v4
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - run: ./deploy.sh test "ghcr.io/${{ github.repository }}@${{ needs.image.outputs.digest }}"

  production:
    needs: [image, test-stage]
    runs-on: [self-hosted, shop]
    environment: production
    concurrency: deploy-production
    permissions: { contents: read, packages: read }
    steps:
      - uses: actions/checkout@v7
      - uses: docker/login-action@v4
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - run: ./deploy.sh prod "ghcr.io/${{ github.repository }}@${{ needs.image.outputs.digest }}"
```

- The yes of a person is not in the file. It is set in the repository, at the environment `production`: "Required reviewers". **In a private repository, this exists only with GitHub Enterprise.** Otherwise, the job would start without asking. Then put production into a second workflow that a person starts with the digest (`on: workflow_dispatch`), as on [page 17](/programming/deploying/17-pipelines/#reading-a-workflow-of-github-actions).
- Test stage and production take the **digest** from the job `image`. Nothing is built twice. The way of the digest: the step has `id: build`, the job hands it out under `outputs`, the next jobs read it with `needs.image.outputs.digest`. Every line is explained in [From the test to production](/programming/deploying/17-pipelines/#from-the-test-to-production).
- `runs-on: [self-hosted, shop]` is a runner on the server itself, because `deploy.sh` starts the container on the machine where it runs. If you assume that `deploy.sh` goes to the server with SSH, a normal machine is right too. **Say which one you assume.**
- If the name on GitHub has capital letters, write the address of the image by hand in small letters.
- `cache: maven` and `type=gha` are the two caches.
- Rights: only the job `image` may write packages.

**What the interviewer wants to see:** you say by yourself what is missing: the actions should be pinned with the full commit hash, a scan, and that the runner on the server belongs only to a private repository. See [Pipelines](/programming/deploying/17-pipelines/).

</details>

## Task 8: twelve guests at once

**Goal.** Find a narrow place, and not break the neighbour.

**Setup.** `./setup.sh 8`. The order service is at http://localhost:8208.

**Your task.** One order needs 0.3 seconds, everybody is happy. Twelve orders at the same time need more than three seconds. They should need less than one, and all must get the code 200. You may set variables in `work/8/orders.env` and start again with `work/8/run.sh`. You may read the programs, but not change them. The stock service belongs to another team.

**How to check.** `./check.sh 8`

<details>
<summary>Show the solution</summary>

First measure: 12 orders need 12 × 0.3 = 3.6 seconds. So they go **one after the other**. The CPU is at zero, so the service waits. In `orders.js`: `maxSockets: Number(process.env.STOCK_CONNECTIONS || 1)`. Only one connection to the stock service, a pool of the size 1.

The obvious step is a large number. Try `STOCK_CONNECTIONS=50`: fast, but the check says that not all have the code 200. The stock service allows six at the same time and answers the others with 503. So:

```text
STOCK_CONNECTIONS=6
```

Twelve orders then go in two rounds of 0.3 seconds, about 0.65 in total.

**What the interviewer wants to see:** you ask what the other side can bear, before you make a pool larger. And one more thought: if a second copy of the order service is started, both together have 12 connections, and the errors are back. So the number must be 3 for two copies. It is the same calculation as with database connections.

</details>

## Task 9: write a Deployment

**Goal.** Turn sentences into YAML.

**Your task.** Write a Deployment and a Service for this text. If you have the cluster from [Kubernetes for applications](/programming/deploying/18-kubernetes/), you can test it there. The cluster checks the file and changes nothing:

```bash norun
docker exec -i cluster kubectl apply --dry-run=server -f - < loyalty.yaml
```

> The service `loyalty` has the image `registry.example.com/loyalty@sha256:` and 64 zeros. It listens on 8080. It is written in Java and needs up to 90 seconds to start. Usually it uses 600 MB, never more than 900 MB. `/live` says if it is alive, `/ready` if it can take guests. The longest request takes 20 seconds. The password of the database is in the Secret `loyalty-db`, under the name `password`, and the program wants it as `DB_PASSWORD`. An update must not lose anybody. It must survive that one server is lost.

<details>
<summary>Show the solution</summary>

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: loyalty
spec:
  replicas: 2
  selector:
    matchLabels: { app: loyalty }
  strategy:
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
  template:
    metadata:
      labels: { app: loyalty }
    spec:
      terminationGracePeriodSeconds: 45
      topologySpreadConstraints:
        - maxSkew: 1
          minDomains: 2
          topologyKey: kubernetes.io/hostname
          whenUnsatisfiable: DoNotSchedule
          labelSelector:
            matchLabels: { app: loyalty }
          matchLabelKeys: [pod-template-hash]
      containers:
        - name: loyalty
          image: registry.example.com/loyalty@sha256:0000000000000000000000000000000000000000000000000000000000000000
          ports: [{ containerPort: 8080 }]
          env:
            - name: JAVA_TOOL_OPTIONS
              value: "-XX:MaxRAMPercentage=70"
            - name: DB_PASSWORD
              valueFrom: { secretKeyRef: { name: loyalty-db, key: password } }
          startupProbe:
            httpGet: { path: /live, port: 8080 }
            periodSeconds: 5
            failureThreshold: 30
          readinessProbe:
            httpGet: { path: /ready, port: 8080 }
            periodSeconds: 5
            timeoutSeconds: 3
          livenessProbe:
            httpGet: { path: /live, port: 8080 }
            periodSeconds: 10
            timeoutSeconds: 5
          lifecycle:
            preStop: { sleep: { seconds: 10 } }
          resources:
            requests: { cpu: 500m, memory: 1Gi }
            limits: { memory: 1Gi }
---
apiVersion: v1
kind: Service
metadata:
  name: loyalty
spec:
  selector: { app: loyalty }
  ports: [{ port: 80, targetPort: 8080 }]
```

- **Start:** 5 × 30 = 150 seconds, a reserve over the 90.
- **Stop:** 10 + 20 is 30, so 45 with a reserve.
- **Memory:** never more than 900 MB, so 1 GB. Request and limit are equal here. Java does not give memory back easily, and so the pod is among the last ones to be removed from a full server.
- **One server lost:** two copies are the least, and they must stand on different servers. `DoNotSchedule` together with `minDomains: 2` makes it a **must**: a pod that finds no other server stays `Pending`. Without `minDomains`, both could start on the same server if it is the only one left. `ScheduleAnyway` would only be a wish, and both could land on the same server. `matchLabelKeys` counts old and new pods separately, so an update also works with only two servers.
- **The password:** `secretKeyRef` takes **one** value out of a Secret and gives it another name. `name` is the Secret, `key` the entry in it.
- **CPU:** the text says nothing about it. 500m is a guess, and you must **say** that it is one.

**What the interviewer wants to see:** the numbers in the YAML have a reason in the text.

</details>

## Task 10: move an old application

**Goal.** Plan like somebody who has done it before.

**Your task.** On a whiteboard. "We have a Java application from 2014 on a server with Tomcat 7 and Java 8. It is a `.war` file. It stores invoices as PDF files under `/opt/invoices`, sends mails each night at two, and keeps the logins in memory. The server is switched off in three months. We want to have it in Kubernetes, with two copies. What do you do?"

First ask questions, then make a plan with steps, and name the risks.

<details>
<summary>Show the solution</summary>

**Questions first:** Who uses it, when, and how bad is one hour without it? Is there the source, and does it build today? Which database? Who knows the application? Are there tests? Must it have two copies, or is it only a wish?

**The plan, in small steps that can each be turned back:**

1. **Write down** how it runs today: version of Java, options, files, ports, connections (`ss`), timers, memory over one week.
2. **The same thing in a container,** with Java 8 and the old Tomcat. One change only: the box. Compare the answers of both.
3. **Settings out of the `.war`** and into variables or a file from outside. Passwords into a Secret. Log to stdout.
4. **The invoices** go into a bucket or a common volume. Copy, then compare the number and the checksums.
5. **The mails at two:** out of the application, into a `CronJob`. Otherwise two copies send each mail twice.
6. **The logins:** in Redis or the database. Until then, one copy, or the same guest always to the same pod (*sticky sessions*), and tell people that a restart logs them out.
7. **Probes, limits, clean stop.** `MaxRAMPercentage` exists in Java 8 since 8u191. But on the servers of today (cgroup v2), Java 8 sees the limit of the container only since **8u372**. Older ones calculate with the memory of the whole server, and the pod is killed. So take the newest Java 8.
8. **Move:** for one week both, the new one for a few users, then all. The old server is switched off, but not deleted, for one month.
9. **Only now update:** Java 8 to 17 or newer, Tomcat 7 to 9. Not directly to 10 or higher, because there `javax` became `jakarta`. But do not stop at 9: its support ends on March 31, 2027.

**Risks:** nobody has the source. Addresses of other systems are written in the program. A certificate or a font is only on the old server. The clock and the time zone are different. The night job runs twice on the day of the move.

**What the interviewer wants to see:** you separate **moving** from **updating**, you ask about people and not only about technology, and there is a way back at each step.

</details>

## After the tasks

If you have solved all of them, repeat tasks 1, 4 and 6 in one week, without looking at the solution, in half the time. Speed comes from repeating, and calm comes from speed.

```next
Lena has watched you the whole afternoon. "When the next café comes," she says, "may I do it?" You give her the notebook. It has become quite thick.
One page is still missing: the one that you tear out and hang on the wall.
/programming/deploying/99-cheat-sheet/ | Cheat sheet
```
