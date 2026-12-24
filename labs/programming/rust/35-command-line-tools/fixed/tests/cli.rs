use std::fs::{self, File};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};

/// A stock file of its own for each test.
fn stock_file(name: &str, text: &str) -> PathBuf {
    let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name);
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).unwrap();
    let file = dir.join("stock.txt");
    fs::write(&file, text).unwrap();
    file
}

fn stock(file: &Path, args: &[&str]) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_stock"));
    command.env("STOCK_FILE", file).args(args).output().unwrap()
}

fn out(output: &Output) -> &str {
    std::str::from_utf8(&output.stdout).unwrap()
}

#[test]
fn list_as_table_and_json() {
    let file = stock_file("list", "Arabica 12\nRobusta 1\n");
    let table = stock(&file, &["list"]);
    assert_eq!(out(&table), "Arabica     12 kg\nRobusta      1 kg\n");
    let json = stock(&file, &["list", "--format", "json", "--below", "3"]);
    assert_eq!(out(&json), "[{\"kind\":\"Robusta\",\"kilos\":1}]\n");
}

#[test]
fn take_and_add() {
    let file = stock_file("take", "Arabica 12\n");
    let taken = stock(&file, &["take", "Arabica", "5"]);
    assert!(taken.status.success());
    assert_eq!(out(&taken), "", "messages belong on stderr");
    assert!(stock(&file, &["add", "Robusta", "3"]).status.success());
    assert!(stock(&file, &["add", "Arabica", "1"]).status.success());
    assert_eq!(fs::read_to_string(&file).unwrap(), "Arabica 8\nRobusta 3\n");
}

#[test]
fn refusals_change_nothing() {
    let file = stock_file("refuse", "Arabica 12\n");
    for (args, code) in [
        (&["take", "Arabica", "13"][..], 1),
        (&["take", "Tea", "1"], 1),
        (&["take", "Arabica", "0"], 2),
        (&["take", "Arabica", "1", "--dry-rnu"], 2),
        (&["lsit"], 2),
    ] {
        let output = stock(&file, args);
        assert_eq!(output.status.code(), Some(code), "{args:?}");
        assert!(output.stdout.is_empty(), "{args:?}");
        assert!(!output.stderr.is_empty(), "{args:?}");
    }
    assert_eq!(fs::read_to_string(&file).unwrap(), "Arabica 12\n");
}

#[test]
fn a_damaged_file_is_named_with_its_line() {
    let file = stock_file("damaged", "Arabica 12\nRobusta many\n");
    let output = stock(&file, &["list"]);
    assert_eq!(output.status.code(), Some(1));
    assert!(String::from_utf8_lossy(&output.stderr).contains("line 2"));
}

#[test]
fn a_closed_pipe_is_a_normal_end() {
    let file = stock_file("pipe", &"Arabica 12\n".repeat(50_000));
    let mut child = Command::new(env!("CARGO_BIN_EXE_stock"))
        .env("STOCK_FILE", &file)
        .arg("list")
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let mut few = [0; 10];
    child.stdout.take().unwrap().read_exact(&mut few).unwrap();
    // Here the pipe is closed, like `head -n 1` does it.
    let end = child.wait_with_output().unwrap();
    assert_eq!(String::from_utf8_lossy(&end.stderr), "");
    assert!(end.status.success());
}

#[test]
fn a_full_disk_is_reported() {
    let file = stock_file("full", "Arabica 12\n");
    let end = Command::new(env!("CARGO_BIN_EXE_stock"))
        .env("STOCK_FILE", &file)
        .arg("list")
        .stdout(File::options().write(true).open("/dev/full").unwrap())
        .status()
        .unwrap();
    assert_eq!(end.code(), Some(1));
}

#[test]
fn the_old_file_survives_a_failure() {
    let file = stock_file("survives", "Arabica 12\n");
    // The place for the new file is taken by a directory, so writing it fails.
    fs::create_dir(file.with_file_name("stock.txt.tmp")).unwrap();
    let output = stock(&file, &["add", "Robusta", "3"]);
    assert_eq!(output.status.code(), Some(1));
    assert_eq!(fs::read_to_string(&file).unwrap(), "Arabica 12\n");
}
