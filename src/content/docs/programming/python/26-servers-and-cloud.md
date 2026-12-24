---
title: Servers, cloud and Kubernetes
description: Work on many servers with SSH, ask a cloud account with the AWS SDK, talk to Kubernetes, and act safely, with limits, plans and few rights.
sidebar:
  label: Servers, cloud and Kubernetes
  order: 26
---

*Tested with Python 3.14.6, boto3 1.45 against the simulator moto, and the Kubernetes client 37 against a Kubernetes 1.38 API server, on Linux. Time: about 90 minutes with the lab.*

```story
"Which of our servers have no backup?" asks Mira.
Lena opens the website of the cloud provider and clicks. Twelve servers, three regions, two accounts. After an hour, she has a list on paper. Two servers were created while she was clicking.
You need the answer every morning. And without paper.
```

```guess
? You have written a program that finds and deletes unused disks. It finds 3 on most days. Today it finds 400. What should it do?
- Delete them, that is its job
+ Stop, and tell somebody
- Delete the first 200
! If a number is suddenly completely different, usually not the world has changed, but an answer. Perhaps a permission is missing, and everything looks unused.
```

## The basics first

### Three remote controls

Your computer sits here. The things you want to control are somewhere else. For this, there are three kinds of remote control:

```cards
server | SSH | For a single server. You start a command there, and read what it says. Like a phone call with somebody who stands in front of the machine
cloud | The API of a cloud | For things that a provider rents to you: servers, disks, networks. You talk to the provider, not to the machine
box | The API of Kubernetes | For containers. You say what should exist, and Kubernetes takes care of it
```

All three are things that you already know. SSH is another program that you start. The two others are HTTP with JSON, a key, pages and limits. For them, there are ready libraries, the **SDKs** (software development kits), so that you do not have to do it by hand.

### The first one: ask a server

```python title="one_server.py"
import subprocess

result = subprocess.run(
    ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "beans", "df -P /"],
    capture_output=True, text=True, timeout=20,
)
print("code:", result.returncode)
print(result.stdout)
```

```text title="Example run"
code: 0
Filesystem     1024-blocks     Used Available Capacity Mounted on
/dev/vda         264212084 11518748  60709312      16% /
```

This is the last-but-two page again, with a longer arm. Three things are new:

1. `beans` is a name from your file `~/.ssh/config`, where address, user and key stand. You need to be able to log in **with a key**, as described on the Linux page about [SSH](/linux/).
2. `BatchMode=yes` means: never ask. If a password is needed, fail at once instead of waiting for somebody at the keyboard.
3. `ConnectTimeout=5` limits the time for the connection. `timeout=20` limits everything.

`df -P /` prints the free space in a fixed form that is meant for programs (`-P`, "portable").

```scene
title One question, many places
p laptop 0,0.7 "Your program" "asks"
s server 50,0 "beans" "SSH"
w cloud 50,0.9 "cloud API" "HTTPS"
k box 50,1.8 "Kubernetes" "HTTPS"
r list 100,0.7 "One report" "for Mira"
step You ask each server for its disk. One of them does not answer. That is normal. | p>s "df -P /" blue | hi p,s
step You ask the provider which servers and copies exist. | p>w "describe" orange | hi w
step You ask the cluster what should be running, and what is running. | p>k "list" purple | hi k
step You put it together. Whatever did not answer also belongs in the report, not under the carpet. | s>r gray ; w>r gray ; k>r gray | hi r
```

:::tip[First visit?]
Read "Many servers" and "The rules for programs with great power". Choose the cloud **or** the Kubernetes part, whichever you need first. The same patterns appear in both of them.
:::

## Why this matters

A company wanted to delete old test servers every night. The program asked for all servers, and kept those with the tag `env=prod`. One night, somebody had renamed the tag to `environment=production`. For the program, **no** server was a production server any more.

It had the rights to delete everything, no limit, and no question. After four minutes, 230 servers were gone. The three lines that would have stopped it: "delete only what is **clearly marked** as test", "at most 10 per run", and "this account may not delete production at all".

## Objectives

After this page you can:

- run a command on many servers, and collect results and errors separately
- use the AWS SDK: clients, pages, waiting, errors
- explain where the credentials come from, and how to need none in the code
- list and watch things in Kubernetes, and change them safely
- limit the damage that a program can do
- test all this without a cloud

## Prerequisites

- [Running other programs](/programming/python/23-other-programs/), [HTTP and APIs](/programming/python/25-http-and-apis/)
- [Overview of the cloud](/cloud/) and [Kubernetes](/kubernetes/): what a server, a volume, a pod and a deployment are
- For the AWS part: `pip install boto3 'moto[server]'`. For Kubernetes: `pip install kubernetes`

## Mental model

```mermaid
flowchart LR
  R["read what is there"] --> D["decide:<br/>a pure function, testable"] --> P["show the plan"] --> L{"within the limits?"}
  L -->|yes| A["act, one by one"] --> V["read again, check"]
  L -->|no| S["stop, tell a human"]
```

Every program on this page has this form. The dangerous step stands alone, late, and behind a gate.

## In depth

### Many servers

```python title="many_servers.py"
import subprocess

OPTIONS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]


def ask(server, command):
    """Run a command on a server. Return its output, or raise a RuntimeError."""
    try:
        result = subprocess.run(
            ["ssh", *OPTIONS, "--", server, command],
            capture_output=True, text=True, timeout=20,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("no answer within 20 seconds") from None
    if result.returncode == 255:
        raise RuntimeError(f"no connection: {result.stderr.strip()}")
    if result.returncode != 0:
        raise RuntimeError(f"the command ended with {result.returncode}: {result.stderr.strip()}")
    return result.stdout


def used_percent(output):
    """Read the percentage from the output of 'df -P /'."""
    return int(output.splitlines()[1].split()[4].rstrip("%"))


results, errors = {}, {}
for server in ["beans", "web1", "web2"]:
    try:
        results[server] = used_percent(ask(server, "df -P /"))
    except RuntimeError as error:
        errors[server] = str(error)

for server, used in results.items():
    print(f"{server:<6}{used:>4}%")
for server, error in errors.items():
    print(f"{server:<6} ??  {error}")
```

```text title="Example run"
beans   16%
web1    16%
web2   ??  no connection: ssh: connect to host 127.0.0.1 port 22: Connection refused
```

1. **255 is special:** `ssh` itself had a problem, usually the connection. Every other number comes from the command over there.
2. **Two collections:** what has worked, and what has not. With 200 servers, there is always one that is missing. It must not stop the others, and it must not disappear.
3. `used_percent` only takes text apart. So it can be tested without any server.
4. **One after the other takes long.** 200 servers with 2 seconds each are nearly 7 minutes. In stage 5, you will do it in 5 seconds.

:::caution[On the other side, there is a shell]
Locally, no shell is involved. But `ssh` hands your text to the shell of the **remote** user. If a foreign value is in it, you must protect it with `shlex.quote`: `ask(server, f"du -s {shlex.quote(directory)}")`.
:::

Do not switch off the check of the host key with `StrictHostKeyChecking=no`. It is the only protection against somebody who stands between you and the server.

If you want to change many servers, look at **Ansible** first. It is written in Python, it works exactly like this, over SSH, and it has solved the hard parts: repeat without harm, only change what is different, show before. In stage 8, you will build a small one yourself, to understand it. As libraries for SSH in Python, there are `paramiko`, `fabric` and `asyncssh`. For most cases, the program `ssh` is enough, and it knows your `~/.ssh/config`.

### AWS with boto3

boto3 is the SDK of AWS. For practising, you need neither an account nor money: **moto** plays AWS on your computer. Start it in a second terminal, and fill it with `seed.py` from the lab directory:

```bash norun
moto_server -p 5000
```

```bash norun
export AWS_ENDPOINT_URL=http://127.0.0.1:5000
export AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1
python3 seed.py
```

As long as `AWS_ENDPOINT_URL` points to your own computer, nothing can reach the real AWS.

```python title="instances.py"
import boto3

ec2 = boto3.client("ec2")

paginator = ec2.get_paginator("describe_instances")
for page in paginator.paginate():
    for reservation in page["Reservations"]:
        for instance in reservation["Instances"]:
            tags = {tag["Key"]: tag["Value"] for tag in instance.get("Tags", [])}
            print(tags.get("Name", "?"), instance["InstanceType"], instance["State"]["Name"])
```

```bash hidden
export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 instances.py
```

```text title="Example run"
beans t3.small running
web1 t3.small stopped
web2 t3.large running
```

1. `boto3.client("ec2")` gives you the client for one service. Its methods are called like the actions of the API, in small letters.
2. The answers are dictionaries, often deeply nested. The documentation shows the form of each one.
3. **The paginator reads all pages.** `ec2.describe_instances()` alone gives you only the first one. You know this trap.
4. Tags are a list of pairs. The first line in the inner loop makes a normal dictionary out of it.

Let the server do the searching, not your program: `paginate(Filters=[{"Name": "tag:env", "Values": ["test"]}])`. This is faster, and it costs less of your limit.

**Errors** all have the same class. The code stands inside:

```python title="aws_error.py"
import boto3
from botocore.exceptions import BotoCoreError, ClientError

s3 = boto3.client("s3")
try:
    s3.head_bucket(Bucket="no-such-bucket")
except ClientError as error:
    print("the API said no:", error.response["Error"]["Code"])
except BotoCoreError as error:
    print("no answer at all:", error)

print([item["Key"] for item in s3.list_objects_v2(Bucket="cup-backups")["Contents"]])
```

```bash hidden
export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 aws_error.py
```

```text title="Example run"
the API said no: 404
['orders/2026-12-01.sql.gz', 'orders/2026-12-02.sql.gz', 'orders/2026-12-03.sql.gz']
```

- `AccessDenied` and `UnauthorizedOperation`: a right is missing. `Throttling`: too fast.
- boto3 repeats by itself in many cases. With `Config(retries={"mode": "standard", "max_attempts": 5})` as the argument `config`, you decide how.
- **`list_objects_v2` gives 1,000 at most.** Here, a paginator would also be right. I cheated, since I know that there are three.

Many things take a while. `ec2.get_waiter("instance_running").wait(InstanceIds=[...])` asks again and again until it is true, or until a limit is reached.

### Where do the credentials come from?

There is **no** key in the programs above. boto3 looks in this order, and takes the first one that it finds:

1. Arguments in the code. Never do that.
2. Environment variables, `AWS_ACCESS_KEY_ID` and others
3. The files `~/.aws/config` and `~/.aws/credentials`, also with `aws sso login`
4. **The role of the machine** or container on which the program runs

The last one is the goal: the provider knows this machine, and gives it a key that is valid only for a few hours. There is nothing to steal, nothing to renew, and nothing to commit by accident. Azure ("managed identity"), Google ("service account") and Kubernetes work in the same way.

`boto3.client("sts").get_caller_identity()["Account"]` tells you **who you are at the moment**. A tool that changes something should print this first, and compare it with the expected account.

### Kubernetes

```python title="deployments.py"
from kubernetes import client, config

config.load_kube_config()
apps = client.AppsV1Api()

for deployment in apps.list_namespaced_deployment("shop").items:
    wanted = deployment.spec.replicas
    ready = deployment.status.ready_replicas or 0
    mark = "ok" if ready == wanted else "NOT READY"
    limits = deployment.spec.template.spec.containers[0].resources.limits
    print(f"{deployment.metadata.name:<8}{ready}/{wanted}  {mark:<10} limits: {limits}")
```

```text title="Example run"
mail    0/1  NOT READY  limits: None
orders  1/2  NOT READY  limits: None
web     3/3  ok         limits: {'memory': '256Mi'}
```

1. `load_kube_config()` reads your `~/.kube/config`, as `kubectl` does. **Inside** a pod, it is `load_incluster_config()`, which uses the service account of the pod.
2. Each group of the API has its own class: `CoreV1Api` for pods, services, nodes and secrets, `AppsV1Api` for deployments and others, `BatchV1Api` for jobs.
3. The fields are called as in YAML, only in small letters with underscores: `readyReplicas` becomes `ready_replicas`.
4. **What does not exist is `None`, not 0.** That is why there is an `or 0`. A deployment without a ready pod has no field `readyReplicas` at all. This trap costs everybody an hour once.
5. `spec` is what somebody **wants**, `status` is what **is**. All of Kubernetes is the comparison of these two.

Changing something, with a dry run on the server:

```python title="scale.py"
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException

config.load_kube_config()
apps = client.AppsV1Api()
body = {"spec": {"replicas": 5}}

answer = apps.patch_namespaced_deployment("web", "shop", body, dry_run="All")
print("would have:", answer.spec.replicas)
print("still has: ", apps.read_namespaced_deployment("web", "shop").spec.replicas)

try:
    apps.patch_namespaced_deployment("wbe", "shop", body)
except ApiException as error:
    print(error.status, error.reason)

report_only = client.AppsV1Api(config.new_client_from_config(context="report"))
try:
    report_only.list_namespaced_deployment("shop")
except ApiException as error:
    print(error.status, error.reason)
```

```text title="Example run"
would have: 5
still has:  3
404 Not Found
403 Forbidden
```

A **patch** changes only the fields in it. With `dry_run="All"`, the server checks everything, including rights and rules, and answers as if it had been done. The last call uses another user, one without any rights, and gets a 403.

If you read an object, change it, and write it back completely (`replace`), somebody else may have changed it in between. Kubernetes notices this by the `resource_version`, and answers **409 Conflict**. Then read again and repeat your change. This is called *optimistic locking*, and you will meet it again with databases.

Do not ask "is there something new?" every second. **Watch** instead: the server keeps the connection open and sends you each change:

```python norun
from kubernetes import watch

for event in watch.Watch().stream(apps.list_namespaced_deployment, "shop", timeout_seconds=60):
    print(event["type"], event["object"].metadata.name)
```

A program that watches and always brings `status` closer to `spec` is a **controller**, and with its own kinds of objects, an *operator*. For Python, there is the framework `kopf`. Most of them are written in Go, for which the libraries are more complete.

### The rules for programs with great power

1. **As few rights as possible.** A report needs only rights to read. Give the program that deletes its own identity, which may delete exactly one kind of thing.
2. **Only delete what is clearly marked.** "Everything except prod" becomes "everything" if a tag is missing. "Only with `cleanup=yes`" becomes "nothing". **Choose the direction in which a mistake is harmless.**
3. **A limit.** More than expected: stop. An absolute number and a share, such as "at most 10, and at most 5 percent".
4. **An empty answer is suspicious.** No servers found? Probably the wrong region, or a missing right.
5. **First a plan, then the action,** from the same list. Print account and region.
6. **Reversible where possible:** first stop or mark, and delete a week later. Take a snapshot before.
7. **Write down what you did,** with a line for each action.

```python title="gate.py"
class TooMuch(Exception):
    """The plan is larger than expected, so a human must look at it."""


def check_plan(to_delete, all_known, *, most=10, share=0.05):
    """Raise TooMuch if the plan does not look like a normal day."""
    if not all_known:
        raise TooMuch("nothing was found at all. Wrong region, or missing rights?")
    if len(to_delete) > most:
        raise TooMuch(f"{len(to_delete)} deletions, at most {most} are allowed")
    if len(to_delete) > max(1, len(all_known) * share):
        raise TooMuch(f"{len(to_delete)} of {len(all_known)} are more than {share:.0%}")


for delete, known in [(3, 100), (6, 100), (400, 4000), (0, 0)]:
    try:
        check_plan(range(delete), range(known))
        print(delete, "of", known, "fine")
    except TooMuch as error:
        print("STOP:", error)
```

```text
3 of 100 fine
STOP: 6 of 100 are more than 5%
STOP: 400 deletions, at most 10 are allowed
STOP: nothing was found at all. Wrong region, or missing rights?
```

These fifteen lines are the most valuable ones on this page. Copy them into every tool that deletes.

```fact
Kubernetes means "helmsman".
The word is Greek, and "cybernetics" and "governor" come from the same root. Inside Google, the project was first called "Seven", after a friendly character from Star Trek, since it came after a system named Borg. That is why the wheel in the logo has seven spokes.
```

## Worked example

**Problem:** Mira's question: which servers have no backup from the last seven days?

1. **What do we need?** All instances with their disks. All snapshots with their time. Then compare.
2. **First the decision, without any cloud.** Simple values in, simple values out:

   ```python title="backup_report.py"
   from datetime import UTC, datetime, timedelta

   import boto3


   def without_backup(volumes, snapshots, now, max_age=timedelta(days=7)):
       """Return the servers with a disk that has no fresh, complete snapshot.

       volumes: {volume id: server name}, snapshots: list of (volume id, time, state)
       """
       fresh = {vol for vol, time, state in snapshots if state == "completed" and now - time <= max_age}
       return sorted({name for vol, name in volumes.items() if vol not in fresh})


   def read_volumes(ec2):
       """Return the volumes of all instances with the name of the server."""
       volumes = {}
       for page in ec2.get_paginator("describe_instances").paginate():
           for reservation in page["Reservations"]:
               for instance in reservation["Instances"]:
                   tags = {tag["Key"]: tag["Value"] for tag in instance.get("Tags", [])}
                   name = tags.get("Name", instance["InstanceId"])
                   for disk in instance.get("BlockDeviceMappings", []):
                       volumes[disk["Ebs"]["VolumeId"]] = name
       return volumes


   def read_snapshots(ec2):
       """Return all snapshots that belong to this account."""
       pages = ec2.get_paginator("describe_snapshots").paginate(OwnerIds=["self"])
       return [(s["VolumeId"], s["StartTime"], s["State"]) for page in pages for s in page["Snapshots"]]


   def main():
       ec2 = boto3.client("ec2")
       account = boto3.client("sts").get_caller_identity()["Account"]
       volumes = read_volumes(ec2)
       if not volumes:
           raise SystemExit(f"no servers in account {account}, region {ec2.meta.region_name}. Is this right?")
       missing = without_backup(volumes, read_snapshots(ec2), datetime.now(UTC))
       print(f"account {account}, region {ec2.meta.region_name}: {len(set(volumes.values()))} servers")
       for name in missing:
           print("no fresh backup:", name)
       raise SystemExit(1 if missing else 0)


   if __name__ == "__main__":
       main()
   ```

   ```bash hidden
   export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 backup_report.py; echo "exit code: $?"; AWS_DEFAULT_REGION=us-west-2 python3 backup_report.py
   ```

   ```text title="Example run"
   account 123456789012, region eu-central-1: 3 servers
   no fresh backup: web2
   exit code: 1
   no servers in account 123456789012, region us-west-2. Is this right?
   ```

3. **`now` is handed in,** so a test can choose the time. **`state` is checked,** because a snapshot that has failed also stands in the list. `OwnerIds=["self"]` leaves out the public ones of others.
4. **The second run** was made in a region without servers, `us-west-2`. "0 without backup" would have been formally right, and dangerously wrong.
5. **What is still missing?** The other regions and accounts: a loop around it, with a client for each. And a snapshot is only a real backup if somebody has tried to restore it.

## Demo lab

Files are in
[`labs/programming/python/26-cloud`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/26-cloud).

You write `cleanup.py`, which deletes old snapshots, and which must not become the program from "Why this matters". You need `boto3` and `moto` in your environment. The check simulates AWS inside of the process.

1. `class TooMuch(Exception)`.
2. `find_old(snapshots, now, max_age_days=30)` is a pure function. `snapshots` is a list as boto3 returns it: dictionaries with `SnapshotId`, `StartTime` and, perhaps, `Tags`. It returns the IDs of the snapshots that are **older** than the limit **and** have the tag `cleanup` with the value `yes`, oldest first.
3. `run(ec2, now, *, dry_run=True, most=10)` reads all own snapshots with a paginator, and returns the list of IDs.
4. Without any snapshot at all, and with more than `most` candidates, it raises `TooMuch` and deletes nothing.
5. With `dry_run=True`, which is the default, it deletes nothing.
6. If one deletion fails with a `ClientError`, the others are still done. At the end, a `RuntimeError` names the failed IDs.
7. `.venv/bin/python check.py ~/python/cleanup.py`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```python title="cleanup.py" norun
from datetime import timedelta

from botocore.exceptions import ClientError


class TooMuch(Exception):
    """The plan does not look normal, so a human must look at it."""


def find_old(snapshots, now, max_age_days=30):
    """Return the IDs of old snapshots that are marked for cleaning, oldest first."""
    limit = now - timedelta(days=max_age_days)
    old = []
    for snapshot in snapshots:
        tags = {tag["Key"]: tag["Value"] for tag in snapshot.get("Tags", [])}
        if snapshot["StartTime"] < limit and tags.get("cleanup") == "yes":
            old.append(snapshot)
    return [s["SnapshotId"] for s in sorted(old, key=lambda s: s["StartTime"])]


def run(ec2, now, *, dry_run=True, most=10):
    """Delete old snapshots, and return their IDs. By default, only show them."""
    snapshots = []
    for page in ec2.get_paginator("describe_snapshots").paginate(OwnerIds=["self"]):
        snapshots.extend(page["Snapshots"])
    if not snapshots:
        raise TooMuch("no snapshots found at all. Wrong region, or missing rights?")
    old = find_old(snapshots, now)
    if len(old) > most:
        raise TooMuch(f"{len(old)} deletions, at most {most} are allowed")
    if dry_run:
        return old
    failed = []
    for snapshot_id in old:
        try:
            ec2.delete_snapshot(SnapshotId=snapshot_id)
        except ClientError as error:
            failed.append(f"{snapshot_id}: {error.response['Error']['Code']}")
    if failed:
        raise RuntimeError("could not delete " + ", ".join(failed))
    return old
```

</details>

## Exercises

**Recall**

1. What does the exit code 255 of `ssh` mean?
2. In which order does boto3 look for credentials, and which place is the best one on a server?
3. What is the difference between `spec` and `status`?

**Apply**

4. Write the call that asks `beans` for the number of files in a directory whose name was typed by a user.
5. Write a loop over all objects of the bucket `cup-backups` whose name begins with `orders/`, also if there are more than 1,000.
6. Print all deployments of **all** namespaces that have no memory limit. (`list_deployment_for_all_namespaces`)

**Troubleshoot**

7. `kubectl get pods` works in your terminal, and your program in a pod says `403 Forbidden`. Why?
8. Your report has said "0 problems" since Tuesday. On Tuesday, the rights were tidied up. What do you suspect, and how do you prevent it?
9. `TypeError: '<' not supported between instances of 'NoneType' and 'int'` at `status.ready_replicas < 3`. Explain it.

**Design**

10. A program should stop all test servers in the evening. Which safety measures do you build in?
11. A colleague puts the access key into a variable of the pipeline. "It is masked, after all." What would be better?
12. Write a Python program for creating servers, or use Terraform?

<details>
<summary>Solutions</summary>

1. `ssh` itself has failed: name, connection, key. The command was probably never started.
2. Code, environment, files, role of the machine. The role: short-lived, nothing to steal.
3. What somebody wants, and what is.
4. `ask("beans", f"ls -A {shlex.quote(directory)} | wc -l")`. The quoting is for the shell on the other side.
5. ```python norun
   pages = s3.get_paginator("list_objects_v2").paginate(Bucket="cup-backups", Prefix="orders/")
   for page in pages:
       for item in page.get("Contents", []):
           print(item["Key"], item["Size"])
   ```

   With an empty result, `Contents` is missing completely, therefore `get`.
6. ```python title="no_limits.py"
   from kubernetes import client, config

   config.load_kube_config()
   for deployment in client.AppsV1Api().list_deployment_for_all_namespaces().items:
       for container in deployment.spec.template.spec.containers:
           if "memory" not in (container.resources.limits or {}):
               print(deployment.metadata.namespace, deployment.metadata.name, container.name)
   ```

   ```text title="Example run"
   shop mail main
   shop orders main
   ```

7. In the terminal, you are the user from your `kubeconfig`. In the pod, it is the service account of the pod. It needs a Role and a RoleBinding.
8. It sees nothing any more, and an empty list has no problems. Compare the number of things that were examined with a minimum, and print it in the report: "0 problems in 214 servers".
9. The field does not exist as long as no pod is ready. Use `(status.ready_replicas or 0) < 3`.
10. Only with the tag `env=test`. A tag for exceptions with an end date. A limit. A plan that is sent at noon. Stopping, not deleting. An identity that may only stop, and only servers with this tag.
11. A key that never expires can be stolen, even if it is masked. Better: the pipeline identifies itself with OIDC to the cloud, and gets a role for a few minutes.
12. Terraform or a similar tool: it knows what is already there, shows a plan, and can repeat it without harm. Python for reports, for checks, for cleaning, and for things that need decisions.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.py` in the lab directory should report which servers are too full. It uses a prepared answer instead of real servers, so you can run it anywhere:

```python title="broken.py" norun
ANSWERS = {
    "beans": (0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/vda 100 91 9 91% /\n", ""),
    "web1": (0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/vda 100 12 88 12% /\n", ""),
    "web2": (255, "", "ssh: connect to host web2 port 22: Connection refused"),
    "db1": (0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/vda 100 9 91 9% /\n", ""),
}


def ssh(server, command):
    """Stands for a real call. Returns exit code, output, error text."""
    return ANSWERS[server]


def full_servers(servers, limit="80%"):
    full = []
    try:
        for server in servers:
            code, out, err = ssh(server, "df -P /")
            used = out.splitlines()[1].split()[4]
            if used > limit:
                full.append(server)
    except IndexError:
        pass
    return full


full = full_servers(ANSWERS)
print("full:", ", ".join(full))
if not full:
    print("everything is fine")
```

**What Lena reports:** "It never mentions `web2`. And when I start `web2` again, it says that `db1` is full, with 9 percent!"

The right output, with exit code 1:

```text title="Example run"
full: beans
no answer: web2 (ssh: connect to host web2 port 22: Connection refused)
checked 3 of 4 servers
```

<details>
<summary>Solution</summary>

1. The `try` stands around the whole loop. At `web2`, there is an `IndexError`, and everything after it is silently left out, so also `db1`. Put the check **into** the loop, and look at `code` instead of catching an `IndexError`.
2. `used > limit` compares texts. `"9%"` is greater than `"80%"`, because 9 comes after 8. Convert: `int(used.rstrip("%")) > 80`.
3. Servers that did not answer belong in a second list and into the output.
4. "Everything is fine" may only appear if all servers were checked. Print how many were examined, and use the exit code.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which option of `ssh` prevents that a program waits for a password?
- `ConnectTimeout=5`
+ `BatchMode=yes`
- `StrictHostKeyChecking=no`
! It fails at once instead.

? One of 200 servers does not answer. What should your report do?
- Stop
- Leave it out
+ Go on, and name it at the end
! Missing answers are also a result.

? Type the method of a boto3 client that helps you to read all pages. Only its name.
= get_paginator
= get_paginator()
! `client.get_paginator("describe_instances").paginate()`.

? Where does a program on a cloud server best get its credentials from?
- From the source code
- From a file in Git
+ From the role of the machine
! Short-lived, and nobody has to store them.

? `deployment.status.ready_replicas` is `None`. What does it mean?
+ No pod is ready
- The deployment does not exist
- You have no rights
! The field is missing as long as the number is 0.

? What does `dry_run="All"` do in Kubernetes?
- It deletes everything on trial
+ The server checks everything, and saves nothing
- It only runs on your computer
! Rights and rules are checked, too.

? Which condition for deleting is safer?
- Everything that does not have the tag `env=prod`
+ Only what has the tag `cleanup=yes`
- Everything older than a year
! If a tag is missing, nothing happens in the safe version.

? A tool finds no servers at all. What is the best reaction?
- "Everything is fine"
- Try again forever
+ Stop, and ask whether region and rights are right
! An empty answer is suspicious.

? Kubernetes answers 409 when you write. What has happened?
- You have no rights
+ Somebody has changed the object since you read it
- The server is overloaded
! Read again, and repeat your change.

? Type the Kubernetes field, one word, that contains what somebody wants.
= spec
! `status` is what is.
```

## Common mistakes

- **Only the first page,** or only one region. Both look like a complete answer.
- **A key in the code.** Robots find published keys within minutes.
- **One identity with all rights for all programs.** Then every mistake is as large as possible.
- **Asking in a loop every second,** instead of using a waiter or a watch.

## In production

- **Record what your tools do:** AWS CloudTrail and the audit log of Kubernetes show who has called what. A `User-Agent` of your own helps to find your program there.
- **Costs:** a forgotten loop that creates servers is expensive. Set a budget alarm in every account.
- **Other providers** have the same patterns under other names: `azure-identity` with the `azure-mgmt-*` packages, and `google-cloud-*`.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go | The first language of this world: Kubernetes, Terraform, Docker and most operators are written in it. `client-go` can do more than the client for Python |
| Rust | There are official SDKs for AWS, and `kube-rs` for Kubernetes |
| Shell | `aws ... --output json \| jq` and `kubectl -o json` are often enough for a question that you ask only once |

## Oral questions

1. *How do you run something on 200 servers?* Strong answer: batch mode, timeouts, results and errors separately, in parallel with a limit, Ansible for changes. ([Many servers](#many-servers))
2. *Where do credentials come from in a good design?* Strong answer: role, short-lived, OIDC, least rights. ([Credentials](#where-do-the-credentials-come-from))
3. *How do you make a tool that deletes safe?* Strong answer: clear marks, limit, empty answer, plan, reversible, log, rights. ([The rules](#the-rules-for-programs-with-great-power))
4. *What is a controller in Kubernetes?* Strong answer: watch, compare `spec` and `status`, bring closer, repeat. ([Kubernetes](#kubernetes))
5. *How do you test such programs?* Strong answer: pure decision, moto or a fake, dry run on the server, one account for tests. ([Worked example](#worked-example))

## Cheat sheet

| Task | How |
| --- | --- |
| Command on a server | `["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "--", host, command]` |
| Protect a value for the other shell | `shlex.quote(value)` |
| Client for AWS | `boto3.client("ec2", region_name="...")` |
| All pages | `client.get_paginator("NAME").paginate(...)` |
| Error code | `except ClientError as e: e.response["Error"]["Code"]` |
| Wait | `client.get_waiter("NAME").wait(...)` |
| Who am I? | `boto3.client("sts").get_caller_identity()` |
| Kubernetes, outside and inside | `config.load_kube_config()`, `config.load_incluster_config()` |
| List | `client.CoreV1Api().list_namespaced_pod("NS").items` |
| Change | `patch_namespaced_...(name, ns, body, dry_run="All")` |
| Changes as they come | `watch.Watch().stream(f, ...)` |

## Primary sources

- [boto3](https://docs.aws.amazon.com/boto3/latest/), [moto](https://docs.getmoto.org/)
- [Kubernetes client for Python](https://github.com/kubernetes-client/python), [the Kubernetes API](https://kubernetes.io/docs/reference/using-api/)
- [OpenSSH: `ssh_config`](https://man.openbsd.org/ssh_config)

```next
You see all servers, disks and pods in one report, and your tools stop by themselves when a day looks strange.
Every morning, the report says how it is now. "Is it getting better or worse?" asks Mira. For that, somebody must remember yesterday. 400 text files will not do it any more.
/programming/python/27-databases/ | Databases
```
