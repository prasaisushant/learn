# Bruna washes herself

The array `STEPS` holds the states of the washing program, one after the other.

1. `state_name(state)` gives the name: 0 off, 1 heating, 2 ready, 3 brewing, 4 cleaning, 5 and 6 empty, all others unknown. Write it with `match`. Begin without `_` and read what the compiler says.
2. Go over the steps and print the number of the step (from 1), the state and its name.
   - State 9 is a mistake in the list: skip it, print nothing.
   - State 0 ends the washing.
3. Then dry: start at 20 degrees and add 15 per round until at least 80 degrees are reached. Print each round.
4. Clean the three nozzles, 1 to 3.
5. Check: `cargo run -q | diff - expected.txt && echo "Same!"`
