---
title: Mathematics for problems
description: Remainders, the greatest common divisor, primes, powers of huge size, counting possibilities, and fair random numbers. Only what problems really need.
sidebar:
  label: Mathematics
  order: 39
---

*Tested with Python 3.14.6. Time: about 90 minutes with the lab.*

```story
Every 4 minutes, every 6, every 9. Lena writes the multiples below one another, and at 36, all three rows meet.
"And with 40 machines?" asks Mira.
Lena looks at the 4 and the 6 for a while. 12, not 24. Something that both contain must not be counted twice. "I need what they have in common," she says. "And for that, I believe, there is a very old trick."
It is 2,300 years old.
```

```guess
? How many steps does the old trick need to find the greatest common divisor of two numbers with 18 digits?
- About a billion
- As many as the smaller number
+ Fewer than 90
! At most every two steps, the number is less than half as large as before. It is one of the oldest algorithms in the world, and still one of the quickest.
```

## The basics first

### The remainder

`%` gives what is left when dividing: `17 % 5` is 2, because 17 = 3 · 5 + 2. This small operation is behind half of all mathematical problems:

- **Is it divisible?** `n % k == 0`.
- **The last digit:** `n % 10`. And `n // 10` cuts it off.
- **A circle:** in 100 hours, a clock shows `(now + 100) % 24`.
- **Distribution:** `number % servers` says to which one of the servers.

Take a number apart into its digits:

```python
n, digits = 5207, []
while n:
    n, last = divmod(n, 10)
    digits.append(last)
print(digits, -7 % 5, divmod(17, 5))
```

```text
[7, 0, 2, 5] 3 (3, 2)
```

`divmod(a, b)` gives both at once: `a // b` and `a % b`. The digits come from right to left. And `-7 % 5` is 3 in Python: the result is never negative if the divisor is positive. (In C, Java, Go and Rust it is -2. Beware when translating.)

### The greatest common divisor

The largest number that divides both: for 12 and 18, it is 6. Euclid's idea: if a number divides both a and b, it also divides the remainder `a % b`. And back: a is some times b plus the remainder, so what divides b and the remainder also divides a. So both pairs have exactly the same common divisors, and `(a, b)` can be replaced with `(b, a % b)`, again and again:

```algo
title The greatest common divisor of 48 and 18
grid 48 18 _
cols a b a%b
step 48 = 2 * 18 + 12. The remainder is 12. | set 0:2=12 | mark blue 0:0,0:1; orange 0:2
step Move on: a = 18, b = 12. The remainder is 6. | set 0:0=18 0:1=12 0:2=6 | mark blue 0:0,0:1; orange 0:2
step a = 12, b = 6. The remainder is 0. | set 0:0=12 0:1=6 0:2=0 | mark blue 0:0,0:1; orange 0:2
step b would now be 0. So a = 6 is the answer. | set 0:0=6 0:1=0 0:2=_ | mark green 0:0 | note 6
```

**How many rounds?** The remainder `a % b` is always less than half of a. Either b is at most half of a, and the remainder is smaller than b. Or b is more than half, then it fits only once, and less than half is left. So after two rounds, the larger number is less than half: O(log a). Even for numbers with 18 digits, that is at most about 90 rounds.
> Jobs run every `periods[i]` minutes, and have all just started together. When will this happen again for the first time?

This is the **least common multiple**: `a * b // gcd(a, b)`. What both contain is divided out, so that it is not counted twice. With several numbers, one after the other:

```python title="common_beat.py"
def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

def common_beat(periods):
    beat = 1
    for p in periods:
        beat = beat * p // gcd(beat, p)
    return beat

print(gcd(48, 18), common_beat([4, 6, 9]))
```

```text
6 36
```

In real code: `math.gcd(a, b)` and `math.lcm(4, 6, 9)`.

:::tip[First visit?]
The remainder, the greatest common divisor, and the sieve for primes are enough. Counting possibilities and dividing with remainders are for the second visit.
:::

## Why this matters

- A cron job `*/7` and one with `*/10` disturb each other only when they start together. How often is that? Every 70 minutes, if they counted on like this.
- Two computers that have never met can agree on a secret key, although everybody can listen. The classic way (Diffie and Hellman, 1976) raises a number to a power with hundreds of digits, and keeps only the remainder. Your browser uses younger relatives of it for this website, and they calculate with remainders too.
- 23 people are in a room. With a probability of more than one half, two of them share a birthday. This also tells you when two random identifiers in your system will be the same.
- A "random" order that is not fair has already cost lotteries and online casinos a lot of money.

## Objectives

After this page you can:

- take numbers apart with `%` and `//`, also in other number systems
- calculate the greatest common divisor and the least common multiple
- find all primes up to n, and take a number apart into primes
- calculate huge powers and possibilities with remainders
- estimate how likely it is that two random values are equal
- mix a list fairly, and choose fairly from a stream

## Prerequisites

- [Big O](/programming/dsa/02-big-o/)
- [Recursion](/programming/dsa/04-recursion/): `power` in O(log n)

## Mental model

```mermaid
flowchart TB
  A["mathematical problem"] --> B["small examples by hand, 5 to 10 of them"]
  B --> C["look for a pattern"]
  C --> D["divisible, digits, circle: remainder"]
  C --> E["common, period: gcd and lcm"]
  C --> F["number of ways: count, multiply, divide duplicates"]
  C --> G["huge number: remainder, halve the exponent"]
```

A mathematical problem rarely wants mathematics. It wants you to notice something. The best tool for this is a table with the first ten results.

**How you recognise it:** n up to 10¹⁵ (a loop is impossible, so O(log n) or O(√n)), "divided by 1,000,000,007", "how many zeros", "without a loop".

## In depth

### Primes

> How many primes are smaller than n? (On LeetCode: 204, Count Primes. Medium.)

A prime is only divisible by 1 and itself. To test **one** number, try all divisors up to its square root (if `n = a * b`, one of the two is not larger than √n): O(√n).

For **all** up to n, turn it round. Do not ask each number who divides it. Go to each prime, and strike out its multiples. This is the **sieve of Eratosthenes**:

```algo
title Strike out the multiples
array 2 3 4 5 6 7 8 9 10 11 12 13
step 2 has not been struck out: a prime. Strike out 4, 6, 8, 10, 12. | mark green 0; gray 2,4,6,8,10
step 3 has not been struck out. Begin at 9 (6 is already gone). 9, 12. | mark green 0,1; gray 2,4,6,7,8,10
step 5: 5 * 5 = 25 is already too large. Finished: whoever is left is a prime. | mark green 0,1,3,5,9,11; gray 2,4,6,7,8,10 | note 2 3 5 7 11 13
```

```python title="count_primes.py"
def count_primes(n):
    if n < 3:
        return 0
    prime = bytearray([1]) * n
    prime[0] = prime[1] = 0
    p = 2
    while p * p < n:
        if prime[p]:
            prime[p * p::p] = bytes(len(range(p * p, n, p)))
        p += 1
    return sum(prime)

print(count_primes(10), count_primes(100))
```

```text
4 25
```

`prime[p * p::p]` means: from p² to the end, in steps of p. All of these are set to 0 in one go: `bytes(k)` is a row of k zeros. There must be exactly as many zeros as places, and `range(p * p, n, p)` goes through exactly these places. So its length is the right number. This loop does the same, only slower:

```python norun
for m in range(p * p, n, p):
    prime[m] = 0
```

Why from p² on? All smaller multiples, such as 2p and 3p, were already struck out by smaller primes. The cost is O(n log log n), in practice nearly O(n).

**Take a number apart into primes:** divide by 2 as long as possible, then by 3, and so on up to √n. What is left at the end, if larger than 1, is a prime itself:

```python title="prime_factors.py"
def prime_factors(n):
    factors = []
    p = 2
    while p * p <= n:
        while n % p == 0:
            factors.append(p)
            n //= p
        p += 1
    if n > 1:
        factors.append(n)                # the last prime
    return factors

print(prime_factors(360), prime_factors(97), prime_factors(2 * 1_000_003))
```

```text
[2, 2, 2, 3, 3, 5] [97] [2, 1000003]
```

Why is nobody caught who is not a prime, such as 4 or 6? Because the 2s and 3s are already gone when their turn comes. And why only up to √n? If n had two factors that are both larger than √n, their product would be larger than n. This also gives the test **"is n a prime?"**: yes, if `prime_factors(n) == [n]`. O(√n).

### Digits without zero

> The columns of a spreadsheet: A, B, ..., Z, AA, AB, ... What is the name of column 703? AAA. (On LeetCode: 168, Excel Sheet Column Title. Easy, but full of traps.)

It looks like a number system with 26 digits. But there is **no zero**: A is 1, Z is 26. Therefore subtract 1 before each step:

```python title="column_name.py"
def column_name(n):
    name = ""
    while n:
        n, letter = divmod(n - 1, 26)
        name = chr(ord("A") + letter) + name
    return name

print([column_name(n) for n in (1, 26, 27, 701, 703)])
```

```text
['A', 'Z', 'AA', 'ZY', 'AAA']
```

Without `- 1`, this is the normal way into any number system: `divmod(n, 2)` for binary, `divmod(n, 16)` for hexadecimal.

### How many zeros at the end?

> How many zeros are at the end of n! = 1 · 2 · ... · n? (On LeetCode: 172, Factorial Trailing Zeroes. Medium.)

Do not calculate it. For n = 10¹⁵, the number alone would need about 6 million gigabytes. Where does a zero come from? From 10 = 2 · 5. There are plenty of 2s. So **count the fives**: each 5th number has one, each 25th a second one, each 125th a third one:

```python title="zeros_at_end.py"
def zeros_at_end(n):
    count = 0
    while n:
        n //= 5
        count += n
    return count

print(zeros_at_end(10), zeros_at_end(25), zeros_at_end(10**15))
```

```text
2 6 249999999999997
```

For 25: 25 // 5 = 5, then 5 // 5 = 1. Together 6.

### Calculating with remainders

"Return the result modulo 1,000,000,007." This is said because the results would otherwise become huge. The rules:

- With `+`, `-` and `*`, you may take the remainder **after each step**. The result stays the same.
- With **division**, you may not. (You need a detour, see the worked example.)
- Powers: `pow(base, exponent, modulus)` halves the exponent, as in lesson 4. O(log n).

```python
print(pow(3, 1_000_000_000_000, 1_000_000_007))
print((7 * 8) % 5, ((7 % 5) * (8 % 5)) % 5)
```

```text
570188345
1 1
```

### Counting possibilities

| Question | Formula | Example |
| --- | --- | --- |
| Independent decisions | multiply | 3 cups · 4 kinds = 12 |
| Orders of n | n! | 4 people: 24 |
| k of n, order counts | n · (n-1) · ... (k factors) | podium with 3 of 8: 336 |
| k of n, order does not count | the same, divided by k! | 3 of 8 in a team: 56 |
| Ways in a grid | `(down + right)` choose `down` | 2 down, 2 right: 6 |

The last one is instructive: each way consists of the same steps, only in another order. So choose at which places "down" stands. That is lesson 35 without a table, if there are no walls. In Python: `math.comb(n, k)`, `math.perm(n, k)`, `math.factorial(n)`.

**The birthday trick:** with N possible values, the first two equal ones are to be expected after about √N random attempts. Why the root? Count the **pairs**: k people form k(k-1)/2 pairs, and each pair is equal with the probability 1/N. So it becomes likely when k² is about as large as N. 23 people already form 253 pairs. That is why they are enough for 365 days (more likely than not). And a random number with 32 bits (4 billion) as an identifier already collides after about 80,000 pieces. This is why UUIDs have 122 random bits.

### Fair random

> Mix a list so that each order is equally likely. (On LeetCode: 384, Shuffle an Array. Medium.)

```python
import random

def mix(cards):
    for i in range(len(cards) - 1, 0, -1):
        j = random.randint(0, i)              # 0 to i, both included
        cards[i], cards[j] = cards[j], cards[i]
    return cards

random.seed(5)
print(mix([1, 2, 3, 4, 5]))
```

```text
[1, 2, 4, 3, 5]
```

From the back: draw one card from all that are left, and put it away. n · (n-1) · ... · 1 = n! equally likely results (Fisher and Yates). The popular mistake `j = randint(0, n - 1)` in each of n rounds makes nⁿ results. From 3 cards on, these cannot be distributed evenly among n! orders, so some come more often.

**Fairly from a stream** of unknown length, with memory for only one: keep the k-th element with probability 1/k. (382, "reservoir sampling".) For the third one: it is taken with 1/3. Each of the first two had 1/2, and survives with 2/3: also 1/3. In general: an older one had 1/(k-1), and survives with (k-1)/k. Multiplied, that is 1/k again.

```python title="fair_pick.py"
import random
from collections import Counter

def fair_pick(stream):
    chosen = None
    for k, x in enumerate(stream, 1):
        if random.randrange(k) == 0:        # one of k cases: 0 to k - 1
            chosen = x
    return chosen

random.seed(1)
print(sorted(Counter(fair_pick("abcd") for _ in range(40_000)).items()))
```

```text
[('a', 9974), ('b', 9790), ('c', 10197), ('d', 10039)]
```

About 10,000 for each letter: fair.

## Worked example

**Problem: Choose.** In how many ways can k of n people be chosen? Return the remainder when divided by 1,000,000,007. n is up to 200,000. (Needed in LeetCode 1569, 1916 and many others.)

1. **Formula:** n! / (k! · (n-k)!). For 5 and 2: 120 / (2 · 6) = 10.
2. **Problem:** the numbers have a million digits. So take remainders. But there is a **division** in it.
3. **The detour:** dividing by 4 is the same as multiplying by 1/4. Is there something like "1/4" among remainders? One looks for a number x with `4 * x % p == 1`. For p = 7, it is 2, since 4 · 2 = 8, remainder 1.
4. **It exists if p is a prime**, and Fermat found out how to calculate it: `x = a^(p-2) % p`. In Python: `pow(a, -1, p)`.
5. **1,000,000,007 is a prime.** That is exactly why it is in so many problems. (And because the product of two remainders still fits into 64 bits.)

```python title="ways_to_choose.py"
def ways_to_choose(n, k):
    p = 1_000_000_007
    if k < 0 or k > n:
        return 0
    k = min(k, n - k)                       # 98 of 100 is the same as 2 of 100
    top = bottom = 1
    for i in range(1, k + 1):
        top = top * (n - k + i) % p
        bottom = bottom * i % p
    return top * pow(bottom, -1, p) % p

print(ways_to_choose(5, 2), ways_to_choose(100, 50))
```

```text
10 538992043
```

6. **Cost:** O(k), and only a single "division" at the end. For many questions, calculate all factorials once in a table first.

## Demo lab

1. Solve `common_beat`, `count_primes` and `column_name` with the judge.
2. Mix `[1, 2, 3]` 60,000 times in the right and in the wrong way, and count the orders. Do you see the difference?
3. Draw random numbers between 1 and 1,000,000 until one comes twice. Repeat it 200 times. What is the average?

<details>
<summary>What you should see</summary>

```python title="fair.py"
import random
from collections import Counter

random.seed(1)

def mix(cards, wrong):
    n = len(cards)
    for i in range(n - 1, -1, -1):
        j = random.randint(0, n - 1 if wrong else i)
        cards[i], cards[j] = cards[j], cards[i]
    return tuple(cards)

for wrong in (False, True):
    count = Counter(mix([1, 2, 3], wrong) for _ in range(60_000))
    print("wrong" if wrong else "right", [count[k] for k in sorted(count)])

def until_twice(size):
    seen = set()
    while True:
        x = random.randrange(size)
        if x in seen:
            return len(seen) + 1
        seen.add(x)

print("average:", sum(until_twice(1_000_000) for _ in range(200)) // 200)
```

```text
right [9898, 9995, 9948, 10111, 9859, 10189]
wrong [9025, 11042, 10982, 8959, 11045, 8947]
average: 1279
```

The right way gives about 10,000 each time. The wrong one prefers some orders by a quarter. And the first repetition comes after about 1,250 numbers out of a million: about √1,000,000, times 1.25.

</details>

## Exercises

**Recall**

1. How does Euclid's trick work?
2. Why is it enough to try divisors up to √n?
3. Why does the sieve begin at p²?

**Apply**

4. **Medium: Zeros at the end.** `python3 judge.py zeros_at_end`.
5. **Easy: Happy number.** Replace a number with the sum of the squares of its digits, again and again. Does it reach 1, or does it go round in a circle? 19 → 82 → 68 → 100 → 1. (On LeetCode: 202. Think of lesson 12.)
6. **Medium: Two jugs.** They hold x and y litres, and there is as much water as you like. Can you measure exactly z litres? (On LeetCode: 365)

**Troubleshoot**

7. A program tests primes with `for d in range(2, n)`. For n = 10¹² it does not come to an end. How many divisors are really necessary?
8. `(a - b) % p` gives a negative number in Java, although a and b are correct remainders. What helps?
9. A colleague calculates `total / k % p` with remainders, and gets nonsense. Explain, and correct it.

**Design**

10. 8 servers, and `hash(key) % 8` distributes the keys. A ninth is added. What fraction of the keys moves? What would be better?
11. A system gives out identifiers with 6 letters and digits (62 characters). After how many random ones do you expect the first two equal ones? Is this enough for a link shortener?
12. How do you choose one line fairly from a log file of 500 GB, reading it only once?

<details>
<summary>Solutions</summary>

1. Replace (a, b) with (b, a % b) until b is 0. The common divisors stay the same.
2. If n = a · b, one of the two is at most √n. If you find none up to there, there is none.
3. All smaller multiples have a smaller prime factor, and have already been struck out.
4. See [How many zeros at the end](#how-many-zeros-at-the-end).
5. The numbers soon become small, so there must be a repetition at some point. A set is enough, or slow and fast:

   ```python title="happy.py"
   def is_happy(n):
       seen = set()
       while n != 1 and n not in seen:
           seen.add(n)
           n = sum(int(d) ** 2 for d in str(n))
       return n == 1

   print(is_happy(19), is_happy(2))
   ```

   ```text
   True False
   ```

6. All amounts you can get are multiples of gcd(x, y): pouring only adds and subtracts x and y. (Bézout's theorem says that all of them are possible.) So: `z <= x + y and z % gcd(x, y) == 0`, with z = 0 as a special case.
7. Up to 10⁶, the square root. And after 2, only odd ones: 500,000.
8. `((a - b) % p + p) % p`. Remainders can be negative there.
9. Division is not allowed with remainders. Multiply by the inverse: `total * pow(k, -1, p) % p`.
10. A key stays only if `h % 8 == h % 9`. This is true for 8 of 72 values, so about 89% move. Better: consistent hashing (lesson 43), then only about 1/9 move.
11. 62⁶ is about 57 billion, the root of it about 240,000. So the first collision is to be expected after about 300,000 links. It is enough if you check for each new one whether it already exists. Without a check, it is not.
12. Reservoir sampling: keep the k-th line with probability 1/k. (Or jump to a random place in the file and take the next line: quick, but long lines have better chances for their successor.)

</details>

## Break-fix scenario

Time limit: 10 minutes. The program names columns. 1 is A, 25 is Y, 27 is AA, 28 is AB, all correct. For 26 it returns `A@`, and for 52 `B@`.

```python title="broken.py"
def column_name(n):
    name = ""
    while n:
        n, letter = divmod(n, 26)
        name = chr(ord("A") + letter - 1) + name
    return name
```

Test it with `python3 judge.py column_name broken/39.py`. Which "digit" does not exist here?

<details>
<summary>Solution</summary>

`divmod(26, 26)` is (1, 0): "one 26, and zero ones". But there is no letter for zero. `chr(ord("A") - 1)` is the character before A, and this is `@`.

26 must be: no 26, and the letter 26. With `divmod(n - 1, 26)`, the letters are numbered from 0 to 25, and 26 gives (0, 25): Z.

Test borders: the last one before a change and the first one after it. 26 and 27, 702 and 703. The mistake only shows itself there.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the greatest common divisor of 84 and 36? Type the number.
= 12

? And their least common multiple? Type the number.
= 252

? What is `-3 % 7` in Python? Type the number.
= 4

? You test whether 101 is a prime. Up to which divisor must you try? Type the number.
= 10

? How many zeros are at the end of 30! ? Type the number.
= 7
! 30 // 5 = 6, and 6 // 5 = 1.

? In how many ways can 2 of 6 people be chosen? Type the number.
= 15

? What may you not simply do with remainders?
- Multiply
- Add
+ Divide

? Which problem is hidden in "3 to the right and 2 down, how many ways"?
+ Choose 2 of 5
- 3 times 2
- 5!

? About after how many random values out of 10,000 is the first repetition to be expected?
- 5,000
+ Between 100 and 150
- 10,000

? How many steps does `pow(2, 1_000_000, p)` need, roughly?
- A million
+ 20 to 40
- 1,000
```

## Common mistakes

- **Calculating the huge number first**, instead of looking for the pattern.
- **`/` instead of `//`.** From 2⁵³ on, decimal numbers lose digits: `int(10**17 / 3)` is wrong.
- **Forgetting 0, 1 and 2** with primes.
- **`randint(0, n - 1)`** when mixing.
- **Comparing decimal numbers with `==`.** `0.1 + 0.2 == 0.3` is False. Use `math.isclose`.

## In production

- **`random` is not for secrets.** Passwords, tokens and keys come from `secrets`. The normal random numbers can be predicted after 624 values.
- **Money** in cents as a whole number, or `decimal.Decimal`, never as a decimal number with `float`.
- **Random times:** if 1,000 machines all start at the full hour, add a random waiting time ("jitter").
- **Primes** in hash tables and keys: always use ready-made libraries.

## The same idea in other languages

- **[Go](/programming/go/):** `int64` overflows silently. `math/big` for large numbers. `crypto/rand` for secrets.
- **[Rust](/programming/rust/):** overflow stops the program in debug mode. `rem_euclid` is Python's `%`.
- **Java, C, C++:** `%` can be negative. In `a * b % p`, `a * b` must fit into 64 bits.

## Oral questions

1. *Explain the greatest common divisor by Euclid, and its cost.* Strong answer: replace by the remainder, why it is allowed, O(log n). ([The greatest common divisor](#the-greatest-common-divisor))
2. *Find all primes up to ten million.* Strong answer: sieve, from p², up to √n; memory. ([Primes](#primes))
3. *Why modulo 1,000,000,007?* Strong answer: results stay small, it is a prime so that inverses exist, products fit into 64 bits. ([Worked example](#worked-example))
4. *How do you mix fairly?* Strong answer: Fisher and Yates, from the back, j from 0 to i; why the simple version is wrong. ([Fair random](#fair-random))
5. *How likely are equal random identifiers?* Strong answer: birthday trick, root of the number of possibilities; UUID. ([Counting possibilities](#counting-possibilities))

## Cheat sheet

| Goal | Tool |
| --- | --- |
| Digits | `n, d = divmod(n, 10)` |
| Common divisor, multiple | `math.gcd`, `math.lcm` |
| Is n a prime? | divisors up to `math.isqrt(n)` |
| All primes up to n | sieve, strike out from p² |
| Power with remainder | `pow(a, n, p)` |
| Divide with remainder | `pow(a, -1, p)` |
| k of n | `math.comb(n, k)` |
| Zeros of n! | count fives: `n // 5 + n // 25 + ...` |
| Circle | `(i + k) % n` |
| Mix | `random.shuffle`, by hand from the back |
| First repetition | about 1.25 · √N |

## Primary sources

- [Python: `math`](https://docs.python.org/3/library/math.html)
- [Python: `secrets`](https://docs.python.org/3/library/secrets.html)
- [cp-algorithms: algebra](https://cp-algorithms.com/algebra/binary-exp.html)
- [RFC 9562: UUIDs](https://www.rfc-editor.org/rfc/rfc9562)

```next
You see the few old tricks that are behind "mathematical" problems.
"In my novel," says the guest, and opens a file of 400 pages, "the word 'nevertheless' occurs too often. Your program compares it at each place from the beginning, doesn't it?" Lena nods. "And when it has already read 'neverthe', and then an x comes?" Lena is silent. "Then it knows quite a lot, and throws everything away."
/programming/dsa/40-string-search/ | Searching in texts
```
