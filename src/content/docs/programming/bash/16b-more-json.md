---
title: Questions to JSON
description: Filter, count, group, join and change JSON with jq, and know the four places where it gives a wrong answer without an error.
sidebar:
  label: Questions to JSON
  order: 16.5
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and jq 1.8. Time: about 90 minutes with the lab.*

```story
"Who ordered for more than 1000?" asks Mira. Omar types one line. Three names. Mira writes three thank-you cards.
One of them goes to Lena, who bought one piece of cake for 450.
No error, no warning, a clean list. "The computer says that 450 is more than 1000?" "No," says Omar, and he looks at the file for a long time. "It says that a **text** is more than a number."
```

```guess
? In `jq`, what is the answer to `"7" > 100`?
- `false`, because 7 is smaller
- An error, because a text is no number
+ `true`
! `jq` can sort everything, also mixed things. For this, it has a fixed order of types, and every text comes after every number. It does not tell you that you compared apples with trucks.
```

## The basics first

### A list is a belt

All examples of this page use one small file: three orders of one day.

```bash title="make-day.sh"
#!/usr/bin/env bash
cat > day.json <<'END'
[
 {"nr":"BC-1","customer":"Omar","city":"Selfoss","total":1090,"tags":["new"],
  "items":[{"name":"tea","n":2},{"name":"cake","n":1}]},
 {"nr":"BC-2","customer":"Hotel Sun","city":"Vik","total":9900,"tags":["renewed","web"],
  "items":[{"name":"cake","n":20},{"name":"soup","n":1}]},
 {"nr":"BC-3","customer":"Lena","city":"Selfoss","total":"450","tags":["web"],
  "items":[{"name":"cake","n":1}]}
]
END
```

```bash
./make-day.sh
jq -c '.[]' day.json | cut -c1-60
```

```text
{"nr":"BC-1","customer":"Omar","city":"Selfoss","total":1090
{"nr":"BC-2","customer":"Hotel Sun","city":"Vik","total":990
{"nr":"BC-3","customer":"Lena","city":"Selfoss","total":"450
```

`.[]` takes the list apart and puts its entries on a belt, one after the other. Everything behind the next `|` is done **for each one**:

```scene
title .[] | select(.city == "Selfoss") | .customer
l list 0,0.6 "the list" "three orders"
a box 36,0.6 ".[]" "one at a time"
s question 70,0.6 "select" "Selfoss?"
o person 100,0.6 ".customer" "only the name"
step `.[]` takes the first order from the list. | l>a "BC-1" blue | hi a
step Is it from Selfoss? Yes, so it may go on. | a>s "BC-1" green | hi s
step From this order, we only want the name. | s>o "Omar" green | hi o
step The second order is from Vik. `select` lets it disappear, without a message. | a>s "BC-2" red | hi s
step The third one is from Selfoss again. | s>o "Lena" green | hi o
```

```bash
jq -r '.[] | select(.city == "Selfoss") | .customer' day.json
```

```text
Omar
Lena
```

### On the belt, or in a box?

This one difference explains most problems with `jq`. The three results above are **loose**. A function such as `length`, `add` or `sort` needs a **list**. Put square brackets around the belt, and everything that comes out is collected in one box:

```boxes
title Loose results, and a list
row .[].customer
seg "Omar" | loose | blue
seg "Hotel Sun" | loose | blue
seg "Lena" | loose | blue
row [ .[].customer ]
seg ["Omar","Hotel Sun","Lena"] | one list, one result | green
```

```bash
jq '[.[] | select(.city == "Selfoss")] | length' day.json
jq -c '[.[].customer] | sort' day.json
jq -c 'map(.customer)' day.json
```

```text
2
["Hotel Sun","Lena","Omar"]
["Omar","Hotel Sun","Lena"]
```

The last line is a short form: `map(X)` is the same as `[.[] | X]`. List in, list out. (`length` counts the entries of a list. For an object, it counts the names, and for a text, the characters.)

### Calculate

`jq` calculates inside of the filter. How many pieces were sold?

```bash
jq '[.[].items[].n] | add' day.json
jq '[.[] | select(.city == "Oslo") | .items[].n] | add' day.json
jq '[.[] | select(.city == "Oslo") | .items[].n] | add // 0' day.json
```

```text
25
null
0
```

Nobody ordered from Oslo, and the sum of an **empty** list is `null`, not 0. So write `add // 0`.

:::tip[First visit?]
`.[] | select(...)`, `[ ... ] | length`, `[ ... ] | add // 0`, and the trap with texts and numbers below. Groups and two files are for the day when you need them. Then come back.
:::

## Why this matters

Cloud tools, containers, monitoring: nearly everything in operations can print JSON. "Which of our 200 machines run the old version?" is one line of `jq`, if you can ask. And a wrong line is worse than none, because its result looks so clean.

## Objectives

After this page you can:

- filter, count, sum and group the entries of a list
- change one entry in a file without losing the others
- bring two files together, and compare two files
- recognize the four places where `jq` is wrong without an error

## Prerequisites

- [JSON and web services](/programming/bash/16-json-and-apis/)

## Mental model

| You have | You want | Take |
| --- | --- | --- |
| A list | Its entries, one after the other | `.[]` |
| Loose results | One list | `[ ... ]` |
| A list | Another list, each entry changed | `map(...)` |
| A list | Only some of them | `map(select(...))` |
| A list | One number | `length`, `add`, `max`, `min` |
| A list | Small lists of those that belong together | `group_by(...)` |

## In depth

### Four answers that are wrong, without an error

**1. A text is larger than every number.** This was Mira's thank-you card. Look at the total of BC-3: it stands in quotes.

```bash
jq -r '.[] | select(.total > 1000) | .customer' day.json
echo "--"
jq -r '.[] | select((.total | tonumber) > 1000) | .customer' day.json
```

```text
Omar
Hotel Sun
Lena
--
Omar
Hotel Sun
```

`tonumber` makes a number from a text, and leaves a number alone. If the text is no number, it stops with an error, and this is good. The other direction is `tostring`: `"n: " + 5` is an error, `"n: " + (5 | tostring)` works, and `"n: \(5)"` is shorter.

In the fixed order of types, `null` comes even **before** all numbers. So an entry without an age passes the question `.age < 18`. Ask for both: `select(.age != null and .age < 18)`.

**2. `contains` is also happy with a part.** Who has the tag `new`?

```bash
jq -c '.[] | select(.tags | contains(["new"])) | [.nr, .tags]' day.json
echo "--"
jq -c '.[] | select(.tags | any(. == "new")) | [.nr, .tags]' day.json
```

```text
["BC-1",["new"]]
["BC-2",["renewed","web"]]
--
["BC-1",["new"]]
```

`renewed` contains `new`. For "exactly this one is in the list", take `any(. == "new")`: "is there any entry that is equal to `new`?"

**3. Two belts give all combinations.** One line for each item, with its name and its number:

```bash
jq -r '.[0] | "\(.items[].name): \(.items[].n)"' day.json
echo "--"
jq -r '.[0].items[] | "\(.name): \(.n)"' day.json
```

```text
tea: 2
cake: 2
tea: 1
cake: 1
--
tea: 2
cake: 1
```

Two items, four lines, and two of them are false. The first form goes through the list **twice**, independently, like two loops inside each other. So take the list apart **once**, and then name the fields of the one entry.

**4. Very long numbers are rounded as soon as you calculate.** `jq` stores numbers with about 17 digits:

```bash
echo '{"id":10765432100123456789}' | jq '.id'
echo '{"id":10765432100123456789}' | jq '.id + 0'
```

```text
10765432100123456789
10765432100123458000
```

Long numbers from services are nearly always names, not amounts. Good services send them as texts. Do the same.

### Groups

`group_by(.team)` sorts a list into small lists, one for each team. `map(...)` does something with each element of a list. Together, they are the "count per name" that you know from `awk`:

```bash
echo '[{"team":"bar","n":3},{"team":"kitchen","n":5},{"team":"bar","n":4}]' > shifts.json
jq -c 'group_by(.team)[]' shifts.json
jq -r 'group_by(.team)[] | "\(.[0].team) \(map(.n) | add)"' shifts.json
jq -r 'map(.n) | max' shifts.json
```

```text
[{"team":"bar","n":3},{"team":"bar","n":4}]
[{"team":"kitchen","n":5}]
bar 7
kitchen 5
5
```

Read the third line from the left: make the groups, take one after the other (`[]`), print the name from its first element (`.[0].team`), and then the sum of all `n` in it. `max` gives the largest one. For whole objects, there is `max_by(.n)`. And `type` tells you what a thing is, as a text: `"array"`, `"object"`, `"string"`, `"number"`, `"null"`.

```boxes
title group_by(.team) | then one line for each group
row The list
seg bar 3 | | blue
seg kitchen 5 | | orange
seg bar 4 | | blue
row group_by
seg [ bar 3, bar 4 ] | first small list | blue | 2
seg [ kitchen 5 ] | second small list | orange
row name and sum
seg bar 7 | .[0].team, and add | blue | 2
seg kitchen 5 | .[0].team, and add | orange
```

### Change one entry, keep the others

The file must stay a complete list. Only the cake becomes more expensive:

```bash title="change.sh"
#!/usr/bin/env bash
echo '[{"name":"tea","price":320},{"name":"cake","price":450}]' > prices.json
echo "1: $(jq -c '.[] | select(.name == "cake") | .price = 480' prices.json)"
echo "2: $(jq -c '(.[] | select(.name == "cake") | .price) = 480' prices.json)"
echo "3: $(jq -c 'map(select(.name != "tea"))' prices.json)"
```

```bash
./change.sh
```

```text
1: {"name":"cake","price":480}
2: [{"name":"tea","price":320},{"name":"cake","price":480}]
3: [{"name":"cake","price":450}]
```

1. Without brackets, the belt lets only the cake through. Write this back into the file, and the tea is gone.
2. The round brackets describe a **place**: "the price of the entry with the name cake". The `=` changes this place, and the whole list comes out.
3. To remove an entry, keep all others.

And back into the file, as always: `jq '...' prices.json > new.json && mv new.json prices.json`.

### Two objects into one

Default values, and the settings of one branch. `+` takes each name at the top from the right side, completely. `*` also looks into the objects inside:

```bash
echo '{"port":80,"log":{"level":"info","file":"a.log"}}' > default.json
echo '{"log":{"level":"debug"}}' > local.json
jq -cs '.[0] + .[1]' default.json local.json
jq -cs '.[0] * .[1]' default.json local.json
```

```text
{"port":80,"log":{"level":"debug"}}
{"port":80,"log":{"level":"debug","file":"a.log"}}
```

`-s` (slurp) reads **all** files and puts them into one list. So `.[0]` is the first file, and `.[1]` the second one.

With `+`, the name of the log file is lost. For settings, you nearly always want `*`.

### Lists from lines and arguments

A list from the lines of a file or the arguments:

```bash
printf 'web1\nweb2\n' | jq -R . | jq -cs '{hosts: .}'
jq -cn '$ARGS.positional' --args tea "mint tea"
```

```text
{"hosts":["web1","web2"]}
["tea","mint tea"]
```

`-R` reads lines as text. `-s` you know already: everything into one list. `--args` takes all following arguments.

The arguments are in the list `$ARGS.positional`, a variable that `jq` fills by itself.

### Two files at once

The orders know how many, the price list knows how much. Do you remember `NR == FNR` in `awk`? Here is the same idea: first make a table for looking up, then go through the orders.

```boxes
title One item of the order BC-2: 20 cakes
row 1. The price list
seg [ {"name":"cake","price":450}, ... ] | a list: you would have to search | gray
row 2. The table
seg tea: 320 | | gray
seg cake: 450 | look here | orange
seg soup: 900 | | gray
row 3. The item
seg cake | its name is the key | orange
seg n: 20 | how many | blue
seg 20 * 450 = 9000 | | green
```

We do it in two runs. First only the table:

```bash title="prices.sh"
#!/usr/bin/env bash
echo '[{"name":"tea","price":320},{"name":"cake","price":450},{"name":"soup","price":900}]' > prices.json
jq -c 'INDEX(.name)' prices.json
jq -c 'INDEX(.name) | map_values(.price)' prices.json
```

```bash
./prices.sh
```

```text
{"tea":{"name":"tea","price":320},"cake":{"name":"cake","price":450},"soup":{"name":"soup","price":900}}
{"tea":320,"cake":450,"soup":900}
```

`INDEX(.name)` makes a dictionary from a list: the name is the key. `map_values(.price)` keeps only the price of each entry. Now the orders:

```bash title="income.sh"
#!/usr/bin/env bash
jq -r --slurpfile p prices.json '
  ($p[0] | INDEX(.name) | map_values(.price)) as $price
  | .[] | "\(.nr) \([.items[] | .n * $price[.name]] | add)"' day.json
```

```bash
./income.sh
```

```text
BC-1 1090
BC-2 9900
BC-3 450
```

Read it piece by piece:

- `--slurpfile p prices.json` loads the second file into the variable `$p`. It is always a list of everything in the file, so the content is `$p[0]`.
- `... as $price` gives the table a name, for later. The belt behind it is **not** changed: it still carries the original input, the orders. So the next `.[]` goes through the orders, not through the prices.
- `$price[.name]` looks up the price for the item on the belt. (If the name comes from Bash: `jq --arg k "$k" '.[$k]'`.)

A drink without a price gives `null` here, and `2 * null` stops with an error. This is what you want: better no sum than a wrong one.

### What has changed?

Yesterday's file and today's file, but the service writes the names in another order. `-S` sorts the names in all objects, and `.` writes everything in the same form:

```bash
echo '{"port":80,"name":"web"}' > a.json
echo '{"name":"web","port":81}' > b.json
diff <(jq -S . a.json) <(jq -S . b.json)
```

```text
3c3
<   "port": 80
---
>   "port": 81
```

Only the real difference is left. The order **inside of a list** is not touched, because there it can have a meaning.

## Worked example

**Problem:** Mira wants a table: each drink, how many were sold, and how much money came in. The best one at the top.

1. **All items into one list.** The orders do not matter any more:

   ```bash
   jq -c '[.[].items[]]' day.json
   ```

   ```text
   [{"name":"tea","n":2},{"name":"cake","n":1},{"name":"cake","n":20},{"name":"soup","n":1},{"name":"cake","n":1}]
   ```

2. **Make groups, and look at them.** Do not write the whole line at once. Add one step, look, add the next:

   ```bash
   jq -c '[.[].items[]] | group_by(.name)[]' day.json
   ```

   ```text
   [{"name":"cake","n":1},{"name":"cake","n":20},{"name":"cake","n":1}]
   [{"name":"soup","n":1}]
   [{"name":"tea","n":2}]
   ```

3. **One object for each group**, with name and sum:

   ```bash
   jq -c '[.[].items[]] | group_by(.name) | map({name: .[0].name, n: (map(.n) | add)})' day.json
   ```

   ```text
   [{"name":"cake","n":22},{"name":"soup","n":1},{"name":"tea","n":2}]
   ```

4. **Add the price, sort, and print.** `sort_by(-.income)` sorts by the income, the largest first, because of the minus sign.

   ```bash title="drinks.sh"
   #!/usr/bin/env bash
   set -u -o pipefail
   orders=${1:?usage: drinks.sh ORDERS PRICES}
   prices=${2:?usage: drinks.sh ORDERS PRICES}
   jq -r --slurpfile p "$prices" '
     ($p[0] | INDEX(.name)) as $price
     | [.[].items[]]
     | group_by(.name)
     | map({name: .[0].name, n: (map(.n) | add)})
     | map(. + {income: (.n * $price[.name].price)})
     | sort_by(-.income)[]
     | [.name, .n, .income] | @tsv' "$orders"
   ```

   ```bash
   ./drinks.sh day.json prices.json
   ```

   ```text
   cake	22	9900
   soup	1	900
   tea	2	640
   ```

5. **Check it by another way.** 9900 + 900 + 640 = 11440. And the totals of the orders: 1090 + 9900 + 450 = 11440. Two ways, one number.

## Demo lab

Files are in
[`labs/programming/bash/16b-more-json`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/16b-more-json), on your computer `/labs/16b-more-json` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/shop.sh`. ORDERS is a file such as `day.json`, PRICES a file such as `prices.json` on this page.

1. `shop.sh sold ORDERS`: each drink and the number sold, with a tab between them. The largest number first. For an empty list of orders, print nothing.
2. `shop.sh tag ORDERS TAG`: the numbers (`nr`) of all orders that have **exactly** this tag.
3. `shop.sh over ORDERS AMOUNT`: the numbers of all orders with a `total` larger than AMOUNT. A total may be a number or a text.
4. `shop.sh price PRICES NAME PRICE`: changes the price of one drink in the file. All others stay. If there is no such drink: a message on the error channel, exit code 3, and the file is not changed. A file that cannot be read is another answer: exit code 1.
5. Wrong usage, or an amount that is no whole number: exit code 2.
6. Check it: `bash /labs/16b-more-json/check.sh ~/bash/shop.sh`. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```bash title="shop.sh"
#!/usr/bin/env bash
set -u -o pipefail
usage() {
  echo "usage: shop.sh sold ORDERS | tag ORDERS TAG | over ORDERS AMOUNT | price PRICES NAME PRICE" >&2
  exit 2
}
is_number() { [[ $1 =~ ^[0-9]+$ ]]; }

case ${1:-} in
  sold)
    [[ $# == 2 ]] || usage
    jq -r '[.[].items[]] | group_by(.name)
           | map({name: .[0].name, n: (map(.n) | add)})
           | sort_by(-.n)[] | [.name, .n] | @tsv' "$2"
    ;;
  tag)
    [[ $# == 3 ]] || usage
    jq -r --arg t "$3" '.[] | select(.tags | any(. == $t)) | .nr' "$2"
    ;;
  over)
    [[ $# == 3 ]] && is_number "$3" || usage
    jq -r --argjson a "$(( 10#$3 ))" '.[] | select((.total | tonumber) > $a) | .nr' "$2"
    ;;
  price)
    [[ $# == 4 ]] && is_number "$4" || usage
    jq -e --arg name "$3" 'any(.[]; .name == $name)' "$2" > /dev/null
    case $? in
      0) ;;                                         # yes, it is there
      1) echo "no such drink: $3" >&2; exit 3 ;;    # jq has looked, and the answer is no
      *) echo "cannot read $2" >&2; exit 1 ;;       # jq could not look at all
    esac
    jq --arg name "$3" --argjson p "$(( 10#$4 ))" \
      '(.[] | select(.name == $name) | .price) = $p' "$2" > "$2.new" && mv -- "$2.new" "$2"
    ;;
  *) usage ;;
esac
```

- `any(.[]; .name == $name)` is the long form of `any`: first the belt, then the question for each one.
- "No" and "I could not look" are two answers. `jq -e` gives 1 only for `false` or `null`. A missing file gives 2, an empty one 4, broken JSON 5.

</details>

## Exercises

**Recall**

1. What is the difference between `.[].name` and `[.[].name]`?
2. What is the sum of an empty list, and what do you write to get 0?
3. What does `map(select(.n > 1))` give: loose results, or a list?

**Apply**

4. Print the customer with the largest number of different items in `day.json`. (`max_by(.items | length)`) Two customers have the same number. Which one does `jq` print?
5. Make a list of JSON objects from lines of the form `name;port`. (`split(";")` cuts a text into a list, and `tonumber` makes a number from a text.)
6. Print the cities, each one only once. (`unique` sorts a list and removes double entries.)

**Troubleshoot**

7. `jq '.[] | select(.city = "Vik")' day.json` prints all three orders, and all of them are from Vik now. Why?
8. After `jq '.[] | select(.name == "tea") | .price = 1' prices.json > new.json`, `new.json` contains only the tea. Why?
9. `jq '.[] | length' day.json` prints 6 three times. What did it count?

**Design**

10. A file of 8 GB contains one JSON object per line. Do you use `jq -s`? Why, or why not?
11. Your filter has 25 lines now. What do you do so that somebody can still read and test it?

<details>
<summary>Solutions</summary>

1. Loose results, one after the other, against one list.
2. `null`. `add // 0`.
3. A list. `map` always gives a list.
4. ```bash
   jq -r 'max_by(.items | length) | .customer' day.json
   ```

   ```text
   Hotel Sun
   ```

   Two orders have two items. `max_by` gives the last of the largest ones.
5. ```bash
   printf 'web;80\ndb;5432\n' |
     jq -R 'split(";") | {name: .[0], port: (.[1] | tonumber)}' | jq -cs .
   ```

   ```text
   [{"name":"web","port":80},{"name":"db","port":5432}]
   ```

6. ```bash
   jq -r 'map(.city) | unique[]' day.json
   ```

   ```text
   Selfoss
   Vik
   ```

7. One `=` is not a question. It **sets** the city, and the result is an order, which counts as "yes". `==` compares.
8. The round brackets are missing. The belt lets only the tea through. `(.[] | select(.name == "tea") | .price) = 1`.
9. The names in each object: `nr`, `customer`, `city`, `total`, `tags`, `items`. For the number of orders, take `length` without `.[] |`.
10. No. `-s` collects everything in memory. Without it, `jq` reads one object after the other, and needs little memory.
11. Put it into a file of its own, `report.jq`, and start it with `jq -f report.jq day.json`. It can have comments with `#`. Test it with a small file whose result you know.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh ORDERS` prints the open amount of all orders that are not paid.

```bash title="broken.sh"
#!/usr/bin/env bash
# broken.sh ORDERS: the open amount of all orders that are not paid
sum=$(jq '.[] | select(.paid == "false") | .total | add' "$1")
echo "open: $sum"
```

**What Lena reports:** "It says `open:` and nothing behind it. But at least two people have not paid. And when nobody owes anything, I want a 0 on the board, not `null` and not an empty place."

```bash
echo '[{"nr":1,"total":500,"paid":false},{"nr":2,"total":"300","paid":false},{"nr":3,"total":900,"paid":true}]' > open.json
```

<details>
<summary>Solution</summary>

1. `"false"` in quotes is a text. The file contains the value `false`, without quotes. Nothing fits, and so nothing comes out. Ask with `.paid == false`, or with `.paid | not`.
2. `add` needs a list. The totals are loose. Put brackets around the belt.
3. One total is a text. `add` stops at a mixture of numbers and texts. `tonumber`.
4. If nobody owes anything, the sum is `null`. `// 0`.
5. Nobody looks at the exit code of `jq`. And an empty file, for example after a failed download, is no error for `jq` without `-e`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
sum=$(jq -e '[.[] | select(.paid | not) | .total | tonumber] | add // 0' "$1") ||
  { echo "cannot read $1" >&2; exit 1; }
echo "open: $sum"
```

```bash
./fixed.sh open.json
echo '[]' > nobody.json
./fixed.sh nobody.json
: > empty.json
./fixed.sh empty.json; echo "exit code $?"
```

```text
open: 800
open: 0
cannot read empty.json
exit code 1
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `.[]` do with a list?
- It counts the entries
+ It gives the entries, one after the other
- It gives the first entry
! Everything behind the next pipe is done for each entry.

? `jq '.[].n | add'` gives an error. What is missing?
+ Square brackets around `.[].n`
- The option `-r`
- A second pipe
! `add` needs a list, not loose results.

? What is the sum of an empty list?
- 0
+ `null`
- An error
! Write `add // 0`.

? Type the function that makes a number from a text.
= tonumber
! Use it before you compare, if you do not trust the source.

? `.total` is the text `"9"`. Is `.total > 500` true?
+ Yes, a text is larger than every number
- No, 9 is smaller
- There is an error
! `jq` orders the types: numbers come before texts.

? The tags are `["web-old"]`. What does `contains(["web"])` say?
+ true, because a part is enough
- false
! For an exact comparison: `any(. == "web")`.

? Which line changes one price and keeps all other entries?
- `.[] | select(.name == "tea") | .price = 1`
+ `(.[] | select(.name == "tea") | .price) = 1`
! The round brackets describe the place, and the whole list comes out.

? What does `group_by(.city)` give?
- One city
+ A list of small lists, one for each city
- A dictionary
! Then go on with `map(...)` for each group.

? `"\(.items[].name): \(.items[].n)"` prints four lines for two items. Why?
+ It goes through the list twice, and combines all with all
- The file contains double entries
! Take the list apart once: `.items[] | "\(.name): \(.n)"`.

? Type the option of `jq` that sorts the names in all objects, so that you can compare two files.
= -S
! `diff <(jq -S . a.json) <(jq -S . b.json)`.
```

## Common mistakes

- **Writing the whole filter at once.** Add one step, look at the result, add the next.
- **`=` instead of `==`** in `select`. It changes instead of asking.
- **Trusting the types.** `"450"` and `450` look nearly the same, and behave differently.
- **`map` on loose results.** `map` needs a list. After `.[]`, you are already on the belt.

## In production

- **Containers:** `docker inspect NAME | jq -r '.[0].State.Status'` works, because `docker inspect` always prints a list.
- **Kubernetes:** `kubectl get pods -o json | jq -r '.items[] | select(.status.phase != "Running") | .metadata.name'` lists all pods whose phase is not `Running`. (Two surprises: finished jobs are in this list. And a pod that crashes again and again is often missing, because its phase is still `Running`.)
- **Logs:** many programs write one JSON object per line. `jq -r 'select(.level == "error") | .message'` needs no `.[]`, because there is no list around them.

## For looking up

You do not need to learn this table. Read it once quickly, so that you know that the answer is here.

<details>
<summary>jq: more tools, one line each</summary>

| Your case | What helps |
| --- | --- |
| Change something with the help of its **old** value | `.items \|= sort_by(.n)`. `\|=` runs the filter on this place, and the whole document stays |
| JSON packed as a text inside of JSON | `.message \| fromjson`. The way back is `tojson` |
| Replace in a text | `sub("a"; "b")` the first one, `gsub("a"; "b")` all of them. Between arguments of a function stands a `;`, not a comma |
| Does a text fit a pattern? | `test("^web[0-9]+$")`, with the patterns that you know from `grep -E` |
| Cut parts out of a text | `capture("drink=(?<drink>[a-z]+)")` gives `{"drink":"tea"}`, and nothing at all if the text does not fit |
| A whole text file as one value | `jq -n --rawfile s FILE '{text: $s}'` |
| Remove a name from an object | `del(.name)` |
| Only some names of an object | `{name, id}`, short for `{name: .name, id: .id}` |
| Filter an object by its names | `with_entries(select(.key \| startswith("web")))` |
| Sort by two things | `sort_by(.city, -.total)` |
| Sort versions such as `1.9` and `1.10` | `sort_by(split(".") \| map(tonumber))` |

</details>

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: HTTP and APIs](/programming/python/25-http-and-apis/) | JSON becomes lists and dictionaries. You write loops, and `"7" > 100` is an error |
| [Go: HTTP clients](/programming/go/29-http-clients/) | You describe the types first. A text in the place of a number is an error when reading |

## Oral questions

1. *How do you find the sum per group in a JSON list?* Strong answer: `group_by`, then `map` with the name of the first element and `add`. ([Groups](#groups))
2. *Which wrong results does `jq` give without an error?* Strong answer: comparing texts with numbers, `contains` with a part, two `[]` at once, long numbers. ([Four answers that are wrong](#four-answers-that-are-wrong-without-an-error))
3. *How do you change one entry in a JSON file?* Strong answer: brackets around the path, a new file, then `mv`. ([Change one entry](#change-one-entry-keep-the-others))
4. *Two configuration files must be compared. How?* Strong answer: `diff` with `jq -S`, and that the order in lists stays. ([What has changed?](#what-has-changed))

## Cheat sheet

| Task | How |
| --- | --- |
| Filter | `.[] \| select(.city == "Vik")` |
| Count | `[.[] \| select(...)] \| length` |
| Sum | `[.[].n] \| add // 0` |
| Exactly in a list | `any(. == "new")` |
| Compare as a number | `(.total \| tonumber) > 1000` |
| Groups | `group_by(.name) \| map({name: .[0].name, n: (map(.n) \| add)})` |
| Sort, largest first | `sort_by(-.n)` |
| Change one entry | `(.[] \| select(.name == "tea") \| .price) = 1` |
| Remove an entry | `map(select(.name != "tea"))` |
| Merge settings | `jq -s '.[0] * .[1]' default.json local.json` |
| Second file | `--slurpfile p FILE`, then `$p[0]` |
| Dictionary from a list | `INDEX(.name)` |
| Compare files | `diff <(jq -S . a) <(jq -S . b)` |

## Primary sources

- [jq manual](https://jqlang.org/manual/), with the order of the types under "sort"
- [jq: the wiki with recipes](https://github.com/jqlang/jq/wiki/Cookbook)

```next
You can read lines, columns and trees. You can ask a service, and you notice when it lies.
Now Mira puts a sheet of paper on the table: "Every Monday, I want one table with all four branches. From the files, please. And with the reasons, if something is wrong." No example, no template, an empty file. This time, you build it.
/programming/bash/17-project-sales-report/ | Project: sales report
```
