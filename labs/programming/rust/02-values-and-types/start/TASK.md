# How much water is left?

The sensor in Bruna's tank gives a number from 0 (empty) to 1023 (full). The full tank holds 4500 ml.

- `ml` = sensor * 4500 / 1023
- `percent` = sensor * 100 / 1023
- Use only whole numbers. Do not use `as`.
- Check: `cargo run -q | diff - expected.txt && echo "Same!"`
