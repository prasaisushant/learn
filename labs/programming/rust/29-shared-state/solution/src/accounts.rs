use std::sync::{Mutex, MutexGuard};

#[derive(Debug, PartialEq)]
pub enum Problem {
    NoSuchAccount,
    TooLittle,
}

/// One lock for all accounts: `total` must never see half a transfer.
pub struct Accounts {
    cents: Mutex<Vec<u32>>,
}

impl Accounts {
    pub fn new(n: usize) -> Self {
        Self {
            cents: Mutex::new(vec![0; n]),
        }
    }

    fn lock(&self) -> MutexGuard<'_, Vec<u32>> {
        self.cents.lock().expect("nobody panics with this lock")
    }

    pub fn pay_in(&self, account: usize, cents: u32) -> Result<(), Problem> {
        let mut all = self.lock();
        let balance = all.get_mut(account).ok_or(Problem::NoSuchAccount)?;
        *balance += cents;
        Ok(())
    }

    pub fn balance(&self, account: usize) -> Result<u32, Problem> {
        self.lock()
            .get(account)
            .copied()
            .ok_or(Problem::NoSuchAccount)
    }

    pub fn total(&self) -> u64 {
        self.lock().iter().map(|c| u64::from(*c)).sum()
    }

    pub fn transfer(&self, from: usize, to: usize, cents: u32) -> Result<(), Problem> {
        let mut all = self.lock();
        // First all checks, then all changes.
        let balance = all.get(from).ok_or(Problem::NoSuchAccount)?;
        let left = balance.checked_sub(cents).ok_or(Problem::TooLittle)?;
        if to >= all.len() {
            return Err(Problem::NoSuchAccount);
        }
        all[from] = left;
        all[to] += cents;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::thread;

    #[test]
    fn everything_or_nothing() {
        let accounts = Accounts::new(2);
        assert_eq!(accounts.pay_in(0, 500), Ok(()));
        assert_eq!(accounts.pay_in(7, 500), Err(Problem::NoSuchAccount));
        assert_eq!(accounts.transfer(0, 1, 200), Ok(()));
        assert_eq!(accounts.transfer(0, 1, 301), Err(Problem::TooLittle));
        assert_eq!(accounts.transfer(0, 9, 100), Err(Problem::NoSuchAccount));
        assert_eq!(accounts.transfer(9, 0, 100), Err(Problem::NoSuchAccount));
        assert_eq!(accounts.transfer(0, 0, 300), Ok(()));
        assert_eq!(
            (accounts.balance(0), accounts.balance(1)),
            (Ok(300), Ok(200))
        );
        assert_eq!(accounts.balance(2), Err(Problem::NoSuchAccount));
    }

    #[test]
    fn no_cent_is_lost() {
        let accounts = Accounts::new(4);
        for account in 0..4 {
            accounts.pay_in(account, 1_000).expect("exists");
        }
        thread::scope(|s| {
            for n in 0..8 {
                let accounts = &accounts;
                s.spawn(move || {
                    for i in 0..20_000 {
                        let (from, to) = ((n + i) % 4, (n + 3 * i + 1) % 4);
                        let _ = accounts.transfer(from, to, (i % 700) as u32);
                    }
                });
            }
            for _ in 0..5_000 {
                assert_eq!(accounts.total(), 4_000, "somebody saw half a transfer");
            }
        });
        assert_eq!(accounts.total(), 4_000);
    }
}
