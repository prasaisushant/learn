const HOTTEST: u32 = 95;
const COFFEE_CENTS: u32 = 350;

fn main() {
    let temperature: u32 = " 92 ".trim().parse().unwrap();
    println!(
        "Temperature: {temperature}, too hot: {}",
        temperature > HOTTEST
    );

    let cups = 4;
    let tip: u32 = "60".parse().unwrap();
    let mut total = cups * COFFEE_CENTS;
    total += tip;
    println!("Total: {}.{:02}", total / 100, total % 100);
    println!("Tip: {tip} cents");
}
