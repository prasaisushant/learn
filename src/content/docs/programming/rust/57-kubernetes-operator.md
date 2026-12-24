---
title: "A Kubernetes operator"
description: Teach Kubernetes a new word. Write steward, an operator in Rust with kube-rs. A custom resource, a control loop that repairs what is broken, owners and finalizers, and tests against a false API server.
sidebar:
  label: A Kubernetes operator
  order: 57
---

*Tested with Rust 1.100.1 (edition 2024), kube 5.3, k8s-openapi 0.29, Kubernetes 1.38. The output was made on a cluster with a simulated node (kwok): the objects are real, but no containers run. Time: about 2.5 hours with the lab.*

```story
In good hotels, there is a **steward**. You do not say to them: "Please fetch a towel, go up to the third floor, open room 9, and lay it on the chair." You say: "In room 9, there should always be two towels."
And then it is so. Somebody takes one away: after a while, there are two again. Nobody has reported it. The steward simply walks round and round with their list and compares.
"And if I write three on the list?", asks Zoë. "Then there will soon be three." "And if I cross out the whole room?" "Then the steward clears it out", says Emil. "And before that, they ask whether somebody has forgotten their glasses in there."
```

```guess
? You delete a Deployment that an operator looks after. The operator has never been told about it. What happens?
- Nothing, deleted is deleted
+ After a moment it is there again
- The operator crashes
! It does not react to your command. It compares the world with the slip, finds something missing, and makes it again. You'll see it below in under two seconds.
```

## The basics first

### Kubernetes in four sentences

[Kubernetes](/kubernetes/) runs containers on many computers. Everything in it is an **object**, a piece of text such as "Deployment `web`: 3 copies of `nginx`". All objects lie behind one door, the **API server**. And around it, small programs run without end, each one responsible for one kind of object, which make true what is written there: the **controllers**.

You can add two things of your own:

1. A new **kind of object**, for example `Cafe`. The description of it is called **CRD** (*custom resource definition*).
2. A **controller** of your own that makes `Cafe` true.

Both together are called an **operator**, because it contains the knowledge of a human operator: how to set up a café, how to repair it, how to close it.

```scene
title The steward's round
you person 0,1 "Zoë" "writes the slip"
api server 40,1 "API server" "all slips"
st gear 80,0 "steward" "compares"
dep box 80,2.4 "Deployment" "airport-till"
you -- api
api -- st
api -- dep
step Zoë writes a slip: café airport, 2 tills. | you>api "2 tills" blue | api
step The steward hears that something about this café has changed. Not what. | api>st "airport!" gray | st
step They look at the slip, and say what they want to have. | st>api "I want: 2 copies" orange | st
step The API server makes what is missing. | api>dep "make" green | dep
step Somebody deletes the Deployment. The steward again only hears: airport! | dep>api "deleted" red; api>st "airport!" gray | st
step They do exactly the same as before. It is there again. | st>api>dep "I want: 2 copies" green | dep
```

### Level, not edge

This is the most important thought of the page. There are two ways to react:

| | Example | What if a message gets lost? |
| --- | --- | --- |
| By **event** (*edge*) | "A towel was taken, so bring one" | One is missing for ever |
| By **state** (*level*) | "There should be 2, there is 1, so bring one" | The next look notices it |

A controller always works by state. The function gets only the name, and no information about what has happened. That feels strange at first, and it is the reason why such systems heal themselves. You know it from [the job system](/programming/rust/56-job-system/): the bell is for speed, looking is for correctness.

:::tip[First visit?]
Read the basics, "The loop", and the worked example. You do not need a cluster for the lab, its tests bring a false API server along.
:::

## Why this matters

On 11 December 2024, ChatGPT and the API of OpenAI were gone for more than four hours. A new small service had been rolled out, for collecting measurements. It ran on **every node** of every cluster, and on every node it asked the API server expensive questions. In the test cluster, that was fine. In the largest clusters, thousands of nodes asked at the same time, and the API servers went to their knees.

Then the trap snapped shut: to remove the service, you need the API server.

An operator is exactly such a program. It sits at the most sensitive place of the whole system and may ask as much as it wants. So two things matter: that it does the right thing, and that it is **quiet** as long as nothing is to be done.

## Objectives

After this page you can:

- describe a kind of object as a Rust struct, and get validation for free
- write a loop that works by state, and may be interrupted anywhere
- use server-side apply, and explain what a field manager is
- let Kubernetes clean up with owners, and clean up yourself with finalizers
- recognise and prevent an operator that wakes itself up for ever
- test all of it without a cluster

## Prerequisites

- What a Deployment and a Service are ([Kubernetes](/kubernetes/), overview)
- [HTTP clients](/programming/rust/37-http-clients/), [Traits](/programming/rust/17-traits/), [Macros](/programming/rust/46-macros/) (what `derive` does)
- For the worked example a cluster to play with, for instance [kind](https://kind.sigs.k8s.io/), and `kubectl`

## Mental model

```mermaid
flowchart TD
  A["Something about airport<br/>has changed, or 5 minutes are over"] --> B["reconcile(airport)"]
  B --> C{"Is it being deleted?"}
  C -->|no| D["Promise the farewell<br/>(finalizer), if not yet done"]
  D --> E["Apply: Deployment, Service"]
  E --> F["Status changed?<br/>Only then write it"]
  F --> G["Done. Wait for the next call"]
  C -->|yes| H["Save the slip"]
  H --> I["Remove the finalizer.<br/>Now it may disappear"]
  E -->|error| R["Again in 5 seconds"]
```

## In depth

### The new word

```bash norun
kind create cluster --name cafe
```

```bash
cargo new steward -q
cd steward
cargo add anyhow futures schemars serde_json thiserror tracing tracing-subscriber -q
cargo add serde --features derive -q
cargo add tokio --features full -q
cargo add kube --features runtime,client,derive -q
cargo add k8s-openapi --features latest,schemars -q
```

`kube` is the client and the loop. `k8s-openapi` contains all the kinds of Kubernetes as Rust structs, made from its official description.

```rust title="src/cafe.rs"
use kube::CustomResource;
use schemars::JsonSchema;
use serde::{Deserialize, Serialize};

/// What a person writes on the slip.
#[derive(CustomResource, Clone, Debug, Deserialize, Serialize, JsonSchema)]
#[kube(group = "shop.example.com", version = "v1", kind = "Cafe", plural = "cafes", namespaced)]
#[kube(status = "CafeStatus")]
#[kube(printcolumn = r#"{"name": "Tills", "type": "integer", "jsonPath": ".spec.tills"}"#)]
#[kube(printcolumn = r#"{"name": "Ready", "type": "integer", "jsonPath": ".status.ready"}"#)]
#[serde(rename_all = "camelCase")]
pub struct CafeSpec {
    /// The number of tills.
    #[schemars(range(min = 1, max = 10))]
    pub tills: i32,
    pub image: String,
    /// A closed café has no tills, but it keeps everything else.
    #[serde(default)]
    pub closed: bool,
}

/// What the steward has seen.
#[derive(Clone, Debug, Default, Deserialize, Serialize, JsonSchema, PartialEq)]
#[serde(rename_all = "camelCase")]
pub struct CafeStatus {
    pub ready: i32,
    /// To which version of the slip this belongs.
    pub observed_generation: Option<i64>,
}
```

You write a struct `CafeSpec`. The macro `CustomResource` makes a second type of it: **`Cafe`**, with `metadata`, `spec` and `status`, as each object in Kubernetes has them. And it writes the CRD.

- **`spec`** belongs to the person: what should be. **`status`** belongs to the steward: what is. Never mix these up.
- **`range(min = 1, max = 10)`** goes into the CRD. The API server checks it, *before* your program sees anything. The comments `///` go in there too, and `kubectl explain` shows them.
- **`#[serde(default)]`:** without this, all old slips would become invalid as soon as you add a field.
- **`observed_generation`:** Kubernetes counts up `generation` with every change of the `spec`. If 4 stands there and 3 here, the status is still from before.

The object is, by the way, the same one as in [the Go course](/programming/go/48-controllers/): group, version, kind, `tills` and `image`. An operator in Go and one in Rust can look after the same slips. The API server is the contract.

### What is wanted

Keep the thinking away from the network. This file has only functions from `Cafe` to "wanted object":

```rust title="src/wanted.rs"
//! From the slip to the wanted world. No network, so everything here can be tested at once.
use crate::cafe::{Cafe, CafeStatus};
use k8s_openapi::api::apps::v1::Deployment;
use k8s_openapi::api::core::v1::{ConfigMap, Service};
use kube::{Resource, ResourceExt};
use serde_json::{Value, from_value, json};

/// The same for all things that belong to this café.
fn head(cafe: &Cafe) -> Value {
    json!({
        "name": format!("{}-till", cafe.name_any()),
        "namespace": cafe.namespace(),
        "labels": { "app.kubernetes.io/managed-by": "steward", "cafe": cafe.name_any() },
        // If the café is deleted, Kubernetes clears these things away too.
        "ownerReferences": [cafe.controller_owner_ref(&())],
    })
}

pub fn deployment(cafe: &Cafe) -> Deployment {
    let labels = json!({ "cafe": cafe.name_any() });
    let wanted = json!({
        "metadata": head(cafe),
        "spec": {
            "replicas": if cafe.spec.closed { 0 } else { cafe.spec.tills },
            "selector": { "matchLabels": labels },
            "template": {
                "metadata": { "labels": labels },
                "spec": { "containers": [{
                    "name": "till",
                    "image": cafe.spec.image,
                    "ports": [{ "containerPort": 80 }],
                }]},
            },
        },
    });
    from_value(wanted).expect("a valid Deployment")
}

pub fn service(cafe: &Cafe) -> Service {
    let wanted = json!({
        "metadata": head(cafe),
        "spec": { "selector": { "cafe": cafe.name_any() }, "ports": [{ "port": 80 }] },
    });
    from_value(wanted).expect("a valid Service")
}

/// What remains of a café that has been deleted. On purpose without an owner.
pub fn farewell(cafe: &Cafe) -> ConfigMap {
    let wanted = json!({
        "metadata": { "name": format!("{}-farewell", cafe.name_any()), "namespace": cafe.namespace() },
        "data": { "spec": serde_json::to_string(&cafe.spec).expect("our own type") },
    });
    from_value(wanted).expect("a valid ConfigMap")
}

pub fn status(cafe: &Cafe, seen: &Deployment) -> CafeStatus {
    let ready = seen.status.as_ref().and_then(|status| status.ready_replicas).unwrap_or(0);
    CafeStatus { ready, observed_generation: cafe.metadata.generation }
}
```

- **`json!` and then `from_value`:** the structs of Kubernetes have dozens of optional fields. As JSON, you write only what you mean, and it looks like the YAML that everybody knows. Mistakes in the types are caught by the first test.
- **`ownerReferences`:** "these things belong to this café". If the café is deleted, the garbage collection of Kubernetes deletes them. You don't have to write a line for it.
- **`farewell`** deliberately has no owner, otherwise it would be cleared away as well.

### The loop

```rust title="src/control.rs"
use crate::cafe::Cafe;
use crate::wanted;
use futures::StreamExt;
use k8s_openapi::api::apps::v1::Deployment;
use kube::api::{Patch, PatchParams};
use kube::runtime::controller::{Action, Controller};
use kube::runtime::finalizer::{self, Event, finalizer};
use kube::runtime::watcher;
use kube::{Api, Client, Resource, ResourceExt};
use serde::{Serialize, de::DeserializeOwned};
use serde_json::json;
use std::fmt::Debug;
use std::sync::Arc;
use std::time::Duration;

const NAME: &str = "steward";
const FAREWELL: &str = "shop.example.com/farewell";

#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error(transparent)]
    Kube(#[from] kube::Error),
    #[error("finalizer: {0}")]
    Finalizer(#[source] Box<finalizer::Error<Error>>),
}

/// Runs until the program gets a signal to end.
pub async fn run(client: Client) {
    let cafes: Api<Cafe> = Api::all(client.clone());
    let deployments: Api<Deployment> = Api::all(client.clone());
    Controller::new(cafes, watcher::Config::default())
        .owns(deployments, watcher::Config::default())
        .shutdown_on_signal()
        .run(reconcile, on_error, Arc::new(client))
        .for_each(|result| async {
            if let Err(error) = result {
                tracing::debug!(%error);
            }
        })
        .await;
}

/// Makes the world as it is on the slip. Knows nothing of what has happened, only what should be.
pub async fn reconcile(cafe: Arc<Cafe>, client: Arc<Client>) -> Result<Action, Error> {
    let namespace = cafe.namespace().expect("a café has a namespace");
    let cafes: Api<Cafe> = Api::namespaced((*client).clone(), &namespace);
    let result = finalizer(&cafes, FAREWELL, cafe, |event| async {
        match event {
            Event::Apply(cafe) => make_true(&client, &cafe).await,
            Event::Cleanup(cafe) => say_goodbye(&client, &cafe).await,
        }
    });
    result.await.map_err(|error| Error::Finalizer(Box::new(error)))
}

async fn make_true(client: &Client, cafe: &Cafe) -> Result<Action, Error> {
    let seen = apply(client, &wanted::deployment(cafe)).await?;
    apply(client, &wanted::service(cafe)).await?;

    let status = wanted::status(cafe, &seen);
    if cafe.status.as_ref() != Some(&status) {
        let namespace = cafe.namespace().expect("a café has a namespace");
        let cafes: Api<Cafe> = Api::namespaced(client.clone(), &namespace);
        let patch = Patch::Merge(json!({ "status": status }));
        cafes.patch_status(&cafe.name_any(), &PatchParams::default(), &patch).await?;
        tracing::info!(cafe = cafe.name_any(), ready = status.ready, wanted = cafe.spec.tills, "seen");
    }
    // Everything that changes wakes us up. This is only the safety net.
    Ok(Action::requeue(Duration::from_secs(300)))
}

async fn say_goodbye(client: &Client, cafe: &Cafe) -> Result<Action, Error> {
    apply(client, &wanted::farewell(cafe)).await?;
    tracing::info!(cafe = cafe.name_any(), "closed for good, its slip is saved");
    Ok(Action::await_change())
}

/// "I want these fields like this." The server works out what is to be done. Gives what is there now.
async fn apply<K>(client: &Client, wanted: &K) -> Result<K, Error>
where
    K: Resource<Scope = k8s_openapi::NamespaceResourceScope, DynamicType = ()>,
    K: Clone + Debug + Serialize + DeserializeOwned,
{
    let namespace = wanted.meta().namespace.as_deref().expect("set in wanted.rs");
    let api: Api<K> = Api::namespaced(client.clone(), namespace);
    let how = PatchParams::apply(NAME).force();
    Ok(api.patch(&wanted.name_any(), &how, &Patch::Apply(wanted)).await?)
}

fn on_error(cafe: Arc<Cafe>, error: &Error, _: Arc<Client>) -> Action {
    tracing::warn!(cafe = cafe.name_any(), %error, "trying again");
    Action::requeue(Duration::from_secs(5))
}
```

In the order in which it runs:

**`Controller::new(cafes).owns(deployments)`** watches both kinds. If a Deployment changes, the controller looks up its owner, and calls `reconcile` for the *café*. Several calls for the same café become one, and never two at the same time.

**`apply`** is a *server-side apply*. We don't say "create" or "change", but "**I want these fields like this**". If the thing does not exist, it is made. If it is different, it is changed. If all is right, nothing happens. The server remembers for each field who set it, the **field manager**, here `steward`. So an autoscaler may set other fields without the two getting in each other's way. `force` means: in a dispute, we win.

**No "if it exists already".** Look for a `get` in the code: there is none. No question, no case distinction, no race between asking and doing. This is what makes the loop so short, and lets it die at any place: the next run simply does everything once more.

**The status only if it is different.** Look at the `if` in `make_true`. Without it, the following would happen: write the status, that is a change of the café, the change wakes the steward, they write the status ... An operator that is constantly busy with itself. With one café nobody notices. With 5,000, you are in the newspaper, see above.

### Saying goodbye

What if something has to be done **before** the café disappears: a last backup, deleting the address in a DNS outside the cluster? When `kubectl delete` arrives, it is too late, isn't it?

For this, there are **finalizers**: a list of names in the object. As long as a name is in it, Kubernetes does not delete the object, but only marks it with a `deletionTimestamp`. Whoever put their name there does their work, and then crosses the name out. Then it disappears.

The function `finalizer` from `kube` takes care of this. On the first visit it enters the name, **before** anything else is made. Later it gives you either `Event::Apply` or `Event::Cleanup`.

And the reverse side: if the steward no longer runs, nobody crosses out the name, and the café can never be deleted. If you ever see an object that hangs in `Terminating`: this is nearly always the reason.

## Worked example

```rust title="src/main.rs"
use kube::{Client, CustomResourceExt};
use steward::{cafe::Cafe, control};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    if std::env::args().nth(1).as_deref() == Some("crd") {
        // JSON is also valid YAML.
        println!("{}", serde_json::to_string_pretty(&Cafe::crd())?);
        return Ok(());
    }
    tracing_subscriber::fmt().without_time().with_target(false).with_ansi(false).init();
    let client = Client::try_default().await?;
    tracing::info!("the steward is at work");
    control::run(client).await;
    tracing::info!("good night");
    Ok(())
}
```

```bash
printf 'pub mod cafe;\npub mod control;\npub mod wanted;\n' > src/lib.rs
cargo build -q
target/debug/steward crd > crd.json
kubectl apply -f crd.json
kubectl wait --for condition=established crd/cafes.shop.example.com --timeout 20s
cat > airport.yaml << 'END'
apiVersion: shop.example.com/v1
kind: Cafe
metadata:
  name: airport
spec:
  tills: 2
  image: nginx:1.29
END
sed 's/tills: 2/tills: 50/' airport.yaml | kubectl apply -f - 2>&1 | tail -1
kubectl explain cafe.spec.closed | tail -3
```

```text
customresourcedefinition.apiextensions.k8s.io/cafes.shop.example.com created
customresourcedefinition.apiextensions.k8s.io/cafes.shop.example.com condition met
The Cafe "airport" is invalid: spec.tills: Invalid value: 50: spec.tills in body should be less than or equal to 10
    A closed café has no tills, but it keeps everything else.
```

Fifty tills are refused, and our program is not even running yet. The slip is a real object. Now the steward begins their work. (While developing, it can simply run on your own computer. It uses the same access as `kubectl`.)

```bash
target/debug/steward > steward.log &
steward=$!
kubectl apply -f airport.yaml
sleep 3
kubectl get cafes,deployments
echo "--- somebody deletes the tills"
kubectl delete deployment airport-till
sleep 2
kubectl get deployments
echo "--- somebody makes nine of them by hand"
kubectl scale deployment airport-till --replicas 9
sleep 2
kubectl get deployments
echo "--- the slip says 4 now"
kubectl patch cafe airport --type merge -p '{"spec":{"tills":4}}'
sleep 2
kubectl get cafes
kill $steward; wait
```

```text title="Example run"
cafe.shop.example.com/airport created
NAME                            TILLS   READY
cafe.shop.example.com/airport   2       2

NAME                           READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/airport-till   2/2     2            2           3s
--- somebody deletes the tills
deployment.apps "airport-till" deleted from default namespace
NAME           READY   UP-TO-DATE   AVAILABLE   AGE
airport-till   2/2     2            2           2s
--- somebody makes nine of them by hand
deployment.apps/airport-till scaled
NAME           READY   UP-TO-DATE   AVAILABLE   AGE
airport-till   2/2     2            2           4s
--- the slip says 4 now
cafe.shop.example.com/airport patched
NAME      TILLS   READY
airport   4       4
```

Three different disturbances, and in the code there is not a single line about "deleted", "wrong number" or "changed". Only "it should be like this". And what has it noted?

```bash
sed 's/reconciling object{.*object.reason=\([^}]*\)}: //' steward.log
```

```text title="Example run"
 INFO the steward is at work
 INFO press ctrl+c to shut down gracefully
 INFO seen cafe="airport" ready=0 wanted=2
 INFO seen cafe="airport" ready=2 wanted=2
 INFO seen cafe="airport" ready=0 wanted=2
 INFO seen cafe="airport" ready=0 wanted=2
 INFO seen cafe="airport" ready=2 wanted=2
 INFO seen cafe="airport" ready=9 wanted=2
 INFO seen cafe="airport" ready=2 wanted=2
 INFO seen cafe="airport" ready=2 wanted=4
 INFO seen cafe="airport" ready=4 wanted=4
 INFO graceful shutdown requested, press ctrl+c again to force shutdown
 INFO good night
```

Now the farewell. With the steward switched off at first:

```bash
timeout 3 kubectl delete cafe airport; echo "exit code $?"
kubectl get cafe airport -o jsonpath='{.metadata.deletionTimestamp} {.metadata.finalizers}{"\n"}' | sed 's/^[^ ]*/(time)/'
echo "--- the steward comes back"
target/debug/steward > steward.log &
sleep 3
kubectl get cafes
kubectl wait --for delete deployment/airport-till --timeout 90s
kubectl get deployments
kubectl get configmap airport-farewell -o jsonpath='{.data.spec}{"\n"}'
kill $!; wait
```

```text title="Example run"
cafe.shop.example.com "airport" deleted from default namespace
exit code 124
(time) ["shop.example.com/farewell"]
--- the steward comes back
No resources found in default namespace.
No resources found in default namespace.
{"tills":4,"image":"nginx:1.29","closed":false}
```

Without the steward, the deletion hangs: `kubectl` waited for three seconds, then `timeout` ended it (code 124). The café is marked, but the name `shop.example.com/farewell` is still in the list. As soon as the steward is back, they save the slip, cross out their name, and everything disappears, including the Deployment. For this last one, nobody has written any code: that was the owner.

**What you should remember:** Describe what should be, not what should be done. Look at the state and not at the event. Say what you want without asking first. Write only if something has changed. And whoever needs a farewell must promise it at the beginning.

## Demo lab

Four functions are empty: `deployment` and `status` in `wanted.rs`, `make_true` and `say_goodbye` in `control.rs`.

```bash norun
./57-kubernetes-operator/setup.sh
cd ~/rust-labs/57-kubernetes-operator
cargo test
```

Look at how `tests/steward.rs` does it: a small web server with axum plays the API server, writes down every wish, and nods. In 40 milliseconds you know whether the right thing is wanted. If you have a cluster, let it run there afterwards.

## Exercises

### Recall

1. Who writes `spec`, who writes `status`?
2. What does "by state, not by event" mean?
3. What is an owner good for, and what a finalizer?

<details>
<summary>Solutions</summary>

1. `spec`: the person (or another program that wants something). `status`: only the controller.
2. The function compares what should be with what is, each time as a whole. It does not rely on hearing of each change.
3. Owner: Kubernetes deletes everything that belongs to it, by itself. Finalizer: your own code runs before the object may disappear, for everything outside the cluster for example.

</details>

### Apply

1. Give the café a field `openFrom: Option<String>`, and pass it on to the till as the environment variable `OPEN_FROM`.
2. Each till needs memory limits. Where do you put them, and how can one café get more?
3. Show in `kubectl get cafes` a column `Closed`.

<details>
<summary>Solutions</summary>

1. In `CafeSpec`: `#[serde(default)] pub open_from: Option<String>`. In `deployment`: `"env": [{ "name": "OPEN_FROM", "value": cafe.spec.open_from.clone().unwrap_or_default() }]`. Then `kubectl apply` the new CRD, otherwise the server throws the unknown field away.
2. In the container: `"resources": { "limits": { "memory": "128Mi" } }`. With an optional field in the `spec` for exceptions. Only then does the operator contain real knowledge: a good default, and one single place for it.
3. One more `#[kube(printcolumn = r#"{"name": "Closed", "type": "boolean", "jsonPath": ".spec.closed"}"#)]`, and apply the CRD again.

</details>

### Troubleshoot

1. An object has been hanging in `Terminating` for days. What do you do?
2. Since yesterday, the steward has been using a whole processor core, although nobody changes anything.
3. The number of tills jumps back and forth between 2 and 5 every few seconds.

<details>
<summary>Solutions</summary>

1. `kubectl get ... -o yaml`, look at `finalizers`. Whose name is that? Is this controller running, and what does it say? Only if it is gone for good: do its work by hand, and then remove the name with `kubectl patch`. Never the other way round.
2. It wakes itself up. Does it write a status in each run, perhaps with the time of day? Compare before writing, and leave out times that change with each run.
3. Two are in a dispute: a second controller sets the same field. Probably a HorizontalPodAutoscaler. Then the steward must leave `replicas` out completely (with server-side apply: simply do not mention it). `kubectl get deployment -o yaml --show-managed-fields` shows who is claiming which field.

</details>

### Design

1. Should your team write an operator for its web service?
2. Three copies of the steward are running, for safety. Is that a problem?
3. The café is to get a new major version of its database. How far may an operator go on its own?

<details>
<summary>Solutions</summary>

1. Mostly not. For "Deployment plus Service with some values", Helm or Kustomize is enough. An operator pays off if something has to be **watched and decided permanently**: backups, changing over after a failure, updates in the right order.
2. They all do the same thing, and that is idempotent, so nothing breaks. But it's three times the load, and with things outside it can get awkward. Usual: only one is working, chosen with a `Lease` object. A small [election](/programming/rust/55-replicated-store/), with etcd as the voter.
3. Only as far as there is a way back. A good pattern: the operator makes a backup and prepares everything, then writes in the status "ready, please confirm", and waits for a field in the `spec`.

</details>

## Break-fix scenario

Time limit: 25 minutes. `./57-kubernetes-operator/break.sh`, then `~/rust-labs/57-kubernetes-operator-broken`.

**The message:** "Since the new steward, the API server has been complaining: 40 writes per second, from one single program, day and night. And café 9 was closed for good a week ago, but its tills are still running. They cost us money."

<details>
<summary>Solution</summary>

1. `nothing_new_means_no_report` finds a third wish: `PATCH status`, although the status is the same. In `make_true`, the comparison is missing. Each write changes the café, wakes up the steward, who writes again. Repair: `if cafe.status.as_ref() != Some(&status)`.
2. `everything_belongs_to_the_cafe` stumbles over the Deployment: no `ownerReferences`. So for Kubernetes it belongs to nobody, and stays after the café has gone. In the code: somebody wrote the `metadata` by hand there, instead of using `head`. Repair: `"metadata": head(cafe)`.
3. The tills that are already orphaned are not found by the repaired program either. They must be removed once by hand: `kubectl get deployments -A -l app.kubernetes.io/managed-by=steward`, and compare with the cafés. That's what the label is good for.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? What is a kind of object called that you add to Kubernetes yourself? Type the three letters of its description.
= CRD | crd
! Custom resource definition.

? What does the function reconcile learn about what has happened?
- The complete event with old and new value
+ Nothing, only which object it is about
- Only whether something was deleted
! It compares the state, each time as a whole.

? Which part of the object may only the controller write?
= status | .status | the status
! The spec belongs to the person.

? What does server-side apply say to the server?
- Create this thing
+ I want these fields like this
- Delete everything else
! Whether it has to be made or changed is decided by the server.

? Who deletes the Deployment when the café is deleted?
- Our function say_goodbye
+ Kubernetes, because of the owner reference
- Nobody
! The garbage collection looks at the owners.

? What keeps an object in the state Terminating?
= finalizer | a finalizer | finalizers
! As long as a name is in the list, the object remains.

? The steward writes the status in every run. What happens?
- Nothing special
+ Each write wakes it up again, for ever
- The API server ignores the second write
! So compare first.

? When must a finalizer be entered?
+ Before the first thing is made that needs a farewell
- When deleting
- After the status
! Otherwise the object could disappear before you could do your work.

? Somebody scales the Deployment to 9 by hand. What does the steward do?
- It writes 9 into the spec
- It reports an error
+ It sets it back to what is on the slip
! The slip counts. Whoever wants 9 must change the slip.

? How do you test an operator quickly, without a cluster?
+ With pure functions, and with a false API server
- Not at all
- By reading the code
! Then a few tests against a real one.
```

## Common mistakes

- Reacting to events ("on deletion do this") instead of comparing.
- First asking whether something exists, then making it. Between the two, everything can change.
- Writing the status in every run.
- Doing something that takes ten minutes inside `reconcile`. Better: start it (a `Job`), note it in the status, and look again later.
- Rights for everything (`cluster-admin`). The steward needs exactly: cafés, Deployments, Services, ConfigMaps.
- Changing a field of the CRD incompatibly, while old slips exist.

## In production

The steward itself runs in the cluster, as a Deployment with **one** copy, in a small image ([Building and releasing](/programming/rust/42-building-and-releasing/)). It needs a `ServiceAccount` and a `ClusterRole` with only the rights that it uses.

Memory is a good reason for Rust here: small operators need 10 to 20 MB. In a cluster with forty operators, that makes a difference. The controller keeps a copy of all watched objects, so watch only what you need (`watcher::Config::default().labels("app.kubernetes.io/managed-by=steward")`).

Known operators in Rust: the ones of Stackable for data platforms, `linkerd` for its policies, and Kubewarden. And look at `kube`'s own [examples](https://github.com/kube-rs/kube/tree/main/examples), they are the best documentation.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Go | The home of Kubernetes: `controller-runtime` and `kubebuilder`, with the most examples and ready-made parts. The function is called `Reconcile` there too. See [controllers in Go](/programming/go/48-controllers/) |
| Python | `kopf`: quickly written, reacts by event with decorators. For small things |
| Terraform | The same idea "describe, do not order", but it only compares when you call it |

## Oral questions

1. Explain to Zoë the difference between ordering and describing. (See [Level, not edge](#level-not-edge))
2. Why may `reconcile` be interrupted at any place? ([The loop](#the-loop))
3. How does an operator begin to wake itself up, and how do you prevent it? ([The loop](#the-loop))
4. What happens step by step when deleting with a finalizer? ([Saying goodbye](#saying-goodbye))
5. When do you *not* need an operator? ([Design](#design))

## Cheat sheet

| Goal | Way |
| --- | --- |
| Define a kind | `#[derive(CustomResource)] #[kube(group, version, kind, namespaced)]` |
| Print the CRD | `serde_json::to_string_pretty(&Cafe::crd())` |
| Start the loop | `Controller::new(..).owns(..).run(reconcile, on_error, ctx)` |
| "I want it like this" | `api.patch(name, &PatchParams::apply("me").force(), &Patch::Apply(&x))` |
| Write the status | `api.patch_status(name, &PatchParams::default(), &Patch::Merge(..))` |
| Owner | `cafe.controller_owner_ref(&())` |
| Farewell | `finalizer(&api, NAME, obj, \|event\| ..)` |
| Look again later | `Ok(Action::requeue(..))`, otherwise `Action::await_change()` |

## Primary sources

- [OpenAI: report about 11 December 2024](https://status.openai.com/incidents/ctrsv3lwd797/write-up)
- [kube.rs](https://kube.rs/), above all the chapters about controllers, and [the crate kube](https://docs.rs/kube)
- [Kubernetes: Operator pattern](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/), [finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/), [server-side apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)
- [James Bowes: Level Triggering and Reconciliation in Kubernetes](https://hackernoon.com/level-triggering-and-reconciliation-in-kubernetes-1f17fe30333d)

```next
win You have taught Kubernetes a word, and written a steward who makes it true, day and night, without being told what has happened.
hook Lena stands in front of the wall with the map. Forty cafés, a doorman, three pantries, a night shift, a steward. "I remember every single line", she says. "And I no longer understand the whole thing." Ada nods. "Welcome. **Now** it's getting interesting." She takes the red pen. "Show me the place at which one single slow printer brings down all forty."
/programming/rust/58-large-systems/ | Large systems
```
