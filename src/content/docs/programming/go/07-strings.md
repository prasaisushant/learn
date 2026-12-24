---
title: Strings, bytes and runes
description: What a text is in memory, UTF-8, why len is not the number of letters, building text quickly, searching, and regular expressions.
sidebar:
  label: Strings, bytes and runes
  order: 7
---

*Tested with Go 1.27.5 on Linux (x86-64). Time: about 90 minutes with the exercises.*

```story
Þórdís is a friendly person. She sends you the photo of the cup with a smiley. "Is this a password?"
You look into the database: `Þórdís`. Correct. You look at the printer: nonsense. And at the bottom of the receipt, names are cut after eleven letters, but "Þórdís Ólafs" is cut after seven, with a strange `�` at the end.
Nobody has done anything wrong with her name. Somebody has done something wrong with **bytes**.
```

```guess
? What is `len("Þórdís")`? It has six letters.
- 6
+ 9
- 12
! `len` counts bytes, not letters. Þ, ó and í need two bytes each. If you remember only one thing from this page, take this one.
```

## The basics first

A computer stores only numbers. So for text, people needed a list: which number stands for which letter?

**First there was ASCII**, in the 1960s. It has 128 signs: A is 65, B is 66, a is 97, 0 is 48. One sign fits into one byte. But there is no é, no ü, no अ and no 😀.

**Today there is Unicode**, one large list for all writing systems of the world, with more than 150,000 signs. Each one has a number, its **code point**. It is written as `U+` and the number in hexadecimal: A is `U+0041`, é is `U+00E9`, ☕ is `U+2615`. (`fmt.Printf("%U\n", 'é')` prints it in this form.)

**How do you store such a large number?** Four bytes for each sign would be a waste for simple English text. So there is **UTF-8**, a clever packing: frequent signs need one byte, others two, three or four.

```boxes
title The same rule, four sizes
row A
seg 41 | 1 byte | blue
row é
seg C3 | | green
seg A9 | 2 bytes | green
row ☕
seg E2 | | orange
seg 98 | | orange
seg 95 | 3 bytes | orange
row 😀
seg F0 | | purple
seg 9F | | purple
seg 98 | | purple
seg 80 | 4 bytes | purple
```

**A useful rule:** every byte of a larger sign is 128 or more. A byte below 128 is **always** a real simple sign. So when you cut at a comma or a line break, you never cut a letter in two, and you need no runes for it.

When Go compares texts with `<` and `>`, it compares these bytes, from left to right, and the first difference decides. So `"10" < "9"` is true (the sign 1 comes before 9), and `"Zebra" < "ant"` too, because all capital letters have smaller numbers than the small ones. A text that is only the beginning of another one is the smaller one.

UTF-8 was invented by Ken Thompson and Rob Pike, in 1992. Fifteen years later, the same two people (with Robert Griesemer) began to design Go. So it is no surprise that in Go, everything is UTF-8.

Now three words, and the whole page is clear:

```cards
box | `byte` | One byte, a number from 0 to 255. A string **is** a row of bytes
letter | `rune` | One code point, so one sign of Unicode. In memory it is an `int32`
file | `string` | Read-only bytes, normally packed as UTF-8
```

See all three at work:

```go title="look/main.go"
package main

import "fmt"

func main() {
	s := "Aé☕"

	fmt.Println(len(s), "bytes")
	for i := range len(s) {
		fmt.Printf("%x ", s[i])
	}
	fmt.Println()

	for i, r := range s {
		fmt.Printf("at byte %d: %c U+%04X\n", i, r, r)
	}
}
```

```text
6 bytes
41 c3 a9 e2 98 95 
at byte 0: A U+0041
at byte 1: é U+00E9
at byte 3: ☕ U+2615
```

- `s[i]` gives one **byte**.
- `for i, r := range s` gives one **rune** after the other. It unpacks the UTF-8 for you. The index jumps: 0, 1, 3, because é needs two bytes.
- `%c` prints a rune as a sign, `%x` prints a number in hexadecimal.

:::tip[First visit?]
Remember: `len` and `s[i]` work with bytes, `range` works with letters. Then learn the [tools of `strings`](#the-tool-box-strings). You will use them every day.
:::

## Why this matters

A login page allowed 72 letters for a password. The function behind it could work with 72 **bytes**. For nearly all people, this is the same. An emoji needs four bytes. For people who used only emojis, everything after the 18th sign was silently ignored. Any password with the same beginning worked.

Bytes and letters are different things. If you mix them up, names are cut in the middle of a letter, limits are wrong, and file names disappear. In a country with accents, or on a website for the whole world, this is not a rare case.

## Objectives

After this page you can:

- explain ASCII, Unicode, UTF-8, byte and rune in one sentence each
- predict `len`, `s[i]` and `range` for a text with accents
- cut a text without destroying a letter
- split, search, replace, trim and join with `strings`
- build a long text without wasting time and memory
- write a simple regular expression, and say when not to
- find the reason for signs such as `Ã©` and `�`

## Prerequisites

- [Slices](/programming/go/05-slices/)
- [Decisions and loops](/programming/go/03-decisions-and-loops/)

## Mental model

```mermaid
flowchart LR
  T["what you see<br/>é"] -->|Unicode: the list| N["rune<br/>U+00E9 = 233"]
  N -->|UTF-8: the packing| B["bytes<br/>C3 A9"]
  B -->|unpack| N
```

Unicode answers "which number has this sign?" UTF-8 answers "how do I write this number into bytes?" Most strange signs on a screen come from one mistake: the bytes were packed with one rule and unpacked with another one.

## In depth

### A string is a small note too

Like a slice, a string in memory is a note that points to bytes. It has only two parts: where, and how long. There is one big difference: **the bytes can never change**.

```go title="readonly/main.go" fails
package main

import "fmt"

func main() {
	s := "tea"
	s[0] = 's'
	fmt.Println(s)
}
```

```text
# command-line-arguments
readonly/main.go:7:2: cannot assign to s[0] (neither addressable nor a map index expression)
```

`cannot assign to s[0]` is all you need of this message. The part in brackets says it in the language of the compiler: this is no place into which one can put something.

This has good consequences. Nobody can change a text behind your back. Copying is cheap, because two notes may point to the same bytes safely. And a string can be the key of a map.

To change something, make a new string:

```go title="change/main.go"
package main

import (
	"fmt"
	"strings"
)

func main() {
	s := "tea"
	s = "s" + s[1:]
	fmt.Println(s)

	fmt.Println(strings.ToUpper(s), s)
}
```

```text
sea
SEA sea
```

`strings.ToUpper` does not change `s`. It returns a new text. This is true for all functions of `strings`. If you write `strings.ToUpper(s)` alone in a line, nothing happens. (Neither the compiler nor `go vet` warns you.)

### Double quotes, single quotes, backquotes

| Written | Type | Use |
| --- | --- | --- |
| `"tea\n"` | `string` | Normal text. `\n` is a new line |
| `` `C:\new` `` | `string` | Everything as it is, also over several lines |
| `'t'` | `rune` | Exactly **one** sign. It is a number |

```go title="quotes/main.go"
package main

import "fmt"

func main() {
	r := 't'
	fmt.Println(r, string(r))
	fmt.Println(r+1, string(r+1))
	fmt.Println('7' - '0')
	fmt.Println("\u2615 \x41")
}
```

```text
116 t
117 u
7
☕ A
```

- `'t'` is the number 116. With `string(r)`, you get the text again.
- `'7' - '0'` is 7. The digits have the numbers 48 to 57 in order, so this turns a digit into its value.
- `\u2615` is a sign by its Unicode number, `\x41` a single byte.

### How many letters?

```go title="howmany/main.go"
package main

import (
	"fmt"
	"unicode/utf8"
)

func main() {
	for _, s := range []string{"Lena", "Þórdís", "☕☕", "👩‍🍳"} {
		fmt.Println(s, "bytes:", len(s), "runes:", utf8.RuneCountInString(s))
	}
}
```

```text
Lena bytes: 4 runes: 4
Þórdís bytes: 9 runes: 6
☕☕ bytes: 6 runes: 2
👩‍🍳 bytes: 11 runes: 3
```

The last one looks like a single sign: a cook. But it consists of three code points: a woman, an invisible connector, and a pan. So even runes are not always "what a person sees as one letter". The proper word for that is **grapheme cluster**. In the same way, é can be one rune, or two: an `e` and an accent that is put on top. They look the same, but `==` says that they are different.

For most programs, counting runes is good enough. If you write a text editor, look at the package `github.com/rivo/uniseg`. If you compare names from different sources, bring them into one form first, with `golang.org/x/text/unicode/norm`.

### Cut without damage

```go title="cutsafe/main.go"
package main

import "fmt"

func firstRunes(s string, n int) string {
	count := 0
	for i := range s {
		if count == n {
			return s[:i]
		}
		count++
	}
	return s
}

func main() {
	name := "Þórdís Ólafs"

	bad := name[:11]
	fmt.Printf("%s %q\n", bad, bad)

	fmt.Println(string([]rune(name)[:10]))
	fmt.Println(firstRunes(name, 10))
	fmt.Println(firstRunes("Tom", 10))
}
```

```text
Þórdís � "Þórdís \xc3"
Þórdís Óla
Þórdís Óla
Tom
```

- `name[:11]` cuts at a **byte**. Here, it hits the middle of a letter. The rest is no valid UTF-8, so the screen shows `�`, the sign for "I cannot read this". `%q` shows the lonely byte.
- `[]rune(name)` unpacks everything into a slice of runes. Then you can cut by letters, and `string(...)` packs it again. It is short, but it copies the whole text. And it panics if there are fewer than 10.
- `firstRunes` uses the index of `range`, which always stands at the beginning of a letter. It copies nothing, and it works for short texts too.
- For a whole file or a connection, there is `bufio.NewReader(f).ReadRune()`. It gives one sign after the other and needs only a few KB, even if the file has no line breaks at all.

### The tool box `strings`

```go title="tools/main.go"
package main

import (
	"fmt"
	"strings"
)

func main() {
	line := "  harbour; latte ;2 \n"
	line = strings.TrimSpace(line)
	fmt.Printf("%q\n", line)

	parts := strings.Split(line, ";")
	fmt.Printf("%q\n", parts)
	fmt.Println(strings.TrimSpace(parts[1]))

	fmt.Println(strings.Join([]string{"a", "b", "c"}, "-"))
	fmt.Printf("%q\n", strings.Fields(" one   two\tthree "))

	key, value, found := strings.Cut("PORT=8080", "=")
	fmt.Println(key, value, found)

	host := "till1.harbour.example"
	fmt.Println(strings.HasPrefix(host, "till"), strings.HasSuffix(host, ".com"))
	fmt.Println(strings.TrimPrefix(host, "till1."), strings.TrimSuffix(host, ".example"))
	fmt.Println(strings.Contains(host, "bour"), strings.Index(host, "."), strings.Count(host, "."))
	fmt.Println(strings.ReplaceAll(host, ".", "/"))
	fmt.Println(strings.EqualFold("LATTE", "latte"))
}
```

```text
"harbour; latte ;2"
["harbour" " latte " "2"]
latte
a-b-c
["one" "two" "three"]
PORT 8080 true
true false
harbour.example till1.harbour
true 5 2
till1/harbour/example
true
```

| Function | Remember |
| --- | --- |
| `TrimSpace(s)` | Removes spaces, tabs and line ends on both sides. Do this with all input from people |
| `Split(s, sep)` | An empty text gives **one** empty part, not zero |
| `Fields(s)` | Cuts at any number of spaces. Better than `Split(s, " ")` |
| `Cut(s, sep)` | Before and after the **first** separator. The best tool for `key=value` |
| `Join(parts, sep)` | The opposite of `Split` |
| `HasPrefix`, `HasSuffix` | How does it begin, how does it end? |
| `TrimPrefix`, `TrimSuffix` | Removes exactly this text, if it is there |
| `Contains`, `Index`, `Count` | Is it there? Where (-1 for no)? How often? |
| `ReplaceAll(s, old, new)` | A new text with replacements |
| `NewReplacer(a, b, c, d).Replace(s)` | Several replacements in **one** walk: `a` to `b` and `c` to `d`. What was replaced is not replaced again, so you can even swap two words |
| `EqualFold(a, b)` | Are they the same, ignoring capital letters? |
| `Repeat(s, n)`, `ToUpper`, `ToLower` | As the names say |

**A trap with a similar name:** `strings.Trim(s, "abc")` and `TrimLeft`, `TrimRight` take a **collection of letters** and not a word. `strings.TrimRight("tablet.net", ".net")` gives `tabl`, because it removes every `.`, `n`, `e` and `t` from the end. You wanted `TrimSuffix`.

### Letters: what kind is it?

```go title="kinds/main.go"
package main

import (
	"fmt"
	"strings"
	"unicode"
)

func slug(title string) string {
	words := strings.FieldsFunc(strings.ToLower(title), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsDigit(r)
	})
	return strings.Join(words, "-")
}

func main() {
	fmt.Println(unicode.IsUpper('Ó'), unicode.IsDigit('5'), unicode.IsSpace('\t'))
	fmt.Println(slug("Coffee & Cake: 2 for 1!"))
	fmt.Println(slug("Þórdís' Café"))
}
```

```text
true true true
coffee-cake-2-for-1
þórdís-café
```

The package `unicode` knows the kind of each sign. Never check with `r >= 'a' && r <= 'z'`, unless you really mean only the 26 English letters.

`strings.FieldsFunc` cuts at every rune for which your function says `true`.

Two more of this kind: `unicode.IsLower` and `unicode.IsLetter` know the letters of all languages. And `strings.Map(f, s)` sends every rune through your function `f`. If `f` returns -1, the rune is removed. This is how you get rid of invisible characters.

### Build a long text

Each `s = s + x` makes a **new** text and copies everything that was there. In a loop, this becomes slow very quickly:

```go title="builder/main.go"
package main

import (
	"fmt"
	"strings"
	"time"
)

func main() {
	const n = 50_000

	start := time.Now()
	s := ""
	for range n {
		s += "coffee "
	}
	slow := time.Since(start)

	start = time.Now()
	var b strings.Builder
	for range n {
		b.WriteString("coffee ")
	}
	t := b.String()
	fast := time.Since(start)

	fmt.Println(s == t, len(t))
	fmt.Println("with +:      ", slow.Round(time.Millisecond))
	fmt.Println("with Builder:", fast.Round(10*time.Microsecond))
}
```

```text title="Example run"
true 350000
with +:       2.301s
with Builder: 420µs
```

```scene
title Why + gets slower and slower
a box 0,0.6 "coffee"
b box 50,0.6 "coffee coffee"
c box 100,0.6 "coffee coffee c..."
step Round 2: a new text for two words. Copy the first one, then add. | a>b "copy 1" blue | hi b
step Round 3: a new text for three. Copy two, then add. | b>c "copy 2" orange | hi c
step Round 50,000: copy 49,999 words to add a single one. | b>c "copy 49,999" red | hi c
```

A `strings.Builder` is a growing slice of bytes inside, so it works like `append`. It has **methods**. These are functions that belong to a value: `b.WriteString(x)` means "write `x` into `b`". Lesson 9 shows how to make your own. The most important ones: `WriteString(s)`, `WriteRune(r)`, `WriteByte(b)`, and `String()` for the result. `fmt.Fprintf(&b, "%d cups\n", 3)` prints into it. (The `&` is explained in the [next lesson](/programming/go/08-pointers/).)

**Never copy a builder that is in use.** The copy shares the bytes with the original, and the next writing panics: `strings: illegal use of non-zero Builder copied by value`. This happens quickly if you hand it to a function. So the parameter must be a pointer, `func header(b *strings.Builder)`, and you call `header(&b)`.

If you already have all parts in a slice, `strings.Join` is the shortest and just as quick. For three or four parts, `+` or `fmt.Sprintf` is fine.

### Texts with gaps: `text/template`

A letter, a settings file, a report: always the same text with other values. For this, there are **templates**. The gaps stand in double curly brackets:

```go title="letter/main.go"
package main

import (
	"fmt"
	"strings"
	"text/template"
)

const letter = `Dear {{.Name}},
{{range .Items}}- {{.}}
{{end}}{{if .Late}}This is late, sorry!{{else}}See you soon.{{end}}
`

func main() {
	t, err := template.New("letter").Option("missingkey=error").Parse(letter)
	if err != nil {
		fmt.Println(err) // a mistake in the template itself
		return
	}
	var b strings.Builder
	err = t.Execute(&b, map[string]any{"Name": "Tom", "Items": []string{"latte", "cake"}, "Late": false})
	fmt.Print(b.String(), err, "\n")

	b.Reset()
	err = t.Execute(&b, map[string]any{"Items": []string{"tea"}})
	fmt.Println(err)
}
```

```text
Dear Tom,
- latte
- cake
See you soon.
<nil>
template: letter:1:7: executing "letter" at <.Name>: map has no entry for key "Name"
```

- `{{.Name}}` puts a value in, `{{range .Items}} ... {{end}}` repeats a part for each one (the dot is then the current one), `{{if .Late}}` chooses.
- **Without `missingkey=error`**, a missing value of a map becomes `<no value>` in the finished text, and nobody notices.
- If `Execute` fails, half a text may be in the builder already. So look at the error first, and send nothing if there is one.
- Templates can lie in files too: `template.ParseFS(files, "*.tmpl")` reads several, and `t.ExecuteTemplate(&b, "mail.tmpl", data)` fills one of them. The name is only the **last** part of the path: `pages/mail.tmpl` is called `mail.tmpl` too. If two have the same last part, the second one replaces the first without a word. And `*` doesn't look into subdirectories.
- For web pages, there is a twin with the same signs, `html/template`. It makes foreign text harmless. **Never** use `text/template` for HTML.

### Strings and `[]byte`

Files and networks give you `[]byte`. You convert in both directions, and each conversion copies:

```go title="bytes/main.go"
package main

import (
	"bytes"
	"fmt"
)

func main() {
	data := []byte("latte;420")
	data[0] = 'L'
	fmt.Println(data[:3], string(data))

	name, price, _ := bytes.Cut(data, []byte(";"))
	fmt.Printf("%s costs %s\n", name, price)

	raw := []byte{0xC3, 0xA9, 0xFF}
	fmt.Printf("%q\n", string(raw))
}
```

```text
[76 97 116] Latte;420
Latte costs 420
"é\xff"
```

- A `[]byte` can be changed. A `string` cannot.
- The package `bytes` has nearly the same functions as `strings`. If your data is already `[]byte`, use it and save the conversion.
- But the pieces of `bytes.Split`, `bytes.Fields` and `bytes.Cut` **share the memory** with the whole. If you read the next line into the same buffer, your piece suddenly has another content. Keep a piece only as a copy: `bytes.Clone(part)` or `string(part)`. With strings, sharing is harmless, because nobody can change them.
- `0xFF` is never valid in UTF-8. A Go string may contain such rubbish without any error. `utf8.Valid(raw)` checks it. `range` does not stop at such a byte. It gives you the replacement sign `�` (U+FFFD) and goes on.

### When the screen shows strange signs

| You see | What happened |
| --- | --- |
| `Ã©` in place of `é` | UTF-8 bytes were read as an old one-byte list (Latin-1 or Windows-1252). Each byte became a sign |
| `�` | Bytes that are no valid UTF-8. Often an old file, or a letter that was cut in the middle |
| `?` or an empty box | The bytes are right, but the font has no picture for this sign |
| `\u00e9` | JSON or a program shows the number in place of the sign. It is still correct |
| Everything has a zero byte between the letters | It is UTF-16, for example from Windows |

```go title="mojibake/main.go"
package main

import "fmt"

func main() {
	var wrong []rune
	for _, b := range []byte("Café") {
		wrong = append(wrong, rune(b))
	}
	fmt.Println(string(wrong))
}
```

```text
CafÃ©
```

This program makes the mistake on purpose: it treats each byte as a sign of its own. Now you know what the printer of the café does: it expects Latin-1 and gets UTF-8. You must send it the right bytes. The package `golang.org/x/text/encoding/charmap` can translate.

### Regular expressions

You know patterns from `grep`. Go has them in the package `regexp`:

```go title="regex/main.go"
package main

import (
	"fmt"
	"regexp"
)

var orderLine = regexp.MustCompile(`^order (\d+): (\w+) x(\d+)$`)

func main() {
	m := orderLine.FindStringSubmatch("order 7731: latte x3")
	fmt.Printf("%q\n", m)

	fmt.Println(orderLine.MatchString("order abc: latte"))

	phone := regexp.MustCompile(`\d`)
	fmt.Println(phone.ReplaceAllString("Call 555-0199", "*"))
}
```

```text
["order 7731: latte x3" "7731" "latte" "3"]
false
Call ***-****
```

- `MustCompile` translates the pattern, and panics if it is wrong. Do it once, outside of functions. In a loop, it would be slow. If the pattern comes from a **user** or a settings file, take `regexp.Compile(p)`. It returns an error, and nobody can crash your program with a bracket.
- Use backquotes, so that you need no double backslashes.
- `FindStringSubmatch` gives the whole match first, then each pair of round brackets. If nothing fits, the result is `nil`, so check it before you take `m[1]`.

- In `ReplaceAllString(s, "...")`, `${1}` inserts what the first pair of brackets has found. Always write the curly brackets: `$1_old` would look for a group with the name `1_old`, and insert nothing.
- `^` and `$` mean the beginning and the end of the **whole** text. With `(?m)` at the front of the pattern, they count for every line. `(?i)` ignores capital letters, and with `(?s)`, the dot also matches the end of a line.
- With `|` ("or"), the **first** word that fits wins, not the longest: `err|error` finds only `err` in `error`. Write the longer one first, or set word borders: `\b(err|error)\b`.

More from the same box:

```go title="regexmore/main.go"
package main

import (
	"fmt"
	"regexp"
)

func main() {
	number := regexp.MustCompile(`[0-9]+`)
	fmt.Println(number.FindAllString("3 latte, 2 tea, 10 cake", -1))
	fmt.Println(number.FindAllString("3 latte, 2 tea, 10 cake", 2))
	fmt.Println(len(number.FindAllString("nothing", -1)))

	order := regexp.MustCompile(`(?P<count>[0-9]+) (?P<thing>[a-z]+)`)
	m := order.FindStringSubmatch("please 3 latte")
	fmt.Println(m[order.SubexpIndex("count")], m[order.SubexpIndex("thing")])
	fmt.Printf("%q\n", order.SubexpNames())

	fromUser := "4.20"
	fmt.Println(regexp.MustCompile(fromUser).MatchString("price 4520"))
	fmt.Println(regexp.MustCompile(regexp.QuoteMeta(fromUser)).MatchString("price 4520"))
}
```

```text
[3 2 10]
[3 2]
0
3 latte
["" "count" "thing"]
true
false
```

- `FindAllString(text, n)` gives all matches, at most `n`. **-1 means all.** Without a match, you get an empty (`nil`) slice.
- `(?P<count>...)` gives a pair of brackets a name. `SubexpIndex("count")` says which number it has, so nothing breaks when somebody adds a pair in front. `SubexpNames` lists all names. Place 0 is the whole match and has none.
- **`QuoteMeta`** puts a backslash before each special sign. Use it whenever a text from a user goes into a pattern. Without it, the dot in `4.20` fits every sign, so it even finds 4520.
- `re.Split(text, -1)` cuts at every match. If the text begins or ends with a separator, the first or last part is empty.

Go's engine is called RE2. It guarantees a run time that grows only in step with the length of the text. In other languages, a clever input can keep a pattern busy for hours. The price: two things from other languages are missing. **Backreferences** ("the same word again") and **lookahead** ("only if X follows").

**Use `strings` where you can.** `strings.HasPrefix` is easier to read than `^`, and many times faster. And for many things there is something better than a pattern: `netip.ParseAddr(s)` checks an IP address, old and new kind, and refuses `999.1.1.1`. The same package answers "is this one of ours?":

```go
office, err := netip.ParsePrefix("10.0.0.0/8")
fmt.Println(office, err)
guest, err := netip.ParseAddrPort("[::ffff:10.1.2.3]:4000")
fmt.Println(guest.Addr(), guest.Port(), err)
fmt.Println(office.Contains(guest.Addr()), office.Contains(guest.Addr().Unmap()))
```

```text
10.0.0.0/8 <nil>
::ffff:10.1.2.3 4000 <nil>
false true
```

The strange address is an old one in a new coat: this is what you see when a server listens on IPv6 and somebody comes with IPv4. `Unmap` takes the coat off. Without it, the answer is wrong.

## Worked example: a clean receipt

The receipt has 24 columns: the name at the left, the price at the right. Long names are cut, and `…` shows it. It must work for Þórdís too.

**Step 1: the plain version, and why it fails.** `%-14s` in `Printf` fills with spaces, and it counts runes. That's good. But `%.14s` cuts without a sign, and we want to show that something is missing.

**Step 2: a function for the cut, one for the line:**

```go title="receipt/main.go"
package main

import (
	"fmt"
	"strings"
	"unicode/utf8"
)

const width = 24

// shorten returns s with at most n runes. A cut is shown with "…".
func shorten(s string, n int) string {
	if utf8.RuneCountInString(s) <= n {
		return s
	}
	return string([]rune(s)[:n-1]) + "…"
}

func line(name string, cents int) string {
	price := fmt.Sprintf("%d.%02d", cents/100, cents%100)
	name = shorten(strings.TrimSpace(name), width-len(price)-1)
	dots := width - utf8.RuneCountInString(name) - len(price)
	return name + strings.Repeat(".", dots) + price
}

func main() {
	fmt.Println(shorten("Guest: Þórdís Ólafsdóttir", width))
	fmt.Println(line("Latte", 420))
	fmt.Println(line(" Crème brûlée ", 1280))
	fmt.Println(line("Grandmother's chocolate cake", 380))
}
```

```text
Guest: Þórdís Ólafsdótt…
Latte...............4.20
Crème brûlée.......12.80
Grandmother's choc….3.80
```

**Step 3: check the details.**

- For the price, `len(price)` is allowed: it contains only digits and a point, so bytes and runes are the same.
- For the name, we count runes everywhere. One forgotten `len(name)`, and the line with the crème brûlée would be three dots short.
- `n-1` leaves space for the `…`, so that the result never gets longer than n.

**Step 4: the borders.** What happens with an empty name? 19 or 20 dots, fine. With a price of a million? Then `width-len(price)-1` gets small, but stays positive. If you allow any width, a negative number would panic. Such limits belong into a comment or a check.

## Demo lab: find the broken lines

A colleague gives you a guest list from an old Windows program. Some names are broken. Time: 20 minutes.

1. Make the file. `printf` can write single bytes with `\x`:

   ```bash
   mkdir -p ~/code/names && cd ~/code/names
   printf 'Lena\nÞórdís\nJos\xe9\nZoë\nAna \nM\xfcller\n' > guests.txt
   file guests.txt
   od -An -tx1 guests.txt | head -3
   ```

   ```text
   guests.txt: Non-ISO extended-ASCII text
    4c 65 6e 61 0a c3 9e c3 b3 72 64 c3 ad 73 0a 4a
    6f 73 e9 0a 5a 6f c3 ab 0a 41 6e 61 20 0a 4d fc
    6c 6c 65 72 0a
   ```

   `od -An -tx1` shows the bytes in hexadecimal: `-An` hides the addresses, `-tx1` means one byte at a time. You find `e9` in "José". As UTF-8, é would be `c3 a9`. So this line comes from Latin-1. The file is a mix of two packings.

2. Write a program that finds and repairs such lines:

   ```go title="names/main.go"
   package main

   import (
   	"fmt"
   	"os"
   	"strings"
   	"unicode/utf8"
   )

   // fromLatin1 reads each byte as one code point.
   func fromLatin1(s string) string {
   	var b strings.Builder
   	for i := range len(s) {
   		b.WriteRune(rune(s[i]))
   	}
   	return b.String()
   }

   func main() {
   	data, err := os.ReadFile("guests.txt")
   	if err != nil {
   		fmt.Fprintln(os.Stderr, "names:", err)
   		os.Exit(1)
   	}
   	for i, line := range strings.Split(strings.TrimSpace(string(data)), "\n") {
   		name := strings.TrimSpace(line)
   		if !utf8.ValidString(name) {
   			fmt.Printf("line %d: %q is not UTF-8, repaired\n", i+1, name)
   			name = fromLatin1(name)
   		}
   		fmt.Println(name, utf8.RuneCountInString(name))
   	}
   }
   ```

3. Run it:

   ```bash
   go run main.go
   ```

   ```text
   Lena 4
   Þórdís 6
   line 3: "Jos\xe9" is not UTF-8, repaired
   José 4
   Zoë 3
   Ana 3
   line 6: "M\xfcller" is not UTF-8, repaired
   Müller 6
   ```

4. Why does `fromLatin1` work? The first 256 numbers of Unicode are exactly the list of Latin-1. So the byte `e9` and the code point `U+00E9` are the same number. This is luck, and only true for Latin-1.

5. Compare with the standard tool: `iconv -f latin1 -t utf8`. It would translate the whole file, and damage the lines that are correct already. Try it: `iconv -f latin1 -t utf8 guests.txt`.

## Exercises

**Recall**

1. What does `len(s)` count?
2. What do you get from `s[0]`, and what from the first round of `range s`?
3. Which quotes are for a rune?

**Apply**

4. Write `func reverse(s string) string` that turns a text around by letters. `reverse("Zoë")` is `ëoZ`.
5. Read lines such as `PORT = 8080 # web` into key and value. Ignore everything after `#`, and empty lines.
6. Hide a card number: `4111 1111 1111 1234` becomes `**** **** **** 1234`.

**Troubleshoot**

7. `strings.TrimLeft("www.wow.example", "www.")` gives `ow.example`. Why? What is right?
8. A colleague compares `input == "yes"`, and it is never true, although the user types `yes`. What do you check first, and with which print sign?
9. A log file has `CafÃ©`. Where do you look: at the reading or at the writing program?

**Design**

10. A database field allows 20 characters. What do you have to find out before you check the length in Go?
11. A program joins one million lines into a text and then writes it to a file. What is better?
12. Regular expression or `strings`: check if a line begins with `#`; take the version from `nginx/1.27.3`; find all e-mail addresses in a text.

<details>
<summary>Solutions</summary>

1. Bytes.
2. A byte, and a rune with its index.
3. The single ones: `'a'`.
4. For example:

    ```go
    package main

    import (
    	"fmt"
    	"slices"
    )

    func reverse(s string) string {
    	r := []rune(s)
    	slices.Reverse(r)
    	return string(r)
    }

    func main() {
    	fmt.Println(reverse("Zoë"), reverse("latte"))
    }
    ```

    ```text
    ëoZ ettal
    ```

5. `line, _, _ = strings.Cut(line, "#")`, then `key, value, ok := strings.Cut(line, "=")`, and `strings.TrimSpace` for both. If `ok` is false and the line is not empty, report an error.
6. Keep the last 4, replace digits in the rest: ``regexp.MustCompile(`\d`).ReplaceAllString(s[:len(s)-4], "*") + s[len(s)-4:]``. Check that the length is at least 4 first. A cut by bytes is fine here, because a card number contains only digits and spaces.
7. The second argument is a collection of letters: `w` and `.`. All of them are removed at the left, also the `w` of `wow`. Use `strings.TrimPrefix(s, "www.")`.
8. An invisible sign at the end, usually a line end. Print with `%q`, and you see `"yes\n"`. The cure is `strings.TrimSpace`.
9. The bytes were correct UTF-8 and were read as Latin-1 somewhere. If the file itself contains `c3 83 c2 a9`, the damage happened before or while writing. If it contains `c3 a9`, the file is right, and your viewer is wrong. `od -tx1` tells you.
10. Whether it means bytes, code points or something else. MySQL counts characters in `VARCHAR(20)`, Oracle counts bytes by default. Then use `len` or `utf8.RuneCountInString`.
11. Write each line directly into the file (with a buffer). Then the memory never holds everything. If a text is really needed, use a `strings.Builder`.
12. `strings.HasPrefix`. `strings.Cut` at the `/`. A regular expression, with the knowledge that it is only an approximation.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `bash ~/learn/labs/programming/go/07-strings/break.sh`. It makes `~/code/broken07`.

**What Lena reports:** "The badge of Anna Þórdís ends with a question mark in a box. Zoë's badge is too narrow. And Tom's badge crashed the program."

It should print:

```text
[Anna Þór]
[Zoë     ]
[Tom     ]
```

Each badge has room for 8 letters.

<details>
<summary>Solution</summary>

1. `name[:8]` cuts at bytes. "Anna Þór" has 8 letters, but 10 bytes, so the cut hits the middle of the ó. Convert to `[]rune`, or use the function `firstRunes` from this page.
2. For "Tom", `name[:8]` panics, because there are only 3 bytes. Check the length first, or use `min`.
3. The filling uses `8-len(name)`, which counts bytes. For "Zoë" it gives 4 in place of 5. Use `utf8.RuneCountInString`, or let `Printf` do the work: `fmt.Printf("[%-8s]\n", short)` counts runes.

The shortest solution is a single line: `fmt.Printf("[%-8.8s]\n", name)`. The first 8 is the width, the `.8` cuts. Both count runes.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is `len("é")` for the usual é? Type the number.
~ 2
~ two
! Two bytes in UTF-8: C3 A9.

? What is a rune?
- One byte
+ The number of one Unicode sign
- A text with one line
! It is another name for `int32`.

? What does `for i, r := range "añb"` give as indexes?
- 0, 1, 2
+ 0, 1, 3
- 1, 2, 3
! The ñ needs two bytes, at 1 and 2.

? `s := "tea"`, then `s[0] = 'p'`. What happens?
- `s` is "pea"
+ The compiler refuses
- A panic
! Strings can never be changed in place.

? How do you split `NAME=Lena=1` into `NAME` and `Lena=1`?
- `strings.Split(s, "=")`
+ `strings.Cut(s, "=")`
- `strings.Fields(s)`
! `Cut` cuts only at the first separator.

? Which function removes spaces and line ends at both ends? Type its name with the package.
= strings.TrimSpace
~ strings.TrimSpace(s)
! Use it for all input from people and files.

? You see `Ã¼` in place of `ü`. What happened?
+ UTF-8 was read as Latin-1
- Latin-1 was read as UTF-8
- The font is missing
! In the other direction, you would see �.

? What is the best way to build a text in a loop with 100,000 rounds?
- `s += x`
- `fmt.Sprintf("%s%s", s, x)`
+ `strings.Builder`
! The others copy the whole text in every round.

? Which sign in `Printf` shows invisible signs such as `\n`? Type it.
= %q
! `fmt.Printf("%q\n", input)` is the first thing to try if a comparison fails. It makes invisible characters visible, `\u200b` for example.

? Why should `regexp.MustCompile` stand outside of the loop?
+ Translating the pattern is expensive and needed only once
- It works only outside of functions
- Otherwise the pattern changes
! A compiled pattern can be used as often as you like.
```

## Common mistakes

- **`len` as the number of letters.**
- **`s[:n]` for the display.** It can hit the middle of a letter, and it panics if the text is shorter.
- **Forgetting the result:** `strings.TrimSpace(s)` alone does nothing.
- **`Trim` in place of `TrimPrefix` or `TrimSuffix`.**
- **`string(65)`** for "65". It gives "A". Use `strconv.Itoa`.
- **`+=` in long loops.**
- **Comparing input without `TrimSpace`.**

## In production

- **Logs:** print values from users with `%q`. Otherwise, somebody can send a line end and add a false line to your log ("log injection").
- **Limits:** decide for each limit if you mean bytes or letters, and write it into the name: `maxNameBytes`.
- **Names look alike:** `аdmin` can begin with a Cyrillic а. For user names, allow only a small set of signs, or compare a normalized form.
- **Memory:** a small part of a string keeps the whole string alive, as with slices. `strings.Clone(part)` makes a copy of its own.

## The same idea in other languages

- **[Python](/programming/python/04-text/):** `len("Þórdís")` is 6, because a Python text consists of code points. Bytes are a separate type, `b"..."`, and you must convert with `encode` and `decode`.
- **Rust:** a `String` is UTF-8 bytes as in Go, but always **valid**. `s[0]` does not even compile. You choose `s.chars()` or `s.bytes()`.
- **Java and JavaScript:** they use UTF-16. `"😀".length` is 2 there.
- The same word, three different lengths: this is why APIs should say what they count.

## Oral questions

1. *What is the difference between Unicode and UTF-8?* Strong answer: list of numbers, and a way to pack them into bytes, 1 to 4 bytes, ASCII stays the same. ([The basics](#the-basics-first))
2. *Why is `len` not the number of letters?* Strong answer: bytes, example, `RuneCountInString`, and even runes are not always letters. ([How many letters?](#how-many-letters))
3. *Why are strings read-only?* Strong answer: cheap copies, safe sharing, keys of maps, the price is copying when building. ([A string is a small note](#a-string-is-a-small-note-too))
4. *A web page shows `Ã©`. How do you find the cause?* Strong answer: look at the bytes with `od`, decide which side is wrong, check the declared encoding. ([Strange signs](#when-the-screen-shows-strange-signs))
5. *How do you join many strings quickly?* Strong answer: `Builder` or `Join`, `+` copies everything each time, or write directly to the target. ([Build a long text](#build-a-long-text))

## Cheat sheet

| Task | Code |
| --- | --- |
| Bytes, runes | `len(s)`, `utf8.RuneCountInString(s)` |
| Letter by letter | `for i, r := range s { }` |
| Clean, split | `strings.TrimSpace(s)`, `strings.Fields(s)`, `strings.Split(s, ",")` |
| `key=value` | `k, v, ok := strings.Cut(s, "=")` |
| Beginning, end | `strings.HasPrefix(s, "a")`, `strings.TrimSuffix(s, ".go")` |
| Build | `var b strings.Builder; b.WriteString(x); b.String()` |
| Join | `strings.Join(list, ", ")` |
| To bytes and back | `[]byte(s)`, `string(b)` |
| See invisible signs | `fmt.Printf("%q", s)` |
| Is it valid UTF-8? | `utf8.ValidString(s)` |
| Fixed width, cut | `fmt.Printf("%-8.8s", s)` |

## Primary sources

- [The Go blog: Strings, bytes, runes and characters in Go](https://go.dev/blog/strings)
- [Packages `strings`](https://pkg.go.dev/strings), [`unicode/utf8`](https://pkg.go.dev/unicode/utf8), [`regexp`](https://pkg.go.dev/regexp)
- [RFC 3629: UTF-8](https://www.rfc-editor.org/rfc/rfc3629)
- [Syntax of regular expressions in Go](https://pkg.go.dev/regexp/syntax)

```next
You know what a letter is, what a byte is, and why Þórdís was angry with your printer. All building blocks of the first stage are in your hands.
Two functions should change the same order. But a function always gets a copy, you said. How do two people work on one thing? They need its **address**.
/programming/go/08-pointers/ | Pointers
```
