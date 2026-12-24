use std::hint::black_box;

fn main() {
    // The sensor gives a u16. This type is right: do not change it.
    // A real value comes from outside. black_box hides it from the compiler,
    // so that it cannot calculate the result in advance.
    let sensor: u16 = black_box(612);

    let ml = sensor * 4500 / 1023;
    let percent = sensor * 100 / 1023;

    println!("Water: {ml:>5} ml");
    println!("Full:  {percent:>5} %");
}
