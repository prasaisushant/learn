use rand::seq::IndexedRandom;
use std::net::SocketAddr;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::{Arc, Mutex};

/// So many failures in a row, and a backend is out.
const FALL: u32 = 3;
/// So many successes in a row, and it is in again.
const RISE: u32 = 2;

struct Health {
    up: bool,
    /// Reports in a row that contradict `up`.
    against: u32,
}

pub struct Backend {
    pub address: SocketAddr,
    active: AtomicUsize,
    health: Mutex<Health>,
}

impl Backend {
    fn new(address: SocketAddr) -> Arc<Self> {
        let health = Mutex::new(Health {
            up: true,
            against: 0,
        });
        Arc::new(Backend {
            address,
            active: AtomicUsize::new(0),
            health,
        })
    }

    pub fn active(&self) -> usize {
        self.active.load(Relaxed)
    }

    pub fn is_up(&self) -> bool {
        self.health.lock().unwrap().up
    }

    /// Something has worked with this backend, or has not.
    pub fn report(&self, ok: bool) {
        let mut health = self.health.lock().unwrap();
        if ok == health.up {
            health.against = 0;
            return;
        }
        health.against += 1;
        if health.against >= if health.up { FALL } else { RISE } {
            *health = Health { up: ok, against: 0 };
            tracing::warn!(backend = %self.address, up = ok, "changed");
        }
    }
}

/// One request that is with a backend right now. Counts itself out when it is dropped.
pub struct Lease(Arc<Backend>);

impl Lease {
    fn new(backend: &Arc<Backend>) -> Self {
        backend.active.fetch_add(1, Relaxed);
        Lease(backend.clone())
    }

    pub fn backend(&self) -> &Arc<Backend> {
        &self.0
    }
}

impl Drop for Lease {
    fn drop(&mut self) {
        self.0.active.fetch_sub(1, Relaxed);
    }
}

pub struct Pool {
    backends: Vec<Arc<Backend>>,
}

impl Pool {
    /// Backends that were already in the old pool keep their numbers and their health.
    pub fn new(addresses: &[SocketAddr], old: Option<&Pool>) -> Self {
        let known = |address| old?.backends.iter().find(|b| b.address == address).cloned();
        let backends = addresses
            .iter()
            .map(|&a| known(a).unwrap_or_else(|| Backend::new(a)))
            .collect();
        Pool { backends }
    }

    pub fn backends(&self) -> &[Arc<Backend>] {
        &self.backends
    }

    /// Two at random, and of these the one with less to do.
    pub fn pick(&self, not: Option<SocketAddr>) -> Option<Lease> {
        let others = || self.backends.iter().filter(|b| Some(b.address) != not);
        let mut choice: Vec<_> = others().filter(|b| b.is_up()).collect();
        if choice.is_empty() {
            // Everybody ill at the same time? Then rather the check is ill.
            choice = others().collect();
        }
        let two = choice.sample(&mut rand::rng(), 2);
        two.min_by_key(|b| b.active()).map(|b| Lease::new(b))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pool(count: u16) -> Pool {
        let addresses: Vec<_> = (1..=count)
            .map(|port| SocketAddr::from(([127, 0, 0, 1], port)))
            .collect();
        Pool::new(&addresses, None)
    }

    #[test]
    fn the_one_with_less_to_do_gets_it() {
        let pool = pool(2);
        let leases: Vec<_> = (0..10).map(|_| pool.pick(None).unwrap()).collect();
        assert_eq!(
            pool.backends()
                .iter()
                .map(|b| b.active())
                .collect::<Vec<_>>(),
            [5, 5]
        );
        drop(leases);
        assert_eq!(
            pool.backends()
                .iter()
                .map(|b| b.active())
                .collect::<Vec<_>>(),
            [0, 0]
        );
    }

    #[test]
    fn out_after_three_and_in_after_two() {
        let pool = pool(1);
        let backend = &pool.backends()[0];
        let mut seen = vec![];
        for ok in [
            false, false, true, false, false, false, true, false, true, true,
        ] {
            backend.report(ok);
            seen.push(if backend.is_up() { '+' } else { '-' });
        }
        assert_eq!(String::from_iter(seen), "+++++----+");
    }

    #[test]
    fn a_reload_keeps_health_and_numbers() {
        let old = pool(2);
        let lease = old.pick(None).unwrap();
        let busy = lease.backend().address;
        (0..3).for_each(|_| lease.backend().report(false));
        let new = Pool::new(&[busy], Some(&old));
        assert!(!new.backends()[0].is_up());
        drop(lease);
        assert_eq!(new.backends()[0].active(), 0);
    }
}
