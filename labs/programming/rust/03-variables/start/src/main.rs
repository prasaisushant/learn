fn main() {
    let mut t = " 92 ";
    let mut a = 95;
    t = t.trim().parse().unwrap();
    println!("Temperature: {t}, too hot: {}", t > a);
    let c = 4;
    t = c * 350;
    let tip = "60".parse().unwrap();
    t = t + tip;
    println!("Total: {}.{:02}", t / 100, t % 100);
    t = tip;
    println!("Tip: {t} cents");
}
