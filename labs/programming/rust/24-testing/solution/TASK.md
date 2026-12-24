# Opening hours

`opening` answers for the café: is it open at a certain minute of the week? When does it open next?

A minute of the week is a number from 0 (Monday 00:00) to 10,079 (Sunday 23:59).

The rules, in words:

1. Monday to Friday: open from 07:00 to 18:00. Saturday: 09:00 to 16:00. Sunday: closed.
2. At the opening minute, the door is open. At the closing minute, it is closed. (07:00 open, 18:00 closed)
3. `minute_of_week("wed", "09:30")` gives the minute. Capital letters do not matter: `Wed`, `WED`. Wrong days and times give an error with the bad part in it. 24:00 is not a valid time.
4. `next_opening(minute)`: if it is open now, this very minute. Else the next minute in which it opens. After Saturday's closing, that is Monday 07:00.
5. The program: `cargo run -q -- wed 09:30` prints `open` (exit code 0), or `closed, opens mon 07:00` (exit code 1). Wrong use: exit code 2.

**Your work**

- Write tests for the rules, before you read the code. Three rules are broken.
- For each mistake: red test, repair, green test.
- One property test (`cargo add --dev proptest`): compare `next_opening` with a simple loop that goes on minute by minute.
- One test for the program from outside, in `tests/cli.rs`.
