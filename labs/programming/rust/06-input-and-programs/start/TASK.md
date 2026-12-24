# The evening reports

Read lines of the form `branch;cups;cents` from the standard input.

- Empty lines are skipped, without a message.
- For each good line, print the branch (10 places, left), the cups (6 places, right) and the money (10 places, right, with two decimals).
- For each bad line, print a message to the **error output**: `line 4: need 3 parts: "harbour"` or `line 5: "abc" is not a number`. Lines are counted from 1. Empty ones count, too.
- At the end, one line with the sums: `Total`, in the same columns.
- Then `cargo run -q < input.txt 2>&1 | diff - expected.txt && echo "Same!"`

Spaces around a part do not matter.
