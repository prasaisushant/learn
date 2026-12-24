use names::Names;
use std::fs::File;
use std::sync::{Mutex, MutexGuard};

/// The program counts for the whole process. So only one test at a time.
fn alone() -> MutexGuard<'static, ()> {
    static LOCK: Mutex<()> = Mutex::new(());
    LOCK.lock().unwrap_or_else(|e| e.into_inner())
}

fn watch() -> Names {
    // `{:#}` shows the whole chain of causes, also the message of the verifier.
    Names::watch(std::process::id()).unwrap_or_else(|e| panic!("{e:#}"))
}

#[test]
fn lengths_of_the_names() {
    let _alone = alone();
    let names = watch();
    let _ = File::open("/no/such/file"); // 13 characters
    let _ = File::open(format!("/{}", "x".repeat(200)));
    assert_eq!(names.with_length(13).unwrap(), 1);
    assert_eq!(names.with_length(201).unwrap(), 1);
}

#[test]
fn four_threads_at_the_same_time() {
    let _alone = alone();
    let names = watch();
    std::thread::scope(|scope| {
        for _ in 0..4 {
            scope.spawn(|| {
                for _ in 0..50_000 {
                    let _ = File::open("/no/such/file");
                }
            });
        }
    });
    let opened = names.opened().unwrap();
    // The standard library may open a few files of its own when it starts the threads.
    assert!((200_000..200_020).contains(&opened), "{opened} were counted instead of 200000");
}
