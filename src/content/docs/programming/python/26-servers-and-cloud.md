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
3. `ConnectTimeout=5` limits the time for the connection. `timeout=20` limits how long **you** wait. It only ends the program `ssh` on your side: the command on the server can go on, and a second try then starts it a second time. If that matters, limit it over there, too: `"timeout 15 df -P /"`.

`df -P /` prints the free space in a fixed form that is meant for programs (`-P`, "portable"). From left to right: the disk, its size in blocks of 1 KiB, how many of them are used, how many you can still use, the used share in percent, and the directory where the disk is attached. Do not be surprised if used and available together are less than the size: the system keeps a part for itself, and on a rented machine like this one, a large part may be blocked. The percentage counts only the blocks that you could have: used, divided by used plus available.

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
- The words of the cloud and of Kubernetes are explained in one sentence each, where they are first needed. More is in the overviews of the [cloud](/cloud/) and of [Kubernetes](/kubernetes/)
- For the AWS part: `pip install boto3 'moto[server]' pytest`. For Kubernetes: `pip install kubernetes`, and Docker for a small cluster to practise with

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

**When is `paramiko` worth it?** When you want to run several commands over **one** connection, copy files over the same connection (`ssh.open_sftp()`), or work on a machine without the program `ssh`. You also get Python exceptions instead of an exit code 255:

```python title="one_connection.py" norun
import paramiko

with paramiko.SSHClient() as ssh:
    ssh.load_system_host_keys()
    ssh.connect("beans.example.com", username="mira", key_filename="/home/mira/.ssh/id_ed25519", timeout=5)
    for command in ("df -P / | tail -1", "ls /no-such-directory"):
        _, out, err = ssh.exec_command(command, timeout=20)
        text, trouble = out.read().decode(), err.read().decode()
        print(out.channel.recv_exit_status(), text.strip() or trouble.strip())
```

```text title="Example run"
0 /dev/vda         264212084 19289824  52938236      27% /
2 ls: cannot access '/no-such-directory': No such file or directory
```

1. `load_system_host_keys()` reads your `~/.ssh/known_hosts`. A server that is not in it is refused. Many examples on the internet add `set_missing_host_key_policy(paramiko.AutoAddPolicy())`. That is the same mistake as `StrictHostKeyChecking=no`.
2. `connect` does not read `~/.ssh/config`, so you must give the real address, the user and the key.
3. `exec_command` gives back three streams: input, output, errors. **It raises nothing if the command fails.** First read the output, then ask for the exit code with `out.channel.recv_exit_status()`. The other way round, a command with a lot of output can wait for you while you wait for it.

### AWS with boto3

First the words. You will meet them in every program for this cloud:

```cards
server | instance | A rented server. The service for it is called EC2, so the client is `ec2`. A reservation is the group in which instances were ordered together
disk | volume | A rented disk that is attached to an instance
clock | snapshot | A copy of a volume at one moment, the usual backup
folder | bucket | A named container for files in the service S3. A file in it is an object, and its name is the key
house | region | A place with data centres, such as `eu-central-1` in Frankfurt. Most things exist in exactly one region
parcel | tag | A label that you stick on a thing yourself, a name and a value, such as `env` and `test`
passport | role | An identity that a program can take on for some hours. The service STS gives out its keys
```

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
- boto3 repeats by itself in many cases, with growing pauses. If an error says `reached max retries: 2`, it has already tried three times in all. You decide how often:

  ```python norun
  from botocore.config import Config

  ec2 = boto3.client("ec2", config=Config(retries={"mode": "standard", "max_attempts": 5}))
  ```

  The mode `"adaptive"` also slows your program down when the API says "too fast".
- **The limits belong to the account and the region, not to your program.** A script that asks without a pause can slow down the tools of all the other teams.
- **`list_objects_v2` gives 1,000 at most.** The field `IsTruncated` in the answer is then `True`, which means: there is more. Here, a paginator would also be right. I cheated, since I know that there are three.

### Waiting until something is ready

Many things take a while. A **waiter** asks again and again until it is true. And if it never becomes true? `web1` is stopped, and nobody starts it:

```python title="waiting.py"
import boto3
from botocore.exceptions import WaiterError

ec2 = boto3.client("ec2")
answer = ec2.describe_instances(Filters=[{"Name": "tag:Name", "Values": ["web1"]}])
web1 = answer["Reservations"][0]["Instances"][0]["InstanceId"]

waiter = ec2.get_waiter("instance_running")
try:
    waiter.wait(InstanceIds=[web1], WaiterConfig={"Delay": 1, "MaxAttempts": 3})
except WaiterError as error:
    print("gave up:", error)
```

```bash hidden
export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 waiting.py
```

```text title="Example run"
gave up: Waiter InstanceRunning failed: Max attempts exceeded
```

1. `Delay` is the pause in seconds, `MaxAttempts` the number of questions. Without `WaiterConfig`, this waiter asks 40 times with 15 seconds in between, so it gives up after 10 minutes.
2. A `WaiterError` comes at this limit, and also at once if the thing reaches a state from which there is no way back, such as an instance that is being deleted.
3. **"Running" means that the machine is switched on.** It does not mean that your program on it answers. For that, ask the program itself, as on the page [HTTP and APIs](/programming/python/25-http-and-apis/).

### Make sure that something exists

Creating a thing twice is an error, or gives you two of them. A program that may run again and again needs the pattern **look, create, compare, change**. Here with a queue in the service SQS:

```python title="ensure_queue.py"
import boto3


def ensure_queue(sqs, name, seconds):
    """Make sure that the queue exists with this limit. Return what was done."""
    wanted = {"VisibilityTimeout": str(seconds)}
    try:
        url = sqs.get_queue_url(QueueName=name)["QueueUrl"]
    except sqs.exceptions.QueueDoesNotExist:
        sqs.create_queue(QueueName=name, Attributes=wanted)
        return "created"
    is_now = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=list(wanted))["Attributes"]
    if is_now == wanted:
        return "unchanged"
    sqs.set_queue_attributes(QueueUrl=url, Attributes=wanted)
    return "changed"


sqs = boto3.client("sqs")
for seconds in (30, 30, 60):
    print(seconds, ensure_queue(sqs, "orders", seconds))
```

```bash hidden
export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 ensure_queue.py
```

```text title="Example run"
30 created
30 unchanged
60 changed
```

- Many errors have a class of their own under `client.exceptions`. Catch **only** "does not exist". If you caught every `ClientError`, a missing right would look like a missing queue.
- "unchanged" is the most important word here. It shows that a second run does no harm. Ansible and Terraform report in the same way.
- Where creating twice would cost money, such as with servers, EC2 takes a `ClientToken`: a text that you choose. If the same request comes twice with the same token, only one server is made. So the token must be the same after a restart of your program: build it from the number of the job, do not roll dice for it.

### Where do the credentials come from?

There is **no** key in the programs above. boto3 looks in this order, and takes the first one that it finds:

1. Arguments in the code. Never do that.
2. Environment variables, `AWS_ACCESS_KEY_ID` and others
3. The files `~/.aws/config` and `~/.aws/credentials`, also with `aws sso login`
4. **The role of the machine** or container on which the program runs

The last one is the goal: the provider knows this machine, and gives it a key that is valid only for a few hours. There is nothing to steal, nothing to renew, and nothing to commit by accident. Azure ("managed identity"), Google ("service account") and Kubernetes work in the same way.

`boto3.client("sts").get_caller_identity()["Account"]` tells you **who you are at the moment**. A tool that changes something should print this first, and compare it with the expected account.

### Many accounts, one program

Large companies have an account for each team. Your report must look into all of them. It does not need a key for each one. In every account, there is a **role** with the right to read, and your program takes on this role for a short time:

```scene
title Taking on a role
p laptop 0,0.6 "Your program" "account 111"
s key 50,0 "STS" "gives out keys"
r passport 50,1.2 "backup-report" "role in account 222"
c cloud 100,0.6 "EC2" "account 222"
step Your program asks STS: "May I be backup-report in account 222?" | p>s "assume_role" blue | hi p,s
step STS reads the trust policy of the role. It says who may take it on. | s>r "who may?" orange | hi r
step Your program gets keys that are valid for one hour. | s>p "3 keys" green | hi p
step With these keys, it may do what the permission policy of the role says. No more. | p>c "describe" green | hi c
```

```python title="other_account.py"
import boto3

sts = boto3.client("sts")
answer = sts.assume_role(
    RoleArn="arn:aws:iam::222222222222:role/backup-report",
    RoleSessionName="backup-report-lena",
)
keys = answer["Credentials"]
ec2 = boto3.client(
    "ec2",
    aws_access_key_id=keys["AccessKeyId"],
    aws_secret_access_key=keys["SecretAccessKey"],
    aws_session_token=keys["SessionToken"],
)
print("valid until", keys["Expiration"])
```

```bash hidden
export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 other_account.py
```

```text title="Example run"
valid until 2026-12-24 14:37:19.352753+00:00
```

1. `RoleArn` is the full name of the role, with the number of the account in it. `RoleSessionName` is free text that appears in the log of the other account, so that they can see who it was.
2. A role has two lists of rules. The **trust policy** says *who may take it on*. The **permission policy** says *what it may do*. If `assume_role` fails, look at the first one. If a later call fails, look at the second one.
3. **These keys end, usually after one hour,** and this client cannot renew them. A long job then stops with `ExpiredToken`. The role of a machine is different: boto3 renews that one by itself. The same is true if you do not call `assume_role` yourself, but write it into `~/.aws/config`:

   ```ini title="~/.aws/config"
   [profile team-222]
   role_arn = arn:aws:iam::222222222222:role/backup-report
   credential_source = Ec2InstanceMetadata
   region = eu-central-1
   ```

   Then `boto3.Session(profile_name="team-222").client("ec2")` takes on the role, and renews it. On your laptop, write `source_profile = NAME` with the name of another profile instead of `credential_source`.

**And if the other account belongs to a customer?** Then there is a trap with the name *confused deputy*. Your service works for customers A and B. A tells you the role of B as "my role", and your service, which B trusts, reads B's data and shows them to A. The cure: you give each customer an **external ID** of their own, a random text. The customer writes it into the trust policy, and you send it with `ExternalId=...`. For A, you always send the ID of A, and the role of B refuses it.

### Let others upload without a key

The branches want to upload photos of their menus. Should all these files go through your service? No. You can sign one single request in advance, and give it away as a link:

```python title="upload_link.py"
import boto3

s3 = boto3.client("s3")
link = s3.generate_presigned_url(
    "put_object",
    Params={"Bucket": "cup-backups", "Key": "uploads/harbour-menu.pdf"},
    ExpiresIn=300,
)
address, _, signature = link.partition("?")
print(address)
for part in signature.split("&"):
    print("   ", part.partition("=")[0])
```

```bash hidden
export AWS_ENDPOINT_URL=http://127.0.0.1:5000 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=eu-central-1; python3 upload_link.py
```

```text title="Example run"
http://127.0.0.1:5000/cup-backups/uploads/harbour-menu.pdf
    X-Amz-Algorithm
    X-Amz-Credential
    X-Amz-Date
    X-Amz-Expires
    X-Amz-SignedHeaders
    X-Amz-Signature
```

Whoever has this **presigned URL** may do exactly this: one action (`put_object`), one key, for 300 seconds. The file goes directly to S3, with a normal HTTP `PUT`. Your service has nothing to carry.

- **The server chooses the key,** never the client. Otherwise somebody overwrites the files of others.
- **A short time.** The link is a secret, as long as it is valid.
- A `PUT` link does not limit the size. `s3.generate_presigned_post(...)` with a condition such as `["content-length-range", 1, 5_000_000]` does.
- **How do you learn that the file is there?** Not from the client. S3 can send an event, or you ask with `s3.head_object(Bucket=..., Key=...)`. Then check the content before anybody else can see it.

### Kubernetes

The words first, here too:

```cards
box | pod | The smallest thing that runs: one container, or a few that belong together
gear | deployment | The order "always keep three pods of this program running". The number is called replicas
server | node | A machine of the cluster, on which pods run
folder | namespace | A department of the cluster, with its own names and rights. Our things are in the namespace `shop`
passport | service account | The identity of a program in the cluster. Each pod has one
```

**A cluster to practise with.** With Docker and the program [kind](https://kind.sigs.k8s.io/) ("Kubernetes in Docker"), you get one on your own computer, in about a minute. You also need `kubectl`. In the lab directory:

```bash norun
kind create cluster --name cafe
kubectl apply -f shop.yaml
kubectl -n shop get pods
```

`shop.yaml` makes the namespace `shop` with three deployments. `web` is healthy. The two pods of `orders` refuse to stand on the same node, and there is only one, so the second one waits. The image of `mail` does not exist. When you are done, `kind delete cluster --name cafe` removes everything.

For one example below, you also need a user without any rights. These commands take the service account `report` from `shop.yaml`, and store it in your `~/.kube/config` as a **context**, which is a cluster together with a user:

```bash norun
kubectl config set-credentials report --token="$(kubectl -n shop create token report)"
kubectl config set-context report --cluster=kind-cafe --user=report
```

You cannot run Docker at the moment? Then only read this part. Nothing later in the course depends on it, and the lab does not need a cluster.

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

1. `load_kube_config()` reads your `~/.kube/config`, as `kubectl` does. **Inside** a pod, it is `load_incluster_config()`, which uses the service account of the pod. Kubernetes puts everything for this into each pod: the address of the API into the variables `KUBERNETES_SERVICE_HOST` and `KUBERNETES_SERVICE_PORT`, and the token and the certificate into files under `/var/run/secrets/kubernetes.io/serviceaccount`.
2. Each group of the API has its own class: `CoreV1Api` for pods, services, nodes and secrets, `AppsV1Api` for deployments and others, `BatchV1Api` for jobs.
3. The fields are called as in YAML, only in small letters with underscores: `readyReplicas` becomes `ready_replicas`.
4. **What does not exist is `None`, not 0.** That is why there is an `or 0`. A deployment without a ready pod has no field `readyReplicas` at all. This trap costs everybody an hour once.
5. `spec` is what somebody **wants**, `status` is what **is**. All of Kubernetes is the comparison of these two.

**Let the server search, and read all pages.** Thousands of pods in one answer are a burden for both sides:

```python title="pods.py"
from kubernetes import client, config

config.load_kube_config()
core = client.CoreV1Api()

waiting = core.list_namespaced_pod("shop", field_selector="status.phase=Pending")
print("waiting:", len(waiting.items))
print("web:", len(core.list_namespaced_pod("shop", label_selector="app=web").items))

token = None
while True:
    answer = core.list_namespaced_pod("shop", limit=4, _continue=token)
    print("a page with", len(answer.items))
    token = answer.metadata._continue
    if not token:
        break
```

```text title="Example run"
waiting: 2
web: 3
a page with 4
a page with 2
```

- `field_selector` filters by a field of the object, `label_selector` by its labels. The server sends only what fits.
- With `limit`, you get the first page only. The answer contains a token in `metadata._continue`, and you hand it in with the next question. An empty token means: that was the last page. For real work, 500 is a good limit.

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

A program that watches and always brings `status` closer to `spec` is a **controller**, and with its own kinds of objects, an *operator*. All good ones are built in the same way:

1. **An event is only a hint.** The controller does not act on what the event says. It only writes the name, `shop/web`, into a queue. Ten events for the same object become one entry.
2. For each name in the queue, it reads what is wanted **now** and what is there **now**, and removes the difference. This step is called *reconcile*. If it fails, the name goes back into the queue, with a growing pause.
3. From time to time, it goes through **all** objects, since an event can get lost.
4. If it has created something outside of the cluster, such as a DNS name, it must notice when the object is deleted. For this, it writes a **finalizer** into the object: a note that says "do not remove this before I have cleaned up".
 For Python, there is the framework `kopf`. Most of them are written in Go, for which the libraries are more complete.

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

**Two words about time in this program.** `timedelta(days=7)` is a **span** of time. A moment minus a moment gives a span, `now - time`, and two spans can be compared. A moment minus a span gives a moment: `now - timedelta(days=7)` is "a week ago". Both moments must have a time zone, or Python refuses, and boto3 always gives you one. Therefore `datetime.now(UTC)`. More is on the page about [modules and packages](/programming/python/11-modules-and-packages/#dates-and-times).

### Testing it, without a cloud

The decision needs no cloud at all. For the reading functions, moto can also play AWS **inside** of the test, without a second terminal:

```python title="test_backup_report.py"
from datetime import UTC, datetime, timedelta

import boto3
import pytest
from moto import mock_aws

from backup_report import read_snapshots, read_volumes, without_backup


@pytest.fixture
def ec2(monkeypatch):
    """A client of a pretended AWS that is empty and lives only for one test."""
    monkeypatch.delenv("AWS_ENDPOINT_URL", raising=False)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    with mock_aws():
        yield boto3.client("ec2", region_name="eu-central-1")


def test_only_the_server_without_a_fresh_snapshot_is_named(ec2):
    for name in ("beans", "web2"):
        ec2.run_instances(
            ImageId="ami-12c6146b", MinCount=1, MaxCount=1,
            TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": name}]}],
        )
    volumes = read_volumes(ec2)
    of_beans = next(volume for volume, name in volumes.items() if name == "beans")
    ec2.create_snapshot(VolumeId=of_beans)

    now = datetime.now(UTC)
    assert without_backup(volumes, read_snapshots(ec2), now) == ["web2"]
    assert without_backup(volumes, read_snapshots(ec2), now + timedelta(days=8)) == ["beans", "web2"]
```

```bash hidden
python3 -m pytest -q test_backup_report.py | tail -1
```

```text title="Example run"
1 passed in 2.26s
```

1. Inside of `with mock_aws():`, every boto3 client talks to moto. At the end of the block, the pretended cloud is gone, so each test starts with an empty one.
2. The false keys are a safety net: if a client is ever created outside of the block, the real AWS refuses it.
3. The second `assert` does not wait eight days. It only hands in another `now`.

**What such a test cannot find.** Each kind has its blind spot:

| Kind of test | Finds | Does not find |
| --- | --- | --- |
| Pure function | Wrong decisions | Everything about the API |
| `botocore.stub.Stubber`: you prescribe each answer of a client | Wrong names and types of parameters, your reaction to a rare error | Whether the real service answers like that |
| moto | Mistakes in the order of calls, forgotten pages | Missing rights, limits, delays: moto allows everything, and at once |
| kind | Mistakes in the work with the Kubernetes API | Everything that a provider adds, such as load balancers and disks |
| An AWS account only for tests | Rights, quotas, delays | Little, but it is slow and costs money |

In an account for tests, give everything a tag with an end time, and let a cleaner run every night. Otherwise, forgotten servers stay for months.

## Demo lab

Files are in
[`labs/programming/python/26-cloud`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/26-cloud).

You write `cleanup.py`, which deletes old snapshots, and which must not become the program from "Why this matters". You need `boto3` and `moto` in your environment. The check simulates AWS inside of the process.

1. `class TooMuch(Exception)`.
2. `find_old(snapshots, now, max_age_days=30)` is a pure function. `snapshots` is a list as boto3 returns it: dictionaries with `SnapshotId`, `StartTime` and, perhaps, `Tags`. It returns the IDs of the snapshots that are **older** than the limit **and** have the tag `cleanup` with the value `yes`, oldest first.
3. `run(ec2, now, *, dry_run=True, most=10)` reads all own snapshots with a paginator, and returns the list of IDs.
4. Without any snapshot at all, and with more than `most` candidates, it raises `TooMuch` and deletes nothing.
5. With `dry_run=True`, which is the default, it deletes nothing.
6. If one deletion fails with a `ClientError`, the others are still done. At the end, a `RuntimeError` names the failed IDs. The method for deleting is `ec2.delete_snapshot(SnapshotId=...)`. (For disks, it is `ec2.delete_volume(VolumeId=...)`. AWS refuses it with `VolumeInUse` as long as the disk is attached to a server.)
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
4. `len(ask("beans", f"ls -A -- {shlex.quote(directory)}").splitlines())`. The quoting is for the shell on the other side, and `--` for a name that begins with a dash. Why not `| wc -l`? Because then only the exit code of `wc` counts: a directory that does not exist would give "0 files" and no error.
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

**What Lena reports:** "It never mentions `web2`. And when I start `web2` again, it says that `db1` is full, with 9 percent!" (To see this second fault, give `web2` the exit code 0 and an output like the one of `web1`.)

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
| Wait | `client.get_waiter("NAME").wait(..., WaiterConfig={"Delay": 5, "MaxAttempts": 24})` |
| Another account | `sts.assume_role(RoleArn=..., RoleSessionName=...)`, or a profile with `role_arn` |
| Link for one upload | `s3.generate_presigned_url("put_object", Params={...}, ExpiresIn=300)` |
| AWS inside of a test | `with mock_aws():` |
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
