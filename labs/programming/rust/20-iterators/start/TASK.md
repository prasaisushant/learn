# Five questions to the measurements

Each line of `cups.txt` holds the hour, the drink and the seconds. `parse` is already there and gives a `Vec<Cup>`.

1. `total(cups)`: how many seconds did Bruna work for `latte`?
2. `slow(cups)`: the drinks of all cups that took more than 30 seconds, in the order of the list, each name in capital letters, as one text: `LATTE, LATTE, MOCHA`
3. `first_after(cups, hour)`: the first cup after this hour, as an `Option<&Cup>`
4. `by_hour(cups)`: how many cups in each hour, as a `BTreeMap<u32, usize>`
5. An own iterator `Pairs<I>` that gives neighbours: from 1, 2, 3 come (1, 2) and (2, 3). It should work with every iterator whose elements are `Clone`. Use it in `longest_pause(cups)`: the largest distance in hours between two cups that follow one another.

One chain for each answer. Check: `cargo test`, then `cargo run -q | diff - expected.txt && echo "Same!"`
