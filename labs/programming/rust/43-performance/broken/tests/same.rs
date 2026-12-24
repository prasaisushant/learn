use performance::{make_log, quick, slow};

fn compare(text: &str, count: usize) {
    let (new, right) = (
        quick::top_customers(text, count),
        slow::top_customers(text, count),
    );
    // Only the first difference, otherwise the message fills the whole screen.
    let difference = right.iter().zip(&new).find(|(r, n)| r != n);
    assert_eq!(difference, None, "(right, yours)");
    assert_eq!(new.len(), right.len(), "the number of customers");
}

#[test]
fn a_small_log() {
    compare(
        "2026-12-24;Ada;300\n2026-12-24;Ben;450\n2026-12-25;Ada;200\n",
        10,
    );
}

#[test]
fn strange_input() {
    compare("", 10);
    compare("\n\n;;\n;;5\n", 10);
    compare("no line end at the end;Zoë;5", 10);
    compare("d;Zoë;1\nd;Jörg;2\nd;Zoë;x\nd;Zoë;-3\nd;Zoë;4;5\nd;;7", 2);
}

#[test]
fn many_random_logs() {
    for seed in 1..200 {
        compare(&make_log(50, 9, seed), 5);
    }
}

#[test]
fn many_customers() {
    compare(&make_log(20_000, 5_000, 7), 5_000);
}
