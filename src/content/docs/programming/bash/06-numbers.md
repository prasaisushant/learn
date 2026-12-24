---
title: Numbers
description: Calculate with whole numbers, avoid the trap of the leading zero, work with money and decimals, and print numbers in a neat form.
sidebar:
  label: Numbers
  order: 6
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 60 minutes with the lab.*

```story
Closing time. The four branches have reported how many cups they used: 212, 95, 130, and the airport, which had fog all day, writes `08`.
Lena's script adds them up. "`08: value too great for base`," answers Bash.
"Eight is too great?" she asks. Mira laughs. You do not. Scripts all over the world stop with exactly this message, many of them only in August and September, or only at eight and nine in the morning.
```

```guess
? What does `echo $((7 / 2))` print?
- 3.5
+ 3
- 4
! Bash knows whole numbers only. It does not round, it cuts off the rest. For everything with a decimal point, you need a helper, or a trick.
```

## The basics first

### Two round brackets

Without brackets, Bash glues texts together. With `$(( ))`, it calculates:

```bash title="calc.sh"
#!/usr/bin/env bash
cups=212
echo "glued:      $cups+95"
echo "calculated: $(( cups + 95 ))"
total=$(( cups + 95 + 130 ))
echo "total: $total"
```

```bash
./calc.sh
```

```text
glued:      212+95
calculated: 307
total: 437
```

Inside the brackets, variables need no `$`, and spaces are free. It is a small world of its own, with the rules of mathematics.

| Sign | Meaning | Example | Result |
| --- | --- | --- | --- |
| `+` `-` `*` | As usual | `6 * 7` | 42 |
| `/` | Divide, the rest is cut off | `7 / 2` | 3 |
| `%` | The rest of the division | `7 % 2` | 1 |
| `**` | To the power of | `2 ** 10` | 1024 |
| `( )` | First this | `(2 + 3) * 4` | 20 |

### Do you see the difference?

```cards
folder | `$( command )` | **One** bracket. Runs a command, gives its output
chart | `$(( 5 + 3 ))` | **Two** brackets with `$`. Calculates, gives the result as text
question | `(( a > 3 ))` | **Two** brackets without `$`. Calculates, gives only an exit code. For `if`, or to change a variable
```

### Count up

```bash title="count.sh"
#!/usr/bin/env bash
guests=0
(( guests++ ))
(( guests += 5 ))
echo "$guests guests"
```

```bash
./count.sh
```

```text
6 guests
```

`guests++` adds one. `guests += 5` adds five. The same exists with `-`, `*`, `/` and `%`.

### The rest is more useful than you think

`%` answers questions such as "every tenth coffee is free" or "is this number even?":

```bash title="free.sh"
#!/usr/bin/env bash
coffee=$1
if (( coffee % 10 == 0 )); then
  echo "Coffee number $coffee is free!"
else
  echo "Still $(( 10 - coffee % 10 )) until the free one"
fi
```

```bash
./free.sh 47
./free.sh 50
```

```text
Still 3 until the free one
Coffee number 50 is free!
```

With negative numbers, division cuts towards zero, and the rest gets the sign of the first number:

```bash
echo "$(( -7 / 2 )) and $(( -7 % 2 ))"
```

```text
-3 and -1
```

So the question "is it odd?" is better `(( n % 2 != 0 ))` than `(( n % 2 == 1 ))`. The second one says no to -7.

:::tip[First visit?]
`$(( ))` to calculate, `(( ))` to compare and count, `%` for the rest, and `10#` for numbers with a leading zero. Take money in cents. This covers nearly every script.
:::

## Why this matters

A script named its backup files after the hour and calculated with it: `$(( $(date +%H) - 1 ))`. It worked from 10 in the morning until midnight, and between 0 and 7. At 8 and at 9 it stopped, with `value too great for base`. The first tests were in the afternoon.

Numbers in Bash are simple. The accidents come from three places: the leading zero, the decimal point, and values which are not numbers at all.

## Objectives

After this page you can:

- calculate, compare and count with whole numbers
- explain why `08` is an error, and why `010` is 8
- calculate with money and with decimals, by three different ways
- print numbers with leading zeros, fixed decimals and in columns
- check whether an input is a number before you use it

## Prerequisites

- [Decisions](/programming/bash/05-decisions/)

## Mental model

```mermaid
flowchart LR
  T["Text: '212'"] -->|"goes into (( ))"| N["Whole number, 64 bits"]
  N -->|"calculate"| N
  N -->|"comes out of $(( ))"| T2["Text again: '437'"]
```

Every variable is a text. Only between the double brackets, Bash reads the text as a number, calculates, and writes the result as a text again. So the question is always: **how does Bash read this text as a number?**

## In depth

### The leading zero

```bash title="zero.sh"
#!/usr/bin/env bash
echo $(( 010 ))
echo $(( 10#010 ))
echo $(( 10#08 + 1 ))
echo $(( 0x1F )) $(( 2#101 ))
echo $(( 08 ))
echo "Is this reached?"
```

```bash
./zero.sh
```

```text
8
10
9
31 5
./zero.sh: line 6: 08: value too great for base (error token is "08")
Is this reached?
```

1. A number that begins with `0` is read in the **octal** system, which has only the digits 0 to 7. So `010` is 8.
2. `10#` in front says: "this is in the system with ten digits, whatever it looks like".
3. The same way, `0x` means hexadecimal (base 16), and `2#101` a binary number.
4. `08` contains a digit that does not exist in octal. This is the message from the story.

And in an `if`, it is even worse than a stop. The error counts as "no", and the script goes on with the wrong answer:

```bash title="octal-if.sh"
#!/usr/bin/env bash
hour=08
if (( hour > 5 )); then echo "the café is open"; else echo "it is still night"; fi
```

```bash
./octal-if.sh
```

```text
./octal-if.sh: line 3: ((: 08: value too great for base (error token is "08")
it is still night
```

Leading zeros come from everywhere: `date +%m`, `date +%H`, file names such as `week-08.csv`, forms. So **always** write `10#` when you calculate with a date:

```bash title="month.sh"
#!/usr/bin/env bash
month=${1:-$(date +%m)}
next=$(( 10#$month % 12 + 1 ))
printf 'After month %s comes %02d\n' "$month" "$next"
```

```bash
./month.sh 08
./month.sh 12
```

```text
After month 08 comes 09
After month 12 comes 01
```

After `10#`, the variable needs its `$`. (Or ask `date` for a number without the zero: `date +%-m`.)

`date` can also calculate, for example `date -d '3 days ago'`. With **months**, there is a trap. It keeps the day number, and if this day does not exist, it runs over into the next month:

```bash
date -d '2026-03-31 -1 month' +%F
date -d '2026-03-01 -1 month' +%Y-%m
```

```text
2026-03-03
2026-02
```

One month before 31 March would be "31 February". This is three days after the 28th, so 3 March. A report "for the last month" would show the same month again, but only at the end of some months. The cure is in the second line: start from the first day. For today: `date -d "$(date +%Y-%m-01) -1 month" +%Y-%m`.

And now look at line 19 of `friday.sh`: `(( n[$drink] += cups ))`. Tom checks in line 18 that `cups` has only digits. But `08` has only digits. **You have found your first real fault in Tom's script.** Write it down. There are more.

### A name without a value is 0, a text is an error

```bash title="junk.sh"
#!/usr/bin/env bash
echo $(( unknown + 1 ))
value="5 apples"
echo $(( value + 1 ))
echo "after"
```

```bash
./junk.sh
```

```text
1
./junk.sh: line 4: 5 apples: arithmetic syntax error in expression (error token is "apples")
after
```

An unknown name counts as 0, without any message. (With `set -u`, it is an error.) A text that is no number stops the calculation with an error.

Even stranger: if the value is a **name**, Bash looks up this name as well. After `a=5; b=a`, the result of `$(( b + 1 ))` is 6. This can be abused by an attacker, as the page about security shows. So check every value from outside before you calculate with it:

```bash title="isnum.sh"
#!/usr/bin/env bash
is_number() {
  [[ $1 =~ ^[0-9]+$ ]]
}
for x in 42 -7 08 3.5 "" "5 apples"; do
  if is_number "$x"; then echo "[$x] yes"; else echo "[$x] no"; fi
done
```

```bash
./isnum.sh
```

```text
[42] yes
[-7] no
[08] yes
[3.5] no
[] no
[5 apples] no
```

`=~` compares with a regular expression: from the beginning `^` to the end `$`, only digits, at least one. Patterns like this have their own page. Until then, use the function as it is. It refuses `-7` on purpose: after `10#`, only digits may follow, and `$(( 10#-7 ))` is an error.

### Money: calculate in cents

A cash desk must be exact. Take the smallest unit, and work with whole numbers. Only for people, you put the point in:

```bash title="money.sh"
#!/usr/bin/env bash
price=420
cups=3
sum=$(( price * cups ))
printf 'Total: %d.%02d\n' $(( sum / 100 )) $(( sum % 100 ))
printf 'Total: %d.%02d\n' $(( 1205 / 100 )) $(( 1205 % 100 ))
```

```bash
./money.sh
```

```text
Total: 12.60
Total: 12.05
```

`sum / 100` are the whole units, `sum % 100` the cents. `%02d` prints at least two digits, and fills with a zero. Without it, 12.05 would become `12.5`.

Percent works the same way. **Multiply first, then divide**, because each division throws something away:

```bash
used=37; all=120
echo "wrong: $(( used / all * 100 )) percent"
echo "right: $(( used * 100 / all )) percent"
```

```text
wrong: 0 percent
right: 30 percent
```

And rounding instead of cutting off: add half of the divisor first. `$(( (a + b / 2) / b ))`.

### Real decimals: ask a helper

```bash title="decimal.sh"
#!/usr/bin/env bash
echo "scale=2; 10 / 3" | bc
awk -v a=4.20 -v b=3 'BEGIN { printf "%.2f\n", a * b }'
python3 -c 'print(10 / 3)'
```

```bash
./decimal.sh
```

```text
3.33
12.60
3.3333333333333335
```

| Tool | Good for | Notes |
| --- | --- | --- |
| `bc` | Exact decimals of any length | `scale=2` is the number of digits after the point. On small systems, it must be installed |
| `awk` | Decimals in reports. It is on every system | `-v a=4.20` hands over a value. `BEGIN { }` runs without reading a file |
| `python3` | Real mathematics | Often not in containers |

**Which one for money?** Not `awk`, and not plain decimals in Python. Both store a decimal in a form that hits most values only nearly. For an average, nobody sees it. In a bill, a cent can go missing:

```bash
awk 'BEGIN { printf "%.20f\n", 0.1 + 0.2 }'
awk 'BEGIN { if (0.1 + 0.2 == 0.3) print "the same"; else print "not the same" }'
```

```text
0.30000000000000004441
not the same
```

It is like 1/3 on paper: 0.333 is close, but three of them are not 1. For money, calculate in **whole cents**, as above. Then nothing is cut off, and you decide where to round.

Compare decimals with `awk` too, because `(( 4.5 > 4 ))` is an error:

```bash title="load.sh"
#!/usr/bin/env bash
load=$1
if awk -v x="$load" 'BEGIN { exit !(x > 4) }'; then
  echo "$load: too high"
else
  echo "$load: fine"
fi
```

```bash
./load.sh 4.5
./load.sh 0.7
```

```text
4.5: too high
0.7: fine
```

`exit !(x > 4)` turns the answer around, because in the shell, 0 is the good code.

### Print numbers: `printf`

Why not `echo`? It has a weak spot. If the text itself looks like one of its options, `echo` obeys instead of printing:

```bash
text=-n
echo "$text"
printf '%s\n' "$text"
```

```text
-n
```

Only one line came out, and it is from `printf`. So for a text that comes from outside, take `printf '%s\n' "$text"`. `echo` is fine for your own sentences.

`printf` gets a pattern, and then the values for it:

```bash title="table.sh"
#!/usr/bin/env bash
printf '%-10s %6s %8s\n' branch cups share
printf '%-10s %6d %7d%%\n' station 212 47 harbour 95 21 airport 8 2
printf '%05d %x %X %o %.2f\n' 42 255 255 8 3.14159
printf -v file 'week-%02d.csv' 7
echo "$file"
```

```bash
./table.sh
```

```text
branch       cups    share
station       212      47%
harbour        95      21%
airport         8       2%
00042 ff FF 10 3.14
week-07.csv
```

```boxes
title What %-10s and %6d do with the space
row %-10s
seg harbour | the text, on the left | blue | 7
seg ... | 3 spaces | gray | 3
row %6d
seg .... | 4 spaces | gray | 4
seg 95 | the number, on the right | green | 2
```

| Pattern | Prints |
| --- | --- |
| `%x`, `%X`, `%o` | Hexadecimal in small or large letters, octal |
| `%d` | A whole number |
| `%6d`, `%-6d` | At least 6 places wide, right or left |
| `%05d` | 5 places, filled with zeros |
| `%.2f` | A decimal with 2 digits after the point. An exact half goes to the even neighbour: `%.0f` makes 0.5 a 0, and 1.5 a 2 |
| `%s`, `%-10s` | A text, at least 10 places wide, left |
| `%-10.10s` | A text in **exactly** 10 places. The number after the point is the maximum, the rest is cut off. Good for tables with long names. (`printf` counts bytes, and a letter such as `è` has two. The project on [page 17](/programming/bash/17-project-sales-report/) shows a way out) |
| `%b` | A text in which `\t` and `\n` do their work. Not for foreign text |
| `%%` | A percent sign |
| `\n` | A line break. `printf` does not add one by itself |

If there are more values than places, `printf` begins the pattern again. This is why the second line prints a whole table. `-v file` puts the result into a variable instead of printing it.

**And if the value is no number?** `printf '%d\n' 1,250` says `invalid number`, and its exit code is 1. But it has already printed `1`, everything up to the first wrong character. So the wrong number stands in your report. Check values before you print them.

**And if there are too few values?** Then there is no error. `%d` prints 0, and `%s` prints nothing. So a forgotten value looks like a real zero in your report:

```bash
printf '%s: %d cups, %d cakes\n' station 212
```

```text
station: 212 cups, 0 cakes
```

**The pattern is always your own text**, in single quotes. Never put a variable there. In `printf "$text"`, each `%` in the text is an instruction:

```bash
text='100% of the cups'
printf "$text\n"
printf '%s\n' "$text"
```

```text
1000f the cups
100% of the cups
```

In the first line, `printf` took `% o` for an instruction ("print an octal number"), found no value, and printed 0.

In line 31 of `friday.sh` you see `printf %x "$c"`. Now you know: it turns a number into its hexadecimal form.

### Large sizes for people

```bash
numfmt --to=iec 4300210432
numfmt --to=si 4300210432
numfmt --from=iec 2G
```

```text
4.1G
4.4G
2147483648
```

`iec` counts in steps of 1024, `si` in steps of 1000. `--from` goes back.

### How large can a number be?

```bash
echo $(( 9223372036854775807 ))
echo $(( 9223372036854775807 + 1 ))
```

```text
9223372036854775807
-9223372036854775808
```

Bash uses 64 bits. After the largest number comes the smallest, without any warning. For bytes and seconds, this is enough for ever. For counting atoms, take `bc`.

### Random numbers

`$(( RANDOM % 6 + 1 ))` throws a die. `$RANDOM` goes from 0 to 32767. Use it for a pause of random length, not for passwords. (The numbers only look random. Bash calculates each one from the one before, so somebody who has seen a few can work out the next. And 32768 possibilities are tried out in a second.) `$SRANDOM` gives 32 random bits from the system, and for secrets there is `openssl rand -hex 16`.

## Worked example

**Problem:** every evening, Lena wants for four branches: the cups, the share in percent, and the total. The numbers come as arguments, and some have a leading zero.

1. **By hand:** 212 + 95 + 130 + 8 = 445. The share of the station is 212 * 100 / 445 = 47.6. Cut off, this is 47, as in the table above. A person would say 48, so round it.
2. **Two rounds are necessary.** The share needs the total, and the total is known only at the end. So first add, then print.
3. **Check each value.** One wrong number would make all shares wrong. So stop.
4. **Remove the zero** with `10#`, at one place, directly after the check.

   ```bash title="evening.sh"
   #!/usr/bin/env bash
   set -u

   total=0
   for n in "$@"; do
     if [[ ! $n =~ ^[0-9]+$ ]]; then
       echo "evening.sh: not a number: $n" >&2
       exit 2
     fi
     total=$(( total + 10#$n ))
   done
   if (( total == 0 )); then
     echo "no cups at all"
     exit 0
   fi

   nr=1
   for n in "$@"; do
     n=$(( 10#$n ))
     printf 'branch %d %6d cups %3d%%\n' "$nr" "$n" "$(( (n * 100 + total / 2) / total ))"
     (( nr++ ))
   done
   printf 'total    %6d cups\n' "$total"
   ```

   ```bash
   ./evening.sh 212 95 130 08
   ./evening.sh 0 0
   ./evening.sh 212 x
   ```

   ```text
   branch 1    212 cups  48%
   branch 2     95 cups  21%
   branch 3    130 cups  29%
   branch 4      8 cups   2%
   total       445 cups
   no cups at all
   evening.sh: not a number: x
   ```

5. **Why the question for 0?** Division by zero is an error. It happens on the one day when all branches are closed, and nobody tests this.

The shares are rounded with the trick from above. Add them: 48 + 21 + 29 + 2 = 100. With rounding, it can also be 99 or 101. This is normal, and now you can explain it to your boss.

## Demo lab

Files are in
[`labs/programming/bash/06-numbers`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/06-numbers), on your computer `/labs/06-numbers` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/bill.sh PRICE CUPS [PERCENT]`. The price is in cents. It prints a bill.

1. Without two or three whole numbers: a message to the error channel and code 2.
2. Leading zeros must not matter: `bill.sh 0420 08` is a valid call.
3. Every tenth cup is free. With 25 cups, 2 are free.
4. `PERCENT` is a discount on the sum. The discount is cut off to whole cents.
5. The output has exactly this form:

   ```text title="Example run"
   Cups: 25, free: 2
   Total: 86.94
   ```

   This is `bill.sh 420 25 10`: 23 cups cost 96.60, minus 10 percent (9.66).

6. Check it: `bash /labs/06-numbers/check.sh ~/bash/bill.sh`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash title="bill.sh"
#!/usr/bin/env bash
set -u
if [[ $# -lt 2 || $# -gt 3 ]]; then
  echo "Usage: bill.sh PRICE CUPS [PERCENT]" >&2
  exit 2
fi
for n in "$@"; do
  if [[ ! $n =~ ^[0-9]+$ ]]; then
    echo "bill.sh: not a whole number: $n" >&2
    exit 2
  fi
done
price=$(( 10#$1 ))
cups=$(( 10#$2 ))
percent=$(( 10#${3:-0} ))

free=$(( cups / 10 ))
sum=$(( (cups - free) * price ))
sum=$(( sum - sum * percent / 100 ))
echo "Cups: $cups, free: $free"
printf 'Total: %d.%02d\n' $(( sum / 100 )) $(( sum % 100 ))
```

</details>

## Exercises

**Recall**

1. What is the difference between `$( )`, `$(( ))` and `(( ))`?
2. Which value has `$(( 010 + 1 ))`, and why?
3. What does `%` calculate, and what does `%` mean in `printf`?

**Apply**

4. Print a number of seconds as hours, minutes and seconds: `3725` becomes `01:02:05`.
5. Calculate the average of 210, 95 and 131 with one digit after the point.
6. Write `even.sh N`, which only sets an exit code: 0 for even numbers, 1 for odd ones.

**Troubleshoot**

7. A script calculates the hour before now. It stops at 08:15 and works again at 10:15. What is wrong?
8. `share=$(( 45 / 60 * 100 ))` is always 0. Why?
9. `if (( $(cat /proc/loadavg | cut -d' ' -f1) > 2 ))` says `arithmetic syntax error`. Why? (The command in the brackets prints the load of the computer, for example `0.15`.)

**Design**

10. Prices come from a file as `4.20`. How do you get to cents without a helper program? What about `4.2` and `4`?
11. A report shows 33, 33 and 33 percent. The boss asks for the missing 1. What do you say, and what could the script do?
12. When do you stop calculating in Bash and take another language?

<details>
<summary>Solutions</summary>

1. Output of a command; result of a calculation as text; a calculation with only an exit code.
2. 9. The leading zero means octal, so `010` is 8.
3. The rest of a division. In `printf`, it begins a place for a value.
4. ```bash title="hms.sh"
   #!/usr/bin/env bash
   s=$1
   printf '%02d:%02d:%02d\n' $(( 10#$s / 3600 )) $(( 10#$s % 3600 / 60 )) $(( 10#$s % 60 ))
   ```

   ```bash
   ./hms.sh 3725
   ```

   ```text
   01:02:05
   ```

5. `awk 'BEGIN { printf "%.1f\n", (210 + 95 + 131) / 3 }'` gives 145.3.
6. `(( 10#$1 % 2 == 0 ))` as the last line of the script. Its exit code is that of the script.
7. `date +%H` gives `08` and `09`, which are not valid octal numbers. `10#$(date +%H)` or `date +%-H`.
8. `45 / 60` is 0 already. Multiply first: `45 * 100 / 60`.
9. The load has a decimal point, `0.15`. Compare with `awk`.
10. Cut the text at the point, and bring the part behind it to two digits. `4.20` gives `4` and `20`, `4.2` gives `4` and `2`, which must become `20`, and `4` has no part behind. With `IFS=.` in front, `read` cuts at the point instead of at spaces. (`<<< TEXT` gives a text to `read`, as if it came from a file. The page about streams explains it.)

    ```bash title="cents.sh"
    #!/usr/bin/env bash
    IFS=. read -r units rest <<< "$1"
    rest=${rest}00                              # 2 becomes 200, nothing becomes 00
    echo $(( 10#$units * 100 + 10#${rest:0:2} ))   # only the first two digits
    ```

    ```bash
    ./cents.sh 4.20; ./cents.sh 4.2; ./cents.sh 4; ./cents.sh 0.08
    ```

    ```text
    420
    420
    400
    8
    ```

    `${rest:0:2}` is on the page about text.
11. Each value was cut off or rounded by itself. The script could give the rest to the largest one, or print one decimal.
12. As soon as the calculation is the main thing and not a side matter: statistics, money with taxes, dates over time zones. Python is made for it.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` calculates how many days are left in a month: `broken.sh DAY DAYS_IN_MONTH`.

```bash title="broken.sh"
#!/usr/bin/env bash
day=$1
days=$2
left=$days-$day
percent=$(( day / days * 100 ))
echo "$left days left"
if [[ $left < 7 ]]; then
  echo "Order for the next month!"
fi
echo "$percent percent of the month are over"
```

**What Lena reports:** "On the 24th of 31 days, it says `31-24 days left`. I tried to repair it. Now it dies on the 8th, and on the 10th, with 21 days left, it wants to order."

<details>
<summary>Solution</summary>

1. `left=$days-$day` glues texts. `$(( days - 10#$day ))`.
2. `day / days` is 0. Multiply by 100 first.
3. `<` in `[[ ]]` compares by the alphabet, so `21` is smaller than `7`. `(( left < 7 ))`.
4. `08` and `09` are invalid octal numbers. `10#`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
day=$(( 10#$1 ))
days=$(( 10#$2 ))
left=$(( days - day ))
echo "$left days left"
if (( left < 7 )); then
  echo "Order for the next month!"
fi
echo "$(( day * 100 / days )) percent of the month are over"
```

```bash
./fixed.sh 08 31
./fixed.sh 27 31
```

```text
23 days left
25 percent of the month are over
4 days left
Order for the next month!
87 percent of the month are over
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the result of `echo $((17 / 5))`.
= 3
! The rest is cut off.

? Type the result of `echo $((17 % 5))`.
= 2
! 3 times 5 is 15, and 2 is left.

? Why is `$((09))` an error?
- Numbers may not begin with a zero
+ A leading zero means octal, and 9 is not an octal digit
- 9 needs quotes
! `10#09` says that it is a decimal number.

? `x=3`. What does `y=$x*2` store in `y`?
- 6
+ The text `3*2`
- An error
! Without double brackets, nothing is calculated.

? How do you calculate 30 of 80 in percent?
+ `$(( 30 * 100 / 80 ))`
- `$(( 30 / 80 * 100 ))`
- `$(( 30 / 80 ))`
! Multiply first. A division throws the rest away.

? What does `printf '%03d\n' 7` print?
- `7`
- `7.000`
+ `007`
! Three places, filled with zeros.

? What happens with `(( 2.5 > 2 ))`?
- It is true
- It is false
+ It is an error
! Bash has no decimals. `awk` or `bc` can compare them.

? Which value has an unknown name inside `$(( ))` without `set -u`?
+ 0
- 1
- It is always an error
! Without any message. This hides typing mistakes.

? How do you calculate safely with prices?
- With `%.2f`
+ In whole cents
- With `RANDOM`
! Only for people, the point is put in at the end.

? Type the prefix that makes Bash read `08` as a decimal number.
= 10#
! `$(( 10#08 ))` is 8.
```

## Common mistakes

- **`expr 5 + 3` and `let x=5+3`** in old scripts. They work, but `$(( ))` is clearer and quicker.
- **`$[5+3]`** is an ancient form. Do not use it.
- **Decimals with a comma.** `printf %.2f 3,5` depends on the language settings of the system. For machines, set `LC_ALL=C`.
- **A division by a value from outside**, without a question for zero.

## In production

- **Disk checks** compare percent. `df --output=pcent / | tail -n 1` gives ` 55%`. Remove everything that is not a digit first: `${x//[!0-9]/}`.
- **Kubernetes** writes memory as `512Mi` and CPU as `250m`. `numfmt --from=iec-i` reads the first, the second needs your own code.
- **Durations:** use `SECONDS`, which Bash counts by itself, or `$EPOCHREALTIME` with microseconds.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: values and variables](/programming/python/03-values-and-variables/) | Whole numbers have no limit, decimals exist, `/` gives 3.5 and `//` gives 3 |
| [Go: values and types](/programming/go/02-values-and-types/) | `7 / 2` is 3 as in Bash, but `7.0 / 2` is 3.5. You choose the size of each number |
| [Rust: values and types](/programming/rust/02-values-and-types/) | A number that gets too large stops a test program, instead of turning negative |

</details>

## Oral questions

1. *A script fails only at 8 and 9 o'clock. Why?* Strong answer: octal, `date +%H`, `10#` or `%-H`. ([The leading zero](#the-leading-zero))
2. *How do you calculate 4.20 times 3 in a script?* Strong answer: cents, or `awk`/`bc`; why not Bash alone. ([Money](#money-calculate-in-cents))
3. *What is the difference between `(( ))` and `$(( ))`?* Strong answer: exit code against text, with an example each, and that a result of 0 "fails". ([Do you see the difference?](#do-you-see-the-difference))
4. *How do you make sure that an argument is a number?* Strong answer: a pattern from beginning to end, before the first calculation, and what else could happen. ([A name without a value is 0](#a-name-without-a-value-is-0-a-text-is-an-error))
5. *Where are the limits of numbers in Bash?* Strong answer: 64 bits, whole, silent overflow; when to change the tool. ([How large can a number be?](#how-large-can-a-number-be))

## Cheat sheet

| Task | How |
| --- | --- |
| Calculate | `x=$(( a * 2 + 1 ))` |
| Count | `(( n++ ))`, `(( n += 5 ))` |
| Compare | `if (( a >= b )); then` |
| Rest | `$(( a % b ))` |
| With leading zero | `$(( 10#$x ))` |
| Percent | `$(( part * 100 / all ))` |
| Round | `$(( (a + b / 2) / b ))` |
| Decimals | `awk -v a="$a" 'BEGIN { printf "%.2f\n", a / 3 }'` |
| Neat output | `printf '%-10s %6d\n' "$name" "$n"` |
| Into a variable | `printf -v x '%02d' "$n"` |
| Sizes | `numfmt --to=iec N` |

## Primary sources

- [Bash manual: Shell arithmetic](https://www.gnu.org/software/bash/manual/bash.html#Shell-Arithmetic)
- `help printf`, `man 1 printf`, `man bc`
- [GNU Coreutils: numfmt](https://www.gnu.org/software/coreutils/manual/html_node/numfmt-invocation.html)

```next
You calculate with cups, percent and money, and you found the first fault in Tom's script: `08`.
The supplier's server is often down for a minute in the evening. Lena stands beside the machine and presses the up arrow and Enter, up arrow and Enter, until it works. Somebody should do this for her. Somebody who never gets tired, but who knows when to give up.
/programming/bash/07-loops/ | Loops
```
