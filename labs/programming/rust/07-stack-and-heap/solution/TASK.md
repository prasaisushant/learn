# A list that never moves

The program collects 200,000 values and counts how often the capacity of the list changes. Each change is a new place in the heap, and all values are copied.

1. Run it. Check the number of moves with a pencil: 4, 8, 16, ...
2. Change one line, so that there are 0 moves.
3. After `truncate(10)`, the capacity should be 10, too.
4. Check: `cargo run -q | diff - expected.txt && echo "Same!"`
