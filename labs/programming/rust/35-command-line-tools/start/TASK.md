# The tool `stock`

A stock file has one kind of beans per line: `KIND KILOS`, for example `Arabica 12`.

    stock [--file FILE] list [--format table|json] [--below KILOS]
    stock [--file FILE] take KIND KILOS
    stock [--file FILE] add KIND KILOS

- The file: `--file`, otherwise the variable `STOCK_FILE`, otherwise `stock.txt`.
- `list` as a table: the kind in 10 places, left, then the number in 4 places, right, then ` kg`. As JSON: one line, a list of objects with `kind` and `kilos`.
- `--below 3`: only kinds with less than 3 kg.
- `take` and `add` need at least 1 kg. `take` refuses if the kind does not exist, or if there is too little of it.
- Messages go to stderr. Exit code 0 for success, 1 for a failure, 2 for a wrong call.
- A damaged line in the file is an error that names the number of the line.
- A closed pipe is a normal end. A full disk is an error.
- `take` and `add` write the new file as `FILE.tmp` first, and then rename it.

`src/main.rs` has the reading of the file and a little of the description. `cargo test` tells you how far you are.
