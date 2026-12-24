#[derive(Debug)]
struct Hit<'t> {
    address: &'t str,
    path: &'t str,
    status: &'t str,
}

fn parse(line: &str) -> Option<Hit<'_>> {
    let mut parts = line.split_whitespace();
    let address = parts.next()?;
    let _method = parts.next()?;
    let path = parts.next()?;
    let status = parts.next()?;
    Some(Hit {
        address,
        path,
        status,
    })
}

fn find_status<'t>(log: &'t str, status: &str) -> Option<Hit<'t>> {
    for line in log.lines() {
        if let Some(hit) = parse(line)
            && hit.status == status
        {
            return Some(hit);
        }
    }
    None
}

fn longer_path<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

struct Log<'t> {
    text: &'t str,
}

impl<'t> Log<'t> {
    fn newest(&self) -> Option<&'t str> {
        self.text.lines().last()
    }
}

fn main() {
    let text = String::from(
        "10.0.0.7 GET /menu 200\nbroken\n10.0.0.9 POST /orders/new 500\n10.0.0.7 GET / 200\n",
    );

    let error = {
        let wanted = String::from("500");
        find_status(&text, &wanted)
    };
    if let Some(hit) = &error {
        println!("{} failed for {} ({})", hit.path, hit.address, hit.status);
    }

    let newest = {
        let log = Log { text: &text };
        log.newest()
    };
    println!("{newest:?}");

    println!("{}", longer_path("/menu", "/orders/new"));
    println!("{:?}", parse("nothing here").is_none());
}
