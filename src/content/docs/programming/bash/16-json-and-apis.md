---
title: JSON and web services
description: Talk to web services with curl, read and build JSON with jq, handle error codes, pages and retries, and keep tokens secret.
sidebar:
  label: JSON and web services
  order: 16
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3, curl 8 and jq 1.8. Time: about 2 hours with the lab.*

```story
The delivery service answers with 40,000 characters in one line. Lena searches for the order number with `grep -o`, and cuts with `cut -d'"' -f4`. It works. She is proud.
On Wednesday, the service adds one new field. `f4` is now the phone number of the customer. The script sends 60 parcels to telephone numbers.
"JSON is a tree," says Omar. "You looked at it as if it were a line. Ask the tree by name, and it does not matter what grows next to it."
```

```guess
? A service answers with "404 not found". What is the exit code of `curl http://...`?
- 404
- 1
+ 0
! `curl` did its work: it asked, and it got an answer. That the answer is "no" is another question. Unless you ask for it, `curl` does not count this as an error.
```

## The basics first

### What an API is

A web page is for people. An **API** is a door for programs: you ask an address, and you get data without colours and pictures. Most answers have the format **JSON**.

```tree
title An order as a tree. Curly brackets hold names, square brackets hold a list
box { } | an order
  letter "nr": "BC-0417" | a text, in double quotes
  chart "total": 1240 | a number
  yes "paid": true | true or false
  question "note": null | nothing
  list "items": [ ] | a list
    box { "name": "tea", "n": 2 }
    box { "name": "cake", "n": 1 }
```

There are only two containers: `{ }` has **names** with values, and `[ ]` has values in an **order**. You know both from the page about arrays. Here they may be nested as deep as you like.

JSON is strict. Names and texts stand in **double** quotes, never in single ones. After the last entry, there is **no comma**. And there are no comments. If you write JSON by hand and `jq` says `parse error`, look for these three first.

### `jq`: ask the tree

`jq` is a program that reads JSON. (`sudo apt install jq`, if it is missing.) The path to a value begins with a dot, which means "here":

```bash title="order.sh"
#!/usr/bin/env bash
cat > order.json <<'END'
{"nr":"BC-0417","total":1240,"paid":true,"note":null,
 "customer":{"name":"Anna Maria","city":"Selfoss"},
 "items":[{"name":"tea","n":2},{"name":"cake","n":1}]}
END
jq '.nr' order.json
jq -r '.nr' order.json
jq -r '.customer.city' order.json
jq -r '.items[0].name' order.json
jq -r '.items[].name' order.json
jq '.items | length' order.json
```

```bash
./order.sh
```

```text
"BC-0417"
BC-0417
Selfoss
tea
tea
cake
2
```

```boxes
title The path through the tree
row .customer.city
seg . | start | gray
seg customer | go to this name | blue
seg .city | and there to this one | green
row .items[0].name
seg . | start | gray
seg items | the list | blue
seg [0] | its first entry | orange
seg .name | the name of it | green
```

- `-r` (raw) prints a text **without** the quotes. In scripts, you nearly always want this.
- `[]` without a number means "each one", so there are two lines.
- `|` hands a result on to the next step, inside of `jq`. As in the shell.

### `curl`: ask the service

We need a service to practise with. The lab folder has a tiny one, `service.py`. You do not need to understand the Python in it. Start it in the background. (`&` at the end means: start this, and do not wait for its end, so that the terminal is free again.)

```bash
python3 /labs/16-json-and-apis/service.py 8099 &
sleep 2
curl -s http://127.0.0.1:8099/health
```

```text
{"status": "ok"}
```

The lab folder is [here on GitHub](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/16-json-and-apis). (If your computer says that there is no `/labs`, make the [short name](/programming/bash/01-first-script/#demo-lab) from the first lesson: `sudo ln -s ~/learn/labs/programming/bash /labs`.) `127.0.0.1` is your own computer, and 8099 is the port. `-s` (silent) switches off the progress display. At the end of the page, we stop the service with `pkill -f '[s]ervice.py'`. It ends all your programs whose command line fits this pattern. (The brackets are a trick: the pattern fits `service.py`, but not its own text. Otherwise, a script with this line would end itself.)

```bash
curl -s http://127.0.0.1:8099/orders/2 | jq -r '"\(.customer) pays \(.total)"'
```

```text
Hotel Sun, Harbour pays 9800
```

`"\( ... )"` puts values into a text. This is `jq`'s form of `${ }`.

### What is in a question and in an answer

A program that asks a web service sends a small letter, and gets one back. Both have the same form: a first line, some lines about the letter (**headers**), and maybe the content (**body**).

```boxes
title A question, and its answer
row You send
seg POST /orders | method and address | blue | 2
seg Content-Type: application/json | a header: NAME: VALUE | orange | 3
seg {"customer": ...} | the body | green | 2
row You get
seg 201 | a number: how it went | blue | 2
seg Content-Type: application/json | a header | orange | 3
seg {"nr": "BC-6", ...} | the body | green | 2
```

Headers are the notes on the envelope: which form does the content have, who is asking, when may you ask again. And the **method** says what you want:

| Method | Means | Twice by accident? |
| --- | --- | --- |
| `GET` | Give me this. Changes nothing | No problem |
| `POST` | Here is something new, for example an order | **Dangerous:** two orders |
| `PUT`, `PATCH` | Replace this, change a part of it | `PUT` is no problem, `PATCH` depends |
| `DELETE` | Remove this | No problem: it is gone in both cases |

`curl` uses `GET` if you say nothing.

### Every answer has a number

| Code | Means | Your script should |
| --- | --- | --- |
| 200 to 299 | It worked | Go on |
| 300 to 399 | It is somewhere else | `curl -L` follows |
| 400, 422 | Your question was wrong | Stop, repeating does not help |
| 401, 403 | Who are you? / You may not | Stop, check the token |
| 404 | Does not exist | Stop, or treat it as "no" |
| 409 | Conflict: it exists already, or somebody has changed it | Look at what is there. For a "create" that ran twice, this is good news |
| 429 | Too many questions | Wait, then try again |
| 500 to 599 | The service has a problem | Wait, then try again |

:::tip[First visit?]
`jq -r '.name.name'`, `.list[]`, and this line for all scripts: `curl -fsS --max-time 10 URL`. Then build JSON with `jq -n --arg`. Pages, retries and files are for the second visit.
:::

## Why this matters

A real-life sentence: "The script ran, but nothing was deployed." In the log stood `curl -s -X POST ... > /dev/null` and `echo "done"`. The service had answered "401, your token has expired", every day for three weeks. `curl` returned 0, and the script said `done`.

A question to a service can fail in **four** ways: the network does not answer, the service says no, the answer has another form than you think, or the content is missing. A good script notices all four.

## Objectives

After this page you can:

- take values, lists and tables out of JSON with `jq`
- build JSON that is right for every content
- call a service so that each kind of error is noticed
- handle tokens without showing them to others
- read answers with several pages, and repeat politely

## Prerequisites

- [Text tools in scripts](/programming/bash/15-text-tools/), [Functions](/programming/bash/09-functions/)

## Mental model

```mermaid
flowchart TD
  C["curl"] --> N{"Answer at all?"}
  N -->|"no: exit code 6, 7, 28"| R["Wait, try again"]
  N -->|"yes"| H{"Code 2xx?"}
  H -->|"429, 5xx"| R
  H -->|"4xx"| X["Stop with a message"]
  H -->|"yes"| J{"Is it JSON, and is my field in it?"}
  J -->|"no"| X
  J -->|"yes"| G["Work with it"]
```

## In depth

### `jq` in scripts

```bash title="jq2.sh"
#!/usr/bin/env bash
f=order.json
echo "1: $(jq -r '.phone' "$f")"
echo "2: $(jq -r '.phone // "no phone"' "$f")"
jq -r '.items[] | select(.n > 1) | .name' "$f"
jq -r '.items[] | [.name, .n] | @tsv' "$f"
jq '[.items[].n] | add' "$f"
jq -r 'if .paid then "paid" else "open" end' "$f"
if jq -e '.phone' "$f" > /dev/null; then echo "phone"; else echo "3: no phone"; fi
```

```bash
./jq2.sh
```

```text
1: null
2: no phone
tea
tea	2
cake	1
3
paid
3: no phone
```

1. A missing name is **not** an error. You get the word `null`. With `-r`, it looks like a real value: this is how files with the name `null` are born. A long path such as `.a.b.c` does not stop at a missing level either. It also gives `null`.
2. `// "text"` gives a value for `null` and `false`. These two are also the only things that count as "no" in `select` and `if`. In `jq`, 0 and an empty text count as "yes".
3. `select( )` keeps what fits. Like the question in `awk`.
4. `@tsv` makes columns with tabs, `@csv` makes real CSV with quotes. `@sh` quotes for a shell.
5. `[ ... ]` collects results into a list, and `add` adds them.
6. `-e` makes the exit code useful: 1 for `null` or `false`. Take it for "is it there?".

**No input at all?** Then `jq` has nothing to do. It prints nothing and says "worked":

```bash
printf '' | jq -r '.nr'; echo "code $?"
printf '' | jq -er '.nr'; echo "with -e: code $?"
```

```text
code 0
with -e: code 4
```

This happens if a failed `curl` stands in front of the pipe. So take `-e`, and `set -o pipefail`.

:::note[There is more in jq]
Sums, groups, two files at once, changing one entry in a list: this is the [next page](/programming/bash/16b-more-json/). For talking to a service, you have all you need now.
:::


### From JSON into variables

Several values at once, without calling `jq` several times:

```bash title="vars.sh"
#!/usr/bin/env bash
IFS=$'\t' read -r nr city total < <(jq -r '[.nr, .customer.city, .total] | @tsv' order.json)
echo "$nr goes to $city for $total"

while IFS=$'\t' read -r name n; do
  echo "pack $n x $name"
done < <(jq -r '.items[] | [.name, .n] | @tsv' order.json)
```

```bash
./vars.sh
```

```text
BC-0417 goes to Selfoss for 1240
pack 2 x tea
pack 1 x cake
```

Remember the trap with tabs from the page about reading data: an **empty** value in the middle moves the others to the left. Give each value a replacement (`.city // "-"`), or print each value on its own line and take `mapfile`.

### Build JSON: never by gluing

```bash title="build.sh"
#!/usr/bin/env bash
name='Omar "Big" O\Brien'
n=3
echo "wrong: {\"name\":\"$name\",\"n\":$n}"
echo "wrong: {\"name\":\"$name\",\"n\":$n}" | sed 's/^wrong: //' | jq . 2>&1 | head -n 1
jq -cn --arg name "$name" --argjson n "$n" '{name: $name, n: $n, items: []}'
```

```bash
./build.sh
```

```text
wrong: {"name":"Omar "Big" O\Brien","n":3}
jq: parse error: Invalid numeric literal at line 1, column 19
{"name":"Omar \"Big\" O\\Brien","n":3,"items":[]}
```

- `{ }` in a `jq` program builds a new object. Simple names may stand there without quotes, as `name:` does. In the output, `jq` adds the quotes, because JSON needs them.
- `-n` reads no input, `-c` writes everything in one line.
- `--arg name value` hands over a **text**, `--argjson` a number, `true`, or ready JSON. Inside the program, they are `$name` and `$n`.
- Therefore the program stands in single quotes, as with `awk`. The same rule again: data are not glued into a program.

Why is `-c` so useful for loops? A line break **inside** a value is written as the two characters `\n`. So one object is always exactly one line, and `while IFS= read -r row` is safe. (With `-r`, the line break would become a real one.)

To change a file: `jq '.total = 990' order.json > new.json && mv new.json order.json`. (`jq` has no `-i`, and you know why `> order.json` directly would be a bad idea.)

### `curl` for scripts

```bash
curl -fsS http://127.0.0.1:8099/orders/99; echo "code $?"
curl -fsS http://127.0.0.1:1/; echo "code $?"
curl -fsS --max-time 1 http://127.0.0.1:8099/slow; echo "code $?"
```

```text
curl: (22) The requested URL returned error: 404
code 22
curl: (7) Failed to connect to 127.0.0.1 port 1 after 0 ms: Could not connect to server
code 7
curl: (28) Operation timed out after 1001 milliseconds with 0 bytes received
code 28
```

| Option | Does |
| --- | --- |
| `-f` | Codes from 400 on become an error: exit code 22 |
| `-sS` | Silent, but show errors |
| `--max-time 10` | At most 10 seconds for one try, from the first step to the last byte. **Without it, `curl` can wait for hours** |
| `--connect-timeout 3` | At most 3 seconds for the connection |
| `-L` | Follow to the new address. Only for questions: after 301, 302 or 303, a `POST` becomes a `GET` without your data |
| `-o file` | Save the answer. With `-f`, an error page is not written into the file. But if the connection breaks in the middle, half a file is left: save to a temporary name, then `mv` |
| `-H "Name: value"` | A header line |
| `--json "$data"` | Sends data as POST, with the right headers. In older scripts: `-d` or `--data "$data"` (only sends) and the header by hand |
| `-d "$data"` | Also sends data as POST, but says that they come from a form (`application/x-www-form-urlencoded`). For JSON, take `--json`. Careful with [data that begin with @](#data-that-begin-with-) |
| `-X DELETE` | Another method |
| `--fail-with-body` | Like `-f`, but it still shows the answer, in which the reason often stands |

In `-d`, and in a URL, `&` separates one parameter from the next, and in a URL, `?` begins the list: `/search?drink=tea&size=2`. So a value that contains `&` itself, such as `fish & chips`, would be cut in two. `--data-urlencode "drink=$text"` writes it in a safe way. A URL may not contain a space either (`curl` stops with code 3). There it is written as `%20`: a percent sign and the number of the character in hexadecimal. (The space has the number 32, and this is 20 in hexadecimal.)

Exit codes that you meet: 6 name not found, 7 no connection, 22 error from `-f`, 28 too slow, 60 certificate not valid. (Please do not "repair" 60 with `-k`. This switches off the check of who you are talking to.)

### Both: the code and the answer

`-f` is enough for many scripts. If you want to react to the code, let `curl` print it at the end, with `-w '%{http_code}'`. If it prints `000`, there was no answer at all: the name is wrong, nobody listens, or the time was over. Then the reason is in the exit code of `curl`.

```bash title="call.sh"
#!/usr/bin/env bash
set -u
base=http://127.0.0.1:8099

# call METHOD PATH [JSON]: sets $status and $body. Returns 1 if there was no answer.
call() {
  local answer opts=(-sS --max-time 10 -X "$1" -w '\n%{http_code}')
  if (( $# > 2 )); then opts+=(--json "$3"); fi
  answer=$(curl "${opts[@]}" "$base$2") || return 1
  status=${answer##*$'\n'}
  body=${answer%$'\n'*}
}

for path in /orders/1 /orders/99; do
  call GET "$path" || exit 1
  case $status in
    2??) echo "customer: $(jq -r .customer <<< "$body")" ;;
    404) echo "$path does not exist" ;;
    *)   echo "$path: unexpected $status" >&2 ;;
  esac
done

call POST /orders "$(jq -cn --arg c 'Omar "O"' '{customer: $c, total: 500}')" || exit 1
echo "$status $body"
```

```bash
./call.sh
```

```text
customer: Omar
/orders/99 does not exist
201 {"nr": "BC-6", "customer": "Omar \"O\"", "total": 500, "paid": false}
```

(Each run of this script adds one more order. If the numbers on this page do not fit any more, stop the service and start it again.)

`-w` writes something after the answer, here a line break and the code. The two forms from the page about text cut it apart: `##*` takes the last line, `%` takes everything before it.

```boxes
title What is in the variable answer, and how it is cut
row answer
seg {"nr": "BC-1", ...} | the body | green | 3
seg \n | the last line break | gray
seg 200 | the code | blue | 2
row The cuts
seg ${answer%$'\n'*} | everything before the last line break | green | 3
seg cut | here | gray
seg ${answer##*$'\n'} | everything behind it | blue | 2
```

### Pages

A service never sends 10,000 entries at once. It sends the first 100, and says where it goes on:

```scene
title Following .next until it is null
u gear 0,0.6 "url" "where to ask"
s server 60,0.6 "the service" "2 orders at a time"
c list 100,0.6 "our list" "grows"
step `url` begins with the address of the first page. | u>s "GET /orders" blue | hi u
step The answer has two orders, and a field `next` with the address of page 2. | s>c "2 orders" green ; s>u "next: page 2" orange | hi s
step The same again, with the new address. | u>s "GET page 2" blue | hi u
step Two more orders, and the address of page 3. | s>c "2 orders" green ; s>u "next: page 3" orange | hi s
step On the last page, `next` is `null`. So `url` becomes empty, and the loop ends. | s>c "2 orders" green ; s>u "next: null" red | hi c
```

```bash title="pages.sh"
#!/usr/bin/env bash
set -u
url=http://127.0.0.1:8099/orders
count=0
while [[ -n $url ]]; do
  body=$(curl -fsS --max-time 10 "$url") || exit 1
  mapfile -t names < <(jq -r '.orders[].customer' <<< "$body")
  echo "page: ${names[*]}"
  (( count += ${#names[@]} ))
  url=$(jq -r '.next // empty' <<< "$body")
done
echo "$count orders"
```

```bash
./pages.sh
```

```text
page: Omar Hotel Sun, Harbour
page: Anna Maria The "Old" Mill
page: Þórdís Omar "O"
6 orders
```

`// empty` gives nothing at all instead of `null`, and the loop ends. The name of the field is different for each service: `next`, a number of the page, or a line `Link:` in the headers. If you forget the pages, your script works well until the 101st order.

### Try again, politely

```bash
curl -fsS --retry 4 --retry-delay 1 --max-time 10 http://127.0.0.1:8099/shaky 2>&1
```

```text
curl: (22) The requested URL returned error: 503
curl: (22) The requested URL returned error: 503
{"status": "ok", "try": 3}
```

The first two answers were 503, the third one was good. `--retry` repeats only what can get better: too slow, 408, 429, 500, 502, 503 and 504. It waits as long as the service says in `Retry-After`. Without `--retry-delay`, it waits 1, 2, 4, 8 seconds: this is better for real services, and we wrote 1 only so that the page is quick. For your own loops, you know the pattern from the [page about loops](/programming/bash/07-loops/).

**How long does this take together?** `--max-time` counts for **each try**. With `--retry 4 --max-time 10`, there can be five tries of 10 seconds, plus the pauses. `--retry-max-time 60` starts no new try after 60 seconds. And `timeout 90 curl ...` is the hard limit for everything.

**Careful with POST.** If the answer gets lost, you do not know whether the order was created. A second try may order twice. Good services accept a number that you make up (`Idempotency-Key`), and do the same order only once.

### Tokens are keys

Many services want to know who is asking. They give you a **token**, a long secret text, and you send it with each question in a header. Nearly all expect the same fixed form: `Authorization: Bearer TOKEN` ("bearer" is the one who carries it). In the script, `umask 077` means that new files can be read only by you ([more about it](/linux/03-permissions/)).

```bash title="token.sh"
#!/usr/bin/env bash
set -u
token_file=~/.config/cup/token
mkdir -p ~/.config/cup
( umask 077; echo "s3cret-t0ken" > "$token_file" )   # only for practice: our service wants this token
ls -l "$token_file" | cut -c1-10

curl -fsS --max-time 10 \
  -H @<(printf 'Authorization: Bearer %s\n' "$(< "$token_file")") \
  http://127.0.0.1:8099/me
```

```bash
./token.sh
```

```text
-rw-------
{"user": "lena"}
```

- **Not in the script**, because scripts go into Git. The line with `umask` breaks this rule, so that you have something to practise with. In real life, you do this once, by hand, and the script only reads the file: `( umask 077; read -rs t; printf '%s\n' "$t" > ~/.config/cup/token )`. Then paste the token and press Enter. (`-s`: you do not see it.)
- **Not as an argument.** Everybody on the computer can see arguments with `ps`. `-H @file` reads the header from a file, and `<( )` makes a "file" that exists only for this moment. `printf` is built into Bash, so no process shows the token.
- **Not in the log.** `set -x` prints it, and so does `curl -v`, which shows the whole conversation with all headers.
- **Not over `http://`.** There, everybody on the way can read it. A token belongs only to an address with `https://`. (Our practice service is on the same computer.)
- `$(< file)` is a short form for `$(cat file)`, without a process.

In CI systems and containers, tokens come from environment variables or mounted files. The rest of the rules stays the same.

### Data that begin with @

`curl` has one sign with a special meaning: `@` in front of a value.

```boxes
title What curl does with -d "$note"
row note='two cups'
seg two cups | an ordinary text | blue
seg sent as it is | "two cups" | green
row note='@/etc/hostname'
seg @ | "a file follows" | red
seg /etc/hostname | curl opens this file | orange
seg its content is sent | not the text | red
```

:::danger[A text that begins with @]
For `-d` and `--json`, a value that begins with `@` is the **name of a file**, and `curl` sends the content of this file. This is useful if you want it. But what if the text comes from a customer?
:::

A customer writes a note for the driver. With `-G`, `curl` puts the data into the address, so we can see what would be sent. (`-w '%{url_effective}'` prints the address that was really used.)

```bash
note='@/etc/hostname'
curl -s -o /dev/null -G -d "$note" -w '%{url_effective}\n' http://127.0.0.1:8099/health
curl -s -o /dev/null -G --data-raw "$note" -w '%{url_effective}\n' http://127.0.0.1:8099/health
```

```text
http://127.0.0.1:8099/health?beans
http://127.0.0.1:8099/health?@/etc/hostname
```

The first line sent the **content** of the file, here the name of the computer. With another path, it would be a password. For foreign text, use one of these:

| What you send | Safe form |
| --- | --- |
| JSON | Build it with `jq -n --arg`. The result begins with `{`, never with `@` |
| One text, unchanged | `--data-raw "$text"` |
| A field of a form | `--data-urlencode "note=$text"`, with the name in front |
| A field next to an uploaded file | `--form-string "note=$text"` |

**Sending files.** The `@` is right when you want it:

| You write | It sends |
| --- | --- |
| `-F "photo=@cup.jpg" -F "title=Cup"` | A form with a file, as the upload button on a web page does |
| `--data-binary @data.csv` | Exactly the content of the file |
| `-d @data.csv` | The content **without its line breaks**. Rarely what you want |

In `-F`, a value that begins with `@` or `<` is also the name of a file. This is why foreign text belongs into `--form-string`.

### Is the answer what I think?

```bash title="shape.sh"
#!/usr/bin/env bash
set -u -o pipefail
get_total() {
  curl -fsS --max-time 10 "$1" | jq -er '.total | numbers'
}
for path in orders/1 html odd; do
  if total=$(get_total "http://127.0.0.1:8099/$path" 2>/dev/null); then
    echo "$path: $total"
  else
    echo "$path: no usable answer"
  fi
done
```

```bash
./shape.sh
```

```text
orders/1: 1240
html: no usable answer
odd: no usable answer
```

`/html` answers with a web page and code 200, as a login page or a broken proxy does. `/odd` sends the total as a text. `numbers` lets only numbers through. With `-e` and `pipefail`, one `if` catches all: no answer, a bad code, no JSON, a missing field, a wrong type.

## Worked example

**Problem:** all open orders of the delivery service, as a CSV file for Mira's spreadsheet.

1. **Ask once by hand**, and look at the tree. `jq .` prints it nicely, `jq 'keys'` shows only the names. A comma asks two questions about the same input, and prints both answers.

   ```bash
   curl -fsS http://127.0.0.1:8099/orders | jq -c 'keys, .orders[0]'
   ```

   ```text
   ["next","orders"]
   {"nr":"BC-1","customer":"Omar","total":1240,"paid":true}
   ```

2. **Develop the filter with one saved answer**, not with the service. Save it with `-o page.json`. It is faster, and you do not disturb anybody.
3. **Put it together:** pages, errors, CSV with a header, and the file appears only when it is complete.

   ```bash title="export.sh"
   #!/usr/bin/env bash
   set -u -o pipefail
   out=${1:?usage: export.sh FILE}
   url=${2:-http://127.0.0.1:8099/orders}
   tmp=$(mktemp "$out.XXXXXX") || exit 1   # makes an empty file with a new name, and prints the name
   echo 'nr,customer,total' > "$tmp"

   while [[ -n $url ]]; do
     if ! body=$(curl -fsS --retry 3 --max-time 10 "$url"); then
       echo "no answer from $url, nothing written" >&2
       exit 1
     fi
     if ! jq -r '.orders[] | select(.paid | not) | [.nr, .customer, .total] | @csv' \
         <<< "$body" >> "$tmp"; then
       echo "unexpected answer from $url, nothing written" >&2
       exit 1
     fi
     url=$(jq -r '.next // empty' <<< "$body")
   done

   chmod 644 "$tmp"                 # mktemp makes a file that only you can read
   mv "$tmp" "$out"
   echo "$(( $(wc -l < "$out") - 1 )) open orders in $out" >&2
   ```

   (`mktemp` replaces the six `X` by random characters. The temporary file lies next to the target, so that `mv` is one single step.)

4. **Test, the good way and the bad way:**

   ```bash
   ./export.sh open.csv && cat open.csv
   ./export.sh other.csv http://127.0.0.1:8099/html; ls other.csv
   ```

   ```text
   4 open orders in open.csv
   nr,customer,total
   "BC-2","Hotel Sun, Harbour",9800
   "BC-4","The ""Old"" Mill",3050
   "BC-5","Þórdís",450
   "BC-6","Omar ""O""",500
   jq: parse error: Invalid numeric literal at line 1, column 19
   unexpected answer from http://127.0.0.1:8099/html, nothing written
   ls: cannot access 'other.csv': No such file or directory
   ```

   In the `jq` line, `select(.paid | not)` keeps the orders that are not paid: `not` turns true and false around, and stands **behind** a pipe.

5. **What is still missing?** The temporary file stays if something goes wrong. The [page about cleaning up](/programming/bash/19-clean-up-and-signals/) solves this for all scripts at once.

## Demo lab

Files are in
[`labs/programming/bash/16-json-and-apis`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/16-json-and-apis), on your computer `/labs/16-json-and-apis` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/orders.sh`. The address of the service comes from the environment variable `ORDERS_URL`, and without it, it is `http://127.0.0.1:8099`.

1. `orders.sh get N`: prints `NR: CUSTOMER, TOTAL`. If the order does not exist: `order N not found` on the error channel, exit code 3.
2. `orders.sh list`: all orders from **all pages**, one line per order: number, tab, customer.
3. `orders.sh sum`: the sum of the totals of all orders.
4. `orders.sh add CUSTOMER TOTAL`: creates an order, prints the new number. It must work for customers with quotes and backslashes. TOTAL must be a whole number, otherwise exit code 2.
5. If there is no answer, or an unexpected one: a message on the error channel, exit code 1. Wrong usage: exit code 2.
6. Check it: `bash /labs/16-json-and-apis/check.sh ~/bash/orders.sh`. The check starts its own service. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```bash title="orders.sh"
#!/usr/bin/env bash
set -u -o pipefail
base=${ORDERS_URL:-http://127.0.0.1:8099}

die() { echo "$2" >&2; exit "$1"; }
usage() { die 2 "usage: orders.sh get N | list | sum | add CUSTOMER TOTAL"; }

# call URL [curl options]: sets $status and $body
call() {
  local answer url=$1
  shift
  answer=$(curl -sS --max-time 10 -w '\n%{http_code}' "$@" "$url") ||
    die 1 "no answer from $url"
  status=${answer##*$'\n'}
  body=${answer%$'\n'*}
}

# all FILTER: runs a jq filter on every order of every page
all() {
  local url=$base/orders
  while [[ -n $url ]]; do
    call "$url"
    [[ $status == 200 ]] || die 1 "unexpected answer: $status"
    jq -r ".orders[] | $1" <<< "$body" || die 1 "unexpected answer from $url"
    url=$(jq -r '.next // empty' <<< "$body")
  done
}

case ${1:-} in
  get)
    [[ $# == 2 && $2 =~ ^[0-9]+$ ]] || usage
    call "$base/orders/$2"
    case $status in
      200) jq -er 'select(.nr and .customer and .total != null) | "\(.nr): \(.customer), \(.total)"' <<< "$body" ||
             die 1 "unexpected answer" ;;
      404) die 3 "order $2 not found" ;;
      *)   die 1 "unexpected answer: $status" ;;
    esac
    ;;
  list)
    all '"\(.nr)\t\(.customer)"'
    ;;
  sum)
    totals=$(all '.total') || exit 1        # first everything, then add: no sum of a half list
    awk '{ s += $1 } END { print s + 0 }' <<< "$totals"
    ;;
  add)
    [[ $# == 3 && -n $2 && $3 =~ ^[0-9]+$ ]] || usage
    data=$(jq -cn --arg c "$2" --argjson t "$(( 10#$3 ))" '{customer: $c, total: $t}')
    call "$base/orders" --json "$data"
    [[ $status == 201 ]] || die 1 "unexpected answer: $status"
    jq -er '.nr' <<< "$body" || die 1 "unexpected answer"
    ;;
  *) usage ;;
esac
```

`select(.nr and .customer and .total != null)` checks the form of the answer: `jq` has `and` and `or`. The number and the name must not be missing. The total is compared with `null`, so that you see the question clearly: "is it there?", and 0 is allowed.

In `all`, the filter is glued into the program of `jq`. This is allowed here, because it comes only from the script itself, never from outside.

</details>

## Exercises

**Recall**

1. What is the difference between `{ }` and `[ ]` in JSON?
2. What does `-r` do in `jq`, and what does `-e`?
3. Which three options should every `curl` in a script have?

**Apply**

4. Print all names of items from `order.json` that begin with `c`. (`startswith("c")` is a function of `jq`.)
5. Add a third item to `order.json`, `soup` with `n` 1. (`+=` works for lists.)
6. Print one line `NAME x N` for each item of `order.json`, for example `tea x 2`. (You know `"\( )"`.)

**Troubleshoot**

7. A script creates a file with the name `null.txt`. Where do you look?
8. `curl -s "$url" | jq .` says `parse error: Invalid numeric literal at line 1, column 10`. What did the service probably send?
9. `curl http://cup.example/a?x=1&y=2` starts something in the background, and `y` is missing. Why?

**Design**

10. A service allows 60 questions per minute. You need data for 500 customers. What do you do?
11. Where do you put the token for a script that runs each night on a server?
12. When is a script with `curl` and `jq` no longer the right tool?

<details>
<summary>Solutions</summary>

1. `{ }` has names with values, `[ ]` values in an order.
2. `-r` prints texts without quotes. `-e` makes the exit code depend on the result.
3. `-f` (or a check of the code), `-sS`, and `--max-time`.
4. ```bash
   jq -r '.items[].name | select(startswith("c"))' order.json
   ```

   ```text
   cake
   ```

5. ```bash
   jq -c '.items += [{name: "soup", n: 1}] | .items' order.json
   ```

   ```text
   [{"name":"tea","n":2},{"name":"cake","n":1},{"name":"soup","n":1}]
   ```

6. ```bash
   jq -r '.items[] | "\(.name) x \(.n)"' order.json
   ```

   ```text
   tea x 2
   cake x 1
   ```

7. At a `jq -r` with a missing or wrongly written name. `// empty` or `-e`, and a check whether the variable is empty.
8. No JSON. Often a web page (`<html>`), a login page or a text. Look at it: `curl -sS -i "$url" | head`. (`-i` also shows the headers of the answer.)
9. No quotes. `&` ends the command and puts it into the background. Always `"$url"`.
10. First look whether one question can give many customers. Otherwise wait about a second between two questions, react to 429 and `Retry-After`, and save results that you already have.
11. In a file that only the user of the script can read (600), or in the secret store of the system, for example `LoadCredential` of systemd. Never in the script, in Git, or on the command line.
12. With many steps that depend on each other, with several services, with complicated data, or if you need tests for all errors. Then Python or Go.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh CUSTOMER TOTAL` creates an order and prints its number.

```bash title="broken.sh"
#!/usr/bin/env bash
answer=$(curl -s -X POST http://127.0.0.1:8099/orders -d "{\"customer\": \"$1\", \"total\": $2}")
nr=$(echo $answer | grep -o '"nr": "[^"]*"' | cut -d'"' -f4)
echo "created: $nr"
exit 0
```

**What Lena reports:** "`./broken.sh Omar 700` works. `./broken.sh 'Anna "Mia" Maria' 700` says `created:` and nothing behind it. When the service is off, it also says `created:`. The script that calls it never notices anything."

<details>
<summary>Solution</summary>

1. The JSON is glued. A quote in the name breaks it. `jq -n --arg`.
2. No `-f`, no `-S`, no time limit. Errors look like an empty answer.
3. `grep` and `cut` on JSON break as soon as the service writes `"nr":"..."` without a space.
4. `exit 0` hides everything.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u -o pipefail
data=$(jq -cn --arg c "$1" --argjson t "$2" '{customer: $c, total: $t}') || exit 2
if ! nr=$(curl -fsS --max-time 10 --json "$data" http://127.0.0.1:8099/orders | jq -er '.nr'); then
  echo "order was not created" >&2
  exit 1
fi
echo "created: $nr"
```

```bash
./fixed.sh 'Anna "Mia" Maria' 700
pkill -f '[s]ervice.py'; sleep 1
./fixed.sh Omar 5; echo "exit code $?"
```

```text
created: BC-7
curl: (7) Failed to connect to 127.0.0.1 port 8099 after 0 ms: Could not connect to server
order was not created
exit code 1
```

The service is stopped now. This was also the test for "nobody answers".

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `jq -r '.items[].name'` print?
- The first name
+ The names of all entries, one per line
- The number of names
! `[]` without a number means each one.

? Type the option of `jq` that prints texts without quotes.
= -r
! Raw.

? A field is missing. What does `jq -r '.phone'` print?
- Nothing, and an error
+ `null`
- An empty line
! With exit code 0. `-e` or `// empty` help.

? How do you put a Bash variable into new JSON?
- `"{\"name\": \"$x\"}"`
+ `jq -n --arg x "$x" '{name: $x}'`
- `sed "s/NAME/$x/"`
! `jq` protects quotes and backslashes in the value.

? Which option of `curl` turns code 404 into an exit code that is not 0?
+ `-f`
- `-s`
- `-L`
! The exit code is 22.

? Why does every `curl` in a script need `--max-time`?
- To make it faster
+ Because it could otherwise wait very long
- Because the service demands it
! A connection that hangs also makes your script hang.

? Which code is worth a second try?
- 401
- 404
+ 503
! The service has a problem that may go away. A wrong token does not get better.

? Why is a token as an argument of `curl` a problem?
- It is too long
+ Other users see it with `ps`
- `curl` prints it
! Read it from a file with `-H @file`.

? A list of orders has always exactly 100 entries. What did you forget?
+ The next pages
- The option `-r`
- The token
! Services divide long lists.

? Type the exit code of `curl` for "no connection".
= 7
! 6 is a name that was not found, 28 is too slow.
```

## Common mistakes

- **`grep`, `sed` and `cut` on JSON.** Every change of the order or of the spaces breaks it.
- **No quotes around the URL.** `&`, `?` and `*` have a meaning in the shell.
- **Spaces and umlauts in a URL.** `curl -G --data-urlencode "q=$text" "$url"` writes them correctly.
- **`-d "$text"` with foreign text.** `@` at the beginning means a file.
- **`jq` for each value.** Twenty calls for one answer. Take all with one `@tsv`.

## In production

- **Health checks and deploys** are full of `curl -fsS` and `jq -e`. Cloud tools such as `aws`, `kubectl -o json` and `gh api` print JSON, too, so `jq` is a tool for every day.
- **YAML:** there are two programs with the name `yq`. Ask `yq --version` before you copy an example.
- **Load:** a script on 500 servers that asks every full minute is an attack with good intentions. Let each one wait a random time first: `sleep $(( RANDOM % 60 ))`.

## For looking up

You do not need to learn these two tables. Read them once quickly, so that you know that the answer is here.

<details>
<summary>curl: the case, and what helps</summary>

| Your case | What helps |
| --- | --- |
| A value from a **header** of the answer | `-w '%header{etag}'`. If you cut it out of `curl -i` or `-D FILE`, there is an invisible `\r` at the end: `${v%$'\r'}`. Search names with `grep -i`: they may come in small letters |
| Where does a redirect lead? | `-o /dev/null -w '%{redirect_url}'` |
| A value inside of the **path** (`/drinks/NAME`) | `jq -rn --arg x "$name" '$x \| @uri'` writes `/`, `?` and spaces as `%2F`, `%3F` and `%20`. `--data-urlencode` is only for the part behind the `?` |
| `[ ]` or `{ }` in the URL | `curl` reads them as patterns for several addresses, also inside quotes. `-g` switches this off |
| Data from a pipe | `--json @-`. The `-` means the standard input, as so often |
| Several addresses in one call | The exit code is only that of the **last** one. `--fail-early` stops at the first error |
| A large download | `--speed-limit 1000 --speed-time 30`: give up if it is slower than 1000 bytes per second for 30 seconds. A slow, healthy download may take its time |
| Two people change the same thing | The answer to `GET` has a mark for its version, the `ETag`. Send it back with the `PUT`: `-H "If-Match: $etag"`. If somebody was faster, the service says 412: begin again with `GET` |
| Options that nobody wrote | `curl` reads `~/.curlrc` at each start. `curl -q ...`, as the very first option, ignores this file |
| `-u NAME:PASSWORD` | Sends both only translated into base64, which anybody can translate back. So only with `https://`, and not as an argument |

</details>

<details>
<summary>jq: the case, and what helps</summary>

| Your case | What helps |
| --- | --- |
| A list as one text | `jq -r '.tags \| join(",")'` |
| Values that contain line breaks, into an array | `mapfile -d '' -t a < <(jq --raw-output0 '.[]' FILE)`: a zero byte after each value (from `jq` 1.7 on) |
| A text in base64, as in a secret of Kubernetes | `jq -r '.data.password \| @base64d'`. `@base64` is the way back |
| Only the values of an object | `.[]` works there, too. `keys` gives the names, sorted. `keys_unsorted` leaves the order of the file |
| Which file is this from? | `jq -r '"\(input_filename): \(.nr)"' *.json` |
| More than two ways | `if A then X elif B then Y else Z end` |

</details>

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: HTTP and APIs](/programming/python/25-http-and-apis/) | One client for many questions, four time limits, tests without a service |
| [Go: HTTP clients](/programming/go/29-http-clients/) | You describe the form of the answer as a type, and wrong forms are noticed |

## Oral questions

1. *What can go wrong with a call to a service, and how do you notice it?* Strong answer: four levels: connection, code, form, content, with one option for each. ([Why this matters](#why-this-matters))
2. *How do you make JSON with a value from a variable?* Strong answer: `--arg`, `--argjson`, why gluing breaks. ([Build JSON](#build-json-never-by-gluing))
3. *Which errors do you repeat?* Strong answer: time, 429, 5xx; growing pauses; POST only with a key. ([Try again, politely](#try-again-politely))
4. *How does a script get its token?* Strong answer: file with 600 or environment, not `ps`, not Git, not the log. ([Tokens are keys](#tokens-are-keys))
5. *How do you read a list with 5,000 entries?* Strong answer: follow the pages until there is no next one, an error in the middle ends everything. ([Pages](#pages))

## Cheat sheet

| Task | How |
| --- | --- |
| One value | `jq -r '.a.b'` |
| Each entry | `jq -r '.list[].name'` |
| Choose | `jq '.list[] \| select(.n > 1)'` |
| Columns | `jq -r '.list[] \| [.a, .b] \| @tsv'` |
| Value if missing | `.a // "none"`, `.a // empty` |
| Exists? | `jq -e '.a' > /dev/null` |
| Build | `jq -n --arg x "$x" --argjson n 3 '{x: $x, n: $n}'` |
| Ask | `curl -fsS --max-time 10 "$url"` |
| Send | `curl -fsS --max-time 10 --json "$data" "$url"` |
| Code and answer | `-w '\n%{http_code}'`, then `##*` and `%` |
| Again | `--retry 4` |
| Foreign text | `--data-raw`, `--data-urlencode "a=$x"`, `--form-string "a=$x"` |
| Token | `-H @<(printf 'Authorization: Bearer %s\n' "$t")` |

## Primary sources

- [jq manual](https://jqlang.org/manual/)
- [curl: manual page](https://curl.se/docs/manpage.html) and [exit codes](https://everything.curl.dev/cmdline/exitcode.html)
- [RFC 9110: HTTP status codes](https://www.rfc-editor.org/rfc/rfc9110#name-status-codes)

```next
You can ask a service, and you notice when it lies.
But then Mira looks at the 300 orders. "Which drink earns the most? And who are the customers from Selfoss?" Lena begins to write a loop in a loop in a loop. Omar needs one line. And one of his lines is wrong, although it prints a nice result.
/programming/bash/16b-more-json/ | Questions to JSON
```
