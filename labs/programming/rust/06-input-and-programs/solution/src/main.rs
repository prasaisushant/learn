use std::io;

fn main() {
    let mut all_cups = 0;
    let mut all_cents = 0;

    for (i, line) in io::stdin().lines().enumerate() {
        let line = line.unwrap();
        if line.trim().is_empty() {
            continue;
        }
        match read_report(&line) {
            Ok((branch, cups, cents)) => {
                print_row(&branch, cups, cents);
                all_cups += cups;
                all_cents += cents;
            }
            Err(problem) => eprintln!("line {}: {problem}", i + 1),
        }
    }
    print_row("Total", all_cups, all_cents);
}

fn print_row(name: &str, cups: u64, cents: u64) {
    println!("{name:<10}{cups:>6}{:>10}", money(cents));
}

fn money(cents: u64) -> String {
    format!("{}.{:02}", cents / 100, cents % 100)
}

fn read_report(line: &str) -> Result<(String, u64, u64), String> {
    let parts: Vec<&str> = line.split(';').collect();
    let [branch, cups, cents] = parts.as_slice() else {
        return Err(format!("need 3 parts: {line:?}"));
    };
    let Ok(cups_number) = cups.trim().parse() else {
        return Err(format!("{cups:?} is not a number"));
    };
    let Ok(cents_number) = cents.trim().parse() else {
        return Err(format!("{cents:?} is not a number"));
    };
    Ok((branch.trim().to_string(), cups_number, cents_number))
}
