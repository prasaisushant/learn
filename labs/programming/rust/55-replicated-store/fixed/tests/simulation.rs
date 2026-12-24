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
