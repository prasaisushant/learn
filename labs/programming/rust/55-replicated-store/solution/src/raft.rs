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
