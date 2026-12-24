---
title: Controllers
description: Teach Kubernetes a new word. Custom resources, the reconcile loop, owners, status, finalizers, the work queue, leader election, tests with a real API server, and Kubebuilder.
sidebar:
  label: Controllers
  order: 48
---

*Tested with Go 1.27.5, controller-runtime 0.25.3, controller-gen 0.23 and a Kubernetes 1.38 control plane (with simulated nodes) on Linux (x86-64). Time: about 150 minutes with the exercises.*

```story
Mira opens the fifth branch and wants to know what you need for it. "A deployment," you say, "a service, a config map, an account, two rules..." You see her face.
"I need a café," she says. "In Reykjavík. With two tills. Why can't I just write **that**?"
Lena laughs. You don't. Kubernetes doesn't know the word "café". But it knew no "deployment" either, until somebody taught it. How did they do that?
```

```guess
? You delete a pod of a deployment, and seconds later there is a new one. Who did that?
- The node noticed that something was missing
+ An ordinary program that compares "ordered" with "there" again and again
- The database etcd has a rule for it
! It's called **controller**, it's written in Go, and it has no special rights. It uses the same API as you in the [last lesson](/programming/go/47-kubernetes-client/). So you can write one for your own words.
```

## The basics first

Think of the heating at home. You don't say "burn for ten minutes". You say "21 degrees". The thermostat looks: 19. Too cold, so heating on. Later it looks again: 21. Enough, heating off. If somebody opens a window, you needn't tell it. It will see it.

```scene
title The thermostat
want list 0,0 "wanted" "21 degrees"
c gear 50,0.65 "thermostat"
is house 100,0.65 "the room" "19 degrees"
step It reads what is wanted. | want>c "21" blue | hi c
step It looks at how it is. | is>c "19" amber | hi c
step Different? Then one step in the right direction. | c>is "heating on" green | hi is
step And from the beginning. Always, even when nothing has happened. | is>c "20" amber; want>c "21" blue | hi c
```

This is all a controller does. The loop is called **reconcile**: to bring two things into agreement. Here it is without Kubernetes:

```go title="heating/main.go"
package main

import "fmt"

var wanted, tills = 3, []string{}

// reconcile does what is missing. It doesn't ask what has happened.
func reconcile() {
	for len(tills) < wanted {
		tills = append(tills, fmt.Sprint("till-", len(tills)+1))
	}
	tills = tills[:wanted]
}

func main() {
	reconcile()
	fmt.Println("start:            ", tills)
	tills = tills[:1] // two fall off the table, nobody reports it
	reconcile()
	fmt.Println("after the accident:", len(tills), "tills")
	reconcile()
	reconcile()
	fmt.Println("called for nothing:", len(tills), "tills")
	wanted = 1
	reconcile()
	fmt.Println("new order:         ", tills)
}
```

```text
start:             [till-1 till-2 till-3]
after the accident: 3 tills
called for nothing: 3 tills
new order:          [till-1]
```

Look at what is **not** in `reconcile`: no word about accident, order or start. A program that reacts to **events** ("a till broke: +1") is wrong forever after one missed event. A program that compares **states** is right again after the next look, no matter what it has missed.

```boxes
title Two ways to think
row by events
seg "a till broke" | then +1 | orange | 50
seg one event lost | wrong forever | red | 50
row by state
seg "3 wanted, 2 there" | then +1 | green | 50
seg one event lost | right at the next look | green | 50
```

The professionals say **edge-triggered** for the first and **level-triggered** for the second. It is the most important sentence in the design of Kubernetes.

:::tip[First visit?]
Read up to "It heals itself", there you have a working controller. Status, finalizers and leader election are for the second round.
:::

## Why this matters

Half of what runs in a modern cluster are controllers of somebody: cert-manager fetches certificates, Argo CD brings Git into the cluster, database operators do backups at night. If you know how one is built, you can read their logs, find the reason when an object "hangs", and put your own operating knowledge into code: the three commands that Tom always types.

A controller for one's own word is also called an **operator**.

## Objectives

After this page you can:

- teach Kubernetes a new kind of object, with checks
- write a reconcile function that may be called any number of times
- let the children disappear with their parent, and tidy up outside of the cluster
- report the state so that people and programs can wait for it
- run two copies of which only one works
- test it with a real API server

## Prerequisites

- [The Kubernetes client](/programming/go/47-kubernetes-client/): `spec` and `status`, conflicts, informers
- [Generics](/programming/go/12-generics/) and [logging](/programming/go/19-debugging/#logs-messages-to-your-future-self) help with reading
- A cluster for practising

## Mental model

```mermaid
flowchart LR
  U["you: kubectl apply"] -->|"Cafe"| A["API server"]
  A -->|"watch"| I["informers and cache"]
  I -->|"only the name"| Q["work queue"]
  Q --> R["Reconcile(name)"]
  R -->|"create, change"| A
  R -->|"status"| A
  R -->|"error: later again"| Q
```

You write the box `Reconcile`. All the rest is supplied by the package **controller-runtime**.

## In depth

### The new word

A **CustomResourceDefinition** (CRD) tells the API server: from now on there is `Cafe`, and it looks like this. You don't write it by hand but as Go types, with comments for a generator:

```bash
mkdir -p ~/code/cafe && cd ~/code/cafe
go mod init example.com/cafe 2> /dev/null
go get sigs.k8s.io/controller-runtime@v0.25.3 2> /dev/null
```

```go title="cafe/api/v1/cafe.go"
// Package v1 describes the new word "Cafe".
// +kubebuilder:object:generate=true
// +groupName=shop.example.com
package v1

import (
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/runtime/schema"
)

// CafeSpec is the order: how it should be.
type CafeSpec struct {
	// Tills is the number of tills.
	// +kubebuilder:validation:Minimum=0
	// +kubebuilder:validation:Maximum=10
	// +kubebuilder:default=1
	Tills int32 `json:"tills"`

	// Image is the program that runs on the tills.
	// +kubebuilder:validation:MinLength=1
	Image string `json:"image"`
}

// CafeStatus is the reality. Only the controller writes it.
type CafeStatus struct {
	// +kubebuilder:default=0
	ReadyTills int32 `json:"readyTills"`
	// +listType=map
	// +listMapKey=type
	Conditions []metav1.Condition `json:"conditions,omitempty"`
}

// +kubebuilder:object:root=true
// +kubebuilder:resource:path=cafes
// +kubebuilder:subresource:status
// +kubebuilder:printcolumn:name="Tills",type=integer,JSONPath=`.spec.tills`
// +kubebuilder:printcolumn:name="Ready",type=integer,JSONPath=`.status.readyTills`
// +kubebuilder:printcolumn:name="Open",type=string,JSONPath=`.status.conditions[?(@.type=="Open")].status`

// Cafe is one of our branches.
type Cafe struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`

	Spec   CafeSpec   `json:"spec"`
	Status CafeStatus `json:"status,omitempty"`
}

// +kubebuilder:object:root=true

type CafeList struct {
	metav1.TypeMeta `json:",inline"`
	metav1.ListMeta `json:"metadata,omitempty"`
	Items           []Cafe `json:"items"`
}

var GroupVersion = schema.GroupVersion{Group: "shop.example.com", Version: "v1"}

// AddToScheme makes the types known to a client.
func AddToScheme(s *runtime.Scheme) error {
	s.AddKnownTypes(GroupVersion, &Cafe{}, &CafeList{})
	metav1.AddToGroupVersion(s, GroupVersion)
	return nil
}
```

- **`Spec` and `Status`** are separated as everywhere in Kubernetes: order and reality.
- **`+kubebuilder:...`** are comments for `controller-gen`. `Minimum`, `Maximum` and `default` become checks in the API server. Wrong orders don't even get in.
- **`object:generate=true`** and **`object:root=true`** say: write `DeepCopy` for these types, and for the root types also what the client needs. **`groupName`** is the part before `/v1`.
- **`listType=map`** with **`listMapKey=type`**: the list of conditions counts as a table with `type` as its key. So two programs can each look after their own condition.
- **`json:",inline"`**: no name, so the fields stand directly in the outer object. That's how `kind` and `apiVersion` get to the top.
- **`subresource:status`**: `status` gets its own address. Whoever changes `spec` can't change `status` by mistake, and the other way round.
- **`printcolumn`** are the columns of `kubectl get`.

(If you need a point in time in your own types, take `*metav1.Time` with `omitempty`, not a string. Then the server checks that it really is one.)

- **`AddToScheme`**: the **scheme** is a table: "`shop.example.com/v1`, kind `Cafe`" belongs to this Go type.

Now generate. This takes the tool `controller-gen` (`go install sigs.k8s.io/controller-tools/cmd/controller-gen@v0.23.0`):

```bash
cd ~/code/cafe
controller-gen object crd paths=./api/... output:crd:dir=config
ls api/v1 config
grep -A 12 'tills:' config/*.yaml | head -13
```

```text
api/v1:
cafe.go
zz_generated.deepcopy.go

config:
shop.example.com_cafes.yaml
              tills:
                default: 1
                description: Tills is the number of tills.
                format: int32
                maximum: 10
                minimum: 0
                type: integer
            required:
            - image
            - tills
            type: object
          status:
            description: CafeStatus is the reality. Only the controller writes it.
```

Two things have come into being: `DeepCopy` for our types (you know from the last lesson what it's for) and the CRD as YAML, with an [OpenAPI](/programming/go/30-http-servers/) schema. The comment of the field has become its description.

```fact
Without the line `resource:path=cafes`, the generator builds the plural itself, by the rules of English: knife, knives. Leaf, leaves. Cafe, **caves**. During the test for this page, the cluster really had `caves.shop.example.com`.
```

Now teach the cluster the word, and try a wrong order:

```bash
cd ~/code/cafe
kubectl apply -f config/ > /dev/null
kubectl wait --for condition=established crd/cafes.shop.example.com --timeout 20s
cat > airport.yaml <<'END'
apiVersion: shop.example.com/v1
kind: Cafe
metadata:
  name: airport
spec:
  tills: 2
  image: nginx:1.29
END
sed 's/tills: 2/tills: 50/' airport.yaml | kubectl apply -f - 2>&1 | tail -1
kubectl explain cafe.spec.tills | tail -4
kubectl apply -f airport.yaml
kubectl get cafes
```

```text title="Example run"
customresourcedefinition.apiextensions.k8s.io/cafes.shop.example.com condition met
The Cafe "airport" is invalid: spec.tills: Invalid value: 50: spec.tills in body should be less than or equal to 10
DESCRIPTION:
    Tills is the number of tills.
    

cafe.shop.example.com/airport created
NAME      TILLS   READY   OPEN
airport   2
```

Without a line of a running program, you already have: storage, validation, rights, `kubectl explain`, watch. But the café has no tills. A word alone does nothing. Someone has to **make it true**.

### The loop

```go title="cafe/controller/cafe.go"
// Package controller turns a Cafe into tills that are running.
package controller

import (
	"context"
	"fmt"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/api/meta"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/controller/controllerutil"

	cafev1 "example.com/cafe/api/v1"
)

// +kubebuilder:rbac:groups=shop.example.com,resources=cafes,verbs=get;list;watch;patch
// +kubebuilder:rbac:groups=shop.example.com,resources=cafes/status,verbs=patch
// +kubebuilder:rbac:groups=shop.example.com,resources=cafes/finalizers,verbs=update
// +kubebuilder:rbac:groups=apps,resources=deployments,verbs=get;list;watch;create;update
// +kubebuilder:rbac:groups=coordination.k8s.io,resources=leases,verbs=get;create;update
// +kubebuilder:rbac:groups="";events.k8s.io,resources=events,verbs=create;patch

// CafeReconciler looks after all cafes.
type CafeReconciler struct {
	client.Client
}

// Reconcile compares the order with reality for ONE cafe, and takes the steps
// that are missing. It may be called at any time, as often as you like.
func (r *CafeReconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
	log := ctrl.LoggerFrom(ctx)

	// 1. What is ordered?
	var cafe cafev1.Cafe
	if err := r.Get(ctx, req.NamespacedName, &cafe); err != nil {
		return ctrl.Result{}, client.IgnoreNotFound(err) // deleted: Kubernetes tidies up
	}

	// 2. Make it so.
	tills := &appsv1.Deployment{ObjectMeta: metav1.ObjectMeta{Namespace: cafe.Namespace, Name: cafe.Name + "-till"}}
	did, err := controllerutil.CreateOrUpdate(ctx, r.Client, tills, func() error {
		labels := map[string]string{"cafe": cafe.Name}
		tills.Spec.Replicas = &cafe.Spec.Tills
		tills.Spec.Selector = &metav1.LabelSelector{MatchLabels: labels}
		tills.Spec.Template.Labels = labels
		// Only touch our own fields: the server fills in many others.
		if len(tills.Spec.Template.Spec.Containers) == 0 {
			tills.Spec.Template.Spec.Containers = []corev1.Container{{Name: "till"}}
		}
		tills.Spec.Template.Spec.Containers[0].Image = cafe.Spec.Image
		return controllerutil.SetControllerReference(&cafe, tills, r.Scheme()) // "belongs to this cafe"
	})
	if err != nil {
		return ctrl.Result{}, fmt.Errorf("tills of %s: %w", cafe.Name, err)
	}
	if did != controllerutil.OperationResultNone {
		log.Info("tills "+string(did), "number", cafe.Spec.Tills)
	}

	// 3. Report how it is.
	before := cafe.DeepCopy()
	cafe.Status.ReadyTills = tills.Status.AvailableReplicas
	open := metav1.Condition{Type: "Open", Status: metav1.ConditionTrue, Reason: "AllTillsReady",
		Message: "come in", ObservedGeneration: cafe.Generation}
	switch s := tills.Status; {
	case s.ObservedGeneration < tills.Generation || s.UpdatedReplicas < cafe.Spec.Tills || s.Replicas > s.UpdatedReplicas:
		// These numbers still speak of the old tills.
		open.Status, open.Reason, open.Message = metav1.ConditionFalse, "RollingOut", "new tills are being set up"
	case s.AvailableReplicas < cafe.Spec.Tills:
		open.Status, open.Reason = metav1.ConditionFalse, "TillsMissing"
		open.Message = fmt.Sprintf("%d of %d tills are ready", s.AvailableReplicas, cafe.Spec.Tills)
	}
	meta.SetStatusCondition(&cafe.Status.Conditions, open)
	if err := r.Status().Patch(ctx, &cafe, client.MergeFrom(before)); err != nil {
		return ctrl.Result{}, client.IgnoreNotFound(err)
	}
	return ctrl.Result{}, nil
}

// SetupWithManager says when Reconcile is called:
// when a Cafe changes, or a Deployment that belongs to one.
func (r *CafeReconciler) SetupWithManager(mgr ctrl.Manager) error {
	return ctrl.NewControllerManagedBy(mgr).
		For(&cafev1.Cafe{}).
		Owns(&appsv1.Deployment{}).
		Complete(r)
}
```

Take your time for this. It's about 50 lines, and each controller in the world has this shape:

1. **It only gets a name**, not an event. Not "changed" or "deleted", just: "look after `default/airport`".
2. **`Get` reads from the cache** of the informer. Not found means: deleted. Then there's nothing to do, and that's **no error**.
3. **`CreateOrUpdate`** reads the deployment, lets your function change it, and writes only if something is different. You describe the target, not the way.
4. **Only touch your own fields.** The API server fills in dozens of defaults. Whoever replaces the whole `Spec` sees a difference each time and writes each time, for nothing. And if what you write really is different each time (a time stamp, for example), each writing triggers the next round: an endless loop at 100% CPU.
   What it did is in the first result: `created`, `updated` or `unchanged`.
5. **Whose status is it?** Right after a change, the deployment's status still counts the **old** pods. So we first look whether its controller has seen our change (`ObservedGeneration`) how many pods are already new (`UpdatedReplicas`), and whether old ones are still standing around (`Replicas` is larger). Otherwise the café would be reported open with an image that doesn't even exist.
6. **The status at the end**, as a [patch](/programming/go/47-kubernetes-client/#change-something-without-destroying-the-work-of-others). If nothing has changed, the patch is empty and triggers nothing.

**What if `Reconcile` crashes?** A panic doesn't end the operator. controller-runtime catches it, writes it into the log, counts it (`controller_runtime_reconcile_panics_total`), and tries this one object again with growing pauses. The others go on. But a panic in a goroutine that **you** have started still ends everything.

**What if you don't want the cache?** The first `Get` for a new type starts an informer for **all** objects of this type. With secrets, that means: every secret of the cluster in your memory, and rights to `list` and `watch` them. Two ways out. For a single look: `mgr.GetAPIReader().Get(...)` asks the server directly, and `get` is enough as a right. For the whole type, when creating the manager:

```go norun
mgr, err := ctrl.NewManager(cfg, ctrl.Options{
	Client: client.Options{Cache: &client.CacheOptions{DisableFor: []client.Object{&corev1.Secret{}}}},
})
```

And if you want the cache, but smaller: `cache.Options{ByObject: ...}` limits a type to a namespace or a label.

What you return decides on what comes next:

| Return | Meaning |
| --- | --- |
| `Result{}, nil` | done, until something changes |
| `Result{}, err` | failed, again with growing pauses. (Then the `Result` doesn't count, not even its `RequeueAfter`) |
| `Result{}, reconcile.TerminalError(err)` | failed, and repeating won't help, for example with an order that makes no sense. It's logged, and tried again only when something changes |
| `Result{RequeueAfter: time.Minute}, nil` | all well, but look again in a minute |

`SetupWithManager` says **when** to call: `For` when a café changes, `Owns` when a deployment changes that belongs to a café. In that case, the name of the **owner** gets into the queue. So `Reconcile` always hears only names of cafés.

**Less noise.** Each writing of the status is also a change of the café, and calls `Reconcile` once more. A **predicate** is a filter before the queue: `For(&cafev1.Cafe{}, builder.WithPredicates(predicate.GenerationChangedPredicate{}))` only lets changes of `spec` through. The price: changes of labels and annotations no longer come either. (Don't use it for `Owns`: there you want to hear about the status.)

**Things that belong to nobody.** Suppose the café names a Secret in its `spec`, and shall react if the Secret changes. It doesn't own it, so `Owns` is no use. You say yourself which cafés are meant:

```go norun
Watches(&corev1.Secret{}, handler.EnqueueRequestsFromMapFunc(
	func(ctx context.Context, secret client.Object) (reqs []ctrl.Request) {
		var cafes cafev1.CafeList
		if err := r.List(ctx, &cafes, client.InNamespace(secret.GetNamespace()),
			client.MatchingFields{"spec.secretName": secret.GetName()}); err != nil {
			return nil
		}
		for _, c := range cafes.Items {
			reqs = append(reqs, ctrl.Request{NamespacedName: client.ObjectKeyFromObject(&c)})
		}
		return reqs
	}))
```

`MatchingFields` searches the cache by a field. It needs an index, which you order once at the start:

```go norun
mgr.GetFieldIndexer().IndexField(ctx, &cafev1.Cafe{}, "spec.secretName", func(o client.Object) []string {
	return []string{o.(*cafev1.Cafe).Spec.SecretName}
})
```

Now the main program:

```go title="cafe/main.go"
// Command cafe is the controller for cafes.
package main

import (
	"flag"
	"log/slog"
	"os"

	"github.com/go-logr/logr"
	"k8s.io/apimachinery/pkg/runtime"
	clientgoscheme "k8s.io/client-go/kubernetes/scheme"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/healthz"
	metricsserver "sigs.k8s.io/controller-runtime/pkg/metrics/server"

	cafev1 "example.com/cafe/api/v1"
	"example.com/cafe/controller"
)

func main() {
	leader := flag.Bool("leader-elect", false, "only one of several copies works")
	health := flag.String("health", "127.0.0.1:18048", "address for the health check")
	metrics := flag.String("metrics", "127.0.0.1:18049", "address for the metrics, 0 for none")
	flag.Parse()
	ctrl.SetLogger(logr.FromSlogHandler(slog.NewTextHandler(os.Stderr, nil)))
	log := ctrl.Log.WithName("main")
	if err := run(*leader, *health, *metrics); err != nil {
		log.Error(err, "stopped")
		os.Exit(1)
	}
}

func run(leader bool, health, metrics string) error {
	scheme := runtime.NewScheme()
	if err := clientgoscheme.AddToScheme(scheme); err != nil {
		return err
	}
	if err := cafev1.AddToScheme(scheme); err != nil {
		return err
	}
	config, err := ctrl.GetConfig()
	if err != nil {
		return err
	}
	mgr, err := ctrl.NewManager(config, ctrl.Options{
		Scheme:                        scheme,
		LeaderElection:                leader,
		LeaderElectionID:              "cafe.shop.example.com",
		LeaderElectionNamespace:       "default",
		LeaderElectionReleaseOnCancel: true, // at a normal end, the next one starts at once
		HealthProbeBindAddress:        health,
		Metrics:                       metricsserver.Options{BindAddress: metrics},
	})
	if err != nil {
		return err
	}
	if err := (&controller.CafeReconciler{Client: mgr.GetClient()}).SetupWithManager(mgr); err != nil {
		return err
	}
	if err := mgr.AddHealthzCheck("alive", healthz.Ping); err != nil {
		return err
	}
	return mgr.Start(ctrl.SetupSignalHandler())
}
```

The **manager** holds together what all controllers need: a client with cache, health check, metrics, leader election, and an orderly end at SIGTERM. `ctrl.SetLogger` takes our [slog](/programming/go/19-debugging/#logs-messages-to-your-future-self).

### It heals itself

Now the moment. We start it, then do three bad things:

```bash
cd ~/code/cafe
go mod tidy 2> /dev/null
go vet ./... && go build -o cafe .
./cafe 2> log.txt & p=$!
sleep 4
echo "--- there is a café"; kubectl get cafes
echo "--- somebody deletes the tills"
kubectl delete deployment airport-till > /dev/null; sleep 3
kubectl get deployment airport-till
echo "--- somebody sets 7 by hand"
kubectl scale deployment airport-till --replicas 7 > /dev/null; sleep 2
kubectl get deployment airport-till
echo "--- the order changes to 3"
kubectl patch cafe airport --type merge -p '{"spec":{"tills":3}}' > /dev/null; sleep 3
kubectl get cafes
kill $p; wait $p
echo "--- its log"
grep 'msg="tills' log.txt | sed 's/ controller=.*reconcileID=[^ ]*//; s/.*level/level/'
```

```text title="Example run"
--- there is a café
NAME      TILLS   READY   OPEN
airport   2       2       True
--- somebody deletes the tills
NAME           READY   UP-TO-DATE   AVAILABLE   AGE
airport-till   2/2     2            2           4s
--- somebody sets 7 by hand
NAME           READY   UP-TO-DATE   AVAILABLE   AGE
airport-till   2/2     2            2           6s
--- the order changes to 3
NAME      TILLS   READY   OPEN
airport   3       3       True
--- its log
level=INFO msg="tills created" number=2
level=INFO msg="tills created" number=2
level=INFO msg="tills updated" number=2
level=INFO msg="tills updated" number=3
```

(`READY` means ready of wanted, `UP-TO-DATE` with the newest description, `AVAILABLE` usable by guests. Look at `AGE` after the deletion: a few seconds. It really is a new one.)

There is no line in our program about deleted or misused deployments. It compares, that's all. Mira's café can no longer be broken, except by changing the order.

(`updated` may come more often than you expect: each change of the deployment is a reason to look, and the cache can be a bit behind.)

### Children belong to someone

`SetControllerReference` wrote into the deployment who it belongs to:

```bash
kubectl get deployment airport-till -o jsonpath='{.metadata.ownerReferences[0]}' | python3 -m json.tool
kubectl delete cafe airport
kubectl wait --for=delete deployment/airport-till --timeout 60s && echo "the tills are gone too"
```

```text title="Example run"
{
    "apiVersion": "shop.example.com/v1",
    "blockOwnerDeletion": true,
    "controller": true,
    "kind": "Cafe",
    "name": "airport",
    "uid": "1d01dfa1-1a71-4808-959a-7c99b826eb69"
}
cafe.shop.example.com "airport" deleted from default namespace
deployment.apps/airport-till condition met
the tills are gone too
```

Our controller was not running at that moment! The **garbage collector** of Kubernetes did it: when the owner disappears, all that belongs to it goes too. The deployment owns a ReplicaSet, and this owns the pods, so the whole tree falls.

```tree
title Who belongs to whom
house Cafe airport
  gear Deployment airport-till
    gear ReplicaSet airport-till-6d4c9
      box Pod airport-till-6d4c9-b7kqp
      box Pod airport-till-6d4c9-kq9wd
```

Two limits. It only works for things **in** the cluster. And the owner must be in the **same namespace** as the child, or belong to no namespace at all.

This second one is dangerous, not just useless: the garbage collector looks for the owner in the child's namespace, doesn't find it, concludes "the owner is gone" and may **delete the child**. `SetControllerReference` protects you, it refuses such an owner with an error. (It also refuses if the child already belongs to another controller.) If you need children in other namespaces: labels to find them again, and a finalizer, which comes soon.

**And a child that is made once and never changed?** For example a `Job` that makes a backup. Then no `CreateOrUpdate` is needed. Give it a name that follows from the café and the time (`airport-20260704`), set the owner, and simply call `r.Create`. If the answer is `apierrors.IsAlreadyExists(err)`, that's **success**: somebody was here already, probably you, one round earlier. The server allows each name only once, so there can't be two.

### Status that you can wait for

`status` is not decoration. Other programs wait for it. That's why there is a common form, the **conditions**: a list of `type`, `status` (`True`, `False`, `Unknown`), `reason` for programs, `message` for people, and `lastTransitionTime`. This time only moves when `status` changes, for example from `True` to `False`, not for a new `reason` or `message`. `meta.SetStatusCondition` does all this for you: it keeps one entry per type, and sets the time only when it should.

```bash
cd ~/code/cafe
./cafe 2> log.txt & p=$!
kubectl apply -f airport.yaml
kubectl wait cafe/airport --for condition=Open --timeout 30s
kubectl get cafe airport -o jsonpath='{.status}' | python3 -m json.tool
kill $p; wait $p
```

```text title="Example run"
cafe.shop.example.com/airport created
cafe.shop.example.com/airport condition met
{
    "conditions": [
        {
            "lastTransitionTime": "2026-12-24T11:21:28Z",
            "message": "come in",
            "observedGeneration": 1,
            "reason": "AllTillsReady",
            "status": "True",
            "type": "Open"
        }
    ],
    "readyTills": 2
}
```

`kubectl wait` knows nothing of cafés, and works all the same, because we kept to the form. `observedGeneration` is a small thing with a great effect: `metadata.generation` counts up at each change of `spec`. If `status.conditions[].observedGeneration` is smaller, the status still speaks of the **old** order. A deploy script that doesn't look at it says "all ready", one second after the change, and is wrong.

And one iron rule: **never take decisions from your own status.** It is a report, not a memory. If it's deleted, the next round must be able to restore it from reality.

### Something outside: finalizers

For each café, there is a contract with the payment service. If the café is deleted, the contract must be cancelled. The garbage collector knows nothing of contracts. And if our controller happens to be switched off, it never learns of the deletion.

The solution is a note on the object: "Do not remove until this is done". It's called **finalizer**:

```scene
title Deleting with a finalizer
u person 0,0.65 "Mira"
s server 50,0.65 "API server"
c gear 100,0 "controller"
p office 100,1.3 "payment service"
step When the café is created, the controller writes its note onto it. | c>s "finalizer: payment" blue | hi s
step Mira deletes. Because of the note, the object stays and only gets a time stamp. | u>s "delete" red | hi s
step The controller sees the time stamp and cancels the contract. | s>c "being deleted" amber; c>p "cancel" amber | hi c
step Only then does it remove its note. No note any more: the object is gone. | c>s "remove finalizer" green | hi s
```

```go title="cafe/controller/payment.go"
package controller

import (
	"context"
	"fmt"

	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/controller/controllerutil"

	cafev1 "example.com/cafe/api/v1"
)

const finalizer = "shop.example.com/payment"

// Cancel ends the contract with the payment service. A cafe without a contract is no error:
// after a crash, we may come here a second time.
var Cancel = func(ctx context.Context, cafe string) error {
	ctrl.LoggerFrom(ctx).Info("contract cancelled")
	return nil
}

// closing leaves the note on the cafe, and tidies up when it is being deleted.
// It returns true if there is nothing else to do.
func (r *CafeReconciler) closing(ctx context.Context, cafe *cafev1.Cafe) (bool, error) {
	// This patch replaces the whole list of notes, also those of others. So we send
	// the version along: if somebody was faster, we get a conflict and try again.
	patch := client.MergeFromWithOptions(cafe.DeepCopy(), client.MergeFromWithOptimisticLock{})
	if cafe.DeletionTimestamp.IsZero() {
		if controllerutil.AddFinalizer(cafe, finalizer) { // true: it wasn't there yet
			return false, r.Patch(ctx, cafe, patch)
		}
		return false, nil
	}
	if !controllerutil.ContainsFinalizer(cafe, finalizer) {
		return true, nil // others are still tidying up
	}
	if err := Cancel(ctx, cafe.Name); err != nil {
		return true, fmt.Errorf("cancel contract of %s: %w", cafe.Name, err) // the note stays!
	}
	controllerutil.RemoveFinalizer(cafe, finalizer)
	return true, client.IgnoreNotFound(r.Patch(ctx, cafe, patch))
}
```

It must be called in `Reconcile`, right before `// 2. Make it so.`:

```go norun
if done, err := r.closing(ctx, &cafe); done || err != nil {
	return ctrl.Result{}, err
}
```

Do it in the editor. The long `sed` line below does the same thing, if you'd rather copy it:

```bash
cd ~/code/cafe
sed -i 's#^\t// 2. Make it so.#\tif done, err := r.closing(ctx, \&cafe); done || err != nil {\n\t\treturn ctrl.Result{}, err\n\t}\n\n&#' controller/cafe.go
gofmt -l .
go build -o cafe .
./cafe 2> log.txt & p=$!
sleep 4
kubectl get cafe airport -o jsonpath='{.metadata.finalizers}{"\n"}'
kill $p; wait $p
echo "--- deleting while the controller is switched off"
kubectl delete cafe airport --wait=false
sleep 2
kubectl get cafe airport -o jsonpath='still there, deletion asked for at {.metadata.deletionTimestamp}{"\n"}'
echo "--- the controller comes back"
./cafe 2> log.txt & p=$!
sleep 4
kubectl get cafes 2>&1
kill $p; wait $p
grep -o 'msg="contract.*Cafe.name=[a-z]*' log.txt | sed 's/ controller=.*Cafe/ Cafe/'
```

```text title="Example run"
["shop.example.com/payment"]
--- deleting while the controller is switched off
cafe.shop.example.com "airport" deleted from default namespace
still there, deletion asked for at 2026-12-24T11:21:34Z
--- the controller comes back
No resources found in default namespace.
msg="contract cancelled" Cafe.name=airport
```

Now you also know the most frequent riddle with operators: **an object that can't be deleted**, `kubectl delete` hangs, and a namespace stays in `Terminating` for days. The note is still on it, and whoever should remove it has been uninstalled long ago. So the order is: first the cafés, then the controller. Look with `kubectl get cafe airport -o jsonpath='{.metadata.finalizers}'`. Taking the note off by hand works, but then nobody cancels the contract.

### The queue between the events and you

Why do you never see the same café in two goroutines, although 10 workers may be running? Why does a broken café not disturb the others? Because of the **work queue**. (controller-runtime now brings its own, which can also let the urgent ones pass. The three properties are the same as those of client-go, and that one is easy to look at.) It has three properties that you can see for yourself:

```go title="cafe/queue/main.go"
package main

import (
	"fmt"

	"k8s.io/client-go/util/workqueue"
)

func main() {
	q := workqueue.NewTypedRateLimitingQueue(workqueue.DefaultTypedControllerRateLimiter[string]())
	defer q.ShutDown()

	for range 100 {
		q.Add("airport") // a hundred events
	}
	q.Add("harbour")
	fmt.Println("1. waiting:", q.Len())

	name, _ := q.Get() // a worker takes it
	q.Add(name)        // and in the meantime, there is another event
	fmt.Println("2. working on", name+", waiting:", q.Len())
	q.Done(name)
	fmt.Println("   after Done, waiting:", q.Len())

	limit := workqueue.DefaultTypedControllerRateLimiter[string]()
	fmt.Print("3. pauses after errors:")
	for range 20 {
		fmt.Print(" ", limit.When("airport"))
	}
	fmt.Println("\n   and harbour:", limit.When("harbour"))
}
```

```bash
cd ~/code/cafe && go run ./queue
```

```text
1. waiting: 2
2. working on airport, waiting: 1
   after Done, waiting: 2
3. pauses after errors: 5ms 10ms 20ms 40ms 80ms 160ms 320ms 640ms 1.28s 2.56s 5.12s 10.24s 20.48s 40.96s 1m21.92s 2m43.84s 5m27.68s 10m55.36s 16m40s 16m40s
   and harbour: 5ms
```

1. **Same names become one.** A hundred events, one piece of work.
2. **A name that is being worked on isn't given out a second time**, it waits until `Done`. So for one café, there is never more than one `Reconcile` at a time, and you need no lock.
3. **Errors get growing pauses**, for each name separately, up to a good 16 minutes. This also explains why a fixed problem sometimes takes a while to be noticed. (Restarting the controller empties the queue.)

Without controller-runtime, you would write the worker yourself. Then these four calls belong together:

```go norun
name, shutdown := q.Get() // waits for work. shutdown is true at the end of the program
if shutdown {
	return
}
defer q.Done(name) // always, or this name is locked for ever
if err := work(name); err != nil {
	q.AddRateLimited(name) // again, after a growing pause
	return
}
q.Forget(name) // it worked: the next error begins with 5 ms again
```

More workers: `WithOptions(controller.Options{MaxConcurrentReconciles: 10})`.

### Two copies, one works

A controller should survive the loss of a node, so run two. But both would create and delete at the same time. So they choose a leader, and for that they need no [Raft](/programming/go/44-consensus/) of their own: they use the API server, which has etcd behind it. The leader writes its name into a small object, a **Lease**, and renews it every 2 seconds. If it hasn't done so for 15 seconds, somebody else may write its name there. Thanks to `resourceVersion`, only one can win.

```bash
cd ~/code/cafe
./cafe -leader-elect 2> one.txt & one=$!
sleep 3
./cafe -leader-elect -health 127.0.0.1:0 -metrics 0 2> two.txt & two=$!
sleep 3
echo "workers of one: $(grep -c 'Starting workers' one.txt), of two: $(grep -c 'Starting workers' two.txt)"
kill $one; wait $one
sleep 4
echo "after the end of one, workers of two: $(grep -c 'Starting workers' two.txt)"
kubectl get lease cafe.shop.example.com -o jsonpath='duration {.spec.leaseDurationSeconds}s, changes of the leader: {.spec.leaseTransitions}{"\n"}'
kill $two; wait $two
```

```text title="Example run"
workers of one: 1, of two: 0
after the end of one, workers of two: 1
duration 15s, changes of the leader: 1
```

If the leader can't renew the lease, controller-runtime ends the **whole program**. That's intended: better none than two. Still, it's no perfect lock: a process that was paused can do one more thing after waking up, exactly the [problem of the lost lease](/programming/go/45-job-scheduler/). Again, reconcile saves you: since it may be repeated at will, two at a time are ugly but do no harm.

### The doorman: webhooks

The rules in the comments (`Minimum`, `Pattern`) look at **one** field. But "at least 2 and at most 5 tills" are two fields that must fit together. And "never from 5 tills to 0 in one step" needs the old value too.

**First try a rule in the CRD.** The API server can calculate small formulas itself, in a language called **CEL**. `self` is the new value, `oldSelf` the one before. Try it with a CRD written by hand:

```bash
mkdir -p ~/code/shifts && cd ~/code/shifts
cat > crd.yaml <<'END'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata: { name: shifts.bluecup.example }
spec:
  group: bluecup.example
  names: { kind: Shift, plural: shifts, singular: shift }
  scope: Namespaced
  versions:
    - name: v1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              required: [least, most]
              properties:
                least: { type: integer }
                most: { type: integer }
              x-kubernetes-validations:
                - rule: "self.least <= self.most"
                  message: "least must not be more than most"
                - rule: "self.most > 0 || oldSelf.most == 0"
                  message: "send the people home first"
END
kubectl apply -f crd.yaml > /dev/null
kubectl wait --for condition=established crd/shifts.bluecup.example > /dev/null; sleep 1
kubectl apply -f - <<'END'
apiVersion: bluecup.example/v1
kind: Shift
metadata: { name: morning }
spec: { least: 0, most: 5 }
END
kubectl patch shift morning --type merge -p '{"spec":{"least":7}}'
kubectl patch shift morning --type merge -p '{"spec":{"most":0}}'
kubectl delete -f crd.yaml > /dev/null
```

```text
shift.bluecup.example/morning created
The Shift "morning" is invalid: spec: Invalid value: least must not be more than most
The Shift "morning" is invalid: spec: Invalid value: send the people home first
```

No program, no address, no certificate, and nothing that can fall asleep. In Go, you write such a rule as a comment above the type, and `controller-gen` puts it into the CRD:

```go norun
// +kubebuilder:validation:XValidation:rule="self.tills > 0 || oldSelf.tills == 0",message="close the café first"
type CafeSpec struct {
```

(A rule with `oldSelf` is only checked when something changes, not when it is created.)

**Only if you must look at something else** does this not suffice: another object, a list of approved images, a system outside. Then the API server can ask **you** before it stores an object. It calls an HTTPS address in the cluster, a **validating webhook**, and you say yes or no. (A **mutating webhook** may also change the object, for example fill in a default that depends on something.) For the pictures, we stay with the simple question:

```scene
title An order passes the doorman
u person 0,0.65 "Tom"
s server 50,0.65 "API server"
w gear 100,0 "webhook" "your program"
e db 100,1.3 "etcd"
step Tom wants 0 tills instead of 5. | u>s "tills: 0" blue | hi s
step Before anything is stored, the server asks your program: old and new object. | s>w "is this allowed?" amber | hi w
step You say no, with a reason. Nothing gets to etcd. | w>s "no: close the café first" red; s>u "refused" red | hi u
```

With controller-runtime, you write a type with three methods:

```go norun
type rules struct{}

func (rules) ValidateCreate(ctx context.Context, c *cafev1.Cafe) (admission.Warnings, error) {
	return nil, nil
}
func (rules) ValidateUpdate(ctx context.Context, before, after *cafev1.Cafe) (admission.Warnings, error) {
	if !after.DeletionTimestamp.IsZero() {
		return nil, nil // it's being deleted: never stand in the way of removing a finalizer
	}
	if before.Spec.Tills > 0 && after.Spec.Tills == 0 {
		return nil, errors.New("close the café first")
	}
	return nil, nil
}
func (rules) ValidateDelete(ctx context.Context, c *cafev1.Cafe) (admission.Warnings, error) {
	return nil, nil
}

// in SetupWithManager or main:
err := ctrl.NewWebhookManagedBy(mgr, &cafev1.Cafe{}).WithValidator(rules{}).Complete()
```

It also needs an object `ValidatingWebhookConfiguration` that says for which objects the server should ask, and a **certificate**. `kubebuilder create webhook ... --programmatic-validation` writes the object and the files for **cert-manager**. That's a program of its own, which you must install in the cluster. It issues the certificate, renews it, and enters into the object which authority the API server shall trust (`caBundle`). Without it, your pod waits for a secret that never comes.

**What if the doorman is asleep?** The field `failurePolicy` decides. `Ignore`: then everything gets in, unchecked. `Fail`: then nothing gets in. This is the famous trap: a webhook for **all pods** with `Fail`, and after a power cut the whole cluster starts anew. To start the webhook's pod, the server must ask the webhook, which isn't running yet. Nothing starts any more, for ever.

- **The way out:** the configuration object itself is never checked by webhooks. `kubectl delete validatingwebhookconfiguration NAME`, wait until the pods run, put it back.
- **Better beforehand:** narrow rules (only your own kind), a `namespaceSelector` that leaves out its own namespace and `kube-system`, several copies, and a short `timeoutSeconds`.

### Test with a real API server

The false client from the last lesson knows no validation and no defaults. **envtest** starts a real API server and etcd, without nodes and without the other controllers. `setup-envtest` fetches the two programs:

```text
go install sigs.k8s.io/controller-runtime/tools/setup-envtest@release-0.25
```

```go title="cafe/controller/cafe_test.go"
package controller

import (
	"testing"
	"time"

	appsv1 "k8s.io/api/apps/v1"
	"k8s.io/apimachinery/pkg/api/meta"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	clientgoscheme "k8s.io/client-go/kubernetes/scheme"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/envtest"
	metricsserver "sigs.k8s.io/controller-runtime/pkg/metrics/server"

	cafev1 "example.com/cafe/api/v1"
)

// start runs an API server and our controller, and returns a client.
func start(t *testing.T) client.Client {
	t.Helper()
	env := &envtest.Environment{CRDDirectoryPaths: []string{"../config"}, ErrorIfCRDPathMissing: true}
	config, err := env.Start()
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { env.Stop() })
	scheme := runtime.NewScheme()
	clientgoscheme.AddToScheme(scheme)
	cafev1.AddToScheme(scheme)
	mgr, err := ctrl.NewManager(config, ctrl.Options{Scheme: scheme, Metrics: metricsserver.Options{BindAddress: "0"}})
	if err != nil {
		t.Fatal(err)
	}
	if err := (&CafeReconciler{Client: mgr.GetClient()}).SetupWithManager(mgr); err != nil {
		t.Fatal(err)
	}
	go mgr.Start(t.Context())
	c, err := client.New(config, client.Options{Scheme: scheme}) // without a cache, always the truth
	if err != nil {
		t.Fatal(err)
	}
	return c
}

// eventually waits until check is true. Controllers need a moment.
func eventually(t *testing.T, what string, check func() bool) {
	t.Helper()
	for end := time.Now().Add(10 * time.Second); time.Now().Before(end); time.Sleep(20 * time.Millisecond) {
		if check() {
			return
		}
	}
	t.Fatal("never happened:", what)
}

func TestCafe(t *testing.T) {
	c := start(t)
	ctx := t.Context()
	at := metav1.ObjectMeta{Namespace: "default", Name: "airport"}
	big := &cafev1.Cafe{ObjectMeta: at, Spec: cafev1.CafeSpec{Tills: 50, Image: "till:1"}}
	if err := c.Create(ctx, big); err == nil {
		t.Fatal("50 tills were accepted")
	}
	cafe := &cafev1.Cafe{ObjectMeta: at, Spec: cafev1.CafeSpec{Tills: 2, Image: "till:1"}}
	if err := c.Create(ctx, cafe); err != nil {
		t.Fatal(err)
	}
	tills := &appsv1.Deployment{ObjectMeta: metav1.ObjectMeta{Namespace: "default", Name: "airport-till"}}
	eventually(t, "the tills are created", func() bool {
		return c.Get(ctx, client.ObjectKeyFromObject(tills), tills) == nil && *tills.Spec.Replicas == 2
	})
	if !metav1.IsControlledBy(tills, cafe) {
		t.Error("the tills don't belong to the cafe")
	}

	open := func() bool {
		return c.Get(ctx, client.ObjectKeyFromObject(cafe), cafe) == nil &&
			meta.IsStatusConditionTrue(cafe.Status.Conditions, "Open")
	}
	if open() {
		t.Error("open without a ready till")
	}
	// There are no nodes here. We play the part of Kubernetes.
	tills.Status = appsv1.DeploymentStatus{ObservedGeneration: tills.Generation, Replicas: 2,
		UpdatedReplicas: 2, ReadyReplicas: 2, AvailableReplicas: 2}
	if err := c.Status().Update(ctx, tills); err != nil {
		t.Fatal(err)
	}
	eventually(t, "the cafe opens", open)

	if err := c.Delete(ctx, cafe); err != nil {
		t.Fatal(err)
	}
	eventually(t, "the cafe is gone", func() bool {
		return client.IgnoreNotFound(c.Get(ctx, client.ObjectKeyFromObject(cafe), cafe)) == nil &&
			c.Get(ctx, client.ObjectKeyFromObject(cafe), cafe) != nil
	})
}
```

```bash
cd ~/code/cafe
go mod tidy 2> /dev/null
export KUBEBUILDER_ASSETS=$(setup-envtest use 1.38.x -p path)
ls $KUBEBUILDER_ASSETS
go test ./controller 2>&1 | tail -5
```

```text title="Example run"
etcd
kube-apiserver
kubectl
ok  	example.com/cafe/controller	4.714s
```

Since no other controllers are running there, no pods come up, `status` of the deployment stays empty (we fill it in ourselves), and **the garbage collector is missing**: that the tills disappear can't be tested here, only that the owner is written on them.

**The quick way: the false client.** For simple questions, you need no server and no manager. You put objects into a client that lives in memory, and call `Reconcile` yourself:

```go title="cafe/controller/quick_test.go"
package controller

import (
	"testing"

	appsv1 "k8s.io/api/apps/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	clientgoscheme "k8s.io/client-go/kubernetes/scheme"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/client/fake"

	cafev1 "example.com/cafe/api/v1"
)

func TestTwiceIsTheSame(t *testing.T) {
	scheme := runtime.NewScheme()
	clientgoscheme.AddToScheme(scheme)
	cafev1.AddToScheme(scheme)
	cafe := &cafev1.Cafe{ObjectMeta: metav1.ObjectMeta{Namespace: "default", Name: "harbour"},
		Spec: cafev1.CafeSpec{Tills: 2, Image: "till:1"}}
	c := fake.NewClientBuilder().WithScheme(scheme).
		WithObjects(cafe).
		WithStatusSubresource(&cafev1.Cafe{}). // status has its own address, as in reality
		Build()

	r := &CafeReconciler{Client: c}
	req := ctrl.Request{NamespacedName: client.ObjectKeyFromObject(cafe)}
	for range 2 { // the second time must change nothing
		if _, err := r.Reconcile(t.Context(), req); err != nil {
			t.Fatal(err)
		}
	}
	var all appsv1.DeploymentList
	if err := c.List(t.Context(), &all); err != nil {
		t.Fatal(err)
	}
	if len(all.Items) != 1 || *all.Items[0].Spec.Replicas != 2 {
		t.Errorf("%d deployments", len(all.Items))
	}
}
```

```bash
cd ~/code/cafe && go test -run Twice ./controller | cut -f1,2
```

```text
ok  	example.com/cafe/controller
```

Milliseconds instead of seconds. Take the false client for your own logic, and envtest for everything that the server does: checks, defaults, and whether `Watches` and `Owns` are right.

## Worked example: what Kubebuilder does for you

You have now written everything by hand once, so that nothing is magic. For the next controller, take **Kubebuilder**, it lays out the frame:

```text
kubebuilder init --domain example.com --repo example.com/cafe
kubebuilder create api --group shop --version v1 --kind Cafe --resource --controller
```

These are the files that matter, out of about 50 (Kubebuilder 4.16):

```tree
title What Kubebuilder makes
folder cafe
  folder api/v1
    file cafe_types.go | Spec and Status: yours
  folder internal/controller
    file cafe_controller.go | Reconcile, still empty: yours
    file suite_test.go | starts envtest
  file cmd/main.go | the manager, 208 lines
  folder config | CRD, rights, deployment, as Kustomize
  file Makefile | make manifests, make test, make deploy
  file PROJECT | what has been generated so far
```

| Command | Does |
| --- | --- |
| `make manifests` | `controller-gen`: CRD and rights from the comments |
| `make generate` | `DeepCopy` |
| `make install` | teaches the cluster the word |
| `make run` | runs the controller on your laptop, against the cluster |
| `make docker-build docker-push deploy IMG=...` | into the cluster |

After each change of the types: `make manifests generate`. The most frequent beginner's error is to forget it, and then to wonder why a new field disappears without a word: the API server throws away fields that aren't in its schema.

## Demo lab: the rights from the comments

Time: 15 minutes. On your laptop, the controller has your rights, thus all of them. In the cluster, it needs its own. Above `CafeReconciler`, there are six lines `+kubebuilder:rbac`. (The last two are for choosing a leader: the lease, and an event that says who has won.)

1. Generate the role:

   ```bash
   cd ~/code/cafe
   controller-gen rbac:roleName=cafe paths=./controller/... output:rbac:dir=config/rbac
   sed -n '/^rules/,$p' config/rbac/role.yaml
   ```

   ```text
   rules:
   - apiGroups:
     - ""
     - events.k8s.io
     resources:
     - events
     verbs:
     - create
     - patch
   - apiGroups:
     - apps
     resources:
     - deployments
     verbs:
     - create
     - get
     - list
     - update
     - watch
   - apiGroups:
     - coordination.k8s.io
     resources:
     - leases
     verbs:
     - create
     - get
     - update
   - apiGroups:
     - shop.example.com
     resources:
     - cafes
     verbs:
     - get
     - list
     - patch
     - watch
   - apiGroups:
     - shop.example.com
     resources:
     - cafes/finalizers
     verbs:
     - update
   - apiGroups:
     - shop.example.com
     resources:
     - cafes/status
     verbs:
     - patch
   ```

2. Compare with the code. For each call of the client, there must be a verb: `Get` on a cached type means `get`, `list` and `watch`. `CreateOrUpdate` means `create` and `update`. `cafes/finalizers` is needed for owner references on clusters with strict rules (OpenShift has them).

3. Delete the line with `deployments`, generate again and look at the difference. In the cluster, the log would now say `deployments.apps is forbidden`, and the informer would never be ready. Put it back.

4. Tidy up. **Deleting a CRD deletes all objects of this kind, without asking:**

   ```bash
   kubectl delete crd cafes.shop.example.com
   kubectl delete lease cafe.shop.example.com --ignore-not-found
   ```

   ```text title="Example run"
   customresourcedefinition.apiextensions.k8s.io "cafes.shop.example.com" deleted
   lease.coordination.k8s.io "cafe.shop.example.com" deleted from default namespace
   ```

## Exercises

**Recall**

1. Why does `Reconcile` get only a name and not the event?
2. What does an owner reference do, and what does it not do?
3. What happens to an object with a finalizer when you delete it?

**Apply**

4. Give the café a field `open: "7-19"` with a check by a pattern (`+kubebuilder:validation:Pattern`).
5. Let the controller also create a Service with the name of the café.
6. Extend the test: somebody sets the replicas of the deployment to 7, and the controller puts it right.

**Troubleshoot**

7. The controller runs with 100% CPU, and the `resourceVersion` of the deployment counts up several times per second. What do you look for?
8. A new field in `CafeSpec` is in the YAML, but in the cluster it's missing. No error. Why?
9. A namespace has been `Terminating` for two days. How do you find the reason?

**Design**

10. A café needs a DNS entry at an outside provider. How do you notice that someone has deleted it there by hand?
11. Somebody wants the controller to count how often a café was opened, in `status.opened++` at each `Reconcile`. What do you say?
12. When would you **not** write an operator?

<details>
<summary>Solutions</summary>

1. Because events can be lost or outdated. It should compare the current state, and for that the name is enough.
2. When the owner is deleted, the children are deleted, and changes of the children lead to the owner. It does nothing outside the cluster. Across namespaces, it is even harmful: the child counts as an orphan and may be deleted.
3. It gets a `deletionTimestamp` and stays until the list of finalizers is empty.
4. `// +kubebuilder:validation:Pattern=` with `^\d{1,2}-\d{1,2}$` in backquotes, a string field, then `controller-gen` and `kubectl apply`.
5. A second `CreateOrUpdate` with a `corev1.Service`, selector `cafe: NAME`, `SetControllerReference`, and `Owns(&corev1.Service{})`. And one more `+kubebuilder:rbac` line, otherwise it's forbidden in the cluster.
6. Read `tills` again, set `Spec.Replicas = new(int32(7))`, `c.Update`, then `eventually` until it's 2 again.
7. For a reconcile that writes something different each time: a time stamp, a list made from a map, in random order. Or two controllers that fight about the same field.
8. The CRD in the cluster is old: `make manifests` and `kubectl apply` were forgotten. Unknown fields are cut off.
9. `kubectl get namespace NAME -o yaml`, the conditions name the remaining objects and finalizers. Then find out which controller should take them off, and whether it's still running.
10. No event comes from outside. So `RequeueAfter: 10 * time.Minute`, and compare each time.
11. That is thinking in events. `Reconcile` is called as often as it likes, so the number says nothing. And decisions or counts don't belong in the status. For counting, use a [metric](/programming/go/33-metrics-and-traces/).
12. When a Helm chart or Kustomize is enough, that is: when after the installation nothing needs to be looked after. An operator is a program that has to be maintained, for years.

</details>

## Break-fix scenario

Time limit: 45 minutes. Run `bash ~/learn/labs/programming/go/48-controllers/break.sh`. It makes `~/code/broken48`, a smaller café controller with tests. You need no cluster: the tests use the false client of controller-runtime. Run `go mod tidy`, then the tests as it says.

**What Mira reports:** "I changed the airport to 4 tills, nothing happened. The harbour was closed, but its tills are still standing around. And the log is full of a café that has long been gone, the same error again and again. Oh, and each time you look, there is one more sign outside the door."

<details>
<summary>Solution</summary>

1. The deployment is only created and never changed. `AlreadyExists` is swallowed. Use `controllerutil.CreateOrUpdate`, with the number inside the function.
2. The owner is missing: `controllerutil.SetControllerReference(&cafe, tills, r.Scheme())` in the same function.
3. "Not found" for the café is returned as an error, so it's tried forever. `client.IgnoreNotFound(err)`.
4. The sign (a ConfigMap) is made with `GenerateName`, and so each round makes a new one. Give it a fixed name derived from the café, and `CreateOrUpdate`. Whatever a reconcile creates must have a name that it can find again.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the loop called that compares "wanted" with "is"? Type the word.
= reconcile
= reconciliation
= reconcile loop
! To bring two things into agreement.

? What does `Reconcile` learn about what has happened?
- The kind of event and the old object
+ Nothing, only the name of the object
- The user who did it
! It should look, not believe.

? The café is not found in `Reconcile`. What do you return?
- An error, so that it's tried again
+ `Result{}, nil`
- `RequeueAfter: time.Minute`
! It was deleted. That's a normal case.

? What do you call the definition with which you teach Kubernetes a new word? Type the three letters.
= CRD
= CustomResourceDefinition
! The objects of the new kind are then called custom resources.

? The café is deleted, and its deployment disappears as well. Who does it?
- Our controller
+ The garbage collector of Kubernetes, because of the owner reference
- The node
! It works even while our controller is switched off.

? What keeps an object alive until something outside is tidied up? Type the word.
= finalizer
= finalizers
= a finalizer
! And if nobody removes it, the object hangs.

? A hundred events for the same café come at once. How often is it put in the queue?
+ Once
- A hundred times
- Never
! Same names become one, and only the newest state counts.

? Why is it safe to have `Reconcile` called twice?
- Because of a lock
+ Because it only does what is missing
- It isn't safe
! That's called idempotent. You know it from the message queue.

? What does the leader write into, so that the second copy knows about it? Type the kind of object.
= Lease
= a Lease
! With an expiry: 15 seconds without renewal, and it's free.

? What does envtest **not** have?
- An API server
- Validation
+ Nodes and the built-in controllers
! So no pods come up, and nobody collects the garbage.
```

## Common mistakes

- **Create instead of make-it-so.** The first time all is well, and the first change does nothing.
- **Overwriting the whole `Spec`** of a child, and fighting with the defaults of the server.
- **Names by chance** for things that `Reconcile` creates.
- **Reading right after writing.** The cache is behind. Go on with the object that came back, or end and wait for the next call.
- **Waiting inside `Reconcile`** (`time.Sleep`, loops until ready). It blocks a worker. Return and let yourself be called again.
- **Decisions from one's own status.**

## In production

- **Metrics are there already:** `controller_runtime_reconcile_errors_total`, `workqueue_depth`, `controller_runtime_reconcile_time_seconds`. A depth that only grows is the alarm.
- **Changing the word later** is hard: `v1` is a promise. New fields with a default are fine, renaming isn't. For a real change, one CRD can offer several versions. In the list `versions`, `served: true` means "the API offers it", and exactly one has `storage: true`: this one is written into etcd. A **conversion webhook** translates in both directions, without losing anything. If you move `storage` to `v2`, the old objects stay stored as `v1` until somebody writes them again. So read and write each one once (*storage migration*), take `v1` out of `status.storedVersions`, and only then out of the CRD.
- **CRDs before the program:** when rolling out, first the new CRD, then the new controller.
- **What if it's off?** Everything goes on running, only nothing is put right any more. That's the beauty of it, and the reason why nobody notices. So monitor it.
- **Events** for people: `mgr.GetEventRecorder("cafe")`, then "why" stands in `kubectl describe`.

## The same idea in other languages

- **Python:** `kopf` makes a controller out of functions with decorators. Quick for small things. It thinks more in events, so take care to compare states.
- **Rust:** `kube-rs` has `Controller::new(...).owns(...).run(reconcile, ...)`, the same structure as here, with `Action::requeue`.
- **Elsewhere:** Terraform compares as well, but only when you call it. systemd restarts services by the same idea. And React does it with the elements of a web page, there it's even called **reconciliation**.

## Oral questions

1. *What is the difference between edge-triggered and level-triggered?* Strong answer: events or state, lost event, examples, why Kubernetes takes state and uses events only as a wake-up call. ([The basics first](#the-basics-first))
2. *Walk through a reconcile function.* Strong answer: get, not found, finalizer, make it so, own fields only, status, return values. ([The loop](#the-loop))
3. *Why does an object hang when being deleted?* Strong answer: finalizer, deletion time stamp, missing controller, consequences of taking it off by hand. ([Finalizers](#something-outside-finalizers))
4. *What does the work queue guarantee?* Strong answer: names become one, never two at a time per name, pauses per name. ([The queue](#the-queue-between-the-events-and-you))
5. *How do two copies agree on who works?* Strong answer: Lease, renewal, resourceVersion, end of the program on loss, no perfect lock. ([Two copies](#two-copies-one-works))

## Cheat sheet

| Task | How |
| --- | --- |
| New word | types with `+kubebuilder:` comments, `controller-gen object crd` |
| When to call | `For(&Cafe{}).Owns(&appsv1.Deployment{})` |
| Deleted? | `client.IgnoreNotFound(err)` |
| Make it so | `controllerutil.CreateOrUpdate(ctx, c, obj, func() error {...})` |
| Belongs to | `controllerutil.SetControllerReference(owner, obj, scheme)` |
| Status | `r.Status().Patch(ctx, obj, client.MergeFrom(before))` |
| Condition | `meta.SetStatusCondition(&conditions, metav1.Condition{...})` |
| Tidy up outside | `AddFinalizer`, `DeletionTimestamp.IsZero()`, `RemoveFinalizer` |
| Look again later | `ctrl.Result{RequeueAfter: d}` |
| Only one works | `LeaderElection: true`, `LeaderElectionID` |
| Wait in a script | `kubectl wait cafe/NAME --for condition=Open` |
| Why does it hang? | `kubectl get KIND NAME -o jsonpath='{.metadata.finalizers}'` |
| Tests | `envtest`, `setup-envtest use -p path` |

## Primary sources

- [The Kubebuilder book](https://book.kubebuilder.io/)
- [controller-runtime](https://pkg.go.dev/sigs.k8s.io/controller-runtime)
- [Controllers](https://kubernetes.io/docs/concepts/architecture/controller/) and [custom resources](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)
- [Finalizers](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/)
- [API conventions](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md): what `spec`, `status` and conditions are supposed to be

```next
Mira writes "a café in Reykjavík, with two tills", and there it is. She deletes the tills just to see it, three times in a row, and laughs each time.
But the coffee beans still come by email to Jón, and the machines are ordered on a web page, by hand. "Can't I write that down as well?" There is a tool that has been making orders outside of the cluster from text files for years. It only doesn't know what coffee is. Not yet.
/programming/go/49-terraform-providers/ | Terraform providers
```
