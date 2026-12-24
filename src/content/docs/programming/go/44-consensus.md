---
title: Consensus
description: Three or five machines, one truth. Build Raft in 250 lines, with elections, a replicated log and majorities, test it in 300 broken worlds, and shoot the leader.
sidebar:
  label: Consensus
  order: 44
---

*Tested with Go 1.27.5 on Linux (x86-64), 4 cores. Time: about 4 hours. The hardest lesson of the course, and the most beautiful.*

```story
There are now three machines, each with a copy of the stock. Sunday, 9:15: "cake: 11". On all three. Wonderful.
At 9:20, a digger cuts the cable to the harbour. The machine there sees nobody any more. "The others are dead," it thinks, "so I'm responsible now." In the station, the two others think the same thing about the harbour. Both sides sell cake number 11.
At noon, the cable is mended. One side says 7, the other 9. Both are sure. Both have receipts.
In the trade, it's called **split brain**, and it has cost real companies real days. How do three machines that can't see each other agree on who may decide?
```

```guess
? Three machines. The cable breaks, on one side there is one machine, on the other two. Who may go on deciding?
- The one with the newest data
- Both, and later one compares
+ Only the side with two
! A **majority** can exist only once. Two of three are a majority, one of three isn't. The lonely machine doesn't need to know what's going on. It counts: "I only reach myself. So I keep still." The whole lesson grows out of this one idea.
```

## The basics first

**Consensus** means: several machines agree on a value, and once decided, it stays decided, even if some of them fail.

Why isn't a copy enough? Because a machine **can't distinguish** whether the other one is dead, slow, or only unreachable. Silence looks the same in all three cases.

The trick is called **majority** (or *quorum*):

- Every decision needs more than half of **all** machines, the dead ones included in the count.
- Two majorities always have at least one machine **in common**. So whoever makes a new decision meets somebody who knows the last one.

```boxes
title Five machines. Every majority of three overlaps with every other
row decision A was confirmed by
seg 1 | knows A | blue | 2
seg 2 | knows A | blue | 2
seg 3 | knows A | blue | 2
seg 4 | | gray | 2
seg 5 | | gray | 2
row decision B is confirmed by
seg 1 | | gray | 2
seg 2 | | gray | 2
seg 3 | knows A and B | purple | 2
seg 4 | | green | 2
seg 5 | | green | 2
```

| Machines | Majority | May fail |
| --- | --- | --- |
| 1 | 1 | 0 |
| 2 | 2 | 0 (worse than one!) |
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |

That's why it's always 3 or 5. The fourth costs money and brings nothing.

**Raft** is a method that makes a usable system out of this. It was invented in 2014 with one goal: to be **understandable**. Its three parts:

1. **Election**: one machine becomes the **leader**. Only it accepts commands.
2. **Copying the list**: the leader sends each command to all. As soon as a majority has it, it's **final** (*committed*).
3. **Safety**: only those can become leader who have all final commands.

Each machine carries out the same list in the same order, and so they all have the same stock. That is called a **replicated state machine**.

:::tip[First visit?]
Read the basics, the picture of the election, and step 4 (shoot the leader). Read the code only on the second visit. Nobody understands Raft at the first attempt, and it was made to be easy.
:::

## Why this matters

Every Kubernetes cluster has this at its heart: **etcd** is a Raft cluster. If it loses its majority, you can't change anything any more. Consul, CockroachDB, NATS, Kafka (KRaft), Docker Swarm: all of them Raft. When the question is "why do we need three control nodes and not two?", or "we have lost two of three etcd nodes, what now?", then this lesson is the answer.

## Objectives

After this lesson you can:

- explain why it needs majorities and why an odd number
- describe an election and the way of a command until it's final
- build the core of a distributed system without network and clock, so that it can be tested
- use chaos tests that check promises, not single cases
- judge what happens if one, two or three machines fail

## Prerequisites

- [A storage engine](/programming/go/41-storage-engine/): first the disk, then confirm
- [Channels](/programming/go/21-channels/) and [Patterns](/programming/go/24-patterns/): one owner instead of a lock
- [Testing](/programming/go/16-testing/) with random values from a seed

## Mental model

```mermaid
stateDiagram-v2
  [*] --> Follower
  Follower --> Candidate: nothing heard from a leader, patience over
  Candidate --> Leader: votes from a majority
  Candidate --> Candidate: nobody won, next term
  Candidate --> Follower: somebody else has won
  Leader --> Follower: sees a newer term
```

A **term** is a term of office with a number: 1, 2, 3 and so on. Each election begins a new one. In each term, there is **at most one** leader. The number is the clock of the system: whoever receives a message with a higher number knows "my time is over", and whoever gets one with a lower number knows "that's somebody from the past".

```scene
title An election
a server 0,0.75 "node 1" "patience over"
b server 60,0 "node 2"
c server 60,1.5 "node 3"
step Nobody has heard from a leader. The patience of node 1 runs out first, because everybody has a random one. | | hi a
step Node 1 begins term 2, votes for itself, and asks the others. | a>b "vote? term 2" blue; a>c "vote? term 2" blue | hi a
step Each one gives one vote per term, to the first who asks and whose list is at least as new. | b>a "yes" green; c>a "yes" green | hi b,c
step Majority. Node 1 is the leader and says so at once, and then again and again: the heartbeat. | a>b "I'm the leader" purple; a>c "I'm the leader" purple | hi a
```

Why **random** patience? If all lost it at the same time, everybody would vote for themselves, and nobody would win. By chance, one is nearly always earlier.

## Step 1: the core, without network and clock

The most important decision comes before the first line: **the core only calculates.** Messages and ticks go in, messages come out. No goroutine, no `time.Now`, no network, no disk. Then a test can play 300 years of bad luck in two seconds.

```bash
mkdir -p ~/code/raft/cmd/node && cd ~/code/raft
go mod init example.com/raft
```

```go title="raft/raft.go"
// Package raft lets several machines agree on one list of commands.
//
// A Node is only a calculation: messages and ticks go in, messages come out.
// It knows no network, no clock and no goroutines, so it can be tested.
package raft

import (
	"math/rand/v2"
	"slices"
)

type Role int

const (
	Follower Role = iota
	Candidate
	Leader
)

func (r Role) String() string { return [...]string{"follower", "candidate", "leader"}[r] }

type Entry struct {
	Term int
	Cmd  string
}

type Kind int

const (
	AskVote Kind = iota
	Vote
	Append // also the heartbeat, if Entries is empty
	Appended
)

type Message struct {
	Kind           Kind
	From, To, Term int
	Index, LogTerm int     // AskVote: my last entry. Append: the entry before Entries
	Entries        []Entry // Append
	Commit         int     // Append
	OK             bool    // Vote, Appended
	Match          int     // Appended: up to here, my list is like yours. With OK false: try again from here
}

// State is what must be on the disk before a message goes out.
type State struct {
	Term  int     // the newest term I know
	Voted int     // whom I have voted for in this term, 0: nobody
	Log   []Entry // Log[0] is a placeholder, the first command has index 1
}

const (
	heartbeat   = 2  // ticks between two signs of life of the leader
	minPatience = 10 // so many ticks a follower waits, up to twice as many
)

type Node struct {
	State
	ID     int
	Role   Role
	Leader int // 0: unknown
	Commit int // up to here, everything is final

	peers       []int // all IDs, my own as well
	votes       map[int]bool
	next, match map[int]int // only as a leader: what does each one have?
	quiet       int         // ticks since the last sign of life
	patience    int
	rnd         *rand.Rand
	out         []Message
}

func New(id int, peers []int, s State, rnd *rand.Rand) *Node {
	if len(s.Log) == 0 {
		s.Log = []Entry{{}}
	}
	n := &Node{State: s, ID: id, peers: peers, rnd: rnd}
	n.calm()
	return n
}

// calm resets the patience. It's random, so that not all lose it together.
func (n *Node) calm() {
	n.quiet = 0
	n.patience = minPatience + n.rnd.IntN(minPatience)
}

func (n *Node) last() int { return len(n.Log) - 1 }

func (n *Node) majority() int { return len(n.peers)/2 + 1 }

func (n *Node) send(m Message) {
	m.From, m.Term = n.ID, n.Term
	n.out = append(n.out, m)
}

// Out returns the messages that must be sent, after State has been stored.
func (n *Node) Out() []Message {
	out := n.out
	n.out = nil
	return out
}

func (n *Node) follow(term, leader int) {
	if term > n.Term {
		n.Term, n.Voted = term, 0
	}
	n.Role, n.Leader = Follower, leader
}

// Tick is called at regular intervals.
func (n *Node) Tick() {
	n.quiet++
	switch {
	case n.Role == Leader && n.quiet >= heartbeat:
		n.quiet = 0
		n.sendAll()
	case n.Role != Leader && n.quiet >= n.patience:
		n.campaign()
	}
}

func (n *Node) campaign() {
	n.calm()
	n.Role, n.Leader = Candidate, 0
	n.Term++
	n.Voted = n.ID
	n.votes = map[int]bool{n.ID: true}
	for _, p := range n.peers {
		if p != n.ID {
			n.send(Message{Kind: AskVote, To: p, Index: n.last(), LogTerm: n.Log[n.last()].Term})
		}
	}
	n.count() // alone in the cluster: elected already
}

func (n *Node) count() {
	if len(n.votes) < n.majority() {
		return
	}
	n.Role, n.Leader, n.quiet = Leader, n.ID, 0
	n.next, n.match = map[int]int{}, map[int]int{}
	for _, p := range n.peers {
		n.next[p] = n.last() + 1
	}
	n.Log = append(n.Log, Entry{Term: n.Term}) // an empty command of my own term
	n.sendAll()
	n.advance()
}

// Propose adds a command. Only the leader can do this.
func (n *Node) Propose(cmd string) (index int, ok bool) {
	if n.Role != Leader {
		return 0, false
	}
	n.Log = append(n.Log, Entry{n.Term, cmd})
	n.sendAll()
	n.advance()
	return n.last(), true
}

func (n *Node) sendAll() {
	for _, p := range n.peers {
		if p != n.ID {
			n.sendTo(p)
		}
	}
}

func (n *Node) sendTo(p int) {
	prev := n.next[p] - 1
	n.send(Message{Kind: Append, To: p, Index: prev, LogTerm: n.Log[prev].Term,
		Entries: slices.Clone(n.Log[prev+1:]), Commit: n.Commit})
}

// Step processes a message from another node.
func (n *Node) Step(m Message) {
	if m.Term > n.Term {
		n.follow(m.Term, 0) // there is a newer time, my office is over
	}
	switch m.Kind {
	case AskVote:
		mine := n.Log[n.last()].Term
		upToDate := m.LogTerm > mine || m.LogTerm == mine && m.Index >= n.last()
		ok := m.Term == n.Term && upToDate && (n.Voted == 0 || n.Voted == m.From)
		if ok {
			n.Voted = m.From
			n.calm()
		}
		n.send(Message{Kind: Vote, To: m.From, OK: ok})
	case Vote:
		if m.Term == n.Term && n.Role == Candidate && m.OK {
			n.votes[m.From] = true
			n.count()
		}
	case Append:
		n.append(m)
	case Appended:
		if m.Term != n.Term || n.Role != Leader {
			return
		}
		if m.OK {
			n.match[m.From] = max(n.match[m.From], m.Match)
			n.next[m.From] = n.match[m.From] + 1
			n.advance()
			return
		}
		// Its list differs. Go back and try again further in front.
		n.next[m.From] = max(n.match[m.From]+1, min(n.next[m.From]-1, m.Match+1))
		n.sendTo(m.From)
	}
}

func (n *Node) append(m Message) {
	if m.Term < n.Term { // a leader from the past
		n.send(Message{Kind: Appended, To: m.From})
		return
	}
	n.follow(m.Term, m.From)
	n.calm()
	if m.Index > n.last() || n.Log[m.Index].Term != m.LogTerm {
		n.send(Message{Kind: Appended, To: m.From, Match: min(m.Index-1, n.last())})
		return
	}
	for i, e := range m.Entries {
		at := m.Index + 1 + i
		if at <= n.last() && n.Log[at].Term == e.Term {
			continue // I have this one already
		}
		n.Log = append(n.Log[:at], e) // whatever stood here was never final
	}
	match := m.Index + len(m.Entries)
	n.Commit = max(n.Commit, min(m.Commit, match))
	n.send(Message{Kind: Appended, To: m.From, OK: true, Match: match})
}

// advance makes everything final that a majority has.
func (n *Node) advance() {
	for i := n.last(); i > n.Commit && n.Log[i].Term == n.Term; i-- {
		have := 1 // myself
		for _, p := range n.peers {
			if p != n.ID && n.match[p] >= i {
				have++
			}
		}
		if have >= n.majority() {
			n.Commit = i
			return
		}
	}
}
```

It's 250 lines, and each one is necessary. Read it in this order.

**The election** (`Tick`, `campaign`, `AskVote`, `count`). The condition for a "yes" has three parts, and each prevents a catastrophe:

| Condition | Without it |
| --- | --- |
| `m.Term == n.Term` | votes from the past count |
| `Voted == 0` or the same one again | two leaders in one term |
| `upToDate` | somebody becomes leader who doesn't know a final command, and wipes it out |

"At least as new" means: the last entry has a higher term, or the same term and the list is at least as long. A final command lies with a majority. The candidate needs a majority. The two overlap in at least one machine, and this one says "no" to a candidate who doesn't know the command. **This is the point where everything fits together.**

**Copying** (`Propose`, `sendTo`, `append`). The leader always sends along what stood **before** the new entries: index and term. If this doesn't match at the follower, it says "no", and the leader goes back one step (or, if the list of the other is shorter, at once to its end) and tries again, until both agree. From there, it overwrites the rest. May one simply overwrite? Yes: what differs was never final.

```scene
title One command on its way
g phone 0,1 "guest" "cake=11"
a server 45,1 "node 1" "leader"
b server 100,0 "node 2" ""
c server 100,2 "node 3" ""
step The guest sends the command. The leader puts it into its own list. | g>a "cake=11" blue | hi a
step It sends the new entry to the others, with the place before it. | a>b "Append" blue; a>c "Append" blue
step Both store it and say up to where their list is right. | b>a "OK, Match 1" green; c>a "OK, Match 1" green | hi b,c
step A majority has it: final. The leader executes it and answers. | a>g "done" green | hi a
step With the next Append, the others hear it too: Commit is 1. They execute it as well. | a>b "Commit 1" gray; a>c "Commit 1" gray | hi b,c
```

A follower executes nothing that it doesn't have. So it takes the smaller one of both numbers: `min(m.Commit, ...)`.

```boxes
title Node 3 was cut off as a leader. What it has alone is overwritten
row node 1, leader in term 3
seg 1 | cake=11 | green | 3
seg 1 | tea=3 | green | 3
seg 3 | latte=7 | blue | 3
row node 3, before
seg 1 | cake=11 | green | 3
seg 1 | tea=3 | green | 3
seg 2 | cake=9, never final | red | 3
row node 3, after
seg 1 | cake=11 | green | 3
seg 1 | tea=3 | green | 3
seg 3 | latte=7 | blue | 3
```

**Final** (`advance`). Final is what a majority has **stored**. With one restriction, which even experienced people overlook: a leader only counts entries of **its own** term (`n.Log[i].Term == n.Term`). Older ones become final along with them. Therefore a new leader immediately appends an empty command of its own term. Why? Because an old entry can lie with a majority and still be wiped out:

```boxes
title An old entry with a majority, and still not safe
row node 1, leader in term 4
seg 1 | cake=11 | green | 3
seg 2 | tea=3 | orange | 3
row node 2
seg 1 | cake=11 | green | 3
seg 2 | tea=3 | orange | 3
row node 3, was leader in term 3
seg 1 | cake=11 | green | 3
seg 3 | latte=7 | blue | 3
```

`tea=3` comes from term 2. Node 1 leads in term 4 and has copied it to node 2 now: two of three. Is it final? If node 1 crashes at this moment, node 3 can win the election, because its last entry has the higher term 3. Then it overwrites `tea=3` everywhere. But if node 1 first gets an entry of **term 4** to a majority, node 3 can't win any more, and everything below is safe as well. (In the Raft paper, this is the famous figure 8.)

**`State` must be on the disk before a message goes out.** Term, vote, list. Imagine that a machine votes, crashes, forgets that and votes again. Two leaders.

## Step 2: 300 broken worlds

A single case proves nothing here. We don't test cases but **promises**:

1. In each term, there is at most one leader.
2. What was final once is never changed, on no machine.

The test builds a world of five machines and rolls the dice: messages get lost, come late, come in the wrong order. Machines crash and return with what was on their disk. Cables break. After **every** step, both promises are checked:

```go title="raft/raft_test.go"
package raft

import (
	"fmt"
	"math/rand/v2"
	"slices"
	"testing"
)

// A world is five nodes and a bad network, driven by dice.
type world struct {
	rnd     *rand.Rand
	peers   []int
	nodes   map[int]*Node // nil: crashed
	disk    map[int]State
	wire    []Message
	cut     map[int]bool // on the other side of a broken cable
	final   []Entry      // what was final once must stay so
	checked map[int]int  // up to here, we have compared each node
	leaders map[int]int  // term: leader
	bad     string
}

func newWorld(seed uint64, size int) *world {
	// The same seed gives the same dice, so each broken world can be played again.
	w := &world{rnd: rand.New(rand.NewPCG(seed, 0)), nodes: map[int]*Node{}, disk: map[int]State{},
		cut: map[int]bool{}, checked: map[int]int{}, leaders: map[int]int{}, final: []Entry{{}}}
	for id := 1; id <= size; id++ {
		w.peers = append(w.peers, id)
	}
	for _, id := range w.peers {
		w.start(id)
	}
	return w
}

func (w *world) start(id int) {
	s := w.disk[id]
	s.Log = slices.Clone(s.Log)
	w.nodes[id] = New(id, w.peers, s, w.rnd)
	w.checked[id] = 0
}

// after stores the state, sends the messages, and checks the two promises.
func (w *world) after(n *Node) {
	w.disk[n.ID] = State{n.Term, n.Voted, slices.Clone(n.Log)}
	w.wire = append(w.wire, n.Out()...)

	if n.Role == Leader {
		if other, ok := w.leaders[n.Term]; ok && other != n.ID {
			w.bad = fmt.Sprintf("two leaders in term %d: %d and %d", n.Term, other, n.ID)
		}
		w.leaders[n.Term] = n.ID
	}
	for i := w.checked[n.ID] + 1; i <= n.Commit; i++ {
		if i == len(w.final) {
			w.final = append(w.final, n.Log[i])
		}
		if w.final[i] != n.Log[i] {
			w.bad = fmt.Sprintf("command %d was %q and is now %q on node %d", i, w.final[i].Cmd, n.Log[i].Cmd, n.ID)
		}
		w.checked[n.ID] = i
	}
}

// round is one moment: everybody ticks, and some messages arrive.
func (w *world) round(lossPercent int) {
	for _, id := range w.peers {
		if n := w.nodes[id]; n != nil {
			n.Tick()
			w.after(n)
		}
	}
	batch := w.wire
	w.wire = nil
	// Shuffle mixes the order. We only tell it how to swap two of them.
	w.rnd.Shuffle(len(batch), func(i, j int) { batch[i], batch[j] = batch[j], batch[i] })
	for _, m := range batch {
		n := w.nodes[m.To]
		switch {
		case n == nil, w.cut[m.From] != w.cut[m.To], w.rnd.IntN(100) < lossPercent:
			continue // lost
		case w.rnd.IntN(100) < 20:
			w.wire = append(w.wire, m) // late
			continue
		}
		n.Step(m)
		w.after(n)
	}
}

func (w *world) chaos() {
	id := w.peers[w.rnd.IntN(len(w.peers))]
	switch w.rnd.IntN(40) {
	case 0:
		w.nodes[id] = nil // the plug
	case 1, 2:
		if w.nodes[id] == nil {
			w.start(id)
		}
	case 3:
		w.cut[id] = true
	case 4:
		clear(w.cut)
	}
}

func (w *world) propose(cmd string) bool {
	for _, id := range w.peers {
		if n := w.nodes[id]; n != nil && n.Role == Leader {
			n.Propose(cmd)
			w.after(n)
			return true
		}
	}
	return false
}

func TestChaos(t *testing.T) {
	const worlds = 300
	commands, terms := 0, 0
	for seed := range uint64(worlds) {
		w := newWorld(seed, 5)
		for i := range 1000 {
			w.chaos()
			if i%5 == 0 {
				w.propose(fmt.Sprint("order ", i))
			}
			w.round(10)
			if w.bad != "" {
				t.Fatalf("world %d, moment %d: %s", seed, i, w.bad)
			}
		}
		// Repair everything. Now they must agree within a short time.
		clear(w.cut)
		for _, id := range w.peers {
			if w.nodes[id] == nil {
				w.start(id)
			}
		}
		for range 100 {
			w.round(0)
		}
		if !w.propose("last") {
			t.Fatalf("world %d: no leader", seed)
		}
		for range 20 {
			w.round(0)
		}
		for _, id := range w.peers {
			n := w.nodes[id]
			if n.Commit != len(w.final)-1 || n.Log[n.Commit].Cmd != "last" {
				t.Fatalf("world %d: node %d has only %d of %d", seed, id, n.Commit, len(w.final)-1)
			}
		}
		if w.bad != "" {
			t.Fatalf("world %d: %s", seed, w.bad)
		}
		commands += len(w.final) - 1
		terms += len(w.leaders)
	}
	t.Logf("%d worlds, %d final commands, %d elected leaders, no contradiction", worlds, commands, terms)
}

func TestMinorityCannotDecide(t *testing.T) {
	w := newWorld(1, 5)
	for range 50 {
		w.round(0)
	}
	w.propose("before")
	for range 10 {
		w.round(0)
	}
	n := len(w.final)
	w.nodes[1], w.nodes[2], w.nodes[3] = nil, nil, nil
	for range 200 {
		w.propose("too few")
		w.round(0)
	}
	if len(w.final) != n {
		t.Error("two of five have decided something")
	}
}
```

```bash
cd ~/code/raft
go vet . && go test -v . | grep -v RUN
```

```text title="Example run"
    raft_test.go:160: 300 worlds, 37644 final commands, 2798 elected leaders, no contradiction
--- PASS: TestChaos (1.98s)
--- PASS: TestMinorityCannotDecide (0.00s)
PASS
ok  	example.com/raft	1.983s
```

Everything is rolled from **one** seed. If world 217 breaks, it breaks the same way every time, and you can look at it calmly. This way of testing has a name: **deterministic simulation**. The makers of FoundationDB built their database around it, and today it's considered the best there is for such systems.

### Is the test any good?

A test that is always green could also be blind. So we break the rules on purpose, one after the other:

```bash
cd ~/code/raft
try() {
  cp raft.go /tmp/raft.keep
  sed -i "$2" raft.go
  echo "== $1"
  go test . 2>&1 | grep -m1 -E 'world|panic:|^ok'
  cp /tmp/raft.keep raft.go
}
try "may vote twice"            's/ && (n.Voted == 0 .*)$//'
try "list may be old"           's/&& upToDate &&/\&\& (upToDate || true) \&\&/'
try "half is enough"            's|len(n.peers)/2 + 1 }|len(n.peers) / 2 }|'
try "confirms without looking"  's/ || n.Log\[m.Index\].Term != m.LogTerm//'
try "also counts old terms"     's/ && n.Log\[i\].Term == n.Term; i--/; i--/'
```

```text title="Example run"
== may vote twice
    raft_test.go:129: world 1, moment 11: two leaders in term 1: 4 and 2
== list may be old
    raft_test.go:129: world 0, moment 349: command 42 was "order 230" and is now "" on node 3
== half is enough
    raft_test.go:129: world 0, moment 332: command 59 was "order 320" and is now "" on node 4
== confirms without looking
    raft_test.go:129: world 2, moment 532: command 62 was "order 470" and is now "order 365" on node 2
== also counts old terms
ok  	example.com/raft	1.991s
```

Four mistakes were found at once. The fifth was **not**, although the paper forbids it! The reason: our leader always sends everything at once, up to its empty entry. So an old entry never lies alone with a majority. As soon as you send in portions (and for long lists, you must), the rule becomes vital. A test finds much, but not what can't happen in its world. This is why there are proofs as well: Raft has been checked with TLA+, a language for such things.

## Step 3: one owner

Now the core gets a real clock, a disk and a network. Several things want to get at it at the same time: ticks, messages, guests. Instead of a lock, there is **one goroutine that alone owns the node**. All others send it something through channels:

```mermaid
flowchart LR
  T["clock"] --> O
  M["messages from others"] --> O
  C["commands from guests"] --> O
  O["one goroutine owns the node"] --> D["1. disk"] --> S["2. send"] --> A["3. carry out, answer"]
```

```go title="raft/node.go"
package raft

import (
	"context"
	"encoding/json"
	"errors"
	"math/rand/v2"
	"os"
	"path/filepath"
	"slices"
	"time"
)

var (
	ErrNotLeader = errors.New("raft: not the leader")
	ErrLost      = errors.New("raft: another leader has replaced the command")
)

// A Server drives a Node with a real clock, a disk and a network.
// Only the goroutine in Run touches the Node, so there is no lock.
type Server struct {
	Path  string              // file for the State
	Every time.Duration       // length of a tick
	Send  func(Message)       // must not block, may lose messages
	Apply func(string) string // carries out a final command

	inbox    chan Message
	commands chan command
	status   chan chan Status
}

type command struct {
	cmd    string
	term   int         // filled in by Run
	answer chan result // has room for one
}

type result struct {
	text string
	err  error
}

type Status struct {
	ID     int
	Role   string
	Term   int
	Leader int
	Commit int
}

func NewServer() *Server {
	return &Server{inbox: make(chan Message, 100), commands: make(chan command), status: make(chan chan Status)}
}

// Receive takes a message from the network.
func (s *Server) Receive(m Message) {
	select {
	case s.inbox <- m:
	default: // full: throw it away, Raft can live with that
	}
}

// Do returns when the command is final and has been carried out.
// If ctx ends first, nobody knows whether it will still happen.
func (s *Server) Do(ctx context.Context, cmd string) (string, error) {
	c := command{cmd: cmd, answer: make(chan result, 1)}
	select {
	case s.commands <- c:
	case <-ctx.Done():
		return "", ctx.Err()
	}
	select {
	case r := <-c.answer:
		return r.text, r.err
	case <-ctx.Done():
		return "", ctx.Err()
	}
}

func (s *Server) Status(ctx context.Context) (Status, error) {
	c := make(chan Status, 1)
	select {
	case s.status <- c:
		return <-c, nil
	case <-ctx.Done():
		return Status{}, ctx.Err()
	}
}

// Run is the only owner of the Node.
func (s *Server) Run(ctx context.Context, id int, peers []int) error {
	stored, err := load(s.Path)
	if err != nil {
		return err
	}
	n := New(id, peers, stored, rand.New(rand.NewPCG(rand.Uint64(), rand.Uint64())))
	waiting := map[int]command{} // who waits for the command at this index?
	applied := 0
	tick := time.NewTicker(s.Every)
	defer tick.Stop()
	for {
		select {
		case <-ctx.Done():
			return nil
		case <-tick.C:
			n.Tick()
		case m := <-s.inbox:
			n.Step(m)
		case c := <-s.commands:
			i, ok := n.Propose(c.cmd)
			if !ok {
				c.answer <- result{err: ErrNotLeader}
				break
			}
			if old, ok := waiting[i]; ok {
				old.answer <- result{err: ErrLost}
			}
			c.term = n.Term
			waiting[i] = c
		case c := <-s.status:
			c <- Status{n.ID, n.Role.String(), n.Term, n.Leader, n.Commit}
		}

		// First the disk, then the others, then the result.
		if n.Term != stored.Term || n.Voted != stored.Voted || !slices.Equal(n.Log, stored.Log) {
			if err := store(s.Path, n.State); err != nil {
				return err
			}
			stored = State{n.Term, n.Voted, slices.Clone(n.Log)}
		}
		for _, m := range n.Out() {
			s.Send(m)
		}
		for applied < n.Commit {
			applied++
			e := n.Log[applied]
			text := ""
			if e.Cmd != "" {
				text = s.Apply(e.Cmd)
			}
			if c, ok := waiting[applied]; ok {
				delete(waiting, applied)
				if c.term == e.Term {
					c.answer <- result{text: text}
				} else {
					c.answer <- result{err: ErrLost}
				}
			}
		}
	}
}

func load(path string) (s State, err error) {
	b, err := os.ReadFile(path)
	if errors.Is(err, os.ErrNotExist) {
		return s, nil
	}
	if err != nil {
		return s, err
	}
	err = json.Unmarshal(b, &s)
	return s, err
}

// store replaces the whole file. Simple, but only good for short lists.
func store(path string, s State) error {
	b, err := json.Marshal(s)
	if err != nil {
		return err
	}
	f, err := os.Create(path + ".new")
	if err != nil {
		return err
	}
	_, err = f.Write(b)
	if err := errors.Join(err, f.Sync(), f.Close()); err != nil {
		return err
	}
	if err := os.Rename(path+".new", path); err != nil {
		return err
	}
	d, err := os.Open(filepath.Dir(path)) // the new name must be on the disk too
	if err != nil {
		return err
	}
	defer d.Close()
	return d.Sync()
}
```

**The order in the second half of the loop is the promise**: first the disk, then the messages, then the answers. If you swap 1 and 2, all tests stay green, and at the next power cut, a machine forgets its vote.

**`ErrLost`**: a guest waits for index 7. The leader loses its office, and the new one puts another command at 7. Whoever compares only the index tells the guest "done" for a command that never happened. So we remember the term as well.

And `Do` with an expired context: **nobody knows.** The command may still become final. You know this from [Message queue](/programming/go/42-message-queue/): the guest may try again, and "set cake to 11" does no harm twice. For "sell one cake", you need a number for each order.

The third file is only plumbing: HTTP in, JSON out. It's a store with `PUT` and `GET`, and whoever asks the wrong machine is sent on to the leader:

```go title="raft/cmd/node/main.go"
// Command node is one machine of a replicated store: node NUMBER ADDRESS...
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"strconv"
	"time"

	"example.com/raft"
)

type change struct {
	Op, Key, Value string
}

func main() {
	id, err := strconv.Atoi(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	addrs := os.Args[2:]
	var peers []int
	mail := map[int]chan raft.Message{}
	for i, addr := range addrs {
		p := i + 1
		peers = append(peers, p)
		mail[p] = make(chan raft.Message, 100)
		go postman("http://"+addr+"/raft", mail[p])
	}

	stock := map[string]string{} // only touched by Apply, so by one goroutine
	s := raft.NewServer()
	s.Path = fmt.Sprintf("node%d.json", id)
	s.Every = 20 * time.Millisecond
	s.Send = func(m raft.Message) {
		select {
		case mail[m.To] <- m:
		default: // the other one is slow or dead
		}
	}
	s.Apply = func(cmd string) string {
		var c change
		if err := json.Unmarshal([]byte(cmd), &c); err != nil {
			return "" // the same on all machines
		}
		if c.Op == "put" {
			stock[c.Key] = c.Value
		}
		return stock[c.Key]
	}

	do := func(w http.ResponseWriter, r *http.Request, c change) {
		b, err := json.Marshal(c)
		if err != nil {
			http.Error(w, "not possible", http.StatusBadRequest)
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
		defer cancel()
		text, err := s.Do(ctx, string(b))
		if errors.Is(err, raft.ErrNotLeader) {
			if st, err := s.Status(ctx); err == nil && st.Leader != 0 && st.Leader != id {
				http.Redirect(w, r, "http://"+addrs[st.Leader-1]+r.URL.Path, http.StatusTemporaryRedirect)
				return
			}
		}
		if err != nil {
			http.Error(w, err.Error(), http.StatusServiceUnavailable)
			return
		}
		fmt.Fprintln(w, text)
	}
	http.HandleFunc("PUT /stock/{key}", func(w http.ResponseWriter, r *http.Request) {
		b, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 64<<10))
		if err != nil {
			http.Error(w, "too large", http.StatusRequestEntityTooLarge)
			return
		}
		do(w, r, change{"put", r.PathValue("key"), string(b)})
	})
	http.HandleFunc("GET /stock/{key}", func(w http.ResponseWriter, r *http.Request) {
		do(w, r, change{Op: "get", Key: r.PathValue("key")})
	})
	http.HandleFunc("GET /status", func(w http.ResponseWriter, r *http.Request) {
		if st, err := s.Status(r.Context()); err == nil {
			fmt.Fprintf(w, "node %d: %s in term %d, %d final\n", st.ID, st.Role, st.Term, st.Commit)
		}
	})
	http.HandleFunc("POST /raft", func(w http.ResponseWriter, r *http.Request) {
		var m raft.Message
		if err := json.NewDecoder(r.Body).Decode(&m); err == nil {
			s.Receive(m)
		}
	})
	go func() { log.Fatal(http.ListenAndServe(addrs[id-1], nil)) }()
	log.Fatal(s.Run(context.Background(), id, peers))
}

// postman delivers messages to one address, one after the other.
func postman(url string, mail <-chan raft.Message) {
	client := &http.Client{Timeout: 200 * time.Millisecond}
	for m := range mail {
		b, err := json.Marshal(m)
		if err != nil {
			continue
		}
		resp, err := client.Post(url, "application/json", bytes.NewReader(b))
		if err != nil {
			continue // lost, that may happen
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
	}
}
```

**Reading goes through the list as well.** Why doesn't the leader answer from its memory? Because it could be a leader **who doesn't know yet that it has been replaced**: cut off, while the others have long elected a new one. It would answer with old values. With an entry in the list, it needs a majority, and only the real one gets that. (etcd saves the entry and only asks the majority "am I still the one?": *ReadIndex*.)

(How do people test this from the **outside**, for example with the tool Jepsen? Each client writes down when it began, when it got its answer, and what the answer was. A timeout counts as "unknown", not as "failed", because the write may have happened. Afterwards, one checks: is every confirmed write there? Did nobody read something older after a confirmed write?)

## Step 4: shoot the leader

```bash
cd ~/code/raft
go build -o node ./cmd/node
cat > demo.sh <<'END'
A="127.0.0.1:18441 127.0.0.1:18442 127.0.0.1:18443"
# start 2: starts node 2 in the background and remembers its process number
start() { ./node $1 $A 2>> node$1.log & pid[$1]=$!; }
# shoot 2: kills node 2 without a warning, and waits until it is gone
shoot() { kill -9 ${pid[$1]}; wait ${pid[$1]} 2> /dev/null; }
# status: asks all three what they think
status() {
  for i in 1 2 3; do
    curl -s --max-time 1 127.0.0.1:1844$i/status || echo "node $i: no answer"
  done
}
rm -f node?.json
start 1; start 2; start 3
sleep 1.5
status
curl -sL -X PUT -d 11 127.0.0.1:18441/stock/cake > /dev/null
echo "cake, asked at node 3: $(curl -sL 127.0.0.1:18443/stock/cake)"

L=$(status | grep leader | cut -c6)
B=$((L % 3 + 1))
C=$((6 - L - B))
echo "--- kill -9 for the leader, node $L"
shoot $L
sleep 1.5
status
echo "cake: $(curl -sL 127.0.0.1:1844$B/stock/cake)"
curl -sL -X PUT -d 10 127.0.0.1:1844$B/stock/cake > /dev/null

echo "--- node $L comes back"
start $L
sleep 1
status

echo "--- nodes $L and $B are shot"
shoot $L; shoot $B
sleep 1.5
echo "cake: $(curl -sL 127.0.0.1:1844$C/stock/cake)"
kill ${pid[$C]}
END
bash demo.sh
```

```text title="Example run"
node 1: leader in term 2, 1 final
node 2: follower in term 2, 1 final
node 3: follower in term 2, 1 final
cake, asked at node 3: 11
--- kill -9 for the leader, node 1
node 1: no answer
node 2: follower in term 3, 4 final
node 3: leader in term 3, 4 final
cake: 11
--- node 1 comes back
node 1: follower in term 3, 6 final
node 2: follower in term 3, 6 final
node 3: leader in term 3, 6 final
--- nodes 1 and 2 are shot
cake: context deadline exceeded
```

Read it slowly:

1. One leader, two followers. A question to the wrong node is redirected.
2. The leader dies by `kill -9`. Half a second later, there is a new one, with a higher term. **The value is there.** Nobody has given an order for this, no human was awake.
3. The dead one comes back, learns what it has missed, and is a follower.
4. With only one of three, there is **no** answer. In this run, the last one even still believes that it's the leader. But it gets no majority for its answer, and so it waits until the time is up. (If a follower is left, you read `raft: not the leader`.) That is no fault but the promise: better no answer than a wrong one.

(There are more final entries than commands: the empty ones of each leader and the reading are in the list too.)

## In depth

### What you have to give up: CAP

If the cable breaks, a system must choose: **C** (consistency: everybody sees the same) or **A** (availability: everybody gets an answer). Raft chooses C: the smaller side is silent. DNS or a shopping basket may choose A: better an old answer than none. "CA" doesn't exist, because cables do break (**P**, partition).

It's a decision for **each kind of data**, and a question for Mira, not for technicians: "May we, when the cable is broken, sell a cake that perhaps is already gone?" For cakes: yes, with an apology. For seats in an aeroplane: airlines do it on purpose. For money: no.

### What it costs

- **Time**: each command needs a trip to a majority and a `Sync` on each. Within one data centre 1 to 2 ms, between Europe and America 80 to 100.
- **It doesn't scale the writing.** Five machines aren't faster than three but slower: everything goes through one leader. For more, the data is divided, and each part has its own Raft group (CockroachDB has thousands), with the leaders spread over all machines. This brings new questions: who knows **where** which part lies, and what if this knowledge is old? What if one part is asked much more than the others? It must be split or moved, while people work with it. And a change in two parts is no longer one entry in one log. For that, you need a transaction [across several groups](/programming/go/42-message-queue/).
- **Therefore only small, important things go in there**: who is the leader, what is the configuration, where does what lie. Not pictures, not logs.

### What is missing in ours

| Missing | What for |
| --- | --- |
| **Snapshots** | the list grows for ever. At some point, store the state and throw away the list before it |
| **Pre-vote** | a machine that was cut off for long comes back with a gigantic term number and disturbs the healthy leader. First ask without obligation: "would you vote for me?" |
| **Changing the members** | from 3 to 5 while running. Carelessly done, two majorities exist for a moment |
| **Sending in portions** | not 10,000 entries in one message |
| **Changing the leader deliberately** | for maintenance, without waiting for the patience to run out |

**Snapshots, a bit more exactly.** A node writes its whole state (all prices) into a file, together with the index and the term of the last entry in it. These two numbers are needed for the question "what stood before?". Only when this file is safely on the disk may the list up to there be deleted. If a follower was away for so long that the leader no longer has the entries, the leader sends the snapshot and then the rest.

**Changing the members.** The new list of members is itself an entry in the common list, not a file that somebody edits on each machine. And only **one machine at a time**: from 3 to 4, and when that is final, from 4 to 5. Then the old and the new majority always overlap in one machine. A new one first joins as a **learner**, which copies but doesn't vote, until it has caught up. etcd does it like this: `etcdctl member add --learner`.

For real use, take [etcd-io/raft](https://github.com/etcd-io/raft) (a core without network, like ours: `Tick`, `Step`, `Ready`) or [hashicorp/raft](https://github.com/hashicorp/raft) (with everything around it). Never your own. But now you can read them.

### etcd in operation

- **Two of three gone**: the cluster is read-only at best. Don't simply add new ones! For this, a majority would be necessary. Restore from a snapshot (`etcdutl snapshot restore`), as a **new** cluster.
- **Slow disk**: `Sync` takes 500 ms, the heartbeat is late, the followers elect. "Leader changed" in the log every few minutes is nearly always a disk, seldom the network. Metric: `etcd_disk_wal_fsync_duration_seconds`.
- **Three nodes in two data centres**: in one of them stand two. If this one fails, everything is gone. It needs three places, and be the third only a tiny one.

## Exercises

**Recall**

1. Why 3 or 5 and not 4?
2. What is a term for?
3. When is a command final?

**Apply**

4. Run `TestChaos` with a loss of 40 percent instead of 10. Do the promises hold? What changes?
5. Write a test: a follower that was cut off for long comes back and gets everything.
6. Let the demo run with five nodes, and shoot two.

**Troubleshoot**

7. A three-node etcd reports "etcdserver: no leader". Two machines are running. What do you check?
8. After a restart from an old copy of the virtual machine (snapshot of the disk), one node is back in the past. Why is that dangerous?
9. The leader changes every ten minutes. The network is fine. What do you look at?

**Design**

10. Two data centres, connected by a line. Where do you put three nodes?
11. Shall each order of the web shop go through Raft?
12. A colleague wants to build a "simple" way: "Whoever doesn't hear the other for 5 seconds takes over." What do you answer?

<details>
<summary>Solutions</summary>

1. 4 needs a majority of 3 and so also survives only one failure, like 3. More machines, more traffic, no gain.
2. It orders the times of office. Whoever has the higher number is newer. Old leaders and old messages are recognised by it.
3. When a majority has stored it and the leader has an entry of its own term there or behind it.
4. The promises always hold: they don't depend on the network. But there are more elections and fewer final commands. **Safety never depends on time, only progress does.** That is the most important property of Raft.
5. As in `TestMinorityCannotDecide`: `w.cut[5] = true`, propose and run rounds, `clear(w.cut)`, run rounds, compare `w.nodes[5].Commit`.
6. Five addresses, five processes. After two are dead, it goes on. After three, it stops.
7. Do the two reach each other (port 2380, firewall, certificates)? Are their clocks and certificates valid? Are both members of the same cluster? Is a disk full? Two of three are enough if they can see each other.
8. It has forgotten its vote and confirmed entries. It may vote again in the same term, or a majority may count on an entry that no longer exists there. Remove such a node and add it as a new one.
9. The disk (`Sync`), then the CPU (is the process throttled?), then memory. A late heartbeat looks like a dead leader.
10. Not possible in two places without a weak point: the data centre with two decides. A third place for one small node (a "witness"), in the cloud, for example.
11. Directly, no: the database does that. It already copies to a second machine. Raft decides at most **which** database is the main one (Patroni with etcd does exactly this).
12. When the cable is broken, both take over: split brain. It needs a third voice, and the old one must be prevented from going on (fencing). More about this in the [next lesson](/programming/go/45-job-scheduler/).

</details>

## Break-fix scenario

Time limit: 45 minutes. Run `bash ~/learn/labs/programming/go/44-consensus/break.sh`. It makes `~/code/broken44`: only the election and the counting, 70 lines. Run the tests as it says.

**What Tom reports:** "After the digger, two machines said 'I'm the leader', in the same term. And later one became the leader that had been off all day, and the orders of the afternoon were gone. I thought that was impossible!"

<details>
<summary>Solution</summary>

1. `HandleVote` gives a vote to everybody who asks. `Voted` must be noted, and only the same one may get it again.
2. When a new term begins, `Voted` isn't reset. So nobody ever votes again after the first election. Reset it if `Term` grows, and only then.
3. `upToDate` compares only the length of the list. First the term of the last entry, then the length.
4. `Majority` uses `n / 2`: 2 of 5 are enough then. `n/2 + 1`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many of 5 machines may fail so that it still goes on? Type the number.
= 2
! 3 are left, and that is a majority.

? Why do two majorities always have a machine in common?
+ Because each is more than half
- Because they are numbered
- That's only by chance
! This common machine knows the last decision.

? Two machines instead of one, with majority. What does it bring?
- Double safety
+ Less than one: both must be running
- More speed
! The majority of two is two.

? What is the situation called in which two sides both think that they decide? Type the two words.
= split brain
= split-brain
! A majority prevents it.

? What does the leader send again and again so that nobody starts an election? Type the word.
= heartbeat
= heartbeats
! In Raft, it's an empty `Append`.

? Why is the patience random?
+ So that not all become candidates at the same moment
- For safety against attackers
- To save power
! Otherwise the votes would be split.

? When does the leader say "done" to a guest?
- When it has stored the command itself
+ When a majority has stored it
- When all have it
! All would mean that one dead machine stops everything.

? What must be on the disk before a vote is sent?
- Nothing
+ The term and the vote
- Only the list
! Otherwise it votes twice after a crash.

? One of three machines is cut off from the other two. What does it answer to a write?
- "Done"
+ An error, or nothing
- It asks the user
! Better none than a wrong one.

? Which well-known part of Kubernetes uses Raft? Type its name.
= etcd
! The memory of the whole cluster.
```

## Common mistakes

- **An even number of machines**, or all in one rack.
- **Trusting the time.** "My lease is valid until 12:00:05" depends on whose clock? In Go, `time.Now()` contains two: the clock on the wall, which can be set, even backwards, and a stopwatch that only runs forward. `time.Since` uses the stopwatch, so durations **within one program** are safe. As soon as a time is stored or sent, only the clock on the wall is left. So never put events of several machines in order by their time, but by an index or a version.
- **Answering before the disk has it.**
- **Large values or many writes in etcd.** Limit: about 1.5 MB per value, 2 to 8 GB in total.
- **Building your own for production.** The core is 250 lines. The missing 5000 are the reason.

## In production

- **Watch:** is there a leader, how often does it change, how long does `Sync` take, how far behind are the followers.
- **Backup:** `etcdctl snapshot save`, daily, to another place, and **practise restoring**.
- **Maintenance:** always only one at a time, and wait until it has caught up before the next.

## The same idea in other languages

- **[Python](/programming/python/43-streams/):** usually one uses it through a client (`etcd3`, `kazoo` for ZooKeeper) and doesn't build it.
- **[Rust](/programming/rust/55-replicated-store/):** `raft-rs` in TiKV is a port of the Go code from etcd. The same functions, the same names.
- **Everywhere:** the algorithm is a paper, not a library. Paxos (1989) was earlier, solves the same thing, and drove generations of students to despair. That's how Raft came about.

## Oral questions

1. *Why does a cluster need an odd number of nodes?* Strong answer: majority, overlap, 3 against 4, split brain. ([Basics](#the-basics-first))
2. *Explain a leader election in Raft.* Strong answer: patience, term, one vote, up to date, majority, heartbeat, random. ([Mental model](#mental-model), [Step 1](#step-1-the-core-without-network-and-clock))
3. *How does a command become final, and what if the leader dies before?* Strong answer: list, majority, storing, may survive or be overwritten, the client doesn't know. ([Step 1](#step-1-the-core-without-network-and-clock), [Step 3](#step-3-one-owner))
4. *How do you test a distributed system?* Strong answer: core without IO, simulation from a seed, promises, breaking on purpose, limits. ([Step 2](#step-2-300-broken-worlds))
5. *Two of three etcd nodes are lost for good. What do you do?* Strong answer: no majority, no writing, snapshot, new cluster, add members one by one. ([etcd](#etcd-in-operation))

## Cheat sheet

| Term | Meaning |
| --- | --- |
| Quorum, majority | more than half of **all** members |
| Term | numbered term of office, at most one leader in each |
| Committed, final | stored by a majority, will never disappear |
| Heartbeat | empty message of the leader: I'm here |
| Split brain | two sides decide |
| Snapshot | state instead of a long list |
| Linearizable | each read sees the newest finished write |
| `etcdctl endpoint status -w table --cluster` | who is the leader, which term, how large |
| `etcdctl endpoint health --cluster` | who answers |
| `etcdctl snapshot save FILE` | backup |

## Primary sources

- [In Search of an Understandable Consensus Algorithm](https://raft.github.io/raft.pdf): the paper, 18 pages. Figure 2 is our file `raft.go`
- [The Raft site](https://raft.github.io/), with a simulation to play with
- [etcd-io/raft](https://github.com/etcd-io/raft) and [etcd: operations guide](https://etcd.io/docs/latest/op-guide/)
- [Jepsen](https://jepsen.io/analyses): how real databases break under a broken network

```next
Sunday, 9:20, the digger again. The harbour is cut off and politely says "I can't decide that at the moment". The station goes on selling. At noon, the cable is mended, and a second later, all three say: 7.
Now you have everything: a wire, a store, a queue, a door, and a truth that survives a digger. One thing is missing. Every night at 3, the report must be written. **Once.** Not zero times because the machine was off, and not three times because there are three of them. In the last project of this stage, all parts come together.
/programming/go/45-job-scheduler/ | A distributed scheduler
```
