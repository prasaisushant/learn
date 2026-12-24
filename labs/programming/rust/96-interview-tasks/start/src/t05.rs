use std::collections::HashMap;
use std::hash::Hash;

/// Keeps at most `limit` values. If it is full, the one that was not used for the longest time goes.
pub struct Cache<K, V> {
    values: HashMap<K, V>, // and whatever else you need
}

impl<K: Hash + Eq + Clone, V> Cache<K, V> {
    pub fn new(limit: usize) -> Self {
        todo!()
    }

    /// Reading counts as using.
    pub fn get(&mut self, key: &K) -> Option<&V> {
        todo!()
    }

    pub fn put(&mut self, key: K, value: V) {
        todo!()
    }

    pub fn len(&self) -> usize {
        todo!()
    }

    pub fn is_empty(&self) -> bool {
        self.values.is_empty()
    }
}
