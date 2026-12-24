use std::process::Command;

fn opening(args: &[&str]) -> (Option<i32>, String) {
    let output = Command::new(env!("CARGO_BIN_EXE_opening"))
        .args(args)
        .output()
        .expect("the program starts");
    (
        output.status.code(),
        String::from_utf8_lossy(&output.stdout).to_string(),
    )
}

#[test]
fn open_closed_and_wrong() {
    assert_eq!(opening(&["wed", "09:30"]), (Some(0), "open\n".into()));
    assert_eq!(
        opening(&["sun", "10:00"]),
        (Some(1), "closed, opens mon 07:00\n".into())
    );
    assert_eq!(opening(&["sun", "25:00"]), (Some(2), "".into()));
    assert_eq!(opening(&["sun"]), (Some(2), "".into()));
}
