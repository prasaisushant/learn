fn main() {
    for name in [
        "  Hot Chocolate, large ",
        "Café au lait",
        "李雷 & Zoë!",
        "--",
        "",
    ] {
        println!("{:?}", slug(name));
    }
    for email in [
        "mira@bluecup.example",
        "zoë@x.example",
        "ë@x.example",
        "@x",
        "nobody",
        "",
    ] {
        println!("{:?}", mask(email));
    }
    println!("{}", rises(&[310, 295, 402, 402, 510, 620, 180]));
    println!("{} {}", rises(&[5]), rises(&[]));
}

fn slug(name: &str) -> String {
    let mut slug = String::with_capacity(name.len());
    let mut gap = false;
    for c in name.chars() {
        if c.is_alphanumeric() {
            // The minus is written only when a letter follows it.
            if gap && !slug.is_empty() {
                slug.push('-');
            }
            gap = false;
            // One capital letter can become several small ones.
            for small in c.to_lowercase() {
                slug.push(small);
            }
        } else {
            gap = true;
        }
    }
    if slug.is_empty() {
        slug.push_str("item");
    }
    slug
}

fn mask(email: &str) -> String {
    let Some((name, domain)) = email.split_once('@') else {
        return String::from("***");
    };
    let Some(first) = name.chars().next() else {
        return String::from("***");
    };
    format!("{first}***@{domain}")
}

fn rises(week: &[u32]) -> usize {
    let mut count = 0;
    for pair in week.windows(2) {
        if pair[1] > pair[0] {
            count += 1;
        }
    }
    count
}
