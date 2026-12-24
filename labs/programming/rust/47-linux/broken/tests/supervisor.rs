use linux::Supervisor;
use std::sync::{Mutex, MutexGuard};
use std::time::Duration;

/// `waitpid` for any child concerns the whole process. So only one test at a time.
fn alone() -> MutexGuard<'static, ()> {
    static LOCK: Mutex<()> = Mutex::new(());
    LOCK.lock().unwrap_or_else(|e| e.into_inner())
}

fn wait() {
    std::thread::sleep(Duration::from_millis(200));
}

#[test]
fn a_finished_worker_stays_finished() {
    let _alone = alone();
    let mut all = Supervisor::default();
    all.start("report", "exit 0").unwrap();
    wait();
    all.look_after().unwrap();
    assert_eq!((all.running(), all.restarts.len()), (0, 0));
}

#[test]
fn three_crash_at_the_same_time() {
    let _alone = alone();
    let mut all = Supervisor::default();
    for name in ["Ada", "Ben", "Zoë"] {
        all.start(name, "exit 1").unwrap();
    }
    wait();
    // Signals of the same kind are not counted: for three children, one may arrive.
    all.look_after().unwrap();
    assert_eq!(all.restarts.len(), 3);
    assert_eq!(all.running(), 3);
}

#[test]
fn killed_by_a_signal() {
    let _alone = alone();
    let mut all = Supervisor::default();
    // As if the kernel had killed it because of too much memory.
    all.start("Ada", "kill -9 $$").unwrap();
    wait();
    all.look_after().unwrap();
    assert_eq!(all.restarts.get("Ada"), Some(&1));
}
