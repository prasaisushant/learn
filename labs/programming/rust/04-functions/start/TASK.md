# The bonus card, without copied lines

The program calculates the points of four guests: 1 point per whole euro, and 5 more for each cake.

1. Save the output: `cargo run -q > before.txt`
2. Move the repeated work into functions. After each step: `cargo run -q | diff - before.txt`
3. New wish: a guest who reaches 100 points gets 10 more.
4. Check: `cargo run -q | diff - expected.txt && echo "Same!"`
