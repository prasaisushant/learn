use starts::{Watcher, text};
use std::path::PathBuf;
use std::process::Command;

/// Our small program under another name, so that the tests do not disturb each other.
fn program(name: &str) -> PathBuf {
    let path = std::env::temp_dir().join(format!("{name}-{}", std::process::id()));
    std::fs::copy(env!("CARGO_BIN_EXE_cup"), &path).unwrap();
    path
}

#[test]
fn reports_name_and_process_number() {
    let path = program("tea");
    let mut watcher = Watcher::new().unwrap();
    let mut child = Command::new(&path).spawn().unwrap();
    child.wait().unwrap();
    let starts = watcher.new_starts().unwrap();
    std::fs::remove_file(&path).unwrap();
    let ours = starts.iter().find(|start| start.pid == child.id());
    let ours = ours.unwrap_or_else(|| panic!("{} was not reported, only {starts:?}", child.id()));
    assert_eq!(
        text(&ours.name),
        path.file_name().unwrap().to_str().unwrap()
    );
}

#[test]
fn counts_on_all_cores() {
    let path = program("latte");
    let watcher = Watcher::new().unwrap();
    std::thread::scope(|scope| {
        for _ in 0..4 {
            scope.spawn(|| {
                for _ in 0..25 {
                    assert!(Command::new(&path).status().unwrap().success());
                }
            });
        }
    });
    let counts = watcher.counts().unwrap();
    std::fs::remove_file(&path).unwrap();
    assert_eq!(
        counts.get(path.file_name().unwrap().to_str().unwrap()),
        Some(&100),
        "{counts:?}"
    );
}
