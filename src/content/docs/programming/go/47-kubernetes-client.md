---
title: The Kubernetes client
description: Talk to Kubernetes from Go. The API behind kubectl, reading, changing without overwriting others, watches, informers with their cache, rights, and tests without a cluster.
sidebar:
  label: The Kubernetes client
  order: 47
---

*Tested with Go 1.27.5, client-go 0.38 and a Kubernetes 1.38 control plane (with simulated nodes) on Linux (x86-64). Time: about 120 minutes with the exercises.*

```story
Tom has a new habit. Every five minutes, he types `kubectl get pods` and looks for red words. During lunch, he takes the laptop along. At night, his wife asks him what he's mumbling.
"I'll write you something," you say. A program that asks every second: "Give me all pods." With 40 shops and 1200 pods, that's 5 megabytes per second, just for hearing "nothing new". On Tuesday, the cluster gets slow. The reason: your program.
There must be a way of not asking all the time, but of being **told**.
```

```guess
? What does `kubectl` do that your own program couldn't do as well?
- It speaks a secret protocol
- It has direct access to the machines
+ Nothing at all
! `kubectl` sends ordinary HTTP requests with JSON to one server, the **API server**. So do the scheduler, the controllers, and every node. There is no back door and no VIP entrance. Whatever `kubectl` can do, you can do, with the same rights.
```

## The basics first

You need a small cluster for practising. [kind](https://kind.sigs.k8s.io/) puts one into a Docker container:

```text
go install sigs.k8s.io/kind@latest
kind create cluster --name cafe
```

Four words, if Kubernetes is new to you:

```cards
box | Pod | One or more containers that run together. The smallest thing that Kubernetes starts.
gear | Deployment | "I want 3 pods of this kind, always." If one dies, a new one comes.
folder | Namespace | A room for things that belong together, for example `harbour`.
server | API server | The only door. Behind it is [etcd](/programming/go/44-consensus/), and there everything is written down.
```

Let's put something in to look at:

```bash
kubectl create namespace harbour
kubectl -n harbour create deployment web --image nginx --replicas 3
kubectl -n harbour create deployment kitchen --image nginx --replicas 1
kubectl -n harbour rollout status deployment web --timeout 60s | tail -1
```

```text title="Example run"
namespace/harbour created
deployment.apps/web created
deployment.apps/kitchen created
deployment "web" successfully rolled out
```

Now without `kubectl get`: the raw truth. `--raw` sends just one GET request and shows the answer:

```bash
kubectl get --raw /apis/apps/v1/namespaces/harbour/deployments/web > /tmp/web.json
python3 - <<'END'
import json
d = json.load(open('/tmp/web.json'))
del d['metadata']['managedFields'], d['status']['conditions'] # long, and not needed today
d['spec'] = {'replicas': d['spec']['replicas'], '...': '...'}
print(json.dumps(d, indent=2))
END
```

```text title="Example run"
{
  "kind": "Deployment",
  "apiVersion": "apps/v1",
  "metadata": {
    "name": "web",
    "namespace": "harbour",
    "uid": "425d544b-24ad-4670-9e07-c2b531aed940",
    "resourceVersion": "6244",
    "generation": 1,
    "creationTimestamp": "2026-12-24T12:40:44Z",
    "labels": {
      "app": "web"
    },
    "annotations": {
      "deployment.kubernetes.io/revision": "1"
    }
  },
  "spec": {
    "replicas": 3,
    "...": "..."
  },
  "status": {
    "observedGeneration": 1,
    "replicas": 3,
    "updatedReplicas": 3,
    "readyReplicas": 3,
    "availableReplicas": 3,
    "terminatingReplicas": 0
  }
}
```

**Everything in Kubernetes is such a document**, with an address, and nearly always with the same four parts (a few, such as Secrets, have `data` instead of `spec`):

| Part | Answers | Who writes it |
| --- | --- | --- |
| `apiVersion`, `kind` | what is it? | |
| `metadata` | what is it called, who does it belong to, which version? | both |
| `spec` | how **should** it be? | you |
| `status` | how **is** it? | Kubernetes |

And the fields in `metadata` and `status` that you'll meet again:

| Field | Meaning |
| --- | --- |
| `uid` | the identity. If you delete `web` and create a new `web`, it gets a new one |
| `resourceVersion` | changes with **every** writing, whoever it was. It's a text from the server: never calculate with it. Since Kubernetes 1.35, you may also ask which of two is **newer**, but only for objects of the same kind, and with the function `resourceversion.CompareResourceVersion` |
| `generation` | counts up when `spec` changes, not when `status` does. (For deployments also when an annotation changes) |
| `observedGeneration` | the generation that the controller has already seen |
| `labels` | short words to search by |
| `annotations` | notes that nobody searches by |
| `updatedReplicas`, `readyReplicas`, `availableReplicas` | pods with the newest description, pods that answer, pods that have answered long enough |

`spec` is the order, `status` the reality. Programs that make one into the other are called [controllers](/programming/go/48-controllers/), and you'll write one in the next lesson.

:::tip[First visit?]
Read up to "Change something without destroying the work of others", then the worked example. An informer looks complicated, but in the end it's a list in memory that keeps itself up to date.
:::

## Why this matters

For a DevOps engineer, this is where the two halves meet: you know the operation, and now you can program it. "Which images run where?", "which pods have no memory limit?", "restart everything that uses this secret", "tell me when a shop has been half empty for 5 minutes": each of these is 50 lines. And if you want to understand why a controller of somebody else goes mad, you must know what a watch is and why conflicts are normal.

## Objectives

After this page you can:

- read and change every object in the cluster from Go
- handle conflicts when several change the same thing
- listen with watches and informers instead of asking again and again
- give a program just the rights it needs, and put it into the cluster
- test it without a cluster

## Prerequisites

- [HTTP clients](/programming/go/29-http-clients/), [Context](/programming/go/23-context/), [JSON](/programming/go/28-files-and-json/)
- A cluster for practising, and `kubectl`. **Never practise in the real one.**

## Mental model

```mermaid
flowchart LR
  K["kubectl"] --> A["API server"]
  Y["your program"] --> A
  S["scheduler"] --> A
  C["controllers"] --> A
  N["kubelet on each node"] --> A
  A --> E[("etcd")]
```

Nobody talks to anybody else. Everyone writes on the same blackboard, and everyone watches it.

## In depth

### Say hello

The package is called `client-go`, and its version goes along with Kubernetes: `v0.38` belongs to 1.38. One version older or newer is no problem.

```bash
mkdir -p ~/code/listen/list && cd ~/code/listen
go mod init example.com/listen 2> /dev/null
go get k8s.io/client-go@v0.38.0 2> /dev/null
cat > list/main.go <<'END'
package main

import (
	"context"
	"fmt"
	"log"
	"time"

	apierrors "k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"
)

func main() {
	// The same file and the same rules as kubectl: KUBECONFIG, ~/.kube/config.
	config, err := clientcmd.NewNonInteractiveDeferredLoadingClientConfig(
		clientcmd.NewDefaultClientConfigLoadingRules(), nil).ClientConfig()
	if err != nil {
		log.Fatal(err)
	}
	client, err := kubernetes.NewForConfig(config)
	if err != nil {
		log.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	deployments, err := client.AppsV1().Deployments("harbour").List(ctx, metav1.ListOptions{})
	if err != nil {
		log.Fatal(err)
	}
	for _, d := range deployments.Items {
		fmt.Printf("%-8s wants %d, has %d, image %s\n", d.Name, *d.Spec.Replicas,
			d.Status.AvailableReplicas, d.Spec.Template.Spec.Containers[0].Image)
	}

	pods, err := client.CoreV1().Pods("harbour").List(ctx, metav1.ListOptions{LabelSelector: "app=web"})
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("pods with app=web:", len(pods.Items))

	_, err = client.AppsV1().Deployments("harbour").Get(ctx, "tea", metav1.GetOptions{})
	fmt.Println(apierrors.IsNotFound(err), err)
}
END
go mod tidy 2> /dev/null
go run ./list
```

```text title="Example run"
kitchen  wants 1, has 1, image nginx
web      wants 3, has 3, image nginx
pods with app=web: 3
true deployments.apps "tea" not found
```

Read the chain like an address: `client.AppsV1().Deployments("harbour").List(...)` is `GET /apis/apps/v1/namespaces/harbour/deployments`.

- **`""` as the namespace** means: all.
- **`*d.Spec.Replicas`** is a [pointer](/programming/go/08-pointers/), because "not given" (then 1) must be different from 0. Whoever builds such an object writes `new(int32(3))`.
- **`apierrors.IsNotFound`, `IsConflict`, `IsForbidden`** tell you what the server meant.
- **`clientcmd.NewNonInteractive...(...)`** is a monster that you copy as it is. It finds the file of `kubectl` by the same rules (*deferred*: it only reads it when needed; `nil`: no wishes of our own, such as another cluster). For one certain file, `clientcmd.BuildConfigFromFlags("", path)` is enough. In this file, a *context* connects two things: a **cluster** (address and certificate) and a **user** (certificate, token, or a command that fetches one).
- **`kubernetes.NewForConfigOrDie`**, which comes soon, is the same without an error: it panics instead. That's fine for small tools.
- **`LabelSelector`** lets the server filter. A comma means "and": `app=web,tier!=front`. (`!=` also matches those that don't have the label at all.) There is a `FieldSelector` as well: `spec.nodeName=node-7` gives only the pods of this node. Don't fetch 1200 pods to throw away 1190. For very long lists: `Limit: 500` and `Continue`. All pages then show the state of the first one, and after about 5 minutes, the server forgets it: `410 Gone`, begin again.
- **An empty selector means everything**, not nothing. If a tool builds `""` by mistake from an empty setting and then deletes what it finds, the namespace is empty. So before each deletion by selector: parse it (`sel, err := labels.Parse(text)`) and refuse `sel.Empty()`.
- **`ResourceVersion: "0"`** in `ListOptions` means "whatever you have in your memory, it may be a bit old". That's quick and spares etcd. Left empty, you get the newest state.

### Change something without destroying the work of others

You read the deployment, set 5 replicas, and write it back. In the meantime, somebody else has changed the image. If you now wrote your whole copy, their change would be gone. You know this problem from [databases](/programming/go/32-databases/#two-guests-one-cake), and Kubernetes solves it with a number:

```scene
title Every object has a version
a person 0,0 "you"
b person 0,1.3 "Tom"
s server 100,0.65 "API server" "version 100"
step Both read the object. Both have version 100. | s>a "version 100" blue; s>b "version 100" blue | hi a,b
step Tom writes first. The server compares: 100 is still right. Now it's version 101. | b>s "new image, based on 100" green | hi s
step You write, based on 100. The server says: 409 Conflict. | a>s "5 replicas, based on 100" red | hi a
step You read again, change again, write again. | s>a "version 101" blue; a>s "5 replicas, based on 101" green | hi a,s
```

It's the field `metadata.resourceVersion`. A conflict isn't a fault but the normal way, and there is a finished helper:

```bash
cd ~/code/listen && mkdir -p change
cat > change/main.go <<'END'
package main

import (
	"context"
	"fmt"
	"log"

	appsv1 "k8s.io/api/apps/v1"
	apierrors "k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/types"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"
	"k8s.io/client-go/util/retry"
)

func main() {
	config, err := clientcmd.NewNonInteractiveDeferredLoadingClientConfig(
		clientcmd.NewDefaultClientConfigLoadingRules(), nil).ClientConfig()
	if err != nil {
		log.Fatal(err)
	}
	deployments := kubernetes.NewForConfigOrDie(config).AppsV1().Deployments("harbour")
	ctx := context.Background()

	mine, err := deployments.Get(ctx, "web", metav1.GetOptions{})
	if err != nil {
		log.Fatal(err)
	}
	// Meanwhile, Tom changes the same object.
	patch := []byte(`{"metadata":{"annotations":{"changed-by":"tom"}}}`)
	if _, err := deployments.Patch(ctx, "web", types.StrategicMergePatchType, patch, metav1.PatchOptions{}); err != nil {
		log.Fatal(err)
	}
	mine.Spec.Replicas = new(int32(5))
	_, err = deployments.Update(ctx, mine, metav1.UpdateOptions{})
	fmt.Println("conflict:", apierrors.IsConflict(err))

	// The right way: read, change and write in a loop.
	var d *appsv1.Deployment
	err = retry.RetryOnConflict(retry.DefaultRetry, func() error {
		if d, err = deployments.Get(ctx, "web", metav1.GetOptions{}); err != nil {
			return err
		}
		d.Spec.Replicas = new(int32(5))
		d, err = deployments.Update(ctx, d, metav1.UpdateOptions{})
		return err // or wrapped with %w, then IsConflict still recognises it
	})
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("replicas:", *d.Spec.Replicas, "and Tom's change is still there:", d.Annotations["changed-by"])
}
END
go run ./change
```

```text
conflict: true
replicas: 5 and Tom's change is still there: tom
```

**The reading must be inside the loop.** Whoever only repeats the writing gets the same conflict each time.

**Delete exactly the one that you looked at.** You check a pod, decide "that one must go", and call `Delete` by its name. In between, it was replaced, and a healthy one has the same name now (a StatefulSet always gives the same names). So send the identity along: `metav1.DeleteOptions{Preconditions: metav1.NewUIDPreconditions(string(p.UID))}`. If it's another one by now, the server says 409 Conflict, and there's nothing left to do.

**Deleting or asking politely?** `Delete` takes a pod away without asking. An **eviction** first looks at the `PodDisruptionBudget`, the rule "at least two must always be there": `client.PolicyV1().Evictions(ns).Evict(ctx, &policyv1.Eviction{ObjectMeta: metav1.ObjectMeta{Name: p.Name}})`. `kubectl drain` does it this way. The answer 429 means "not now": wait and try again, up to a total limit. Leave out the pods of DaemonSets (they'd come back at once), and be careful with pods that have no owner: nobody makes them again.

Three ways of writing:

| Way | Sends | Good for |
| --- | --- | --- |
| `Update` | the whole object, with a version | "I've looked at it and decided on that basis" |
| `Patch` | only the change, without a version | one field, no matter what else is in there |
| `Apply` (server-side) | the fields that **belong to you** | programs that look after an object permanently |

**Two kinds of patch.** `types.StrategicMergePatchType` knows the types of Kubernetes: in a list of containers, it finds the right one by its name, and leaves the others alone. `types.MergePatchType` is simpler and knows nothing: a list is replaced **as a whole**, and containers that you left out are gone. For your own kinds of objects ([next lesson](/programming/go/48-controllers/)), only this simple one works.

There is a third one, `types.JSONPatchType`, a list of commands: `[{"op":"add","path":"/metadata/annotations/example.com~1owner","value":"tom"}]`. Look at `~1`: `/` separates the levels, so a `/` **inside** a name is written like this. And `add` fails if there are no annotations at all yet. A merge patch simply creates them.

With **server-side apply**, the server notes who owns which field (`managedFields`). If you want to change a field that belongs to somebody else, you get a conflict with a name: "conflict with kubectl: .spec.replicas". This is the modern way, `kubectl apply --server-side` uses it, and from Go, it looks like this:

```bash
cd ~/code/listen && mkdir -p own
cat > own/main.go <<'END'
package main

import (
	"context"
	"fmt"
	"log"

	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	corev1 "k8s.io/client-go/applyconfigurations/core/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"
)

func main() {
	config, err := clientcmd.NewNonInteractiveDeferredLoadingClientConfig(
		clientcmd.NewDefaultClientConfigLoadingRules(), nil).ClientConfig()
	if err != nil {
		log.Fatal(err)
	}
	maps := kubernetes.NewForConfigOrDie(config).CoreV1().ConfigMaps("harbour")
	ctx := context.Background()

	apply := func(who string, force bool, data map[string]string) {
		menu := corev1.ConfigMap("menu", "harbour").WithData(data) // only my own fields
		got, err := maps.Apply(ctx, menu, metav1.ApplyOptions{FieldManager: who, Force: force})
		if err != nil {
			fmt.Println(who+":", err)
			return
		}
		fmt.Println(who+":", got.Data)
	}
	apply("lena", false, map[string]string{"latte": "4.80", "tea": "3.20"})
	apply("tom", false, map[string]string{"cake": "5.50"})
	apply("tom", false, map[string]string{"cake": "5.50", "tea": "1.00"})
	apply("tom", true, map[string]string{"cake": "5.50", "tea": "1.00"})
	apply("lena", false, map[string]string{"latte": "4.80"})
	apply("tom", false, map[string]string{"cake": "5.50"})
}
END
go run ./own
```

```text
lena: map[latte:4.80 tea:3.20]
tom: map[cake:5.50 latte:4.80 tea:3.20]
tom: Apply failed with 1 conflict: conflict with "lena": .data.tea
tom: map[cake:5.50 latte:4.80 tea:1.00]
lena: map[cake:5.50 latte:4.80 tea:1.00]
tom: map[cake:5.50 latte:4.80]
```

Read it line by line:

1. Lena creates the object. There is no `Get` before it: whether it exists or not, the server puts it together.
2. Tom only sends **his** field. Lena's two stay.
3. Tom wants to change Lena's tea. Conflict, with a name.
4. With `Force`, he takes the field over. It belongs to him now.
5. Lena no longer sends the tea. It was hers, but it's Tom's now, so it stays.
6. Tom no longer sends the tea either. Nobody owns it any more, so the server **removes** it. This is how you delete a field: leave it out.

The package `applyconfigurations` has a second form of every type, in which each field may be missing. With the normal types, Go would send the zero values too, and you would own fields that you never wanted. Every field has a function that begins with `With`, and you put them in a chain: `corev1.ConfigMap("prices", ns).WithLabels(map[string]string{"app": "shop"}).WithData(data)`. The labels then belong to you too, like every field that you send.

### Objects without a Go type

`client-go` only knows what Kubernetes itself brings. What about a kind that somebody else has added, for example a certificate of cert-manager? For this, there is the **dynamic client**. It works with `map[string]any` instead of a type:

```bash
cd ~/code/listen && mkdir -p any
cat > any/main.go <<'END'
package main

import (
	"context"
	"fmt"
	"log"

	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/apis/meta/v1/unstructured"
	"k8s.io/apimachinery/pkg/runtime/schema"
	"k8s.io/client-go/dynamic"
	"k8s.io/client-go/tools/clientcmd"
)

func main() {
	config, err := clientcmd.NewNonInteractiveDeferredLoadingClientConfig(
		clientcmd.NewDefaultClientConfigLoadingRules(), nil).ClientConfig()
	if err != nil {
		log.Fatal(err)
	}
	client := dynamic.NewForConfigOrDie(config)
	// Group, version and the plural name, as in the address.
	what := schema.GroupVersionResource{Group: "apps", Version: "v1", Resource: "deployments"}
	u, err := client.Resource(what).Namespace("harbour").Get(context.Background(), "web", metav1.GetOptions{})
	if err != nil {
		log.Fatal(err)
	}
	n, found, err := unstructured.NestedInt64(u.Object, "spec", "replicas")
	fmt.Println(u.GetKind(), u.GetName(), n, found, err)
	n, found, err = unstructured.NestedInt64(u.Object, "spec", "replica")
	fmt.Println("misspelt:", n, found, err)
}
END
go run ./any
```

```text
Deployment web 5 true <nil>
misspelt: 0 false <nil>
```

The second line shows the price: a misspelt field is no error, only `found` is false. If the field exists but has **another type**, you get `found` false **and** an error. So look at both. With real types, the compiler would have told you. So: real types where they exist, the dynamic client for the kinds of others and for tools that must handle everything.

### Watch: be told

Add `?watch=true` to a list, and the answer doesn't end. For each change, a line comes. Try it with nothing but `kubectl`:

```bash
kubectl get --raw '/api/v1/namespaces/harbour/pods?watch=true&labelSelector=app=kitchen' > /tmp/watch.txt & p=$!
sleep 1
kubectl -n harbour scale deployment kitchen --replicas 0 > /dev/null
sleep 3; kill $p
python3 - <<'END'
import json
for line in open('/tmp/watch.txt'):
    e = json.loads(line)
    o = e['object']
    print(e['type'], o['metadata']['name'][:7], 'version', o['metadata']['resourceVersion'],
          o['status']['phase'], 'deleting' if 'deletionTimestamp' in o['metadata'] else '')
END
kubectl -n harbour scale deployment kitchen --replicas 1 > /dev/null
```

```text title="Example run"
ADDED kitchen version 6254 Running 
MODIFIED kitchen version 6306 Running deleting
MODIFIED kitchen version 6311 Running deleting
DELETED kitchen version 6312 Running deleting
```

First comes what exists already (`ADDED`), then each change. This is a **stream** of the kind you know from [HTTP servers](/programming/go/30-http-servers/).

And why don't we simply use this? Because the unpleasant part begins now:

- The connection breaks off, at the latest after some minutes. Continue from which version?
- If you were away too long, the server says `410 Gone`: "I no longer have the old changes". Then list everything again, compare, and find out what was **deleted** in the meantime.
- You need the current state all the time, and don't want to ask for it each time.

If you ever do use a raw watch (`client.CoreV1().Pods(ns).Watch(...)` gives a channel, `w.ResultChan()`): a closed channel is normal, so start again. And an event of the kind `watch.Error` doesn't carry a pod but a `*metav1.Status`. Whoever writes `e.Object.(*corev1.Pod)` without `ok` gets a panic.

### Informer: a list that keeps itself up to date

All this has been solved once and for all, in the **informer**:

```mermaid
flowchart LR
  A["API server"] -->|"1. list, 2. watch, at a break: again"| R["reflector"]
  R --> C["cache in memory"]
  R --> H["your functions: added, changed, deleted"]
  H --> Q["queue with names"]
  Q --> W["your work"]
  C -->|"reading costs nothing"| W
```

An informer fetches the list **once** and then only the changes. Reading from the cache costs nanoseconds and doesn't disturb the server. Four rules, and each of them has already cost somebody a weekend:

1. **Wait for the first list** (`WaitForCacheSync`). Before that, the cache is empty, and "not found" means nothing at all.
2. **Never change an object from the cache.** Everybody shares it. First `DeepCopy()`. (It's the [data race](/programming/go/22-shared-memory/) of Kubernetes.)
3. **The cache is always a bit old**, usually milliseconds. After your own writing, you may still read the old value. This is why conflicts are normal.
4. **Do nothing slow in the event functions.** They only put the **name** into a queue, as `namespace/name`. (`cache.MetaNamespaceKeyFunc(obj)` makes this text for any kind of object, `cache.SplitMetaNamespaceKey` takes it apart.) The work is done elsewhere. Why only the name? Because until it's done, ten more changes may have come, and only the newest counts.

And a trap when deleting: if the informer missed the deletion (connection gone), it reports it afterwards, in a wrapper: `cache.DeletedFinalStateUnknown`. Whoever writes `obj.(*corev1.Pod)` without `ok` gets a [panic](/programming/go/10-interfaces/), months later. If you only need the name, `cache.DeletionHandlingMetaNamespaceKeyFunc(obj)` can deal with both.

**Why is a slow event function so dangerous, although nothing gets blocked?** Each function has a waiting line of its own **without a limit**. The watch goes on, the other functions too. But in front of the slow one, the events pile up, each with the old and the new object, until the memory is full and the pod gets killed.

**Search by something else than the name.** "All pods on node 7" would mean going through the whole cache. An index does it at once. Before the start: `inf.AddIndexers(cache.Indexers{"byNode": func(obj any) ([]string, error) { return []string{obj.(*corev1.Pod).Spec.NodeName}, nil }})`. Afterwards: `inf.GetIndexer().ByIndex("byNode", "node-7")`.

## Worked example: Tom's evening off

A program that says something only when the number of a shop's running pods changes to "too few" or back to "all there":

```bash
cd ~/code/listen
cat > main.go <<'END'
// Command listen reports when a deployment has too few running pods.
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"log"
	"os"
	"os/signal"
	"syscall"
	"time"

	appsv1 "k8s.io/api/apps/v1"
	"k8s.io/client-go/informers"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/rest"
	"k8s.io/client-go/tools/cache"
	"k8s.io/client-go/tools/clientcmd"
)

// connect uses the account of the pod, or on a laptop the file of kubectl.
func connect() (*kubernetes.Clientset, error) {
	config, err := rest.InClusterConfig()
	if errors.Is(err, rest.ErrNotInCluster) {
		config, err = clientcmd.NewNonInteractiveDeferredLoadingClientConfig(
			clientcmd.NewDefaultClientConfigLoadingRules(), nil).ClientConfig()
	}
	if err != nil {
		return nil, err
	}
	config.UserAgent = "listen/1.0" // visible in the log of the API server
	return kubernetes.NewForConfig(config)
}

// missing returns how many pods a deployment lacks.
func missing(d *appsv1.Deployment) int32 {
	want := int32(1) // the default, if nothing is given
	if d.Spec.Replicas != nil {
		want = *d.Spec.Replicas
	}
	return max(0, want-d.Status.AvailableReplicas)
}

// Listen calls say for each change between "all there" and "too few".
func Listen(ctx context.Context, client kubernetes.Interface, namespace string, say func(string)) error {
	factory := informers.NewSharedInformerFactoryWithOptions(client, 10*time.Minute, informers.WithNamespace(namespace))
	informer := factory.Apps().V1().Deployments().Informer()

	_, err := informer.AddEventHandler(cache.ResourceEventHandlerFuncs{
		AddFunc: func(obj any) {
			if d := obj.(*appsv1.Deployment); missing(d) > 0 {
				say(fmt.Sprintf("%s/%s: %d missing", d.Namespace, d.Name, missing(d)))
			}
		},
		UpdateFunc: func(before, after any) {
			a, b := before.(*appsv1.Deployment), after.(*appsv1.Deployment)
			switch {
			case missing(a) == 0 && missing(b) > 0:
				say(fmt.Sprintf("%s/%s: %d missing", b.Namespace, b.Name, missing(b)))
			case missing(a) > 0 && missing(b) == 0:
				say(fmt.Sprintf("%s/%s: all there again", b.Namespace, b.Name))
			}
		},
		DeleteFunc: func(obj any) {
			if gone, ok := obj.(cache.DeletedFinalStateUnknown); ok {
				obj = gone.Obj // we missed it, this is the last known state
			}
			if d, ok := obj.(*appsv1.Deployment); ok {
				say(fmt.Sprintf("%s/%s: deleted", d.Namespace, d.Name))
			}
		},
	})
	if err != nil {
		return err
	}
	factory.Start(ctx.Done())
	defer factory.Shutdown()
	if !cache.WaitForCacheSync(ctx.Done(), informer.HasSynced) {
		return errors.New("stopped before the first list was there")
	}
	say(fmt.Sprintf("listening to %d deployments", len(informer.GetStore().List())))
	<-ctx.Done()
	return nil
}

func main() {
	namespace := flag.String("n", "", "namespace, empty for all")
	flag.Parse()
	client, err := connect()
	if err != nil {
		log.Fatal(err)
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	if err := Listen(ctx, client, *namespace, func(s string) { fmt.Println(s) }); err != nil {
		log.Fatal(err)
	}
}
END
go mod tidy 2> /dev/null
go vet . && go build -o listen .
./listen -n harbour & p=$!
sleep 2
kubectl -n harbour delete pod -l app=kitchen > /dev/null
sleep 3
kubectl -n harbour delete deployment kitchen > /dev/null
sleep 1
kill $p
```

```text title="Example run"
listening to 2 deployments
harbour/kitchen: 1 missing
harbour/kitchen: all there again
harbour/kitchen: deleted
```

**How `Listen` works, from top to bottom:**

1. A **factory** makes informers and shares them: if three parts of your program ask for deployments, there is still only one watch.
2. `10*time.Minute` is the **resync**: every ten minutes, `UpdateFunc` is called again for everything in the **cache**, as a safety net. This asks the API server nothing. `0` switches it off.
3. `.Informer()` orders an informer from the factory. `factory.Start` starts all that have been ordered **until then**. If you order one afterwards, it never runs, and its list stays empty, without an error.
4. `AddEventHandler` hands over our three functions.
5. `WaitForCacheSync` waits until the first list is there.
6. `GetStore()` is the cache itself, `.List()` gives everything in it.
7. `factory.Shutdown()` waits at the end until all its goroutines have stopped.

Tom's evening is saved. From here, it's not far to a message in the chat, or to a [metric](/programming/go/33-metrics-and-traces/).

(In a real operation, you wouldn't want a message at each short gap, but only when something has been missing for 5 minutes. That's an exercise.)

### Test without a cluster

`Listen` takes a `kubernetes.Interface` and not the real client. So we can hand over a false one, which keeps everything in memory:

```bash
cd ~/code/listen
cat > main_test.go <<'END'
package main

import (
	"context"
	"testing"
	"time"

	appsv1 "k8s.io/api/apps/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes/fake"
)

func TestListen(t *testing.T) {
	d := &appsv1.Deployment{
		ObjectMeta: metav1.ObjectMeta{Namespace: "harbour", Name: "web"},
		Spec:       appsv1.DeploymentSpec{Replicas: new(int32(3))},
		Status:     appsv1.DeploymentStatus{AvailableReplicas: 3},
	}
	client := fake.NewClientset(d)
	ctx, cancel := context.WithCancel(t.Context())
	defer cancel()
	said := make(chan string, 10)
	go Listen(ctx, client, "harbour", func(s string) { said <- s })
	expect := func(want string) {
		t.Helper()
		select {
		case got := <-said:
			if got != want {
				t.Errorf("got %q, want %q", got, want)
			}
		case <-time.After(5 * time.Second):
			t.Fatalf("nothing heard, want %q", want)
		}
	}
	expect("listening to 1 deployments")

	for _, step := range []struct {
		available int32
		want      string
	}{{1, "harbour/web: 2 missing"}, {3, "harbour/web: all there again"}} {
		d = d.DeepCopy()
		d.Status.AvailableReplicas = step.available
		if _, err := client.AppsV1().Deployments("harbour").UpdateStatus(ctx, d, metav1.UpdateOptions{}); err != nil {
			t.Fatal(err)
		}
		expect(step.want)
	}
}
END
go mod tidy 2> /dev/null
go test -race .
```

```text title="Example run"
ok  	example.com/listen	1.879s
```

The false one doesn't check everything (for example no rights and no complete validation). It has two more helpers. `client.Actions()` lists every call that was made, so a test can prove "nothing was written". And with `PrependReactor("update", "deployments", func...)`, you make a call fail on purpose.

For more, there is `envtest`: a real API server with etcd, without nodes. You'll meet it in the [next lesson](/programming/go/48-controllers/).

### Six small things that everybody has to look up

This program needs no cluster either. The false client is enough:

```bash
cd ~/code/listen && mkdir -p bits
cat > bits/main.go <<'END'
package main

import (
	"context"
	"errors"
	"fmt"
	"io"

	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/labels"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/kubernetes/fake"
	ktest "k8s.io/client-go/testing"
	"k8s.io/client-go/tools/cache"
)

// ready: "Running" isn't enough. The pod must say so itself.
func ready(p *corev1.Pod) bool {
	if p.DeletionTimestamp != nil {
		return false
	}
	for _, c := range p.Status.Conditions {
		if c.Type == corev1.PodReady {
			return c.Status == corev1.ConditionTrue
		}
	}
	return false
}

// logs copies what a container has written.
func logs(ctx context.Context, client kubernetes.Interface, ns, pod string, w io.Writer) error {
	lines := int64(100)
	r, err := client.CoreV1().Pods(ns).GetLogs(pod, &corev1.PodLogOptions{Follow: true, TailLines: &lines}).Stream(ctx)
	if err != nil {
		return err
	}
	defer r.Close()
	_, err = io.Copy(w, r)
	return err
}

func main() {
	ctx := context.Background()
	client := fake.NewClientset(
		&corev1.Secret{ObjectMeta: metav1.ObjectMeta{Name: "db", Namespace: "shop"},
			Data: map[string][]byte{"password": []byte("beans")}},
		&corev1.Pod{ObjectMeta: metav1.ObjectMeta{Name: "web", Namespace: "shop"},
			Status: corev1.PodStatus{Phase: corev1.PodRunning}},
	)

	// 1. A secret is already decoded.
	s, _ := client.CoreV1().Secrets("shop").Get(ctx, "db", metav1.GetOptions{})
	fmt.Println("1.", string(s.Data["password"]))

	// 2. Running, but not ready.
	p, _ := client.CoreV1().Pods("shop").Get(ctx, "web", metav1.GetOptions{})
	fmt.Println("2.", p.Status.Phase, ready(p))

	// 3. The key of a queue.
	for _, key := range []string{"shop/web", "node-7", "a/b/c"} {
		ns, name, err := cache.SplitMetaNamespaceKey(key)
		fmt.Printf("3. %q %q %v\n", ns, name, err)
	}

	// 4. An empty selector fits everything.
	fmt.Println("4.", labels.SelectorFromSet(nil).Matches(labels.Set{"app": "bank"}))

	// 5. Make a call fail on purpose.
	client.PrependReactor("delete", "pods", func(a ktest.Action) (handled bool, obj runtime.Object, err error) {
		if a.GetNamespace() != "shop" {
			return false, nil, nil // not my business, ask the next one
		}
		return true, nil, errors.New("the server is on fire")
	})
	fmt.Println("5.", client.CoreV1().Pods("shop").Delete(ctx, "web", metav1.DeleteOptions{}))

	// 6. What was called?
	for _, a := range client.Actions() {
		fmt.Println("6.", a.GetVerb(), a.GetResource().Resource)
	}

	fmt.Println("logs:", logs(ctx, client, "shop", "web", io.Discard))
}
END
go run ./bits
```

```text
1. beans
2. Running false
3. "shop" "web" <nil>
3. "" "node-7" <nil>
3. "" "" unexpected key format: "a/b/c"
4. true
5. the server is on fire
6. get secrets
6. get pods
6. delete pods
logs: <nil>
```

1. **`Data` holds the real bytes.** Base64 exists only in the YAML and JSON form. Whoever decodes a second time gets `illegal base64 data`.
2. **`Running` only means that the process runs.** Whether guests are let in is said by the condition `Ready`.
3. **The key without a `/`** belongs to something without a namespace, such as a node.
4. See above: check `Empty()` before you delete.
5. **A reactor** returns three things. `true` means "I've answered this, stop here", with the object and the error. `false` passes the question on to the next one, in the end to the normal store in memory.
6. **`Actions`** also contains the calls that failed, and the reading ones. So a test for "nothing was written" goes through the list and complains about every verb other than `get`, `list` and `watch`.

**Logs** are a stream: with `Follow`, it goes on until the container ends or you cancel `ctx`. A cancelled context is then a normal end, not a mistake.

## Demo lab: only the rights it needs

Time: 20 minutes. In the cluster, a program runs under a **ServiceAccount**, and this may do nothing at first. You give it exactly what it needs.

1. An account, a role, and a connection between the two:

   ```bash
   mkdir -p ~/code/rights && cd ~/code/rights
   cat > rights.yaml <<'END'
   apiVersion: v1
   kind: ServiceAccount
   metadata: { name: listen, namespace: harbour }
   ---
   apiVersion: rbac.authorization.k8s.io/v1
   kind: Role
   metadata: { name: listen, namespace: harbour }
   rules:
     - apiGroups: [apps]
       resources: [deployments]
       verbs: [get, list, watch]
   ---
   apiVersion: rbac.authorization.k8s.io/v1
   kind: RoleBinding
   metadata: { name: listen, namespace: harbour }
   roleRef: { apiGroup: rbac.authorization.k8s.io, kind: Role, name: listen }
   subjects:
     - { kind: ServiceAccount, name: listen, namespace: harbour }
   END
   kubectl apply -f rights.yaml
   ```

   ```text
   serviceaccount/listen created
   role.rbac.authorization.k8s.io/listen created
   rolebinding.rbac.authorization.k8s.io/listen created
   ```

2. Check it, before the program runs into it:

   ```bash
   me=system:serviceaccount:harbour:listen
   echo "watch deployments:   $(kubectl auth can-i watch deployments.apps -n harbour --as $me)"
   echo "delete deployments:  $(kubectl auth can-i delete deployments.apps -n harbour --as $me 2>/dev/null)"
   echo "read secrets:        $(kubectl auth can-i get secrets -n harbour --as $me 2>/dev/null)"
   echo "in other namespaces: $(kubectl auth can-i list deployments.apps -n default --as $me 2>/dev/null)"
   ```

   ```text
   watch deployments:   yes
   delete deployments:  no
   read secrets:        no
   in other namespaces: no
   ```

   How to read a role: `apiGroups` is the part before the version in `apiVersion`. For `apps/v1`, it's `apps`. Pods, secrets, services and config maps have only `v1`, without a group, and you write `""` for them. `resources` is the plural in small letters, `verbs` is what may be done.

   A `Role` counts in one namespace. `./listen` without `-n` looks at all of them, and for that you need the same with **ClusterRole** and **ClusterRoleBinding**. (If an error says "at the cluster scope", this is what's missing.)

3. An informer needs `list` and `watch`, and one usually gives it `get` as well. If `watch` is missing, it works at first, and then it asks again and again, and you wonder about the load. Take `watch` out, apply again, and look at the first line. Then put it back and apply once more: the program needs it in the next step.

4. Now into the cluster. [`ko`](/programming/go/46-releasing/#ko-images-without-a-dockerfile) builds the image, and with `KO_DOCKER_REPO=kind.local`, it puts it straight into your kind cluster (the one from the beginning, called `cafe`):

   ```bash norun
   cd ~/code/listen
   cat > deploy.yaml <<'END'
   apiVersion: apps/v1
   kind: Deployment
   metadata: { name: listen, namespace: harbour }
   spec:
     replicas: 1
     selector: { matchLabels: { app: listen } }
     template:
       metadata: { labels: { app: listen } }
       spec:
         serviceAccountName: listen
         containers:
           - name: listen
             image: ko://example.com/listen
             args: ["-n", "harbour"]
   END
   export KO_DOCKER_REPO=kind.local KIND_CLUSTER_NAME=cafe
   ko apply -f deploy.yaml
   kubectl -n harbour rollout status deployment/listen --timeout 60s
   kubectl -n harbour logs deployment/listen
   ```

   The important line is `serviceAccountName: listen`. Without it, the pod runs under the account `default`, which may do nothing.

(Why `rollout status` first? `ko apply` returns as soon as the objects are stored. The pod is only being made then, and `logs` would answer `ContainerCreating`.)

   How does the program find the server? Kubernetes puts the address into each pod as a variable, `KUBERNETES_SERVICE_HOST`, and a token and a certificate into the folder `/var/run/secrets/kubernetes.io/serviceaccount`. `rest.InClusterConfig()` reads these. The token is valid for a short time only, and Kubernetes renews the file. client-go reads it again by itself, so never copy the token out of it.

5. Tidy up:

   ```bash
   kubectl delete namespace harbour --wait=false
   ```

   ```text title="Example run"
   namespace "harbour" deleted
   ```

**Four rights that are more than they seem.** Whoever checks a role should look for these first:

| Right | What it really means |
| --- | --- |
| `create` on `pods` | start a pod with **any** ServiceAccount of the namespace, so have its rights too, and mount each secret |
| `create` on `pods/exec` | a shell in every container |
| `escalate` on roles | write a role with more rights than one has oneself |
| `bind` on roles | give somebody (yourself) any role, up to `cluster-admin` |

And `*` for the resources of the core group contains all of the above, with the secrets. So never in a program of yours.

## Exercises

**Recall**

1. What is the difference between `spec` and `status`?
2. What does `resourceVersion` protect against?
3. Why must one never change an object from the cache?

**Apply**

4. Write a program that lists all container images in the cluster, each once, sorted.
5. Find all pods without a memory limit.
6. Extend `Listen`: report only if something has been missing for more than 5 minutes.

**Troubleshoot**

7. `deployments.apps is forbidden: User "system:serviceaccount:harbour:default" cannot list resource`. What two things are wrong?
8. A program changes a label every second. Every few seconds: `the object has been modified; please apply your changes to the latest version`. Is that bad?
9. Your program asks the cache immediately after `Create`, and gets "not found". Why?

**Design**

10. A tool shall run once a day and make a list. Informer or `List`?
11. Two programs set the number of replicas of the same deployment: yours, and the autoscaler. What happens, and how do you solve it?
12. Would you give a monitoring tool the role `cluster-admin`?

<details>
<summary>Solutions</summary>

1. `spec` is what you want, `status` what there is. You write the first, controllers write the second.
2. Against lost changes: writing on the basis of an outdated copy is refused.
3. All readers share the same object in memory. A change without a lock is a data race, and the cache then differs from the server.
4. `Pods("").List`, a loop over `Spec.Containers` and `Spec.InitContainers`, a `map[string]bool`, `slices.Sorted(maps.Keys(m))`.
5. For each container: `c.Resources.Limits.Memory().IsZero()`. And how does one find that? Ask in the folder of the program: `go doc k8s.io/api/core/v1.Container` shows the field `Resources`, `go doc k8s.io/api/core/v1.ResourceRequirements` the field `Limits`, a `ResourceList`, and `go doc k8s.io/api/core/v1.ResourceList` its method `Memory`. You need this way of searching from here on.
6. Note the time of the beginning in a `map[string]time.Time`, and a ticker that looks at it every 10 seconds. Or a queue from client-go with `AddAfter(name, 5*time.Minute)`: it gives the name out only then. (More on this queue in the next lesson.) Both need a lock, because the events come from another goroutine.
7. The pod runs under `default`: `serviceAccountName` is missing. And this account lacks the role.
8. No. Somebody else changes the same object, and the server protects you. `RetryOnConflict`, or better: a `Patch` or server-side apply for this one label.
9. The cache is only filled by the watch, a few milliseconds later. Use the object that `Create` returned.
10. `List`, with `Limit` and `Continue`. An informer is worthwhile for something that runs constantly.
11. They fight: 3, 7, 3, 7. One field, one owner. Leave `replicas` out of your object, server-side apply shows such conflicts.
12. No. `get`, `list`, `watch` on what it needs. Whoever can read secrets is practically the administrator.

</details>

## Break-fix scenario

Time limit: 40 minutes. Run `bash ~/learn/labs/programming/go/47-kubernetes-client/break.sh`. It makes `~/code/broken47`. You need no cluster. Run `go mod tidy` first, then the tests as it says.

**What Tom reports:** "The tool that marks our shops works in the test. In reality, half of the marks are missing, always when something is going on. Once it simply crashed when I deleted a shop. And another program in the same process suddenly sees marks that nobody has saved."

<details>
<summary>Solution</summary>

1. `Mark` gives up at the first conflict. `retry.RetryOnConflict`, with the `Get` **inside** the function.
2. `Labelled` changes the object from the cache. `d = d.DeepCopy()` first.
3. `NameOf` in the event for deleting assumes that the object is always a `*Deployment`. Unpack `cache.DeletedFinalStateUnknown` first.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the only door to the state of the cluster? Type the two words.
= API server
= apiserver
= kube-apiserver
! `kubectl`, scheduler and controllers all use it.

? Which part of an object do you write?
+ `spec`
- `status`
- `resourceVersion`
! The order. Reality is in `status`.

? Two write the same object at the same time. What does the second one get?
- Success, the last one wins
+ 409 Conflict
- 404
! Then read again, change again, write again.

? Where does the `Get` belong with `RetryOnConflict`?
- Before the loop
+ Into the function that is repeated
- Behind it
! Otherwise you write with the same old version again.

? What does an informer do after the first list?
- It asks again every second
+ It keeps a watch open and only gets changes
- Nothing
! And it repairs a broken connection by itself.

? What must you do before changing an object from the cache? Type the method.
= DeepCopy
= DeepCopy()
! The cache belongs to everybody.

? What does one put into the queue in an event function?
- The whole object
+ Only its name
- The error
! When it's its turn, only the newest state counts.

? Under what does a program in the cluster run? Type the word.
= ServiceAccount
= service account
! At first, it has practically no rights.

? Which three verbs does one give to a program with an informer?
- `get`, `create`, `delete`
+ `get`, `list`, `watch`
- `read`, `write`, `execute`
! `list` and `watch` are necessary, `get` is customary. Without `watch`, it only asks again and again.

? What does `fake.NewClientset` give you?
- A small cluster in Docker
+ A client that keeps everything in memory, for tests
- An empty namespace
! That's why your functions should take `kubernetes.Interface`.
```

## Common mistakes

- **Asking in a loop.** The API server is shared by everybody.
- **Not waiting for `HasSynced`** and drawing conclusions from an empty cache. Example from life: "this node has no pods, so I delete it".
- **Wrapping the error in `RetryOnConflict`** in such a way that `IsConflict` no longer recognises it. (`%w` is fine.)
- **`cluster-admin`, because it's quicker.**
- **An informer for secrets of the whole cluster**, although you only need one. All of them then lie in your memory.

## In production

- **`UserAgent`** with a name and version. Whoever looks for the loud one in the API server's log finds you, and can write to you.
- **Watch out for memory:** an informer for 20,000 pods needs some hundred MB. Transform (`SetTransform`) throws away what you don't need, `managedFields` above all. If you only need names, labels or owners, there is the package `metadatainformer`: the server then sends nothing else, neither `spec` nor `status`. A program that runs on each node only needs the pods of its own node: `informers.WithTweakListOptions` with `FieldSelector: "spec.nodeName=" + node`.
- **Limits of the client:** client-go brakes itself (`QPS`, `Burst` in the config). "Waited for 1.2s due to client-side throttling" in the log means just that.

## The same idea in other languages

- **Python:** the package `kubernetes`, with `watch.Watch()`. There is no complete informer in it, for larger things, `kopf` is popular.
- **Rust:** `kube-rs`, with `watcher` and `reflector`, and those are the same ideas under the same names.
- **Everywhere:** list once, then only changes, and at a break compare again. Databases (replication) and mail programs (IMAP IDLE) do it too.

## Oral questions

1. *What happens when you type `kubectl scale`?* Strong answer: HTTP, API server, `spec`, etcd, controllers watch, pods, `status`. ([Mental model](#mental-model))
2. *How do you change an object safely?* Strong answer: version, conflict, retry with reading, patch, apply with owners. ([Change](#change-something-without-destroying-the-work-of-others))
3. *What is an informer, and why not simply `watch`?* Strong answer: list, watch, breaks, 410, cache, handlers, queue. ([Informer](#informer-a-list-that-keeps-itself-up-to-date))
4. *Which traps does the cache have?* Strong answer: sync, shared, old, memory. ([Informer](#informer-a-list-that-keeps-itself-up-to-date))
5. *How does a program in the cluster get its rights?* Strong answer: ServiceAccount, token, Role, RoleBinding, `can-i`, as little as possible. ([Demo lab](#demo-lab-only-the-rights-it-needs))

## Cheat sheet

| Task | How |
| --- | --- |
| Laptop or cluster | `rest.InClusterConfig()`, otherwise `clientcmd` |
| Read | `client.CoreV1().Pods(ns).Get(ctx, name, metav1.GetOptions{})` |
| List with filter | `List(ctx, metav1.ListOptions{LabelSelector: "app=web"})` |
| What kind of error? | `apierrors.IsNotFound(err)`, `IsConflict`, `IsForbidden` |
| Change | `retry.RetryOnConflict(retry.DefaultRetry, func() error {...})` |
| Listen | `informers.NewSharedInformerFactory(client, resync)` |
| Wait for the first list | `cache.WaitForCacheSync(ctx.Done(), inf.HasSynced)` |
| Own copy | `obj.DeepCopy()` |
| Test | `fake.NewClientset(objects...)` |
| Raw | `kubectl get --raw /apis/apps/v1/...` |
| May I? | `kubectl auth can-i VERB WHAT --as WHO` |
| What does kubectl send? | `kubectl get pods -v=8` |

## Primary sources

- [client-go](https://pkg.go.dev/k8s.io/client-go/kubernetes) and its [examples](https://github.com/kubernetes/client-go/tree/master/examples)
- [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/): watch, resourceVersion, 410
- [Server-side apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)
- [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)

```next
Tom eats lunch without a laptop. When something is missing, his telephone buzzes. Usually he then types the same three commands, and all is well.
"Hm," says Lena, "if it's always the same three commands, why does Tom have to be woken up at all?" Good question. Kubernetes knows pods and deployments. What if it also knew what a **café** is? You'd write "a café in the airport, with two tills", and everything else would come by itself, and would stay so.
/programming/go/48-controllers/ | Controllers
```
