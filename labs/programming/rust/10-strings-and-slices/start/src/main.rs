fn main() {
    for name in ["  Hot Chocolate, large ", "Café au lait", "李雷 & Zoë!", "--", ""] {
        println!("{:?}", slug(name));
    }
    for email in ["mira@bluecup.example", "zoë@x.example", "ë@x.example", "@x", "nobody", ""] {
        println!("{:?}", mask(email));
    }
    println!("{}", rises(&[310, 295, 402, 402, 510, 620, 180]));
    println!("{} {}", rises(&[5]), rises(&[]));
}

fn slug(name: &str) -> String {
    name.to_string()
}

fn mask(email: &str) -> String {
    email.to_string()
}

fn rises(week: &[u32]) -> usize {
    week.len()
}
