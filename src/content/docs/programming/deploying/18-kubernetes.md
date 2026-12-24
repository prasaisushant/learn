---
title: Kubernetes for applications
description: What an application needs to live well in Kubernetes. Requests and limits, probes, updates without lost requests, and database changes that both versions can live with.
sidebar:
  order: 18
---

*Tested with Kubernetes 1.37.4 (K3s in one Docker container), Node.js 24 and PostgreSQL 18. All numbers are from this lab.*

```story
December. The Blue Cup sells gingerbread, and the line reaches the street. One server is not enough, so you have three copies now, and Kubernetes shares the work between them.
At noon, you bring a new version. The screen says "successfully rolled out", everything is green. Then the telephone rings. "Every third order was an error," says Lena. "For eleven seconds. Now it is good again."
Green, and wrong at the same time. How can this be?
```

```guess
? Kubernetes replaces three old copies by three new ones, one after the other. Your program needs five seconds until it can answer. You have told Kubernetes nothing about this. What happens?
- Kubernetes notices it, and waits
+ It sends guests to programs that do not listen yet
- It refuses the update
! For Kubernetes, "the process runs" means "ready", unless you say something else. In the lab, 253 of 825 orders were lost this way. With a few lines in a file, it was zero.
```

## The basics first

Kubernetes is a manager for containers on several servers. You do not tell it "start this". You write down how it **should be**: three copies of this image. It compares again and again with how it **is**, and repairs the difference.

```cards
box | Pod | One running copy of your program, with an own address
gear | Deployment | "I want three pods of this image", and how to replace them
tower | Service | One fixed address in front of all pods
lock | ConfigMap and Secret | The settings, given as variables or files
```

An update is a slow exchange. For a short time, **old and new run together**:

```scene
title An update, one after the other
s switch 0,1 "Service" "the fixed address"
a server 60,0 "Pod 1" "old"
b server 60,1 "Pod 2" "old"
n box 60,2 "Pod 3" "new"
step The guests go to the two old pods. | s>a ; s>b | hi s
step A new pod starts. It still heats the oven. **Nobody may be sent to it.** | s>a ; s>b | hi n
step It says "ready". Now it gets guests too. | s>a ; s>b ; s>n "ready" green | hi n
step An old one must go. First, nobody new is sent to it. Then it finishes its open orders. Then it ends. | s>b ; s>n "" green | hi a
```

Two moments are dangerous: when a pod **comes** too early, and when it **goes** too early. This page is about these two moments, and about the database, which cannot be exchanged one after the other.

:::tip[First visit?]
Do the [lab](#demo-lab) first. You will see lost orders with your own eyes, and then make them disappear. After it, read [The good file, line by line](#the-good-file-line-by-line).
:::

## Why this matters

Kubernetes does not know Java from PHP. It knows only what you write into the file. All that you have learned in this course, how much memory, how long to start, how to stop, becomes about twenty lines there. Most faults of applications in Kubernetes are not faults of Kubernetes. They are missing lines.

## Objectives

After this page you can:

- write a Deployment that loses no request during an update, and explain each line
- set requests and limits for each of the languages of this course
- choose the three probes so that they help and do not harm
- change a database while old and new versions run at the same time
- read the state of a pod and know the next command

## Prerequisites

- [Memory, CPU and a clean stop](/programming/deploying/03-running-well/): SIGTERM, exit codes, the three health checks
- [Pipelines](/programming/deploying/17-pipelines/): one image, going back
- A little YAML and SQL. You need no knowledge of Kubernetes itself, but a first look at the [overview of Kubernetes](/kubernetes/) helps

## Mental model

```mermaid
flowchart TB
  P[Pod starts] --> S{"startupProbe<br/>finished starting?"}
  S -->|not yet| S
  S -->|never| K[Restart]
  S -->|yes| R{"readinessProbe<br/>can take guests?"}
  R -->|yes| G[Gets requests]
  R -->|no| W["Gets no requests,<br/>keeps running"]
  S -->|yes| L{"livenessProbe<br/>still alive?"}
  L -->|three times no| K
```

Three questions, three different consequences: wait, send nobody, kill.

## In depth

### The good file, line by line

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ginger
spec:
  replicas: 3
  selector:
    matchLabels: { app: ginger }
  strategy:
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
  template:
    metadata:
      labels: { app: ginger }
    spec:
      terminationGracePeriodSeconds: 40
      containers:
        - name: ginger
          image: ginger:1
          envFrom: [{ secretRef: { name: database } }]
          ports: [{ containerPort: 8000 }]
          startupProbe:
            httpGet: { path: /live, port: 8000 }
            periodSeconds: 1
            failureThreshold: 60
          readinessProbe:
            httpGet: { path: /ready, port: 8000 }
            periodSeconds: 5
            timeoutSeconds: 3
          livenessProbe:
            httpGet: { path: /live, port: 8000 }
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 3
          lifecycle:
            preStop: { sleep: { seconds: 5 } }
          resources:
            requests: { cpu: 100m, memory: 128Mi }
            limits: { memory: 256Mi }
```

| Lines | Meaning |
| --- | --- |
| `replicas: 3` | Three copies |
| `selector`, `labels` | How the Deployment recognises its pods. The Service uses the same label |
| `maxSurge: 1` | During an update, one additional pod is allowed |
| `maxUnavailable: 0` | Never fewer than three ready ones |
| `terminationGracePeriodSeconds: 40` | Time from the beginning of the end until SIGKILL. The default is 30 |
| `envFrom` | All values of the Secret `database` become variables |
| `startupProbe` | Up to 60 tries, one each second. As long as it runs, the other two are silent |
| `readinessProbe` | Every five seconds: can you take guests? |
| `livenessProbe` | Every ten seconds. Three failures: restart |
| `timeoutSeconds: 3` | The default is **one second**. A short pause of the garbage collector can be longer |
| `preStop` | Wait five seconds before SIGTERM. The reason follows below |
| `requests` | What is reserved for the pod |
| `limits` | What it may never exceed |

`100m` means 100 *millicores*, a tenth of a CPU. `128Mi` means 128 mebibytes.

### When a pod goes

This is the part that nearly nobody knows. When a pod is to end, **two things start at the same time**:

```scene
title Two messengers, and who is faster?
k crown 0,1 "Kubernetes" "Pod 1 must go"
p server 100,0 "Pod 1"
s switch 100,2 "Service" "on each server"
g person 50,2 "Guest"
step Kubernetes sends both messengers at the same moment. | k>p "SIGTERM" orange ; k>s "send nobody to pod 1" blue | hi k
step The first one is faster. Pod 1 closes the door. | k>p "closed" orange | hi p
step The Service does not know it yet, and still sends a guest there. | g>s ; s>p "?" red | hi g
step With `preStop`, pod 1 stays open for five more seconds. When SIGTERM comes, the other messenger has long arrived. | s>p "still open" green | hi p
```

So the order is: first `preStop`, then SIGTERM, then your program finishes its open requests, then it ends. All of it must fit into `terminationGracePeriodSeconds`:

> pause of `preStop` + longest request + some reserve < `terminationGracePeriodSeconds`

`sleep` is a built-in action of Kubernetes, so the image needs no `sleep` program. In older files you find `exec: { command: ["sleep", "5"] }`. It fails in images without a shell and tools.

If a load balancer of a cloud stands in front, it often learns the news later than Kubernetes. Then 15 to 30 seconds are usual.

:::note[Zero is not a law of nature]
In seven measured updates with the good file, five lost nothing, and two lost 1 and 7 of about 1,700 orders. Networks can always break a connection. So the caller must be able to try again, and the order must not be booked twice by it. This property is called **idempotent**.
:::

### Memory and CPU

- The **scheduler** looks at the `requests` and searches a server with enough free space. If there is none, the pod stays `Pending`.
- **Memory over the limit:** the kernel kills the process. `OOMKilled`, exit code 137.
- **CPU over the limit:** nobody is killed, but the process is paused, again and again. It becomes slow, and nothing in the log says why.

Therefore a usual rule is: **memory with a limit, CPU with a request and without a limit.** Then a pod may use free CPU, and in a crowd each one gets its share. Some companies want CPU limits anyway, because then the costs and the speed are the same every day.

What each language needs to know:

| Language | Setting for memory | Setting for CPU |
| --- | --- | --- |
| Java | `-XX:MaxRAMPercentage=70` | Reads the CPU **limit**. Without one, it sees all CPUs of the server: set `-XX:ActiveProcessorCount=2` |
| .NET | Reads the limit by itself (75%) | `DOTNET_PROCESSOR_COUNT=2` |
| Node.js | `--max-old-space-size-percentage` or a number | One thread calculates. More than one CPU helps little, so take more pods |
| PHP-FPM | `pm.max_children` × memory of one worker | Number of workers |
| Ruby (Puma) | Workers × 300 to 500 MB | `WEB_CONCURRENCY` |
| Go | `GOMEMLIMIT` at about 90% of the limit | Reads the limit by itself since 1.25 |
| Python (Gunicorn) | Workers × memory of one | `--workers` as a fixed number, never from the count of CPUs |

Since version 1.35, Kubernetes can change requests and limits of a **running** pod. For most runtimes, this helps little with memory: a JVM decides the size of its heap at the start.

### Probes that do not harm

| Rule | Reason |
| --- | --- |
| The liveness probe never asks the database | A short problem of the database would restart all pods at once |
| Slow start? A `startupProbe`, not a long `initialDelaySeconds` | The pause is always too long or too short. The probe is exact |
| `timeoutSeconds` larger than 1 | A pause for garbage collection is not death |
| No probe is better than a wrong liveness probe | If the program ends itself in case of trouble, you hardly need one |

Should the readiness probe ask the database? If it does, all pods become "not ready" together when the database is away, and the guests get an error of the load balancer instead of your nice page. If it does not, a pod with a wrong password would count as ready, and an update with a wrong setting would go through to the end. In the lab, we ask. This protects the update. Many teams ask only once, at the start.

Ready addresses in the frameworks:

| Framework | Address |
| --- | --- |
| Spring Boot | `/actuator/health/liveness` and `/actuator/health/readiness` |
| Quarkus | `/q/health/live` and `/q/health/ready` |
| ASP.NET Core | You choose: `app.MapHealthChecks("/live", ...)` |
| Rails | `/up`. It does not ask the database |
| Laravel | `/up` |
| Next.js, Express | Write a small route yourself |
| PHP-FPM, Puma without HTTP | `tcpSocket: { port: 9000 }` |

### Database changes with two versions

During an update, old and new run together. Both use **one** database. So each change must be good for both of them. Renaming a column is never good for both.

The solution is called **expand and contract**: first make it wider, then make it narrow again.

```scene
title The column "name" becomes "guest"
o server 0,0 "Version 1" "knows name"
m server 0,1 "Version 2" "knows both"
n server 0,2 "Version 3" "knows guest"
a file 100,0 "name"
b file 100,2 "guest"
step In the beginning, there is one column. | o>a "writes" blue | hi o
step **Expand:** add the new column. Version 1 does not notice it. | o>a "writes" blue | hi b
step Version 2 writes into **both**. Now old and new can run side by side. | o>a "writes" blue ; m>a "writes" green ; m>b "writes" green | hi m
step **Copy** the old values into the new column. | a>b "copy" orange | hi b
step Version 3 only uses the new one. | m>a "writes" green ; m>b "writes" green ; n>b "writes" green | hi n
step **Contract:** when nobody uses the old column any more, remove it. | n>b "writes" green | hi b
```

It is more work: three versions instead of one. In exchange, there is no moment in which anything stands still, and up to the last step you can go back at any time.

Rules for the change itself, called a **migration**:

1. **It runs once,** not in each pod at the start. If three pods start at the same time, three migrations fight. Use a `Job` that runs before the update, or a step of the pipeline.
2. **It is its own step.** If it fails, the update does not begin.
3. **Do not lock the table.** `ALTER TABLE` needs a short, complete lock. If a long query is running, it waits, **and everybody behind it waits too**. Set `lock_timeout` to some seconds and try again.
4. **Large tables in small pieces.** Copy 10,000 rows at a time, not a hundred million.
5. **An index** with `CREATE INDEX CONCURRENTLY` in PostgreSQL, or no one can write meanwhile.

| Framework | Command for the job |
| --- | --- |
| Java: Flyway, Liquibase | Inside of the application at the start (they set a lock), or `flyway migrate` |
| .NET: Entity Framework | A *migration bundle*, or `dotnet ef migrations script` |
| Node.js: Prisma | `npx prisma migrate deploy`, never `migrate dev` |
| Rails | `bin/rails db:migrate` |
| Laravel | `php artisan migrate --force` |
| Django | `python manage.py migrate` |

And the number of connections: **pool size × number of pods** must be smaller than what the database allows. In PostgreSQL the default is 100. Ten pods with a pool of 20 are 200. During an update, there is also one pod more.

### Settings and secrets

A change in a ConfigMap or Secret does **not** restart the pods. Variables are read once at the start. So after a change: `kubectl rollout restart deployment NAME`. Tools such as Helm put a hash of the settings into the pod template, and then it happens by itself.

A Secret is only written in base64, which is not encryption. Whoever may read Secrets, reads the password.

### More copies

```cards
chart | More when busy | `HorizontalPodAutoscaler`: more pods when the CPU or another number rises
shield | Never too few | `PodDisruptionBudget`: "at least two must stay" when servers are emptied for updates
server | Spread out | `topologySpreadConstraints`: do not put all copies on one server
```

Can your program have copies at all? Three questions:

- **Is anything kept in memory or on the disk?** Sessions, uploaded files, a cache. It must go into a database, Redis or a bucket.
- **Is there a clock inside?** A timer that sends the bills each night then sends them three times. Use a `CronJob`.
- **Is the time to start short enough?** If a new pod needs three minutes, the autoscaler always comes too late.

### Reading the state of a pod

| `STATUS` | Meaning | Next command |
| --- | --- | --- |
| `Pending` | No server has space, or a volume is missing | `kubectl describe pod NAME`, at the end: Events |
| `ImagePullBackOff`, `ErrImagePull` | Wrong name, or no login for the registry | `describe`, Events |
| `CreateContainerConfigError` | A ConfigMap or Secret is missing | `describe`, Events |
| `CrashLoopBackOff` | It starts and ends, again and again. "BackOff" is the growing pause | `kubectl logs NAME --previous` |
| `OOMKilled` | Over the memory limit | `describe`: Last State |
| `Running`, `0/1` ready | Runs, but the readiness or startup probe says no | `describe`, Events |
| `Running`, `1/1`, no answer | The Service does not find the pod, or the wrong port | `kubectl get endpointslices` |
| `Completed` in a Deployment | The program ended without an error. A service must not end | `logs --previous` |

`--previous` shows the log of the container **before** the last restart. Without it, you only see the new one, which has not yet had time to fail.

## Worked example

**Problem:** the stock system in Java restarts every few minutes, only on Mondays at eight, and "yesterday it was still good".

1. **State:** `kubectl get pods` shows `RESTARTS 14`. `describe` says in *Last State*: `Exit Code: 143`. So not memory (137), but SIGTERM. Somebody asked it to go.
2. **Who?** Events: `Liveness probe failed: context deadline exceeded`, then `Killing`. The probe got no answer in time. `timeoutSeconds` is not set, so it is 1 second.
3. **Why slow at eight?** On Mondays, all cafés order. The log shows pauses for garbage collection of 1.4 seconds. The probe hits one of them three times.
4. **The spiral:** a pod dies, the other two get its work, become slower, and die too.
5. **At once:** `timeoutSeconds: 5`. The restarts end. The pages are still slow for some minutes, but they come.
6. **Then the real work:** the heap is too small, see [Java troubleshooting](/programming/deploying/06-java-troubleshooting/). And one more pod on Mondays.

The probe was meant to help. It turned "a bit slow" into "down".

## Demo lab

You start a real Kubernetes in **one Docker container** (K3s), send 50 orders per second, and update the service meanwhile. Files are in
[`labs/programming/deploying/18-kubernetes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/18-kubernetes).

```bash norun
cd ~/learn/labs/programming/deploying/18-kubernetes
./setup.sh
```

It needs about 2 GB of memory and 2 minutes for the first start. (`--privileged` in the script gives the container nearly all rights on your machine. Kubernetes needs it to start containers itself. Only do this on a machine for learning.)

**1. Your shortcut.** `kubectl` is inside of the container. This function saves typing:

```bash
k() { docker exec -i cluster kubectl "$@"; }
k get nodes
k get pods
```

```text
NAME           STATUS   ROLES           AGE   VERSION
9ab9622da5e7   Ready    control-plane   20s   v1.37.4+k3s1
NAME                 READY   STATUS    RESTARTS   AGE
db-67d846767-9hdmm   1/1     Running   0          5s
```

One server, and the database is already there. `READY 1/1` means: one container, and it is ready.

**2. The first file.** It has only what Kubernetes demands: an image, three copies, a Service.

```bash
k apply -f - < k8s/first.yaml
sleep 2
k get pods -l app=ginger
curl -s -m 2 http://localhost:8180/ || echo "curl: exit code $?"
sleep 8
curl -s http://localhost:8180/
```

```text
deployment.apps/ginger created
service/ginger created
NAME                      READY   STATUS    RESTARTS   AGE
ginger-86588c4974-25r95   1/1     Running   0          3s
ginger-86588c4974-cvxxl   1/1     Running   0          3s
ginger-86588c4974-zbqkk   1/1     Running   0          3s
curl: exit code 56
gingerbread v1 from ginger-86588c4974-25r95
```

Look closely. After three seconds, all pods are `Running` and `1/1`, but they cannot answer. (56 means: the connection was broken off.) The oven needs five seconds. Kubernetes does not know it.

**3. An update with guests.** `load.sh` sends 50 orders per second. `rollout restart` replaces all pods, as an update would do:

```bash
./load.sh start
sleep 3
k rollout restart deployment ginger
k rollout status deployment ginger | tail -1
sleep 12
./load.sh stop
```

```text
deployment.apps/ginger restarted
deployment "ginger" successfully rolled out
   225 BAD, ECONNRESET
    28 BAD, timeout
   572 good, v1
```

"Successfully rolled out", and a large part of the guests got nothing. `ECONNRESET` means: nobody was behind the door. `timeout`: the guest was sent to an address that did not exist any more. This is the noon of the story.

**4. The good file.** See what is new, and apply it:

```bash
diff k8s/first.yaml k8s/good.yaml | grep '^>'
k apply -f - < k8s/good.yaml
k rollout status deployment ginger | tail -1
sleep 6
```

```text
>   strategy:
>     rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
>       terminationGracePeriodSeconds: 40
>           startupProbe:
>             httpGet: { path: /live, port: 8000 }
>             periodSeconds: 1
>             failureThreshold: 60
>           readinessProbe:
>             httpGet: { path: /ready, port: 8000 }
>             periodSeconds: 5
>             timeoutSeconds: 3
>           livenessProbe:
>             httpGet: { path: /live, port: 8000 }
>             periodSeconds: 10
>             timeoutSeconds: 3
>             failureThreshold: 3
>           lifecycle:
>             preStop: { sleep: { seconds: 5 } }
>           resources:
>             requests: { cpu: 100m, memory: 128Mi }
>             limits: { memory: 256Mi }
deployment.apps/ginger configured
deployment "ginger" successfully rolled out
```

Now the same update once more:

```bash
./load.sh start
sleep 3
k rollout restart deployment ginger
k rollout status deployment ginger | tail -1
sleep 12
./load.sh stop
```

```text
deployment.apps/ginger restarted
deployment "ginger" successfully rolled out
  1704 good, v1
```

The update needs a little longer, because each new pod is waited for. No guest has noticed it.

**5. A rude database change.** The column `name` should be called `guest`. We rename it while version 1 is running:

```bash
p() { k exec -i deploy/db -- psql -U postgres "$@"; }
./load.sh start
sleep 2
p -c 'alter table orders rename column name to guest'
sleep 3
p -c 'alter table orders rename column guest to name'
sleep 2
./load.sh stop
```

```text
ALTER TABLE
ALTER TABLE
   157 BAD, 500 column "name" of relation "orders" does not exist
   207 good, v1
```

In the three seconds in between, every order was lost. The program had not changed at all.

**6. The polite way: expand, copy, contract.** Version 2 of the image writes both columns, version 3 only the new one.

```bash
cat sql/1-expand.sql sql/2-copy.sql sql/3-contract.sql
./load.sh start
p < sql/1-expand.sql
k set image deployment/ginger ginger=ginger:2
k rollout status deployment ginger | tail -1
sleep 8
p < sql/2-copy.sql
k set image deployment/ginger ginger=ginger:3
k rollout status deployment ginger | tail -1
sleep 8
p < sql/3-contract.sql
sleep 2
./load.sh stop
```

```text
alter table orders add column guest text;
alter table orders alter column name drop not null;
update orders set guest = name where guest is null;
alter table orders drop column name;
ALTER TABLE
ALTER TABLE
deployment.apps/ginger image updated
deployment "ginger" successfully rolled out
UPDATE 3161
deployment.apps/ginger image updated
deployment "ginger" successfully rolled out
ALTER TABLE
   676 good, v1
  1352 good, v2
   802 good, v3
```

Three versions, three changes of the database, in less than a minute and in the middle of the business. (`sleep 8` gives the last old pod time to go. In real life, days lie between these steps.)

**7. Too much memory.** The limit is 256 MB. The address `/eat` takes 100 MB each time. We ask one pod, three times:

```bash
POD=$(k get pods -l app=ginger -o name | head -1)
for i in 1 2 3; do
  k exec $POD -- node -e 'fetch("http://localhost:8000/eat").then(r => r.text()).then(t => console.log(t.trim()))' 2>&1 | tail -1
done
sleep 2
k get pods -l app=ginger
k describe $POD | grep -A 2 'Last State'
```

```text
+100 MB
+100 MB
command terminated with exit code 137
NAME                      READY   STATUS    RESTARTS     AGE
ginger-665594cbb6-rldg6   0/1     Running   1 (2s ago)   26s
ginger-665594cbb6-sdr5g   1/1     Running   0            20s
ginger-665594cbb6-xzxq6   1/1     Running   0            32s
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
```

The pod is the same (same name), but the container in it was started again: `RESTARTS 1`. The other two took over the guests.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What happens after a failed readiness probe, and what after a failed liveness probe?
2. Why does the good file have a `preStop`?
3. Name the difference between `requests` and `limits` for memory.

**Apply**

4. In the lab, remove `lifecycle` and `preStop` from a copy of `good.yaml` (with version `ginger:3`), apply it and repeat step 4 twice. Who loses now, and how many?
5. A service needs up to 25 seconds for one report. Which `terminationGracePeriodSeconds` do you set with a `preStop` of 10 seconds?
6. The database allows 100 connections, 10 of them are for administrators. The service has 6 pods and `maxSurge: 1`. How large may the pool be?

**Troubleshoot**

7. `Running`, `0/1`, `RESTARTS 0`, for ten minutes. Where do you look?
8. After a change in a ConfigMap, the service still behaves as before. Why?
9. In the lab, after step 6, go back to version 1: `k set image deployment/ginger ginger=ginger:1`. Wait ten seconds. What do you see with `k rollout status deployment ginger` and with `curl http://localhost:8180/order`? What follows for the step "contract"?

**Design**

10. A PHP application stores uploaded pictures in its own folder. You want three copies. What must change?
11. Each pod runs the migration at its start. It works in the test stage with one pod. Which two things can go wrong in production, and what do you do instead?
12. Write a checklist of eight points that an application must fulfil before it may go into your cluster.

<details>
<summary>Solutions</summary>

1. Readiness: no more requests, the pod keeps running and may come back. Liveness: after the set number of failures, the container is restarted.
2. Because the news "send nobody to this pod" and SIGTERM go out at the same time. The pause gives the news time to arrive everywhere.
3. `requests` is reserved and decides on which server the pod may go. `limits` is the most that it may use. Above it, it is killed.
4. In our two runs, 40 and 32 of about 1,700 orders were lost, most of them as `timeout`: guests who were sent to a pod that was gone. (Write `ginger:3`, because after step 6 the older versions do not fit to the database.)
5. More than 10 + 25, plus a reserve, for example 45.
6. 90 connections for 7 pods: 12 at most. Better 10.
7. `kubectl describe pod`, the Events at the end. The startup or readiness probe fails, for example because of a wrong port or path, or because the database cannot be reached.
8. Variables are read at the start only. `kubectl rollout restart`.
9. `rollout status` succeeds: `/ready` only asks if the database answers. But each order ends with an error, because the column `name` is gone. After the step "contract", there is no way back to version 1. So do it days later, when nobody wants to go back any more.
10. The pictures must go into a bucket or a common volume, the same for sessions. Then the pods hold nothing.
11. Three pods start it at the same time. And if it needs longer than the startup probe allows, the pod is killed in the middle. Use a `Job` or a step in the pipeline, before the update.
12. For example: logs go to stdout, settings from outside, stops cleanly after SIGTERM, has a cheap address for liveness, starts in a known time, keeps nothing on its disk, memory measured and limited, normal user, image with digest, database changes fit to the version before.

</details>

## Break-fix scenario

Time limit: 30 minutes. The cluster from the lab must be running. Run `./break.sh`.

**What the user reports:** "I have written my own file for the gingerbread, much shorter than yours. Nothing comes, not even an error page."

```bash norun
curl -m 3 http://localhost:8180/
```

The file is `my.yaml`. Change it and apply it with `k apply -f - < my.yaml`. There are four faults, and each one hides the next. You are done when `curl` answers and `k get pods` shows no restarts for two minutes.

<details>
<summary>Hint</summary>

`k get pods` after each change, then the table [Reading the state of a pod](#reading-the-state-of-a-pod).

</details>

<details>
<summary>Solution</summary>

1. `ErrImagePull`: the image `ginger:1.0` does not exist. The right name is `ginger:1`.
2. `CreateContainerConfigError`: `describe` says `secret "database-login" not found`. `k get secrets` shows that it is called `database`.
3. `CrashLoopBackOff`, but the exit code is 0. `k logs POD --previous` shows "heating the oven, 5 seconds", then "SIGTERM: finishing the open orders". It did not crash, it was asked to go. The liveness probe asks each second, and after three failures it kills the pod, before the oven is hot. Add the `startupProbe` from `good.yaml`.
4. Everything is `Running`, `1/1`, and still no answer. `k get endpointslices -l kubernetes.io/service-name=ginger` shows `<unset>` under ENDPOINTS: the Service knows no pod. Its selector is `app: gingerbread`, but the label of the pods is `app: ginger`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which probe decides if a pod gets requests? Type the word.
= readiness
~ readinessProbe
! A failed readiness probe takes the pod out of the Service, but does not restart it.

? What must a liveness probe never ask?
- The own port
+ The database
- The own process
! Otherwise a short fault of the database restarts all pods at once.

? A program needs 40 seconds to start. What do you add?
- A larger memory limit
+ A startupProbe
- A second Service
! Until it succeeds, the other probes are silent.

? A pod uses more memory than its limit. What happens?
- It becomes slower
+ It is killed, with exit code 137
- It moves to another server
! Slower is what happens with CPU.

? What does `preStop` with a sleep prevent?
- A crash during the start
+ Requests that are sent to a pod which has already closed
- Too many connections to the database
! The pod stays open until everybody knows that it is leaving.

? Type the option of `kubectl logs` that shows the container before the last restart.
= --previous
~ -p
! In a crash loop, this is the log with the reason.

? In which order do you rename a column without an interruption?
+ Add the new one, write both, copy, use the new one, remove the old one
- Rename it, then update quickly
- Stop everything, rename, start
! Expand and contract. At each moment, two neighbouring versions can run together.

? The pool has 20 connections, there are 6 pods. How many connections can the database get, without an update? Type the number.
= 120
! More than the 100 that PostgreSQL allows by default.

? `Running`, `1/1`, but the Service does not answer. `ENDPOINTS` is empty. What is wrong?
- The image
+ The selector of the Service
- The memory limit
! It must have the same label as the pods.

? You have changed a Secret. What do the running pods do?
- They restart by themselves
+ They keep the old variables until they are restarted
- They stop
! `kubectl rollout restart deployment NAME`
```

## Common mistakes

- **No readiness probe.** Then `rollout status` says "good" as soon as the process exists.
- **The same address for liveness and readiness,** and it asks the database.
- **The start command through a shell or `npm start`.** SIGTERM does not arrive, and each pod is killed after 30 seconds.
- **A CPU limit of `100m` for a Java program.** The start then takes minutes, and the probe kills it.
- **`latest` as the image.** Then the pods of one Deployment can have different versions.
- **The migration in the start command of each pod.**
- **"Contract" on the same day.** Then going back is not possible any more.

## In production

- **Watch from outside.** Numbers of the pods can all be good while guests get errors. Measure where the guests come in.
- **`kubectl rollout undo deployment NAME`** goes back to the version before. With GitOps, go back in Git, or the tool turns your change around.
- **Slow and careful updates:** first five percent of the guests, then more. This is a *canary* release, with Argo Rollouts or Flagger.
- **Do not give each pod a login for the cluster.** `automountServiceAccountToken: false`, if the program does not talk to Kubernetes.
- **`securityContext`:** `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`. The images from [lesson 2](/programming/deploying/02-container-images/) can do all three.
- **A full disk removes images.** Above 85% used space, Kubernetes deletes images that are not running. An image that was only loaded by hand, and is in no registry, is then gone. It happened to us while we wrote this page.

## The same idea in other languages

- **[Go](/programming/go/):** starts in milliseconds, so probes are simple. [`http.Server.Shutdown`](/programming/go/30-http-servers/) finishes the open requests.
- **[Python](/programming/python/):** Gunicorn and Uvicorn stop cleanly by themselves. Its own time limit (`--graceful-timeout`) must be smaller than the one of Kubernetes.
- **[Java](/programming/deploying/05-java-applications/):** the slowest to start, so the `startupProbe` is most important here.
- **[PHP](/programming/deploying/13-php/):** nginx and PHP-FPM in one pod. Both must stay open long enough.
- **[Elixir](/programming/deploying/16-more-languages/):** has the same idea inside: watch, and start again.

## Oral questions

1. *How do you update without losing requests?* Strong answer: readiness, `maxUnavailable: 0`, `preStop`, clean stop, enough time, retries by the caller. ([When a pod goes](#when-a-pod-goes))
2. *Explain the three probes and their risks.* Strong answer: three questions, three consequences, no database in liveness, timeouts. ([Probes that do not harm](#probes-that-do-not-harm))
3. *How do you change a table during an update?* Strong answer: expand, write both, copy, switch, contract later, as an own job, short locks. ([Database changes](#database-changes-with-two-versions))
4. *A pod is in CrashLoopBackOff. What do you do?* Strong answer: `describe`, exit code, `logs --previous`, events, then the reason. ([Reading the state](#reading-the-state-of-a-pod))
5. *How do you set memory and CPU?* Strong answer: measure, request, memory limit, runtime knows its limit, CPU limit slows down silently. ([Memory and CPU](#memory-and-cpu))

## Cheat sheet

| I want to | Command |
| --- | --- |
| See what is running | `kubectl get pods -o wide` |
| Know why it does not start | `kubectl describe pod NAME`, read the Events |
| See the last words | `kubectl logs NAME --previous` |
| Look inside | `kubectl exec -it NAME -- sh` |
| Look inside of an image without a shell | `kubectl debug -it NAME --image=busybox --target=CONTAINER` |
| Bring a new image | `kubectl set image deployment/NAME CONTAINER=IMAGE` |
| Wait until it is done | `kubectl rollout status deployment NAME` |
| Go back | `kubectl rollout undo deployment NAME` |
| Restart all pods, one after the other | `kubectl rollout restart deployment NAME` |
| Does the Service find the pods? | `kubectl get endpointslices -l kubernetes.io/service-name=NAME` |
| Reach a pod from my machine | `kubectl port-forward deploy/NAME 8080:8000` |

## Primary sources

- [Kubernetes: configure liveness, readiness and startup probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Kubernetes: termination of pods](https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/)
- [Kubernetes: resource management for pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [Kubernetes 1.35: in-place resize of pods](https://kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-pod-resize-ga)
- [K3s documentation](https://docs.k3s.io/)
- [PostgreSQL: `ALTER TABLE`](https://www.postgresql.org/docs/current/sql-altertable.html)

```next
On the second Saturday of December, you bring four updates in one afternoon. Lena sells gingerbread and notices none of them. "Did you do anything today?" she asks. It is the best thing that somebody can say to you.
Then Mira comes with an envelope. In it is one key, one address, and no name. "It runs somewhere in the cellar of the theatre café," she says. "Nobody knows what it is. Since this morning, it is slow."
/programming/deploying/19-unknown-service/ | Repair an unknown service
```
