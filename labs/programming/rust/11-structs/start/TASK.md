# The bonus card

Build a type `Card` in `src/main.rs`, inside of `mod card`.

- `Card::new(owner: &str)`: a new card without stamps.
- `buy(cups)`: each cup gives one stamp. As soon as 10 stamps are there, they become one free coffee, and the rest stays. 23 cups on an empty card: 2 free coffees, 3 stamps.
- `redeem()`: uses one free coffee. Gives `true` if there was one, else `false`.
- `stamps()`, `free()`: the numbers, only for looking.
- `merge(other)`: takes a second card, which is gone afterwards, and adds its stamps and free coffees.
- `Display`: `Ada: 3 stamps, 2 free`.

There must never be 10 stamps or more on a card, and nobody outside of the module may write the fields.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
