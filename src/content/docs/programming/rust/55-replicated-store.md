---
title: "A replicated store"
description: Three computers, one truth. Raft from the ground up in Rust, with elections, a replicated log, majorities, and a simulation that plays 600 stories full of crashes and broken networks in a few seconds.
sidebar:
  label: A replicated store
  order: 55
---

*Tested with Rust 1.100.1 (edition 2024), axum 0.8, reqwest 0.13. Time: about 4 hours with the lab, better in two sittings.*

```story
Three pantries, in three streets. In each one sits somebody with a book: Mira, Zoë and Ben. Whatever is ordered, all three write it down.
On the second day, the telephone line to Ben is dead for ten minutes. When it is back, his book says "12 croissants", and the other two say "9". "I have sold three!", says Ben. "We have sold three!", says Mira. "To whom?" "To somebody else."
"There were nine", says Zoë slowly, "and you have both promised the same croissants."
Emil draws three points on the wall. "One rule", he says. "Nobody promises anything until **two of three** have it in their book. Then, no matter which one burns down, at least one knows it." "And if I am alone on the line?", asks Ben. "Then you say nothing. That is the hard part."
```

```guess
? Five servers form a group. How many may fail at the same time, so that it goes on working without losing anything?
- 1
+ 2
- 4
! It needs a majority: 3 of 5. Two may fail. With 4 servers it is only 1, no better than with 3. This is why such groups nearly always have an odd number.
```

## The basics first

### Why copying is not enough

A copy on a second computer: that sounds easy. Each write goes to both. But then the line between them breaks. Both are still running, and neither can know whether the other one is dead or only out of reach. **From the inside, both look exactly the same:** no answer.

- If both go on, they promise the same croissant twice. This is called **split brain**.
- If both stop, two computers are worse than one: now each fault of one of them stops everything.

With two, there is no way out. With **three** there is: whoever can reach a second one goes on. Two are a majority. And two groups with a majority can never exist at the same time.

```scene
title Majority
a server 0,0 "Mira" ""
b server 0,2.2 "Zoë" ""
c server 98,1.1 "Ben" "alone"
x bolt 58,1.1 "line cut" ""
a -- b
a .. x
b .. x
x .. c
step The line to Ben breaks. Each side counts: how many are we? | a>b "you there?" blue; b>a "yes" blue | a,b
step Mira and Zoë are two of three. A majority. They go on working. | a>b "9 croissants" green | a,b
step Ben is alone. He might be the last one alive. Or the only one cut off. He can't know. | c>x "hello?" red | c
step So he says to his guests: sorry, not now. That is unpleasant, but it is not wrong. | c>c "" red | c
step The line is back. Ben gets everything that he has missed. | a>x>c "10, 9, 8" green | c
```

A second consequence, a little more hidden: **two majorities always overlap.** If something is written down by a majority, then every *later* majority contains at least one who knows it. The whole safety of this page rests on this one sentence.

### One gives the orders

If three people write at the same time, they have to agree on the order. The simplest way: they elect **one**, the **leader**. Only the leader accepts orders. The leader numbers them, and the others write them down in this order. If the leader fails, a new one is elected.

This procedure is called **Raft**. Diego Ongaro and John Ousterhout designed it in 2014 with an unusual goal: that people *understand* it. Today, etcd (and with it every Kubernetes), Consul, CockroachDB, TiKV and many others run on it.

:::tip[First visit?]
Read the basics, "Terms and elections", "The log", and then the worked example, where you shoot at the leader. The rules in Rust and the simulation are for the second time. Nobody understands Raft on the first evening.
:::

## Why this matters

On 21 October 2018, a piece of network equipment was replaced at GitHub. For **43 seconds**, the connection between two data centres was gone.

The program that watched over the MySQL databases was itself built with Raft, and it did its job perfectly: a majority of its nodes was outside the cut-off data centre, so it elected new main databases on the other coast. But the databases themselves were copied **without** waiting for a majority. In the old place, there were still some seconds of writes that had never arrived on the other side. In one of the busiest clusters, it was 954. When the line was back, both sides had something that the other did not.

GitHub decided to lose nothing, and to bring everything together carefully. It took **24 hours and 11 minutes**. The lesson: it is not enough that the *election* is right. The *promise* to the user must wait for the majority too.

## Objectives

After this page you can:

- explain split brain, and why a majority prevents it
- describe an election, with terms, votes and random waiting times
- say when an entry is certain, and why the leader may not simply count
- write the rules as a pure state machine, without network, disk and clock
- build a simulation that finds faults which would occur once a year in operation
- judge what such a store can do, and what it costs

## Prerequisites

- [A storage engine](/programming/rust/53-storage-engine/) and [A database server](/programming/rust/54-database-server/): log, `sync`, the actor
- [Enums](/programming/rust/14-enums/), and [Web services](/programming/rust/38-web-services/) for the shell around it

## Mental model

Three words, which you need all the time:

- **Term:** a period of office, with a number. Term 7 has at most one leader. The number only ever grows.
- **Log:** the numbered list of commands. Each entry remembers in which term it was written.
- **Certain** (in Raft: *committed*): a majority has the entry. It will never disappear again, and only now is it carried out.

```mermaid
stateDiagram-v2
  Follower --> Candidate: I haven't heard from any leader for a long time
  Candidate --> Leader: A majority has elected me
  Candidate --> Candidate: Nobody has won, new term
  Candidate --> Follower: Somebody else leads
  Leader --> Follower: I hear of a newer term
```

Remember the last arrow: whoever hears a higher term number gives up **at once**, no matter what they were just doing. A deposed leader who comes back from an island learns in this way that the world has moved on.

## In depth

### Terms and elections

```scene
title An election
a server 0,1 "1" "term 4"
b server 98,0 "2" "term 4"
c server 98,2 "3" "term 4"
a -- b
a -- c
b -- c
step Number 1 has not heard from a leader for a while. The time that each one waits is random, 1 was the first to lose patience. | a>a "" gray | a
step It begins term 5, votes for itself, and asks the others. | a>b "elect me, term 5" blue; a>c "elect me, term 5" blue | a
step Each one has only one vote per term. And writes down on the disk to whom it gave it. | b>a "yes" green; c>a "yes" green | b,c
step Three of three. Number 1 leads, and says so to everybody at once. | a>b "I lead term 5" orange; a>c "I lead term 5" orange | a
step From now on, it reports every 50 ms. As long as that comes, nobody stands for election. | a>b "still here" gray; a>c "still here" gray | a
```

Three details, each one with a reason:

1. **Random waiting times** (150 to 300 ms). If all of them lost patience at the same moment, each one would vote for itself, and nobody would win. Again and again.
2. **The vote is on the disk** before the answer goes out. Otherwise: vote for 1, crash, restart, everything forgotten, vote for 3. Now term 5 has two leaders.
3. **Not everybody may be elected.** Whoever asks for votes says how their log ends. I say yes only if it is **at least as up to date as mine**: a later last term, or the same term and at least as long. Since whatever is certain is with a majority, and a majority must say yes, one of them would notice if something were missing. So a new leader has *everything* that was certain. It never needs to fetch anything.

### The log

The leader appends, and sends. With each message, it also says what stands **before** the new entries:

```boxes
title "After entry 3 from term 2 comes this"
row Leader
seg 1 | term 1: tea 280 | blue | 2
seg 2 | term 1: latte 450 | blue | 2
seg 3 | term 2: milk 90 | green | 2
seg 4 | term 4: tea 290 | orange | 2
row Follower A: fits, 4 is appended
seg 1 | term 1 | blue | 2
seg 2 | term 1 | blue | 2
seg 3 | term 2 | green | 2
seg . | | gray | 2
row Follower B: does not fit
seg 1 | term 1 | blue | 2
seg 2 | term 1 | blue | 2
seg 3 | term 3: cake 300 | red | 2
seg 4 | term 3 | red | 2
```

B was itself a leader for a moment, in term 3, on an island. Its entry 3 was never certain. It answers "different". The leader goes one step back and tries again with what comes before, until it fits. Then B's red entries are cut off and replaced.

From this follows a wonderful property: if two logs have an entry with the same number **and** the same term, then they are identical **up to there**. One comparison is enough for the whole past.

### When is something certain?

"When a majority has it", we said. The leader counts the answers, and takes the number that at least the majority reaches. With three nodes at 7, 5 and 4: the middle one, 5.

But there is one trap that even experienced people fall into. The leader may count like this **only for entries of its own term**. An entry from an earlier term can lie with a majority and *still* be overwritten, by somebody with a later last term. (This is figure 8 in the Raft paper, the most famous picture in it.) Once an entry of the own term is certain, everything before it is certain as well.

That is why a new leader immediately writes an **empty entry**. As soon as it is through, the old ones are certain too. Otherwise, they would have to wait until the next order comes.

### The rules in Rust

Now the most important design decision of this page. This code contains **no** network, **no** disk, **no** clock, and not a single `async`. It is a machine: something happens, and then you ask it what is to be done.

```mermaid
flowchart LR
  A["tick()<br/>receive(..)<br/>propose(..)"] --> N["Node<br/>pure rules"]
  N --> O["output()<br/>1. save<br/>2. send<br/>3. carry out"]
```

This style is called **sans I/O** ("without input and output"). It costs a little rethinking, and it gives you a treasure: in a test, you can play the network, the disk and the clock **yourself**.

```bash
cargo new trio -q
cd trio
mkdir tests
printf 'max_width = 100\nuse_small_heuristics = "Max"\n' > rustfmt.toml
cargo add anyhow axum rand serde_json -q
cargo add serde --features derive -q
cargo add reqwest --no-default-features --features json -q
cargo add tokio --features full -q
```

```rust title="src/raft.rs"
//! The rules of Raft, and nothing else: no network, no disk, no clock.
//! Something happens (`tick`, `receive`, `propose`), then `output` says what is to be done.
use rand::{RngExt, SeedableRng, rngs::StdRng};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

pub type Id = u8;

/// A leader is heard at least every 5 ticks. Whoever hears nothing for 15 to 30 ticks stands for election.
const HEARTBEAT: u32 = 5;
const PATIENCE: std::ops::Range<u32> = 15..30;
/// So many entries travel in one message. In tests only a few, so that the rare cases become frequent.
const AT_ONCE: usize = if cfg!(debug_assertions) { 2 } else { 100 };

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Entry {
    pub term: u64,
    pub command: String,
}

/// What a node must never forget, not even after a crash.
#[derive(Clone, Debug, Default)]
pub struct Saved {
    pub term: u64,
    pub vote: Option<Id>,
    /// The first entry has the number 1.
    pub log: Vec<Entry>,
}

/// A change of it: the log is cut to `keep` entries, then the new ones are appended.
#[derive(Debug, Serialize, Deserialize)]
pub struct Change {
    pub term: u64,
    pub vote: Option<Id>,
    pub keep: usize,
    pub entries: Vec<Entry>,
}

impl Saved {
    pub fn apply(&mut self, change: Change) {
        (self.term, self.vote) = (change.term, change.vote);
        self.log.truncate(change.keep);
        self.log.extend(change.entries);
    }

    fn term_of(&self, number: usize) -> u64 {
        number.checked_sub(1).and_then(|i| self.log.get(i)).map_or(0, |entry| entry.term)
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub enum Message {
    /// "Please elect me. My log ends like this."
    Elect {
        term: u64,
        last: usize,
        last_term: u64,
    },
    Vote {
        term: u64,
        yes: bool,
    },
    /// "I am the leader. After entry `before` come these."
    Append {
        term: u64,
        before: usize,
        before_term: u64,
        entries: Vec<Entry>,
        committed: usize,
    },
    /// "My log is the same as yours up to here", or "it does not fit, try from here".
    Same {
        term: u64,
        up_to: usize,
    },
    Different {
        term: u64,
        try_from: usize,
    },
}

#[derive(Debug)]
enum Role {
    Follower {
        leader: Option<Id>,
    },
    Candidate {
        votes: BTreeSet<Id>,
    },
    /// For each other node: the next entry to send, and up to where it is certainly the same.
    Leader {
        next: BTreeMap<Id, usize>,
        same: BTreeMap<Id, usize>,
    },
}

#[derive(Default)]
pub struct Output {
    /// First save this, and bring it to the disk ...
    pub change: Option<Change>,
    /// ... then send these ...
    pub send: Vec<(Id, Message)>,
    /// ... and carry out these. They are certain. The first one has this number.
    pub first: usize,
    pub certain: Vec<Entry>,
}

pub struct Node {
    id: Id,
    others: Vec<Id>,
    saved: Saved,
    role: Role,
    /// Up to here, the log is certain.
    committed: usize,
    delivered: usize,
    /// Ticks until something must happen.
    wait: u32,
    rng: StdRng,
    /// Since the last output: something was changed, and from this entry on.
    changed: Option<usize>,
    send: Vec<(Id, Message)>,
}

impl Node {
    pub fn new(id: Id, others: Vec<Id>, saved: Saved, seed: u64) -> Self {
        let mut rng = StdRng::seed_from_u64(seed);
        let wait = rng.random_range(PATIENCE);
        let role = Role::Follower { leader: None };
        Node {
            id,
            others,
            saved,
            role,
            committed: 0,
            delivered: 0,
            wait,
            rng,
            changed: None,
            send: vec![],
        }
    }

    pub fn term(&self) -> u64 {
        self.saved.term
    }

    pub fn is_leader(&self) -> bool {
        matches!(self.role, Role::Leader { .. })
    }

    /// Who leads, as far as this node knows.
    pub fn leader(&self) -> Option<Id> {
        match self.role {
            Role::Leader { .. } => Some(self.id),
            Role::Follower { leader } => leader,
            Role::Candidate { .. } => None,
        }
    }

    fn majority(&self) -> usize {
        self.others.len().div_ceil(2) + 1
    }

    /// A moment has passed.
    pub fn tick(&mut self) {
        self.wait = self.wait.saturating_sub(1);
        if self.wait > 0 {
            return;
        }
        if self.is_leader() {
            self.wait = HEARTBEAT;
            self.tell_all();
        } else {
            self.stand_for_election();
        }
    }

    /// Appends a command, if this node is the leader. It is certain only when it comes out of `output`.
    pub fn propose(&mut self, command: String) -> Option<usize> {
        if !self.is_leader() {
            return None;
        }
        self.append(command);
        self.tell_all();
        Some(self.saved.log.len())
    }

    pub fn receive(&mut self, from: Id, message: Message) {
        let (Message::Elect { term, .. }
        | Message::Vote { term, .. }
        | Message::Append { term, .. }
        | Message::Same { term, .. }
        | Message::Different { term, .. }) = message;
        if term > self.saved.term {
            // The world has moved on without us.
            self.saved.term = term;
            self.saved.vote = None;
            self.mark(self.saved.log.len());
            if self.is_leader() {
                self.wait = self.rng.random_range(PATIENCE);
            }
            self.role = Role::Follower { leader: None };
        }
        let old = term < self.saved.term;
        match message {
            Message::Elect { last, last_term, .. } => {
                let mine = (self.saved.term_of(self.saved.log.len()), self.saved.log.len());
                let free = self.saved.vote.is_none_or(|vote| vote == from);
                let yes = !old && free && (last_term, last) >= mine;
                if yes {
                    self.saved.vote = Some(from);
                    self.mark(self.saved.log.len());
                    self.wait = self.rng.random_range(PATIENCE);
                }
                self.send.push((from, Message::Vote { term: self.saved.term, yes }));
            }
            Message::Vote { yes, .. } => {
                let majority = self.majority();
                if let Role::Candidate { votes } = &mut self.role
                    && yes
                    && !old
                {
                    votes.insert(from);
                    if votes.len() >= majority {
                        self.become_leader();
                    }
                }
            }
            Message::Append { .. } if old => {
                self.send.push((from, Message::Different { term: self.saved.term, try_from: 0 }));
            }
            Message::Append { before, before_term, entries, committed, .. } => {
                self.role = Role::Follower { leader: Some(from) };
                self.wait = self.rng.random_range(PATIENCE);
                let term = self.saved.term;
                if before > self.saved.log.len() || self.saved.term_of(before) != before_term {
                    // Go back over the whole term that does not fit, not entry by entry.
                    let end = before.min(self.saved.log.len());
                    let wrong = self.saved.term_of(end);
                    let same =
                        (0..end).rev().find(|&n| self.saved.term_of(n) != wrong).unwrap_or(0);
                    self.send.push((from, Message::Different { term, try_from: same + 1 }));
                    return;
                }
                let up_to = before + entries.len();
                for (number, entry) in (before + 1..).zip(entries) {
                    // Only cut off what contradicts. An old message must not shorten the log.
                    if self.saved.log.get(number - 1).is_none_or(|mine| mine.term != entry.term) {
                        self.saved.log.truncate(number - 1);
                        self.saved.log.push(entry);
                        self.mark(number - 1);
                    }
                }
                self.committed = self.committed.max(committed.min(up_to));
                self.send.push((from, Message::Same { term, up_to }));
            }
            Message::Same { up_to, .. } => {
                if let Role::Leader { next, same } = &mut self.role
                    && !old
                {
                    let known = same.entry(from).or_default();
                    *known = up_to.max(*known);
                    next.insert(from, *known + 1);
                    self.count();
                }
            }
            Message::Different { try_from, .. } => {
                if let Role::Leader { next, .. } = &mut self.role
                    && !old
                {
                    next.insert(from, try_from.max(1));
                    self.tell(from);
                }
            }
        }
    }

    /// What is to be done now, in this order.
    pub fn output(&mut self) -> Output {
        let change = self.changed.take().map(|keep| Change {
            term: self.saved.term,
            vote: self.saved.vote,
            keep,
            entries: self.saved.log[keep..].to_vec(),
        });
        let first = self.delivered + 1;
        let certain = self.saved.log[self.delivered..self.committed].to_vec();
        self.delivered = self.committed;
        Output { change, send: std::mem::take(&mut self.send), first, certain }
    }

    fn mark(&mut self, keep: usize) {
        self.changed = Some(self.changed.map_or(keep, |earlier| earlier.min(keep)));
    }

    fn append(&mut self, command: String) {
        self.mark(self.saved.log.len());
        self.saved.log.push(Entry { term: self.saved.term, command });
        self.count(); // alone in the cluster, we are the majority
    }

    fn stand_for_election(&mut self) {
        self.saved.term += 1;
        self.saved.vote = Some(self.id);
        self.mark(self.saved.log.len());
        self.role = Role::Candidate { votes: BTreeSet::from([self.id]) };
        self.wait = self.rng.random_range(PATIENCE);
        let last = self.saved.log.len();
        let ask =
            Message::Elect { term: self.saved.term, last, last_term: self.saved.term_of(last) };
        self.send.extend(self.others.iter().map(|&other| (other, ask.clone())));
        if self.majority() == 1 {
            self.become_leader();
        }
    }

    fn become_leader(&mut self) {
        let next = self.others.iter().map(|&other| (other, self.saved.log.len() + 1)).collect();
        self.role = Role::Leader { next, same: BTreeMap::new() };
        self.wait = HEARTBEAT;
        // An empty entry of our own term. With it, everything before it becomes certain too.
        self.append(String::new());
        self.tell_all();
    }

    fn tell_all(&mut self) {
        for other in self.others.clone() {
            self.tell(other);
        }
    }

    fn tell(&mut self, other: Id) {
        let Role::Leader { next, .. } = &self.role else {
            return;
        };
        let before = next[&other] - 1;
        let entries = self.saved.log.iter().skip(before).take(AT_ONCE).cloned().collect();
        let (term, before_term, committed) =
            (self.saved.term, self.saved.term_of(before), self.committed);
        self.send.push((other, Message::Append { term, before, before_term, entries, committed }));
    }

    /// An entry is certain when a majority has it. But only entries of our own term are counted.
    fn count(&mut self) {
        let Role::Leader { same, .. } = &self.role else {
            return;
        };
        let mut have: Vec<usize> =
            self.others.iter().map(|other| same.get(other).copied().unwrap_or(0)).collect();
        have.push(self.saved.log.len());
        have.sort_unstable_by(|a, b| b.cmp(a));
        let number = have[self.majority() - 1];
        if number > self.committed && self.saved.term_of(number) == self.saved.term {
            self.committed = number;
        }
    }
}
```

About 400 lines, and each one has its reason. Read it in this order: the enums first (`Message`, `Role`), then `tick`, then `receive` arm by arm, and at the end `count`.

- **`enum Role`** contains only what this role needs. A follower has no list of votes. In Go or Java, all of these would be fields that are "valid only if ...". Here, the compiler watches over it.
- **At the beginning of `receive`** stands the arrow from the diagram: higher term, give up everything. An *or* pattern (`A { term, .. } | B { term, .. }`) takes the number out of all five kinds of message.
- **`Append` cuts off only contradictions.** Messages can overtake each other. If an old, short message arrives after a long one, the longer log must remain as it is.
- **`committed.min(up_to)`:** we believe the leader's number only as far as this message has *proved* that our log is the same.
- **`output`** gives an order: first save, **then** send. If you turn it round, you promise something that you may have forgotten after a crash.

### A world full of misfortune

How do you test something like this? With three real computers and by pulling plugs, you'd find a fault that needs a certain order of five accidents perhaps in three years. So we build a **world**: all nodes in one thread, a network that loses and delays letters, a clock that we move forward ourselves, and dice that decide on the misfortune. All dice come from one **seed**. The same number gives exactly the same story.

```rust title="tests/simulation.rs"
//! A whole cluster in one thread, with an evil network and a clock of our own.
//! The same seed gives the same story every time.
use rand::{RngExt, SeedableRng, rngs::StdRng, seq::IndexedRandom};
use std::collections::{BTreeMap, BTreeSet};
use trio::raft::{Entry, Id, Message, Node, Saved};

struct Machine {
    disk: Saved,
    /// `None`: switched off.
    node: Option<Node>,
    /// What this machine has carried out since it was started.
    done: Vec<Entry>,
}

struct World {
    machines: BTreeMap<Id, Machine>,
    /// On the way: arrives at this time, from, to.
    letters: Vec<(u32, Id, Id, Message)>,
    /// These can't reach the others.
    island: BTreeSet<Id>,
    now: u32,
    rng: StdRng,
    /// Loss in percent, and longest time on the way.
    loss: u32,
    slowest: u32,
    leaders: BTreeMap<u64, Id>,
    /// The one true story: the longest list that anybody has carried out.
    truth: Vec<Entry>,
}

impl World {
    fn new(size: Id, seed: u64) -> Self {
        let machines = (1..=size)
            .map(|id| (id, Machine { disk: Saved::default(), node: None, done: vec![] }))
            .collect();
        let mut world = World {
            machines,
            letters: vec![],
            island: BTreeSet::new(),
            now: 0,
            rng: StdRng::seed_from_u64(seed),
            loss: 0,
            slowest: 2,
            leaders: BTreeMap::new(),
            truth: vec![],
        };
        (1..=size).for_each(|id| world.switch_on(id));
        world
    }

    fn switch_on(&mut self, id: Id) {
        let others = self.machines.keys().copied().filter(|&other| other != id).collect();
        let seed = self.rng.random();
        let machine = self.machines.get_mut(&id).unwrap();
        machine.node = Some(Node::new(id, others, machine.disk.clone(), seed));
        machine.done.clear();
    }

    fn switch_off(&mut self, id: Id) {
        self.machines.get_mut(&id).unwrap().node = None;
    }

    /// Lets one node do something, and does what it asks for.
    fn with<T>(&mut self, id: Id, action: impl FnOnce(&mut Node) -> T) -> Option<T> {
        let machine = self.machines.get_mut(&id).unwrap();
        let node = machine.node.as_mut()?;
        let result = action(node);
        let output = node.output();
        if let Some(change) = output.change {
            machine.disk.apply(change);
        }
        machine.done.extend(output.certain);
        if node.is_leader() {
            let leader = *self.leaders.entry(node.term()).or_insert(id);
            assert_eq!(leader, id, "two leaders in term {}", node.term());
        }
        // Nobody may ever carry out something else at the same place.
        let both = machine.done.len().min(self.truth.len());
        assert_eq!(machine.done[..both], self.truth[..both], "{id} tells another story");
        if machine.done.len() > both {
            self.truth = machine.done.clone();
        }
        for (to, message) in output.send {
            if self.rng.random_range(0..100) >= self.loss {
                let time = self.now + self.rng.random_range(1..=self.slowest);
                self.letters.push((time, id, to, message));
            }
        }
        Some(result)
    }

    fn step(&mut self) {
        self.now += 1;
        for id in self.machines.keys().copied().collect::<Vec<_>>() {
            self.with(id, |node| node.tick());
        }
        let (due, later) =
            std::mem::take(&mut self.letters).into_iter().partition(|(time, ..)| *time <= self.now);
        self.letters = later;
        let due: Vec<_> = due;
        for (_, from, to, message) in due {
            if self.island.contains(&from) == self.island.contains(&to) {
                self.with(to, |node| node.receive(from, message));
            }
        }
    }

    fn steps(&mut self, count: u32) {
        (0..count).for_each(|_| self.step());
    }

    /// The leader of the newest term that is reachable for the majority.
    fn leader(&self) -> Option<Id> {
        let on = self.machines.iter().filter(|(id, _)| !self.island.contains(id));
        let leaders = on.filter_map(|(&id, m)| {
            m.node.as_ref().filter(|n| n.is_leader()).map(|n| (n.term(), id))
        });
        leaders.max().map(|(_, id)| id)
    }

    fn has_done(&self, command: &str) -> usize {
        self.machines
            .values()
            .filter(|m| m.done.iter().any(|entry| entry.command == command))
            .count()
    }
}

#[test]
fn one_leader_and_everybody_has_everything() {
    let mut world = World::new(3, 1);
    world.steps(100);
    let leader = world.leader().expect("nobody leads");
    world.with(leader, |node| node.propose("tea 280".into())).flatten().unwrap();
    world.steps(20);
    assert_eq!(world.has_done("tea 280"), 3);
    assert_eq!(world.leaders.len(), 1, "without trouble, one election is enough");
}

#[test]
fn the_leader_burns_down() {
    let mut world = World::new(3, 2);
    world.steps(100);
    let old = world.leader().unwrap();
    world.with(old, |node| node.propose("before".into()));
    world.steps(20);
    world.switch_off(old);
    world.steps(100);
    let new = world.leader().expect("nobody has taken over");
    assert_ne!(new, old);
    world.with(new, |node| node.propose("after".into()));
    world.steps(20);
    assert_eq!((world.has_done("before"), world.has_done("after")), (3, 2));
    world.switch_on(old);
    world.steps(100);
    assert_eq!((world.has_done("before"), world.has_done("after")), (3, 3));
}

#[test]
fn a_leader_on_an_island_can_promise_nothing() {
    let mut world = World::new(5, 3);
    world.steps(100);
    let old = world.leader().unwrap();
    let friend = world.machines.keys().copied().find(|&id| id != old).unwrap();
    world.island = BTreeSet::from([old, friend]);
    world.with(old, |node| node.propose("on the island".into()));
    world.steps(100);
    let new = world.leader().unwrap();
    world.with(new, |node| node.propose("on the mainland".into()));
    world.steps(50);
    assert_eq!((world.has_done("on the island"), world.has_done("on the mainland")), (0, 3));
    world.island.clear();
    world.steps(100);
    assert_eq!((world.has_done("on the island"), world.has_done("on the mainland")), (0, 5));
}

/// One story full of misfortune. `with` checks after every single step that nobody contradicts.
fn story(seed: u64) -> usize {
    let mut world = World::new(if seed.is_multiple_of(2) { 3 } else { 5 }, seed);
    let ids: Vec<Id> = world.machines.keys().copied().collect();
    (world.loss, world.slowest) = (10, 12);
    for number in 0..100 {
        let id = *ids.choose(&mut world.rng).unwrap();
        match world.rng.random_range(0..10) {
            0 => world.switch_off(id),
            1..4 => {
                // The light has only flickered.
                world.switch_off(id);
                world.switch_on(id);
            }
            4..6 if world.machines[&id].node.is_none() => world.switch_on(id),
            6 => world.island = ids.iter().copied().filter(|_| world.rng.random()).collect(),
            7 => world.island.clear(),
            _ => {}
        }
        for &id in &ids {
            world.with(id, |node| node.propose(format!("{number} from {id}")));
        }
        let count = world.rng.random_range(1..30);
        world.steps(count);
    }
    // The storm is over. Now it must go on, and everybody must have the same.
    world.island.clear();
    (world.loss, world.slowest) = (0, 2);
    for &id in &ids {
        if world.machines[&id].node.is_none() {
            world.switch_on(id);
        }
    }
    world.steps(500);
    let leader = world.leader().expect("nobody leads after the storm");
    world.with(leader, |node| node.propose("sunshine".into()));
    world.steps(100);
    assert_eq!(world.has_done("sunshine"), ids.len());
    world.truth.len()
}

#[test]
fn whatever_happens_nobody_contradicts() {
    let carried_out: usize = std::thread::scope(|scope| {
        let part = |start: u64| {
            (start..600).step_by(4).map(|seed| (seed, std::panic::catch_unwind(|| story(seed))))
        };
        let threads: Vec<_> =
            (0..4).map(|start| scope.spawn(move || part(start).collect::<Vec<_>>())).collect();
        let results = threads.into_iter().flat_map(|thread| thread.join().unwrap());
        results
            .map(|(seed, entries)| {
                entries.unwrap_or_else(|_| panic!("the story with seed {seed} ends badly"))
            })
            .sum()
    });
    // A cluster that never does anything makes no mistakes either.
    assert!(carried_out > 20_000, "only {carried_out} entries in all stories");
}
```

The heart is the function `with`. After **each single step** of each node, it checks two sentences:

1. In one term there is never more than one leader.
2. Nobody ever carries out something different at the same place from somebody else.

And at the end of each story a third one: after the storm, it goes on. Because a cluster that never does anything makes no mistakes either.

```bash
echo 'pub mod raft;' > src/lib.rs
printf '\n[lints.cargo]\nunused_dependencies = "allow"\n' >> Cargo.toml
cargo test -q --test simulation 2>&1 | grep 'test result'
```

```text title="Example run"
test result: ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.23s
```

600 stories with about 100 accidents each, in a few seconds. But does the simulation find anything at all? A test that has never failed proves little. So let us build in the famous mistakes on purpose, one after the other:

```bash
cp src/raft.rs good.rs
try() {
  sed "$2" good.rs > src/raft.rs
  echo "== $1"
  cmp -s good.rs src/raft.rs && echo "nothing was changed"
  cargo test -q --test simulation 2>&1 | grep -o 'two leaders\|tells another story\|out of range' | sort | uniq -c
}
try "the vote is not saved"               's/vote: self.saved.vote,/vote: None,/'
try "whoever has the longer log may lead" 's/(last_term, last) >= mine/last >= mine.1/'
try "old terms are counted too"           's/ \&\& self.saved.term_of(number) == self.saved.term//'
try "believes the number of the leader"   's/committed.min(up_to)/committed.min(self.saved.log.len())/'
cp good.rs src/raft.rs; rm good.rs
```

```text title="Example run"
== the vote is not saved
      8 two leaders
== whoever has the longer log may lead
      4 out of range
     12 tells another story
== old terms are counted too
      1 tells another story
== believes the number of the leader
     59 tells another story
```

(The number in front says in how many stories.) Each of these four mistakes has already been made in real products. And each one would pass every "normal" test: without an accident, everything works.

One more confession. The first version of this simulation found only **one** of these four mistakes. For the votes, there was no accident in which a node restarts *immediately*. And for the last two, 100 entries travelled in each message, so everybody was up to date at once, and the dangerous situations never came about. Only with `AT_ONCE = 2` in tests did they become frequent enough. Even now, the third mistake shows itself only very rarely: so take many stories. Remember this trick: **make all limits tiny in tests.** (You did the same with `TINY` in the [storage engine](/programming/rust/53-storage-engine/).)

### The shell around it

What is missing is the real world: disk, network, clock. For the disk, one line of JSON per change:

```rust title="src/journal.rs"
use crate::raft::{Change, Saved};
use std::fs::{File, OpenOptions};
use std::io::{Read, Write};
use std::path::Path;

/// One change per line, as JSON. Reading means: do everything once more.
pub struct Journal(File);

impl Journal {
    pub fn open(path: &Path) -> anyhow::Result<(Self, Saved)> {
        let mut file = OpenOptions::new().read(true).append(true).create(true).open(path)?;
        let (mut text, mut saved, mut good) = (String::new(), Saved::default(), 0);
        file.read_to_string(&mut text)?;
        for line in text.split_inclusive('\n') {
            if !line.ends_with('\n') {
                break; // torn off by a power cut
            }
            saved.apply(serde_json::from_str(line)?);
            good += line.len();
        }
        file.set_len(good as u64)?;
        file.sync_all()?;
        Ok((Journal(file), saved))
    }

    pub fn save(&mut self, change: &Change) -> anyhow::Result<()> {
        let mut line = serde_json::to_vec(change)?;
        line.push(b'\n');
        self.0.write_all(&line)?;
        self.0.sync_data()?;
        Ok(())
    }
}
```

And the loop, which you know from the [database server](/programming/rust/54-database-server/): one thread that owns everything. As the language between the nodes and to the guests, we simply take HTTP.

```rust title="src/server.rs"
use crate::journal::Journal;
use crate::raft::{Id, Message, Node};
use axum::extract::{Path, State};
use axum::http::StatusCode;
use axum::response::{IntoResponse, Redirect, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap};
use std::sync::Arc;
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::time::{Duration, Instant};
use tokio::sync::{mpsc, oneshot};
use tokio::time::timeout;

const TICK: Duration = Duration::from_millis(10);

/// Reading goes through the log too. Otherwise an old leader on an island could give old answers.
#[derive(Serialize, Deserialize)]
pub enum Command {
    Set { key: String, value: String },
    Get { key: String },
}

type Value = Option<String>;
/// The way back: the value, or who leads instead.
type Answer = oneshot::Sender<Result<Value, Option<Id>>>;

pub enum Input {
    Letter(Id, Message),
    Do(Command, Answer),
    Status(oneshot::Sender<String>),
}

/// Where the other nodes are, and the way to our own one.
pub struct Shared {
    pub addresses: BTreeMap<Id, String>,
    pub inputs: Sender<Input>,
}

/// The loop around the rules: it brings the clock, the disk and the network.
fn run(
    mut node: Node,
    mut journal: Journal,
    inputs: Receiver<Input>,
    post: HashMap<Id, mpsc::Sender<Message>>,
) -> anyhow::Result<()> {
    let mut data: HashMap<String, String> = HashMap::new();
    let mut waiting: BTreeMap<usize, (u64, Answer)> = BTreeMap::new();
    let mut next_tick = Instant::now() + TICK;
    loop {
        let first = match inputs.recv_timeout(next_tick.saturating_duration_since(Instant::now())) {
            Ok(input) => Some(input),
            Err(RecvTimeoutError::Timeout) => None,
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
        };
        // Everything that is already waiting shares one trip to the disk.
        for input in first.into_iter().chain(inputs.try_iter().take(1000)) {
            match input {
                Input::Letter(from, message) => node.receive(from, message),
                Input::Do(command, answer) => {
                    match node.propose(serde_json::to_string(&command)?) {
                        Some(number) => drop(waiting.insert(number, (node.term(), answer))),
                        None => drop(answer.send(Err(node.leader()))),
                    }
                }
                Input::Status(answer) => {
                    let leader = node.leader().map_or("nobody".into(), |id| id.to_string());
                    let _ = answer.send(format!(
                        "term {}, leader: {leader}, {} keys\n",
                        node.term(),
                        data.len()
                    ));
                }
            }
        }
        if Instant::now() >= next_tick {
            node.tick();
            next_tick = Instant::now() + TICK;
        }

        let output = node.output();
        if let Some(change) = &output.change {
            journal.save(change)?;
        }
        for (to, message) in output.send {
            let _ = post[&to].try_send(message); // too many on the way: a lost letter does no harm
        }
        for (number, entry) in (output.first..).zip(output.certain) {
            let value = match serde_json::from_str(&entry.command) {
                Ok(Command::Set { key, value }) => data.insert(key, value),
                Ok(Command::Get { key }) => data.get(&key).cloned(),
                Err(_) => None, // the empty entry of a new leader
            };
            if let Some((term, answer)) = waiting.remove(&number) {
                // Another term: another leader has put something else in our place.
                let _ =
                    answer.send(if term == entry.term { Ok(value) } else { Err(node.leader()) });
            }
        }
    }
}

/// Starts the node and gives the web service for it.
pub fn start(
    id: Id,
    addresses: BTreeMap<Id, String>,
    journal: std::path::PathBuf,
) -> anyhow::Result<Router> {
    let (journal, saved) = Journal::open(&journal)?;
    let others: Vec<Id> = addresses.keys().copied().filter(|&other| other != id).collect();
    let client = reqwest::Client::new();
    let mut post_boxes = HashMap::new();
    for &other in &others {
        let (sender, mut letters) = mpsc::channel::<Message>(100);
        post_boxes.insert(other, sender);
        let (client, url) = (client.clone(), format!("http://{}/raft", addresses[&other]));
        tokio::spawn(async move {
            while let Some(message) = letters.recv().await {
                let _ = client
                    .post(&url)
                    .json(&(id, message))
                    .timeout(Duration::from_millis(100))
                    .send()
                    .await;
            }
        });
    }
    let (inputs, receiver) = channel();
    let node = Node::new(id, others, saved, rand::random());
    std::thread::spawn(move || {
        if let Err(error) = run(node, journal, receiver, post_boxes) {
            eprintln!("node {id} gives up: {error:#}");
        }
        std::process::exit(1); // without the rules, nothing here may go on answering
    });
    Ok(Router::new()
        .route("/raft", post(letter))
        .route("/status", get(status))
        .route("/key/{key}", get(read).put(write))
        .with_state(Arc::new(Shared { addresses, inputs })))
}

async fn letter(State(shared): State<Arc<Shared>>, Json((from, message)): Json<(Id, Message)>) {
    let _ = shared.inputs.send(Input::Letter(from, message));
}

async fn status(State(shared): State<Arc<Shared>>) -> String {
    let (answer, answered) = oneshot::channel();
    let _ = shared.inputs.send(Input::Status(answer));
    answered.await.unwrap_or_default()
}

async fn read(State(shared): State<Arc<Shared>>, Path(key): Path<String>) -> Response {
    carry_out(&shared, &key, Command::Get { key: key.clone() }).await
}

async fn write(
    State(shared): State<Arc<Shared>>,
    Path(key): Path<String>,
    value: String,
) -> Response {
    carry_out(&shared, &key, Command::Set { key: key.clone(), value }).await
}

async fn carry_out(shared: &Shared, key: &str, command: Command) -> Response {
    let reading = matches!(command, Command::Get { .. });
    let (answer, answered) = oneshot::channel();
    let _ = shared.inputs.send(Input::Do(command, answer));
    match timeout(Duration::from_secs(1), answered).await {
        Ok(Ok(Ok(Some(value)))) if reading => format!("{value}\n").into_response(),
        Ok(Ok(Ok(None))) if reading => (StatusCode::NOT_FOUND, "not there\n").into_response(),
        Ok(Ok(Ok(_))) => "safe\n".into_response(),
        Ok(Ok(Err(Some(leader)))) => {
            Redirect::temporary(&format!("http://{}/key/{key}", shared.addresses[&leader]))
                .into_response()
        }
        Ok(Ok(Err(None))) => {
            (StatusCode::SERVICE_UNAVAILABLE, "nobody leads at the moment\n").into_response()
        }
        _ => (StatusCode::GATEWAY_TIMEOUT, "perhaps done, perhaps not\n").into_response(),
    }
}
```

- **`Get` goes through the log**, like a write. That looks wasteful. But imagine a leader on an island who does not know yet that the others have elected somebody new. From its memory, it would give old answers. Only a majority can confirm: you are still leading. (Real systems do it more cheaply: they ask the majority "am I still leading?" for many reads at once, without writing.)
- **A lost letter does no harm.** So `try_send`, and errors are ignored. The next heartbeat repeats everything. The whole protocol is **idempotent**.
- **307, "temporary redirect":** whoever asks the wrong one is sent on to the leader. `curl -L` follows by itself.
- **504, "perhaps done, perhaps not":** the honest answer after a time limit. The entry may still become certain later.

## Worked example

```rust title="src/main.rs"
use anyhow::Context;
use std::collections::BTreeMap;
use std::path::PathBuf;
use trio::{raft::Id, server};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let [id, addresses, journal] = arguments.as_slice() else {
        anyhow::bail!("usage: trio NUMBER ADDRESS,ADDRESS,ADDRESS JOURNAL");
    };
    let id: Id = id.parse().context("the number")?;
    let addresses: BTreeMap<Id, String> =
        (1..).zip(addresses.split(',').map(String::from)).collect();
    let own = addresses.get(&id).context("there is no address with this number")?;
    let listener = tokio::net::TcpListener::bind(own).await?;
    let app = server::start(id, addresses, PathBuf::from(journal))?;
    axum::serve(listener, app).await?;
    Ok(())
}
```

```bash
printf 'pub mod journal;\npub mod raft;\npub mod server;\n' > src/lib.rs
cargo build -q --release
```

Three nodes on one computer. We write through number 1, and read from number 2, whoever is leading. Then we shoot down the leader, and measure how long it takes until writing works again. `-m 1` gives up after one second.

```bash
A=127.0.0.1:8001,127.0.0.1:8002,127.0.0.1:8003
for i in 1 2 3; do target/release/trio $i $A node$i.journal 2> /dev/null & node[$i]=$!; done
sleep 1
for i in 1 2 3; do echo -n "$i: "; curl -s 127.0.0.1:800$i/status; done
echo -n "write: "; curl -sL -X PUT -d 280 127.0.0.1:8001/key/tea
echo -n "read:  "; curl -sL 127.0.0.1:8002/key/tea

leader=$(curl -s 127.0.0.1:8001/status | grep -o 'leader: .' | cut -c9)
other=$((leader % 3 + 1)); third=$((other % 3 + 1))
echo "--- shooting down number $leader"
kill -9 ${node[$leader]}; wait ${node[$leader]} 2> /dev/null
start=$(date +%s%N)
until curl -sL -m 1 -X PUT -d 290 127.0.0.1:800$other/key/tea | grep -q safe; do sleep 0.01; done
echo "writing works again after $(( ($(date +%s%N) - start) / 1000000 )) ms"
echo -n "$other: "; curl -s 127.0.0.1:800$other/status

echo "--- and one more: $third"
kill -9 ${node[$third]}; wait ${node[$third]} 2> /dev/null
sleep 0.5
curl -sL -m 3 -X PUT -d 300 127.0.0.1:800$other/key/tea

echo "--- number $leader comes back"
target/release/trio $leader $A node$leader.journal 2> /dev/null &
sleep 1
echo -n "read:  "; curl -sL 127.0.0.1:800$leader/key/tea
kill $(jobs -p)
```

```text title="Example run"
1: term 1, leader: 1, 0 keys
2: term 1, leader: 1, 0 keys
3: term 1, leader: 1, 0 keys
write: safe
read:  280
--- shooting down number 1
writing works again after 250 ms
2: term 2, leader: 2, 1 keys
--- and one more: 3
perhaps done, perhaps not
--- number 1 comes back
read:  300
```

Read it like a story. The leader dies, and less than half a second later, writing works again. Nobody has phoned anybody at night. Then only one of three is left, and it does the hard thing: it **refuses**. Finally, the first one comes back with an old book, gets what is missing from the last survivor, and knows the right value.

(What is the value at the end, 290 or 300? If the survivor still thought itself the leader when `300` came in, it had already written it down: "perhaps done". Now there is a majority again, and it has become certain. Both are correct. Your client was told so honestly.)

**What you should remember:** Two majorities always overlap, the rest follows from this. One leader per term, one vote per term, and both on the disk. Certain is what a majority has. Write the rules without the world, and then let the world go wild in tests.

## Demo lab

Three places in `src/raft.rs` are empty: the answer to `Elect`, the two arms of `Append`, and `count`. The simulation is complete.

```bash norun
./55-replicated-store/setup.sh
cd ~/rust-labs/55-replicated-store
cargo test
```

Do it in this order: `Elect`, then `one_leader_and_everybody_has_everything` still fails, but with "nobody ..." less. Then `Append`, then `count`. If a story ends badly, you see its seed. Set `0..600` to only this number, print in `with` what happens, and read it like a crime novel.

## Exercises

### Recall

1. Why are four nodes no better than three?
2. What must be on the disk before a node answers?
3. Why does each new leader write an empty entry?

<details>
<summary>Solutions</summary>

1. The majority of 4 is 3, so only one may fail, as with 3. But there is one more that can break.
2. The term, whom it voted for in this term, and all entries that it confirms.
3. It may count only entries of its own term. Once the empty one is certain, all before it are certain too, and can be carried out.

</details>

### Apply

1. Add `Delete { key }` to the commands. Which files do you have to change?
2. Print in the simulation how many ticks each election took, and compare `PATIENCE` 15..30 with 15..17.
3. Add another accident to the simulation: letters arrive **twice**.

<details>
<summary>Solutions</summary>

1. Only `server.rs`: a variant in `Command`, an arm in `run` (`data.remove(&key)`), a route `delete(...)`. The rules in `raft.rs` do not know what a command means. That is the point.
2. With 15..17, several stand for election at the same moment very often, the votes are split, and it takes several terms. Randomness is not decoration here.
3. In `with`: `if self.rng.random_range(0..100) < 5 { self.letters.push((time + 3, id, to, message.clone())) }`. All sentences must still hold, since real networks do that as well.

</details>

### Troubleshoot

1. An etcd log says every few minutes: "leader changed". The network is fine, but the disks are at 100 %. How are the two connected?
2. A node had to be set up anew after a disk fault. The colleague started it with an empty folder and the **same** number. What can happen?
3. Two data centres, two nodes in one, one in the other. The first data centre fails. What now?

<details>
<summary>Solutions</summary>

1. The leader has to save before it sends. If a `sync` takes 300 ms, the heartbeat comes too late, and the others lose patience. That is why etcd wants fast disks of its own.
2. It has forgotten whom it voted for, and what it had confirmed. A majority that relied on it is none any more: certain things can disappear. Right: remove the old node from the group, and add a new one with a **new** number.
3. One of three is no majority: everything stands still, until somebody decides by hand. For the failure of a whole data centre, you need **three** places. The third one can be small.

</details>

### Design

1. The log grows for ever. What do you do?
2. A client gets no answer to `INCR`, and repeats it. How do you avoid counting twice?
3. How would you distribute 10 TB over 30 computers?

<details>
<summary>Solutions</summary>

1. **Snapshots:** save the state of the `HashMap` together with the number and term of the last entry in it, then throw away the log up to there. Whoever is so far behind that the entries are gone gets the snapshot (another kind of message). From now on, the log no longer begins with number 1, so all indices need an offset.
2. The client gives each command a number of its own, and the state machine remembers the last number and result **per client**, in the log order. A repetition gets the old result. Important: the memory of it belongs into the replicated state, otherwise the next leader does not know it.
3. Many small Raft groups instead of a large one: divide the keys into ranges of about 100 MB, and each range is a group of three nodes. A node takes part in thousands of groups. CockroachDB and TiKV (in Rust!) are built in this way. Difficult: changes across several ranges.

</details>

## Break-fix scenario

Time limit: 40 minutes. `./55-replicated-store/break.sh`, then `~/rust-labs/55-replicated-store-broken`.

**The message:** "After the maintenance night, in which all three computers were restarted one after the other, the cash register shows a different turnover, depending on whom we ask. The log of the elections shows something impossible: two leaders in the same term."

<details>
<summary>Solution</summary>

1. `cargo test` shows both: "two leaders in term ..." and "... tells another story". Take the smaller complaint first: two leaders.
2. A vote is given in the arm `Elect`. `self.saved.vote = Some(from)` is there, but no `mark` afterwards. So `output` contains no change, and the vote never reaches the disk. After a restart, the same node votes again in the same term. Repair: `self.mark(self.saved.log.len())`.
3. Test again. "tells another story" remains. In the same arm, only the **length** of the logs is compared: `last >= mine.1`. A node that has written much on an island has a long log with a lot of uncertain things, wins the election, and overwrites what was already certain. Repair: `(last_term, last) >= mine`, first the term, then the length. Tuples are compared in this order.
4. Lesson: both lines look harmless, and both are "practically never" wrong. A maintenance night is exactly the time at which "practically never" happens.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 8 of 10. Explain any wrong answer to yourself before you continue.

```quiz
? How many of 7 nodes form a majority?
= 4 | four
! So 3 may fail.

? What is it called when both halves of a cluster think they are in charge?
= split brain | Split brain | split-brain
! A majority prevents it, because there can't be two of them.

? Why is the time until an election random?
+ So that not all stand for election at the same time
- To confuse attackers
- To save electricity
! Otherwise, the votes would be split again and again.

? When may the leader tell the client "safe"?
- As soon as it has written the entry itself
+ As soon as a majority has the entry on the disk
- When all nodes have it
! Waiting for all would mean: one failure stops everything.

? A node hears of a higher term. What does it do?
+ Becomes a follower at once
- Ignores it if it is the leader
- Begins an even higher term
! In this way, an old leader learns that it has been replaced.

? Whom does a node give its vote to?
- Always the one who asks first
+ The first one who asks and whose log is at least as up to date
- The one with the longest log
! First the term of the last entry counts, then the length.

? What is the style called in which the rules contain no network, no disk and no clock?
= sans I/O | sans io | sans-io | sans-I/O | Sans I/O
! That makes it possible to simulate the whole world in a test.

? Why does reading go through the majority as well?
- Because reading is slow
+ Because the leader might have been replaced without knowing it
- Because the data are only on the other nodes
! Otherwise it would give old answers from its island.

? The simulation finds no fault. What should you do first?
- Publish
+ Build in a known mistake and see whether it is found
- Take more nodes
! A test that has never failed proves little.

? One of three nodes is left. What does it do with a write?
- It accepts it and tells the others later
+ It does not confirm it
- It deletes the log
! One of three is no majority.
```

## Common mistakes

- Answering before `sync`.
- Counting entries of older terms.
- Letting the leader answer reads from memory, without asking the majority.
- Spreading an even number of nodes over two places.
- Taking the clock of the computers for decisions between them. They are never the same. Terms and numbers are.
- Writing your own Raft for production. See below.

## In production

You have now written one, so you know why you'd rather take one that has had ten years of simulated accidents: the crates `openraft` and `raft` (from TiKV, sans I/O as well), or simply **etcd**, Consul, or a database that has it built in, such as CockroachDB.

What ours lacks: snapshots, adding and removing nodes while it is running, a round of questions before an election (*pre-vote*, so that a node from an island does not depose a healthy leader), and cheap reads.

And what it costs: each write needs a trip through the network and two `sync`. Within a data centre that is 1 ms, between continents 100 ms. For orders, that's fine. For counting clicks, it is too expensive. The rule: put **little** and **important** things in there, such as who is responsible for what. The mass goes somewhere else.

The hardest tester in the world is called **Jepsen**. Kyle Kingsbury has been checking databases with it for years, and has found errors in nearly all of them. His reports are the best crime novels of computing.

## The same idea in other languages

| Language | What it looks like there |
| --- | --- |
| Go | `etcd/raft` is the model for the whole world, and also sans I/O. See [consensus in Go](/programming/go/44-consensus/) |
| Python | Rather use one than write one: locks and leaders with etcd or PostgreSQL, see [Several machines](/programming/python/44-several-machines/) |
| TLA+ | Not a programming language, but one for rules. The authors of Raft have written it down in there, and checked it by computer |

## Oral questions

1. Why are two computers not enough? Explain it with the croissants. (See [Why copying is not enough](#why-copying-is-not-enough))
2. How does an election proceed, and what can go wrong? ([Terms and elections](#terms-and-elections))
3. How does the leader find out where a follower's log differs? ([The log](#the-log))
4. When is an entry certain, and what is the trap? ([When is something certain?](#when-is-something-certain))
5. What does "sans I/O" bring for testing? ([The rules in Rust](#the-rules-in-rust), [A world full of misfortune](#a-world-full-of-misfortune))

## Cheat sheet

| Word | Meaning |
| --- | --- |
| Majority of n | `n / 2 + 1` |
| Term | Period of office. Higher wins, always |
| Vote | One per term, saved before the answer |
| Up to date | `(last_term, last) >= mine` |
| Append | "After `before` from `before_term` comes ..." |
| Certain | On a majority, **and** in the own term |
| Order | save, send, carry out |
| Heartbeat, patience | 50 ms, 150 to 300 ms at random |

## Primary sources

- [Ongaro and Ousterhout: In Search of an Understandable Consensus Algorithm](https://raft.github.io/raft.pdf), 18 pages, worth reading
- [raft.github.io](https://raft.github.io/), with a Raft that you can play with
- [GitHub: October 21 post-incident analysis](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/)
- [Jepsen, the analyses](https://jepsen.io/analyses)
- [openraft](https://docs.rs/openraft) and [the crate raft](https://docs.rs/raft)

```next
win You have built what stands at the bottom of every Kubernetes: several computers that agree, even while one of them is on fire. And a world in which you can burn them down 600 times in a few seconds.
hook 3 January, 3:00 in the night. The monthly statement for forty cafés is to be calculated, sent and filed. At 3:07 the computer restarts. In the morning, 23 cafés have a statement. Four have two. "And the others?", asks Mira. Nobody knows. It doesn't stand anywhere.
/programming/rust/56-job-system/ | A job system
```
