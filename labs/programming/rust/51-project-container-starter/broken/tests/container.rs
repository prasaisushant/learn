//! Needs root and `busybox-static`.

use std::os::unix::fs::symlink;
use std::path::PathBuf;
use std::process::Command;
use std::sync::OnceLock;

/// A tiny image: one program that can do the work of 300.
fn image() -> &'static PathBuf {
    static IMAGE: OnceLock<PathBuf> = OnceLock::new();
    IMAGE.get_or_init(|| {
        let image = std::env::temp_dir().join("mug-test-image");
        let _ = std::fs::remove_dir_all(&image);
        std::fs::create_dir_all(image.join("bin")).unwrap();
        std::fs::copy("/bin/busybox", image.join("bin/busybox"))
            .expect("sudo apt install busybox-static");
        for name in [
            "sh", "ls", "ps", "ip", "wc", "cat", "sleep", "hostname", "mount", "grep", "head",
            "tail",
        ] {
            symlink("busybox", image.join("bin").join(name)).unwrap();
        }
        image
    })
}

/// Runs a script in the container. Gives back the exit code, and everything that was printed.
fn mug(options: &[&str], script: &str) -> (i32, String) {
    let output = Command::new(env!("CARGO_BIN_EXE_mug"))
        .arg("run")
        .args(options)
        .arg(image())
        .args(["--", "sh", "-c", script])
        .output()
        .unwrap();
    let text = [output.stdout, output.stderr].concat();
    (
        output.status.code().unwrap(),
        String::from_utf8_lossy(&text).trim().to_string(),
    )
}

#[test]
fn a_world_of_its_own() {
    assert_eq!(
        mug(&["--name", "bruna"], "hostname; echo $$"),
        (0, "bruna\n1".into())
    );
    assert_eq!(
        mug(&[], "ip -o link | wc -l").1,
        "1",
        "only the inner network card"
    );
    let processes = mug(&[], "ls /proc | grep -c '^[0-9]'").1;
    assert!(
        processes.parse::<u32>().unwrap() < 6,
        "{processes} processes are visible"
    );
}

#[test]
fn only_the_image_is_visible() {
    assert_eq!(mug(&[], "ls -A /").1, "bin\ndev\nproc\ntmp");
}

#[test]
fn changes_do_not_reach_the_image() {
    assert_eq!(
        mug(&[], "echo hello > /note; cat /note"),
        (0, "hello".into())
    );
    assert!(!image().join("note").exists());
    assert_eq!(mug(&[], "cat /note").0, 1);
}

#[test]
fn exit_codes_like_docker() {
    assert_eq!(mug(&[], "exit 7").0, 7);
    let code = |program: &str| {
        let mut command = Command::new(env!("CARGO_BIN_EXE_mug"));
        command
            .arg("run")
            .arg(image())
            .arg("--")
            .arg(program)
            .output()
            .unwrap()
            .status
            .code()
    };
    assert_eq!(code("no-such-program"), Some(125));
}

#[test]
fn root_inside_is_not_root_outside() {
    assert_eq!(
        mug(&[], "grep CapEff /proc/self/status").1,
        "CapEff:\t00000000000000eb"
    );
    assert_ne!(mug(&[], "mount -t tmpfs none /tmp").0, 0);
    assert_ne!(mug(&[], "echo 0 > /proc/sys/vm/swappiness").0, 0);
}

#[test]
fn nothing_is_left_behind() {
    mug(&["--name", "guest"], "true");
    let left = std::fs::read_dir("/run/mug").unwrap().flatten();
    let left: Vec<_> = left
        .map(|e| e.file_name())
        .filter(|n| n.to_string_lossy().starts_with("guest-"))
        .collect();
    assert!(left.is_empty(), "{left:?}");
}

#[test]
fn limits() {
    if !std::path::Path::new("/sys/fs/cgroup/cgroup.controllers").exists() {
        eprintln!("skipped: this computer has no cgroup version 2");
        return;
    }
    // `tail` has to remember everything, because there is no line break.
    let (code, text) = mug(&["--memory", "20M"], "tail /dev/zero");
    assert_eq!(code, 137, "{text}");
    assert!(text.contains("more than 20M memory"), "{text}");
    let (_, text) = mug(
        &["--pids", "5"],
        "for i in 1 2 3 4 5 6 7 8; do sleep 1 & done; wait",
    );
    assert!(text.contains("can't fork"), "{text}");
}
