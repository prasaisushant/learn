use std::collections::{BTreeMap, HashMap};
use std::hash::Hash;

/// Keeps at most `limit` values. If it is full, the one that was not used for the longest time goes.
pub struct Cache<K, V> {
    limit: usize,
    clock: u64,
    values: HashMap<K, (u64, V)>,
    by_age: BTreeMap<u64, K>,
}

impl<K: Hash + Eq + Clone, V> Cache<K, V> {
    pub fn new(limit: usize) -> Self {
        Cache { limit, clock: 0, values: HashMap::new(), by_age: BTreeMap::new() }
    }

    /// Reading counts as using.
    pub fn get(&mut self, key: &K) -> Option<&V> {
        let (used, value) = self.values.get_mut(key)?;
        let key = self.by_age.remove(used)?;
        self.clock += 1;
        *used = self.clock;
        self.by_age.insert(self.clock, key);
        Some(value)
    }

    pub fn put(&mut self, key: K, value: V) {
        if self.limit == 0 {
            return;
        }
        self.clock += 1;
        if let Some((used, _)) = self.values.insert(key.clone(), (self.clock, value)) {
            self.by_age.remove(&used);
        }
        self.by_age.insert(self.clock, key);
        if self.values.len() > self.limit
            && let Some((_, oldest)) = self.by_age.pop_first()
        {
            self.values.remove(&oldest);
        }
    }

    pub fn len(&self) -> usize {
        self.values.len()
    }

    pub fn is_empty(&self) -> bool {
        self.values.is_empty()
    }
}
