use std::sync::mpsc;
use std::time::Duration;
use webassembly::Filter;

fn filter(name: &str) -> Filter {
    Filter::load(format!("target/plugins/{name}.wasm")).unwrap()
}

/// Runs the filter in a thread, so that the test does not hang with it.
fn apply(name: &'static str, text: &'static str) -> Result<String, String> {
    let (sender, receiver) = mpsc::channel();
    std::thread::spawn(move || sender.send(filter(name).apply(text).map_err(|e| e.to_string())));
    match receiver.recv_timeout(Duration::from_secs(10)) {
        Ok(answer) => answer,
        Err(mpsc::RecvTimeoutError::Timeout) => panic!("the host hangs"),
        Err(mpsc::RecvTimeoutError::Disconnected) => panic!("the host has crashed"),
    }
}

#[test]
fn an_honest_one() {
    assert_eq!(apply("upper", "Tea and Latte"), Ok("TEA AND LATTE".into()));
    assert_eq!(apply("upper", ""), Ok(String::new()));
}

#[test]
fn several_times_with_the_same_filter() {
    let filter = filter("upper");
    for text in ["a long text", "short"] {
        assert_eq!(filter.apply(text).unwrap(), text.to_uppercase());
    }
}

#[test]
fn an_answer_outside_of_the_memory() {
    assert!(apply("liar", "Tea").is_err());
}

#[test]
fn one_that_never_ends() {
    assert!(apply("endless", "Tea").is_err());
}

#[test]
fn one_that_wants_all_the_memory() {
    assert_eq!(apply("greedy", "Tea"), Ok("stopped".into()));
}
