use std::hint::black_box;

fn main() {
    // A real value comes from outside. black_box hides it from the compiler,
    // so that it cannot calculate the result in advance.
    // Cups in one month: station, harbour, market, airport
    let cups: [u64; 4] = black_box([7400, 9120, 5231, 4350]);
    let cents: u64 = 350;

    let station = cups[0] * cents;
    println!("Station: {}.{:02}", station / 100, station % 100);

    let total = cups[0] + cups[1] + cups[2] + cups[3];
    println!("Cups:    {total}");
    let hundredths = total * 100 / 4;
    println!("Average: {}.{:02}", hundredths / 100, hundredths % 100);
}
