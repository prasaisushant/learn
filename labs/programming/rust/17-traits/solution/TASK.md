# Discounts

`cents` holds the prices of one bill, for example `[420, 280, 450]`.

1. `trait Discount` with `fn apply(&self, cents: &[u32]) -> u32` (what the guest pays) and `fn name(&self) -> String`.
2. Three types:
   - `Fixed(u32)`: this amount less, never below 0. Name: `100 off`
   - `Percent(u32)`: this percentage less, rounded down in favour of the guest (`sum * (100 - p) / 100`). Name: `10%`
   - `ThirdFree`: of each full three items, the cheapest one of the whole bill is free. With 7 items, the 2 cheapest are free. Name: `third free`
3. `fn receipt(cents: &[u32], discount: &impl Discount) -> String`: `1150 -> 1050 (100 off)`
4. `struct Both<A, B>(A, B)`: pays the lower one of the two. Name: `100 off or 10%`

Check: `cargo test`, then `cargo run -q | diff - expected.txt && echo "Same!"`
