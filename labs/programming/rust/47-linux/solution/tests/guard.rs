use std::process::Command;
use std::time::{Duration, Instant};

/// Runs `guard` with the options, and in it a shell with the script. Gives back code, output and time.
fn guard(options: &[&str], script: &str) -> (i32, String, Duration) {
    let start = Instant::now();
    let output = Command::new(env!("CARGO_BIN_EXE_guard"))
        .args(options)
        .args(["--", "sh", "-c", script])
        .output()
        .unwrap();
    let text = String::from_utf8_lossy(&output.stdout).trim().to_string();
    (
        output.status.code().expect("guard itself was killed"),
        text,
        start.elapsed(),
    )
}

#[test]
fn passes_on_the_exit_code() {
    assert_eq!(guard(&[], "echo hello; exit 3").0, 3);
    assert_eq!(guard(&["--time", "5"], "echo hello").1, "hello");
}

#[test]
fn killed_by_a_signal() {
    assert_eq!(guard(&["--time", "5"], "kill -9 $$").0, 137);
}

#[test]
fn time_is_up() {
    let (code, text, time) = guard(
        &["--time", "0.3"],
        "trap 'echo tidying; exit 0' TERM; for i in $(seq 60); do sleep 0.05; done",
    );
    assert_eq!((code, text.as_str()), (124, "tidying"));
    assert!(
        time < Duration::from_millis(900),
        "{time:?}: do not wait for the whole grace period"
    );
}

#[test]
fn a_stubborn_program_is_killed() {
    let (code, _, time) = guard(
        &["--time", "0.2", "--grace", "0.2"],
        "trap '' TERM; for i in $(seq 60); do sleep 0.05; done",
    );
    assert_eq!(code, 124);
    assert!(time < Duration::from_secs(2), "{time:?}");
}

#[test]
fn children_do_not_stay_behind() {
    let (_, pid, _) = guard(
        &["--time", "0.2"],
        "sleep 4 >/dev/null 2>&1 & echo $!; wait",
    );
    std::thread::sleep(Duration::from_millis(100));
    let status = std::fs::read_to_string(format!("/proc/{pid}/status")).unwrap_or_default();
    // Gone, or a zombie that process 1 has not cleared away yet.
    assert!(
        status.is_empty() || status.contains("Z (zombie)"),
        "the sleep is still running"
    );
}

#[test]
fn limits_the_open_files() {
    assert_eq!(guard(&["--files", "32"], "ulimit -n").1, "32");
}

#[test]
fn an_unknown_program() {
    let status = Command::new(env!("CARGO_BIN_EXE_guard"))
        .args(["--", "no-such-program"])
        .status()
        .unwrap();
    assert_eq!(status.code(), Some(127));
}
