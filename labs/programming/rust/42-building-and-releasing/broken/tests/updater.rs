use std::fs;
use std::path::PathBuf;
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{Mutex, MutexGuard, PoisonError};
use std::time::{Duration, Instant};
use updater::{Store, UpdateError, checksum};

/// One test after the other: while one thread writes a program and another one starts one,
/// Linux may say "text file busy".
static ALONE: Mutex<()> = Mutex::new(());

fn store(name: &str) -> (Store, PathBuf, MutexGuard<'static, ()>) {
    let alone = ALONE.lock().unwrap_or_else(PoisonError::into_inner);
    let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name);
    let _ = fs::remove_dir_all(&dir);
    let store = Store::open(&dir, Duration::from_millis(500)).unwrap();
    (store, dir, alone)
}

fn good(version: &str) -> Vec<u8> {
    format!("#!/bin/sh\necho till {version}\n").into_bytes()
}

fn install(store: &Store, version: &str, program: &[u8]) -> Result<(), UpdateError> {
    store.install(version, program, &checksum(program))
}

#[test]
fn install_two_and_go_back() {
    let (store, dir, _alone) = store("normal");
    assert_eq!(store.current(), None);
    assert!(matches!(store.go_back(), Err(UpdateError::NothingBefore)));
    install(&store, "1.0.0", &good("1.0.0")).unwrap();
    install(&store, "1.1.0", &good("1.1.0")).unwrap();
    assert_eq!(store.current().as_deref(), Some("1.1.0"));
    let said = Command::new(dir.join("current")).output().unwrap().stdout;
    assert_eq!(said, b"till 1.1.0\n");
    store.go_back().unwrap();
    assert_eq!(store.current().as_deref(), Some("1.0.0"));
}

#[test]
fn damaged_files_are_refused() {
    let (store, dir, _alone) = store("damaged");
    install(&store, "1.0.0", &good("1.0.0")).unwrap();
    let mut program = good("1.1.0");
    let sha256 = checksum(&program);
    program.truncate(12);
    let result = store.install("1.1.0", &program, &sha256);
    assert!(matches!(result, Err(UpdateError::Checksum)), "{result:?}");
    assert_eq!(store.current().as_deref(), Some("1.0.0"));
    assert!(!dir.join("versions/1.1.0").exists());
}

#[test]
fn versions_that_do_not_work_are_refused() {
    let (store, dir, _alone) = store("bad");
    install(&store, "1.0.0", &good("1.0.0")).unwrap();
    for program in [
        &b"#!/bin/sh\nexit 1\n"[..],
        b"#!/bin/sh\nkill -SEGV $$\n",
        b"#!/no/such/shell\n",
        b"#!/bin/sh\necho till 9.9.9\n",
    ] {
        let result = install(&store, "1.1.0", program);
        assert!(matches!(result, Err(UpdateError::Trial(_))), "{result:?}");
        assert_eq!(store.current().as_deref(), Some("1.0.0"));
        assert!(!dir.join("versions/1.1.0").exists());
    }
}

#[test]
fn a_hanging_version_is_refused() {
    let (store, _dir, _alone) = store("hanging");
    let start = Instant::now();
    let result = install(&store, "1.1.0", b"#!/bin/sh\nexec sleep 5\n");
    assert!(matches!(result, Err(UpdateError::Trial(_))), "{result:?}");
    assert!(
        start.elapsed() < Duration::from_secs(3),
        "{:?}",
        start.elapsed()
    );
}

/// Somebody looks at the link all the time. It must never be missing.
#[test]
fn there_is_always_a_current_version() {
    let (store, dir, _alone) = store("always");
    install(&store, "1.0.0", &good("1.0.0")).unwrap();
    install(&store, "1.1.0", &good("1.1.0")).unwrap();
    let stop = AtomicBool::new(false);
    let missing = std::thread::scope(|s| {
        let watcher = s.spawn(|| {
            let mut missing = 0;
            while !stop.load(Relaxed) {
                missing += u32::from(!dir.join("current").exists());
            }
            missing
        });
        for _ in 0..3000 {
            store.go_back().unwrap();
        }
        stop.store(true, Relaxed);
        watcher.join().unwrap()
    });
    assert_eq!(missing, 0, "the link was gone for a moment");
}
