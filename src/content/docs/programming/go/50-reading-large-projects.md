---
title: Reading large projects
description: Two million lines, and where to begin. Finding code from a message, following callers with grep, gopls and the debugger, testing what you have read, history, and generated code. With real hunts in the source of Kubernetes.
sidebar:
  label: Reading large projects
  order: 50
---

*Tested with Go 1.27.5, gopls 0.25, Delve and the source of Kubernetes 1.38.0 on Linux (x86-64). Time: about 120 minutes with the exercises.*

```story
Quarter past four in the morning, a message from Þórdís in Reykjavík. "The till program crashes once every few minutes and comes back. But the pauses in between get longer and longer. Now it's five minutes. Does it ever get better by itself?"
Tom asks a search engine. One page says the pauses are reset after ten minutes. Another says never. A third is from 2017.
"There is one place where the truth stands," you say, and open the source of Kubernetes. Tom looks over your shoulder at the number of files. "In **there**?"
```

```guess
? The source of Kubernetes has 2.2 million lines of Go (without the packages that are kept separately). How much of it is neither test nor generated?
- About 90%
- About 60%
+ About a third
! More than half is **tests**, 1.16 million lines. A tenth is generated. The rest is 780,000 lines, and of those, you need about 100 for the question of Þórdís. Reading isn't the skill. **Not** reading is.
```

## The basics first

Imagine a city with a million inhabitants, and you're looking for one flat. Nobody would walk through each street. You take a name, look it up, and go to the right house. In a large program, it's the same. You need three things:

```cards
star | A question | "How does Kubernetes work?" can't be answered. "What happens after 5 minutes of waiting?" can.
key | A thread | A text that you can see: an error message, a log line, the name of an option. It stands in the source, letter by letter.
eye | A stop | When the question is answered, you stop. The rest of the city stays unknown, and that's fine.
```

And then it's always the same way:

```scene
title From the message to the answer
m bell 0,0.65 "message" "Scaled up replica set"
g eye 34,0.65 "search" "grep"
c file 67,0 "the place" "sync.go:299"
w gear 67,1.3 "who calls it?" "debugger"
a star 100,0.65 "answer"
step Take a text that you can see, and look for it. | m>g "the words that never change" blue | hi g
step One hit or two: this is the place. | g>c "file and line" green | hi c
step From there you go upwards: who calls this, and when? | c>w "callers" amber | hi w
step Check with an experiment. Only then it's an answer. | w>a "try it out" green | hi a
```

Try it right now, on a project of moderate size that you have anyway: Go itself. Who prints this famous message?

```bash
cd $(go env GOROOT)/src
grep -rn --include='*.go' 'all goroutines are asleep' . | grep -v _test
```

```text
./runtime/proc.go:6519:	fatal("all goroutines are asleep - deadlock!")
```

One hit. The line above it tells you when it's printed, and in ten minutes you know how Go notices a deadlock. That is everything that this page teaches. The rest is making it quicker, and not getting fooled.

:::tip[First visit?]
Do the two hunts at your computer. The commands are short, and the feeling of standing in the middle of Kubernetes and understanding it is worth the evening.
:::

## Why this matters

Documentation tells you what was intended. The source tells you what **is**. In the night, when something behaves differently from the manual, this is the difference between guessing and knowing. It's also how you become better: nobody learns to write by only writing. And the day you find a fault in there, and fix it for everybody, you'll remember for a long time.

## Objectives

After this page you can:

- find the place in unknown code that belongs to a message
- follow callers and implementations with `grep`, `gopls` and Delve
- check with an experiment whether you have understood correctly
- recognise generated code, feature gates and registrations, the three places where people get lost
- ask the history why something is as it is, and contribute a change yourself

## Prerequisites

- [Debugging](/programming/go/19-debugging/), [Testing](/programming/go/16-testing/), [Tools for code](/programming/go/18-code-tools/)
- [Controllers](/programming/go/48-controllers/): you'll meet an old acquaintance

- `gopls` for the terminal: `go install golang.org/x/tools/gopls@latest`. (Your editor has probably brought its own copy, but that one isn't in the `PATH`.)
- **Room and patience:** plan for some gigabytes: the source, and the build cache of Go, which grows with the first test. This first test translates half of Kubernetes. It takes several minutes and says nothing meanwhile. The same goes for the first `gopls` command. Afterwards, both are quick. `go clean -cache` gives the room back.

## Mental model

```mermaid
flowchart TD
  Q["question"] --> T["a text that you can see"]
  T --> P["the place"]
  P --> U["upwards: who calls it?"]
  P --> D["downwards: only what the question needs"]
  U --> H["a guess, in one sentence"]
  D --> H
  H --> E["experiment"]
  E -->|"wrong"| P
  E -->|"right"| S["write it down, stop"]
```

## In depth

### Get it, and look from above

```text
git clone --depth 1 --branch v1.38.0 https://github.com/kubernetes/kubernetes ~/code/kubernetes
```

`--depth 1` leaves out the history. And take **the version that is running at your place**. Whoever reads `main` reads about a program that doesn't exist yet.

First, a look from the airplane, 5 minutes and no longer:

```bash
cd ~/code/kubernetes
find . \( -path ./staging -o -path ./vendor \) -prune -o -name '*.go' -print > /tmp/all.txt
grep -E 'zz_generated|generated|\.pb\.go' /tmp/all.txt > /tmp/generated.txt
grep -vFf /tmp/generated.txt /tmp/all.txt | grep '_test\.go$' > /tmp/tests.txt
grep -vFf /tmp/generated.txt /tmp/all.txt | grep -v '_test\.go$' > /tmp/people.txt
for f in all generated tests people; do printf '%-10s %8d lines\n' $f $(cat $(cat /tmp/$f.txt) | wc -l); done
```

```text
all         2183097 lines
generated    236094 lines
tests       1163076 lines
people       783927 lines
```

```boxes
title What the two million lines are
row lines of Go
seg tests | 1.16 million | green | 53
seg by people | 0.78 million | blue | 36
seg tools | generated, 0.24 million | gray | 11
```

Then the directories. Almost all Go projects follow the [same order](/programming/go/13-packages-and-modules/):

```bash
cd ~/code/kubernetes
ls cmd | grep -E '^kube' | tr '\n' ' '
echo; ls pkg | tr '\n' ' '
echo; sed -n '/^func main/,/^}/p' cmd/kube-controller-manager/controller-manager.go
```

```text
kube-apiserver kube-controller-manager kube-proxy kube-scheduler kubeadm kubectl kubectl-convert kubelet 
OWNERS admission api apis auth capabilities certauthorization client cluster controller controlplane credentialprovider features fieldpath generated kubeapiserver kubectl kubelet printers probe proxy quota registry routes scheduler security securitycontext serviceaccount util volume windows 
func main() {
	command := app.NewControllerManagerCommand()
	code := cli.Run(command)
	os.Exit(code)
}
```

- **`cmd/`**: one directory per program. The `main` is always tiny. From there, `app` leads on to the wiring: here the parts are put together.
- **`pkg/`**: the parts. The names are the table of contents: `kubelet`, `scheduler`, `controller`, `proxy`.
- **`staging/`**: packages that also appear separately, for example `client-go`. The original is here.
- **`OWNERS`**: who decides here. Good for questions.
- **`hack/`**: scripts for the developers, for example those that generate code. **`test/e2e/`**: tests of the whole system. **`api/`**: the public types.

(Only three names mean something to Go itself: `internal`, `vendor` and `testdata`. All the others are habits.)

To list all programs of an unknown module, ask Go: `go list -f '{{if eq .Name "main"}}{{.ImportPath}}{{end}}' ./...`. The template prints the path only where the name of the package is `main`. (`eq` compares two values.)

For questions that no tool answers, write one: [Go can read Go](/programming/go/18-code-tools/#a-check-of-your-own), for example "all methods of `Kubelet`, sorted by length".

And `go doc` shows a package without its inside:

```bash
cd $(go env GOROOT)/src
go doc -short container/heap
```

```text
func Fix(h Interface, i int)
func Init(h Interface)
func Pop(h Interface) any
func Push(h Interface, x any)
func Remove(h Interface, i int) any
type Interface interface{ ... }
```

### First hunt: who scales the pods?

In the [lesson before last](/programming/go/48-controllers/), `kubectl describe deployment` would have told you something like this:

```text
Normal  ScalingReplicaSet  deployment-controller  Scaled up replica set web-5c8f7 from 0 to 3
```

This is our thread. But don't search for the whole sentence: `web-5c8f7` and the numbers are inserted (`%s`, `%d`). Search for the **words that never change**:

```bash
cd ~/code/kubernetes
grep -rn --include='*.go' 'Scaled up replica set' pkg | grep -v _test
```

```text
pkg/controller/deployment/sync.go:299:		dc.eventRecorder.Eventf(d, v1.EventTypeNormal, "ScalingReplicaSet", "Scaled up replica set %s from 0 to %d", createdRS.Name, newReplicasCount)
```

2.2 million lines, one second, **one** place. What if nothing is found?

- The text is put together from parts. Search for a shorter piece, or for the name of the kind (`ScalingReplicaSet`).
- It comes from a dependency. `go mod vendor` or `grep` in `$(go env GOMODCACHE)`.
- It's a name in JSON or YAML: search for the struct tag, `json:"replicas`.
- It's an option: search for `"leader-elect"` with the quotes.

### Upwards: who calls this?

Three ways, from quick to certain.

**1. `grep` for the name.** Quick, needs nothing, and also finds comments and things with the same name:

```bash
cd ~/code/kubernetes/pkg/controller/deployment
grep -n 'scaleReplicaSet(' *.go | cut -c1-90
```

```text
recreate.go:75:		scaledRS, updatedRS, err := dc.scaleReplicaSet(ctx, rs, 0, deployment, fa
recreate.go:119:	scaled, _, err := dc.scaleReplicaSet(ctx, newRS, *(deployment.Spec.Replic
rolling.go:69:		scaled, _, err := dc.scaleReplicaSet(ctx, newRS, *(deployment.Spec.Replica
rolling.go:76:	scaled, _, err := dc.scaleReplicaSet(ctx, newRS, newReplicasCount, deployme
rolling.go:175:		_, updatedOldRS, err := dc.scaleReplicaSet(ctx, targetRS, newReplicasCoun
rolling.go:220:		_, _, err := dc.scaleReplicaSet(ctx, targetRS, newReplicasCount, deployme
sync.go:327:		_, _, err := dc.scaleReplicaSet(ctx, activeOrLatest, *(deployment.Spec.Repli
sync.go:335:			if _, _, err := dc.scaleReplicaSet(ctx, old, 0, deployment, false); err != 
sync.go:406:			if _, _, err := dc.scaleReplicaSet(ctx, rs, nameToSize[rs.Name], deployment
sync.go:420:func (dc *DeploymentController) scaleReplicaSet(ctx context.Context, rs *apps.
```

**2. `gopls`**, the language server in your editor. It knows types, so it finds exactly this function. In the editor: "Go to references", "Show call hierarchy", and for interfaces, "Go to implementations". It also works in the terminal, with file, line and column:

```bash
cd ~/code/kubernetes
gopls call_hierarchy pkg/controller/deployment/sync.go:420:36 | grep ^caller | sed 's/.*function \([A-Za-z]*\) in .*deployment\//\1  /'
```

```text
scaleDownOldReplicaSetsForRecreate  recreate.go:67:33-67
scaleUpNewReplicaSetForRecreate  recreate.go:118:33-64
reconcileNewReplicaSet  rolling.go:62:33-55
cleanupUnhealthyReplicas  rolling.go:149:33-57
scaleDownOldReplicaSetsForRollingUpdate  rolling.go:187:33-72
scale  sync.go:320:33-38
```

**3. Let it run and look at the stack.** The first two show who **could** call. The [debugger](/programming/go/19-debugging/) shows who **does**, through all interfaces and function variables. You needn't start a cluster for that, **a test is enough**. Which test comes past our line? One whose name sounds like it:

By hand, as you know it from the debugger:

```text
dlv test ./pkg/controller/deployment -- -test.run TestSyncDeploymentCreatesReplicaSet
(dlv) break sync.go:299
(dlv) continue
(dlv) bt 6
(dlv) exit
```

`bt 6` shows the stack, down to level 6. If you need this more often, write the commands into a file. `--init` reads them from there, and the long option allows Delve to work without a keyboard:

```bash
cd ~/code/kubernetes
cat > /tmp/look.txt <<'END'
break sync.go:299
continue
bt 6
exit
END
dlv test ./pkg/controller/deployment --init /tmp/look.txt --allow-non-terminal-interactive=true \
  -- -test.run TestSyncDeploymentCreatesReplicaSet 2>&1 |
  grep -A 1 -E '^[0-6]  0x' | sed 's/0x[0-9a-f]* in k8s.io.*deployment\.//'
```

```text title="Example run"
0  (*DeploymentController).getNewReplicaSet
   at ./pkg/controller/deployment/sync.go:299
1  (*DeploymentController).getAllReplicaSetsAndSyncRevision
   at ./pkg/controller/deployment/sync.go:130
2  (*DeploymentController).rolloutRolling
   at ./pkg/controller/deployment/rolling.go:32
3  (*DeploymentController).syncDeployment
   at ./pkg/controller/deployment/deployment_controller.go:686
4  (*fixture).run_
   at ./pkg/controller/deployment/deployment_controller_test.go:227
5  (*fixture).run
   at ./pkg/controller/deployment/deployment_controller_test.go:213
6  TestSyncDeploymentCreatesReplicaSet
   at ./pkg/controller/deployment/deployment_controller_test.go:286
```

Read it from bottom to top, and you have the whole story: the test → `syncDeployment` → a rolling rollout → "is there a ReplicaSet for this version?" → no, make one → our message.

This trick, **a test and a breakpoint**, is the best on this page. Someone has already written a small world in which exactly this code runs.

### And there it is

Now look at `syncDeployment`. We leave out everything between the milestones:

```bash
cd ~/code/kubernetes
sed -n '/) syncDeployment(/,/^}/p' pkg/controller/deployment/deployment_controller.go |
  grep -nE 'func|dLister|IsNotFound|return nil$|DeepCopy|getReplicaSets|DeletionTimestamp|isScalingEvent|rolloutRolling'
```

```text
1:func (dc *DeploymentController) syncDeployment(ctx context.Context, key string) error {
11:	defer func() {
15:	deployment, err := dc.dLister.Deployments(namespace).Get(name)
16:	if errors.IsNotFound(err) {
18:		return nil
25:	d := deployment.DeepCopy()
34:		return nil
39:	rsList, err := dc.getReplicaSetsForDeployment(ctx, d)
44:	if d.DeletionTimestamp != nil {
73:	scalingEvent, err := dc.isScalingEvent(ctx, d, rsList)
91:		return dc.rolloutRolling(ctx, d, rsList)
```

Do you recognise it? **You have written this yourself.**

| Your café controller | The original |
| --- | --- |
| `Reconcile(ctx, req)` | `syncDeployment(ctx, key)` |
| `r.Get`, from the cache | `dLister...Get(name)` |
| `client.IgnoreNotFound(err)` | `errors.IsNotFound(err)`, `return nil` |
| `DeepCopy` before changing | "Deep-copy otherwise we are mutating our cache" |
| `CreateOrUpdate` | `rolloutRolling`, `scaleReplicaSet` |
| `Owns(&appsv1.Deployment{})` | event functions for ReplicaSets, which put the owner into the queue |
| the work queue of controller-runtime | `processNextWorkItem`, 10 lines, a few screens above |

This isn't by chance. Large projects consist of **a few patterns, repeated very often**. If you know one controller, you know forty. That's why the second hunt always goes faster than the first.

### Second hunt: does it ever get better by itself?

Back to Þórdís. The question, sharpened: *A container crashes, and the pauses grow. After how long is the count reset?* The thread is in `kubectl describe pod`: `Back-off restarting failed container`.

```bash
cd ~/code/kubernetes
grep -rn --include='*.go' 'Back-off restarting failed container' pkg | grep -v _test | cut -c1-120
sed -n '/) doBackOff(/,/^}/p' pkg/kubelet/kuberuntime/kuberuntime_manager.go | grep -n 'backOff\.\|ts :='
```

```text
pkg/kubelet/kuberuntime/kuberuntime_manager.go:2922:				"Back-off restarting failed container %s in pod %s", container.N
pkg/kubelet/kuberuntime/kuberuntime_manager.go:2926:		logger.V(3).Info("Back-off restarting failed container", "err", er
17:	ts := cStatus.FinishedAt
20:	if backOff.IsInBackOffSince(key, ts) {
25:		backoff := backOff.Get(key)
31:	backOff.Next(key, ts)
```

So there is an object `backOff` with `IsInBackOffSince` and `Next`. Its type is `flowcontrol.Backoff`, from client-go. We go **down** to `Next`:

```bash
cd ~/code/kubernetes
f=$(go list -m -f '{{.Dir}}' k8s.io/client-go)/util/flowcontrol/backoff.go
sed -n '/) Next(/,/^}/p;/) hasExpired(/,/^}/p' $f
```

```text
func (p *Backoff) Next(id string, eventTime time.Time) {
	p.Lock()
	defer p.Unlock()
	entry, ok := p.perItemBackoff[id]
	if !ok || p.hasExpired(eventTime, entry.lastUpdate, p.maxDuration) {
		entry = p.initEntryUnsafe(id)
		entry.backoff += p.jitter(entry.backoff)
	} else {
		delay := entry.backoff * 2       // exponential
		delay += p.jitter(entry.backoff) // add some jitter to the delay
		entry.backoff = min(delay, p.maxDuration)
	}
	entry.lastUpdate = p.Clock.Now()
}
func (p *Backoff) hasExpired(eventTime time.Time, lastUpdate time.Time, maxDuration time.Duration) bool {
	if p.HasExpiredFunc != nil {
		return p.HasExpiredFunc(eventTime, lastUpdate, maxDuration)
	}
	return eventTime.Sub(lastUpdate) > maxDuration*2 // consider stable if it's ok for twice the maxDuration
}
```

There's the answer! Each pause is twice as long as the one before, at most `maxDuration`. And if the container ran longer than `maxDuration*2`, it begins anew. The highest pause is 5 minutes, so: after 10 minutes. Done?

**Stop. This is the moment when most people make their mistake.** Look at the first line of `hasExpired`: `if p.HasExpiredFunc != nil`. Somebody can replace this rule from outside. Does the kubelet do that?

```bash
cd ~/code/kubernetes
grep -rn --include='*.go' 'HasExpiredFunc' pkg | grep -v _test
sed -n '/boMax, base := newCrashLoopBackOff/,/^	}/p' pkg/kubelet/kubelet.go
grep -n 'BackOff.* = .*time.Second\|MaxCrashLoopBackOff = ' pkg/kubelet/kubelet.go
grep -rn 'MaxContainerBackOff = ' pkg/kubelet/apis/config/v1beta1/defaults.go
```

```text
pkg/kubelet/kubelet.go:1146:	klet.crashLoopBackOff.HasExpiredFunc = func(eventTime time.Time, lastUpdate time.Time, maxDuration time.Duration) bool {
	boMax, base := newCrashLoopBackOff(kubeCfg)

	klet.crashLoopBackOff = flowcontrol.NewBackOff(base, boMax)
	klet.crashLoopBackOff.HasExpiredFunc = func(eventTime time.Time, lastUpdate time.Time, maxDuration time.Duration) bool {
		return eventTime.Sub(lastUpdate) > 600*time.Second
	}
174:	MaxCrashLoopBackOff = v1beta1.MaxContainerBackOff
178:	reducedMaxCrashLoopBackOff = 60 * time.Second
181:	initialCrashLoopBackOff = time.Second * 10
185:	reducedInitialCrashLoopBackOff = 1 * time.Second
188:	MaxImageBackOff = 300 * time.Second
234:	imageBackOffPeriod = time.Second * 10
45:	MaxContainerBackOff = 300 * time.Second
```

It does! The rule of client-go is **not** used here. It's a fixed 600 seconds. By chance, it gives the same ten minutes with the usual settings. But since Kubernetes 1.35, one can set the longest pause per node (`crashLoopBackOff.maxContainerRestartPeriod`). Whoever sets it to 30 seconds and has only read the first place expects a reset after one minute, and waits for ten.

So the rule for all hunts: **when you've found the place, ask who can change it.** Function fields, options, environment variables, feature gates, `init()`.

### The experiment

You now have a guess in one sentence: "10, 20, 40, 80, 160, 300, 300 seconds, and after more than 10 minutes, it begins at 10." Don't believe it, try it. The package can be used directly, with a false clock:

```bash
mkdir -p ~/code/backoff && cd ~/code/backoff
go mod init example.com/backoff 2> /dev/null
go get k8s.io/client-go@v0.38.0 2> /dev/null
cat > main.go <<'END'
package main

import (
	"fmt"
	"time"

	"k8s.io/client-go/util/flowcontrol"
	clocktesting "k8s.io/utils/clock/testing"
)

func main() {
	clock := clocktesting.NewFakeClock(time.Date(2026, 5, 4, 4, 0, 0, 0, time.UTC))
	b := flowcontrol.NewFakeBackOff(10*time.Second, 300*time.Second, clock)
	b.HasExpiredFunc = func(event, last time.Time, _ time.Duration) bool { return event.Sub(last) > 600*time.Second }

	crashAfter := func(running time.Duration) {
		clock.Step(running)
		b.Next("till", clock.Now())
		fmt.Printf("ran %-5v then the pause is %v\n", running, b.Get("till"))
	}
	for range 7 {
		crashAfter(time.Second)
	}
	crashAfter(9 * time.Minute)
	crashAfter(11 * time.Minute)
}
END
go mod tidy 2> /dev/null
go run .
```

```text
ran 1s    then the pause is 10s
ran 1s    then the pause is 20s
ran 1s    then the pause is 40s
ran 1s    then the pause is 1m20s
ran 1s    then the pause is 2m40s
ran 1s    then the pause is 5m0s
ran 1s    then the pause is 5m0s
ran 9m0s  then the pause is 5m0s
ran 11m0s then the pause is 10s
```

You write to Þórdís: "Yes. When it has run for more than ten minutes, the pauses begin again at ten seconds. Before that, never. But let's look at why it crashes." With a link to the line, for the version that she has. That's an answer for which nobody has to trust you.

### Change it, to understand it

The second best way of checking whether you have understood something: break it on purpose, and predict **which** test will fail.

```bash
cd ~/code/kubernetes
f=pkg/controller/deployment/sync.go
cp $f /tmp/sync.go.good
sed -i 's/if !forceUpdate \&\& \*(rs.Spec.Replicas) == newScale {/if !forceUpdate {/' $f
diff /tmp/sync.go.good $f
go test ./pkg/controller/deployment 2>&1 | grep -E '^(--- FAIL|ok|FAIL)'
cp /tmp/sync.go.good $f
```

```text title="Example run"
422c422
< 	if !forceUpdate && *(rs.Spec.Replicas) == newScale {
---
> 	if !forceUpdate {
--- FAIL: TestDeploymentController_rolloutRecreate (0.11s)
--- FAIL: TestScaleDownOldReplicaSets (0.00s)
--- FAIL: TestDeploymentController_rolloutRolling (0.02s)
--- FAIL: TestDeploymentController_reconcileNewReplicaSet (0.00s)
--- FAIL: TestDeploymentController_reconcileOldReplicaSets (0.00s)
--- FAIL: TestDeploymentController_scaleDownOldReplicaSetsForRollingUpdate (0.00s)
--- FAIL: TestScale (0.00s)
FAIL
FAIL	k8s.io/kubernetes/pkg/controller/deployment	0.187s
FAIL
```

If nothing fails, either there's a gap in the tests, or your idea of the code is wrong. Both are worth knowing.

### Where people get lost

**Generated code.** The first line says so: `// Code generated by ... DO NOT EDIT.` Don't read it, read the generator's input. In Kubernetes: `zz_generated.*`, `*.pb.go`, almost everything in `client-go/kubernetes`.

**And in the generated code, `unsafe`**, as [promised](/programming/go/39-cgo-and-unsafe/). Each kind of object exists in several versions: `v1` for the outside, one for the inside. If both have the same fields in the same order, copying would be a waste. So:

```bash
cd ~/code/kubernetes
grep -n -m 2 'unsafe.Pointer' pkg/apis/apps/v1/zz_generated.conversion.go
```

```text
384:	out.Items = *(*[]apps.ControllerRevision)(unsafe.Pointer(&in.Items))
395:	out.Items = *(*[]appsv1.ControllerRevision)(unsafe.Pointer(&in.Items))
```

A list with thousands of pods changes its type without a byte being copied. You know this pattern from the rules of `unsafe`: two types with the same layout. It's dangerous when a person writes it, since one day somebody adds a field. Here a generator writes it, and it compares the fields each time.

**Interfaces.** `Send(...)` is called, but on whom? In the editor: "Go to implementations". There are often three, two of them for tests. Or a breakpoint and `print` in Delve: it shows the real type.

**Registration.** A function is called by nobody and runs all the same. It's put into a map in an `init()`, or it's a field in a table: `constructor: newDeploymentController`. So search for the **name without brackets**, as a value.

**Feature gates.** `if utilfeature.DefaultFeatureGate.Enabled(features.X)`. Half of the code is switched off at your place, or only now switched on. The table with the versions:

```bash
cd ~/code/kubernetes
grep -m 1 -A 3 'KubeletCrashLoopBackOffMax: {' pkg/features/kube_features.go
```

```text
	KubeletCrashLoopBackOffMax: {
		{Version: version.MustParse("1.32"), Default: false, PreRelease: featuregate.Alpha},
		{Version: version.MustParse("1.35"), Default: true, PreRelease: featuregate.Beta},
	},
```

Read: invented in 1.32 and off, on by default since 1.35. Such a table answers many questions of the kind "but in the documentation it says".

### Ask the history

Strange code usually has a reason, and it stands in the history (for this, you need a clone without `--depth 1`, or the web page of GitHub):

| Question | Command |
| --- | --- |
| Who wrote this line, and in which change? | `git blame -L 299,299 FILE` |
| When did this text come in or go out? | `git log -S 'HasExpiredFunc' --oneline` |
| How has this function changed? | `git log -L :syncDeployment:FILE` |
| What was the discussion? | the number of the pull request from the commit message, on GitHub |
| Why was it built at all? | in Kubernetes: the KEP, a design paper for each larger feature |

The discussion in the pull request is often worth more than the code: there stands what was **not** done, and why.

(More about these commands in the [Git course](/programming/git/).)

## Worked example: twenty minutes, written down

This is what a hunt looks like on paper. Get used to such notes. They keep you from losing yourself, and tomorrow you'll still have them:

```text
Question: when are the pauses after crashes reset?          (Kubernetes 1.38.0)
Thread:   "Back-off restarting failed container"
04:20  kuberuntime_manager.go, doBackOff -> flowcontrol.Backoff
04:23  backoff.go, hasExpired: more than 2 x max. BUT HasExpiredFunc!
04:26  kubelet.go, HasExpiredFunc = more than 600 s, fixed
04:28  not looked at: jitter (is 0 here?), image pulls (own object)
04:35  experiment confirms: 10 20 40 80 160 300 300, after 11 min: 10
Answer:   after a run of more than 10 minutes. Doesn't depend on the setting.
```

The most useful line is "not looked at". It says how far your answer reaches.

## Demo lab: a hunt of your own

Time: 30 minutes. Three questions about Kubernetes 1.38, from easy to hard. Write notes as above. The answers are below, but look only when you have a place **and** have asked who can change it.

1. How often does the kubelet at most try a failed image download again? What is the longest pause? (Thread: `ImagePullBackOff`)
2. A deployment fails for good after how many attempts of the controller in a row? What happens then? (Thread: a constant that you have already seen in the queue)
3. What does Kubernetes do if two pods match a **ReplicaSet's** selector but belong to nobody?

<details>
<summary>Answers</summary>

1. There is no limit on the number. The longest pause is `MaxImageBackOff`, 300 seconds, in `pkg/kubelet/kubelet.go`.

   ```bash
   cd ~/code/kubernetes
   grep -n 'MaxImageBackOff\|imageBackOff' pkg/kubelet/kubelet.go | head -5
   ```

   ```text
   187:	// MaxImageBackOff is the max backoff period for image pulls, exported for the e2e test
   188:	MaxImageBackOff = 300 * time.Second
   234:	imageBackOffPeriod = time.Second * 10
   741:	imageBackOff := flowcontrol.NewBackOff(imageBackOffPeriod, MaxImageBackOff)
   881:		imageBackOff,
   ```

2. `maxRetries = 15` in `deployment_controller.go`. Then it's dropped from the queue ("Dropping deployment out of the queue"). But not forever: the next event for it, or for one of its ReplicaSets, puts it in again.
3. Pods belong to ReplicaSets, so look there: `ClaimPods` in `controller_ref_manager.go`. They are **adopted**: the ReplicaSet writes itself in as the owner. If it then has too many, it deletes some. That's how foreign pods with the wrong label disappear. (For a deployment, this rarely happens: its ReplicaSets have one more label in their selector, `pod-template-hash`. Pods that only have `app=web` are left alone. You find it in `sync.go`, line 203.)

   ```bash
   cd ~/code/kubernetes
   grep -n -B 9 '^func (m \*PodControllerRefManager) ClaimPods' pkg/controller/controller_ref_manager.go
   ```

   ```text
   174-// Optional: If one or more filters are specified, a Pod will only be claimed if
   175-// all filters return true.
   176-//
   177-// A non-nil error is returned if some form of reconciliation was attempted and
   178-// failed. Usually, controllers should try again later in case reconciliation
   179-// is still needed.
   180-//
   181-// If the error is nil, either the reconciliation succeeded, or no
   182-// reconciliation was necessary. The list of Pods that you now own is returned.
   183:func (m *PodControllerRefManager) ClaimPods(ctx context.Context, pods []*v1.Pod, filters ...func(*v1.Pod) bool) ([]*v1.Pod, error) {
   ```

</details>

## From reading to contributing

You've found something: a wrong comment, a missing test, a real fault. How does it get in?

1. Read `CONTRIBUTING.md`. In many projects, you must sign an agreement once.
2. **Ask first**, with an issue, for everything larger than a typo. Nothing is sadder than a finished change that nobody wants.
3. Small. One change, one reason. With a test that fails before and passes after.
4. Look at the last merged changes in the same directory, and do it like them: names, tests, commit text.
5. Patience, and friendliness. On the other side sits somebody who does this after work.

Labels like `good first issue` are meant seriously. And documentation is a contribution too.

## Exercises

**Recall**

1. Why do you not search for the whole error message?
2. What does the debugger show that `grep` can't?
3. How do you recognise generated code?

**Apply**

4. Find in the standard library the place where `net/http` says `http: Server closed`. In which cases is it returned?
5. How long does `http.DefaultTransport` keep an idle connection? Find it in the source, not in the documentation.
6. Set a breakpoint in a test of the standard library (`strings`, `Builder.WriteString`) and look at the stack.

**Troubleshoot**

7. You find a message three times in the source. How do you find out which one it is in your case?
8. A function `newCronJobController` seems to be called by nobody. How do you go on?
9. In the source it says "300 seconds", but your cluster waits for 60. Name three possible reasons.

**Design**

10. How must **you** write messages so that others find the place in your code quickly?
11. You take over a program with 80,000 lines whose author has left. What do your first two days look like?
12. When is reading the source the wrong way?

<details>
<summary>Solutions</summary>

1. Because names and numbers were inserted. You find the format text only through the parts that never change.
2. The real way: which interface, which function variable, which values, in this run.
3. `Code generated ... DO NOT EDIT.` in the first lines, often also by the file name.
4. `grep -rn 'Server closed' $(go env GOROOT)/src/net/http/server.go`: `ErrServerClosed`. Then its uses: `Serve`, `ListenAndServe` and others, after `Shutdown` or `Close`.
5. `grep -n 'IdleConnTimeout:' $(go env GOROOT)/src/net/http/transport.go`: 90 seconds.
6. `dlv test strings`, `break strings.(*Builder).WriteString`, `continue`, `bt`.
7. By what stands around it: other fields in the same log line, the file and line (`klog` prints them at the beginning), the program that wrote it, the log level. Or a breakpoint on all three.
8. Search for the name without brackets. It's handed over as a value, in a table or to a registration.
9. A different version. A setting or an option overrides it. A feature gate. (Or somebody has patched it, or another place with the same number is meant.)
10. A fixed, unique text with the variable parts at the end or as fields (`slog`). Not the same text in two places. No text put together from pieces.
11. For example: build and run the tests. Find `main` and draw the wiring. Follow one real request with the debugger from start to end. Read the last 30 commits and the files that are changed most often. Write notes and show them to someone. Not: read file after file.
12. When the documentation answers it in two minutes. When you need a promise: what stands in the source but not in the documentation can change tomorrow. And when a look at the running system (log, metrics, trace) is quicker.

</details>

## Break-fix scenario

Time limit: 40 minutes. Run `bash ~/learn/labs/programming/go/50-reading-large-projects/break.sh`. It makes `~/code/broken50`: the program `courier`, which somebody has left behind. Read only `README.md`, then run it. **Don't read file after file.** Take a line of the output as the thread each time.

**What Tom reports:** "The harbour never got order 10012, but the program says it was sent. The airport is always given up, although it can be reached from 08:20. And the pauses are never what the README says."

<details>
<summary>Solution</summary>

1. Thread `already sent, skipped` → `app.go` → `done.Has` → `internal/seen`. `split` uses only the first four characters: `number[2:4]`. So `10012` is the same as `1001`. It must be `number[2:]`.
2. Thread `next try in` → `app.go`, `p.After(try)` → `pause.go`. There is a field `Next` that replaces the calculation. Who sets it? `grep -rn 'Next = '`: `app.go` takes it from the settings of the branch, and `airport.go` registers one in an `init()`: always 45 seconds, "only for the test on Friday". Six tries of 45 seconds don't reach until 08:20. Delete the lines.
3. Now the pause is always 10 minutes: in `pause.go`, it says `max(d, p.Max)` where `min` belongs. The first fault had hidden the second one.

`go test ./...` shows whether the morning is now right. Did you notice that point 2 is the same trap as with the kubelet?

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you need first, before you open unknown code?
- An overview of all packages
+ A question that can be answered
- The whole history
! And a thread: a text that you can see.

? The message is `Scaled up replica set web-5c8f7 from 0 to 3`. What do you search for?
- The whole line
- `web-5c8f7`
+ `Scaled up replica set`
! The words that never change.

? Which version do you read?
- Always `main`
+ The one that is running at your place
- The oldest one, it's simpler
! Everything else is about a different program.

? In which directory of a Go project do you usually find the `main` functions? Type its name.
= cmd
= cmd/
! One directory per program, and `main` is tiny.

? Which tool knows types and shows callers and implementations? Type its name.
= gopls
! Your editor uses it in the background.

? What's the simplest way of getting a debugger to a place in Kubernetes?
- Set up a cluster and attach to it
+ Run a test that comes past there
- Add print statements everywhere
! `dlv test PACKAGE -- -test.run NAME`.

? You've found the place that explains everything. What do you ask next?
- Nothing, done
+ Who can change or replace this from outside?
- Who wrote it?
! Function fields, options, feature gates, `init()`.

? The first lines say `DO NOT EDIT`. What does it mean?
- The code is especially important
+ It was generated: read and change the input of the generator
- You need permission
! At the next run, your change would be gone.

? Which `git log` option finds the commits that added or removed a text? Type it.
= -S
= git log -S
! `git log -S 'HasExpiredFunc'`.

? A function seems to be called by nobody. What is most likely?
- It's dead code
+ It's handed over as a value or registered
- The compiler has made a mistake
! Search for the name without brackets.
```

## Common mistakes

- **Reading from the beginning.** Nobody understands a city by walking along each street.
- **Stopping at the first hit.** See `HasExpiredFunc`.
- **Reading the wrong version**, or a fork.
- **Following each call.** Two levels down are usually enough. Trust the names, and look only if the name lies.
- **Not writing anything down**, and beginning again the next day.
- **Calling something nonsense** before having read the history.

## In production

- **Link to a line with the version in the link**, not to `main`. On GitHub, the key `y` turns the address into a permanent one.
- **Keep the source of your most important dependencies at hand**, in the version that you run. In the night, the network may be the thing that's broken.
- **Answers from an AI** about large projects sound certain and often mean another version. Take them as a thread, not as the answer: let them name you the file, and look for yourself.
- **Whoever has understood something writes it down**: a page in the wiki, a comment, a better error message. The next one at a quarter past four may be you.

## The same idea in other languages

- **Python:** the source is always there: `inspect.getsource(f)`, `python -m pdb`, and `site-packages` can be changed on the spot, for trying out. Finding callers is harder, since types are often missing.
- **Rust:** `rust-analyzer` instead of gopls, `cargo expand` shows what macros have generated, and on docs.rs, each item has a link to its source.
- **Everywhere:** thread, place, callers, experiment. Only the names of the tools change.

## Oral questions

1. *How do you find the cause of an unknown error message in unknown code?* Strong answer: fixed words, version, place, callers, who can change it, experiment. ([First hunt](#first-hunt-who-scales-the-pods))
2. *What are the ways of finding callers, and where are their limits?* Strong answer: grep, gopls, debugger with a test, each with one weakness. ([Upwards](#upwards-who-calls-this))
3. *What did the second hunt teach?* Strong answer: function field, override in the kubelet, same result by chance, different with other settings. ([Second hunt](#second-hunt-does-it-ever-get-better-by-itself))
4. *Which things make a large Go project hard to read?* Strong answer: generated code, interfaces, registration, feature gates, and the way around each. ([Where people get lost](#where-people-get-lost))
5. *How do you bring in a change to a foreign project?* Strong answer: rules, ask first, small, test, style, patience. ([From reading to contributing](#from-reading-to-contributing))

## Cheat sheet

| Task | How |
| --- | --- |
| Get exactly this version | `git clone --depth 1 --branch TAG URL` |
| From text to place | `grep -rn --include='*.go' 'fixed words' .` |
| A package from outside | `go doc PACKAGE`, `go doc -src PACKAGE.Name` |
| Where is a dependency? | `go list -m -f '{{.Dir}}' MODULE` |
| Callers | `gopls call_hierarchy FILE:LINE:COLUMN`, `gopls references ...` |
| Who fulfils the interface? | `gopls implementation FILE:LINE:COLUMN` |
| The real stack | `dlv test PACKAGE -- -test.run NAME`, `break`, `continue`, `bt` |
| Why is it like that? | `git blame -L`, `git log -S TEXT`, `git log -L :FUNC:FILE` |
| Who depends on whom? | `go list -deps PACKAGE`, `go mod why -m MODULE` |
| Have I understood it? | break it on purpose, predict the failing test |

## Primary sources

- [The source of Kubernetes](https://github.com/kubernetes/kubernetes) and the [guide for contributors](https://www.kubernetes.dev/docs/guide/)
- [gopls](https://go.dev/gopls/)
- [Delve](https://github.com/go-delve/delve/tree/master/Documentation)
- [How to contribute to Go](https://go.dev/doc/contribute)

```next
Half past six. In Reykjavík it gets light, and the till has been running for eleven minutes. (It was the memory limit. Somebody had copied 32 MB from the smallest café, and the price list of Reykjavík alone has 40. Þórdís has read the word `OOMKilled` aloud, and you have both laughed.) Tom has read along the whole time. "So that's all just... programs," he says. "Written by people." Mira puts a cup in front of each of you. On the wall hangs a sheet of paper from the first day, with a single line on it: `fmt.Println("Welcome to the Blue Cup")`.
There's one thing left. Somebody at the next table has heard you and asks whether you're looking for a job. Can you also **say** what you can do?
/programming/go/95-interview-questions/ | Interview questions
```
