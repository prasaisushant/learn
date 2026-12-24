# The list of deliveries

`src/main.rs` reads lines such as `beans 1200` (name and amount) and prints the sum. It panics at the first problem.

1. Write an enum `DeliveryError` with these cases:
   - `Read`: the file cannot be read, with the cause
   - `NoAmount { line }`: only a name
   - `BadAmount { line, found }`: the amount is not a number
   - `Twice { line, name }`: the same name for the second time
2. Give it a `Display` with these sentences:
   - `cannot read data/none.txt: No such file or directory (os error 2)`
   - `line 3: sugar has no amount, expected "name amount"` (so `NoAmount` needs the name, too)
   - `line 2: "forty" is not a number`
   - `line 2: beans is there twice`
3. `load` gives back `Result<u32, DeliveryError>`. No `unwrap` is left.
4. Without arguments, `main` tests all files and prints one line for each. With an argument, it tests only this file, prints an error on standard error and ends with exit code 1.

Check: `cargo run -q | diff - expected.txt && echo "Same!"` and `cargo run -q -- data/none.txt; echo $?`
