# The lamp speaks in Morse code

`#` stands for one unit of light, `.` for one unit of darkness. The word "a" is a dot and a dash: `#.###.......`

**Part 1: `morse/`, without hardware.** Write `flashes(text)`. It gives an iterator over `Flash { on, off }`:

- A dot is on for 1 unit, a dash for 3.
- After it comes darkness: 1 unit inside a letter, 3 after a letter, 7 after a word and at the end of the text.
- Characters without a code are left out.

There is no heap: no `String`, no `Vec`. You need only iterators. (Hint: `char_indices` also tells you what comes after a letter. `flat_map` makes several flashes out of one letter.) Test on the PC: `cd morse && cargo test`.

**Part 2: `lamp/`, on the chip.** The timer interrupt counts `TICKS`, 100 per second.

- `wait(ticks)` sleeps with `cortex_m::asm::wfi()` until so many ticks have passed. Think of the overflow of the counter.
- `show(sign, units)` prints the sign once per tick.
- `main` lets the lamp say `no h2o` once, prints a line break, and ends the emulator.

Test everything: `./check.sh`.
