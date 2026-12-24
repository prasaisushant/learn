fn pour(from: &mut u32, to: &mut u32) {
    *to += *from;
    *from = 0;
}

pub fn run() -> String {
    let mut tanks = vec![30, 0, 12];
    pour(&mut tanks[0], &mut tanks[1]);
    format!("{tanks:?}")
}
