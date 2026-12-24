# Rules for the kitchen

An order has a drink, a number of cups and an hour (0 to 23).

`trait Rule` has two methods:

- `fn check(&self, order: &Order) -> bool`: is it allowed?
- `fn describe(&self) -> String`: the rule in words.

Types:

- `MaxCups(u32)`: at most so many cups. Words: `at most 10 cups`
- `KnownDrink(Vec<String>)`: the drink is in the list. Words: `one of latte, tea, espresso, mocha`
- `DrinkAfter { drink, hour }`: true for this drink from this hour on. Words: `latte from 11 o'clock`
- `Not(Box<dyn Rule>)`: turns another rule around. Words: `not latte from 11 o'clock`

`fn parse(line: &str) -> Result<Box<dyn Rule>, String>` reads one line of `rules.txt`. `not` may stand in front of every rule, also twice.

For each order, print `ok`, or the description of the **first** rule that is broken:

    3 latte at 9: ok
    3 latte at 12: broken: not latte from 11 o'clock

Orders: `(latte, 3, 9)`, `(latte, 3, 12)`, `(tea, 12, 15)`, `(cola, 1, 8)`, `(mocha, 10, 23)`.
At the end, print the result of parsing `max-cups many`: `bad number "many"`.

Check: `cargo run -q | diff - expected.txt && echo "Same!"`
