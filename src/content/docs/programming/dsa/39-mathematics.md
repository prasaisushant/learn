---
title: Mathematics for problems
description: Remainders, the greatest common divisor, primes, powers of huge size, counting possibilities, and fair random numbers. Only what problems really need.
sidebar:
  label: Mathematics
  order: 39
---

*Tested with Python 3.14.6. Time: about 175 minutes with the lab.*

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

**Compare fractions without a float.** Is 3/7 larger than 5/12? `/` rounds to about 16 digits, and two fractions that are very close can come out equal. Multiply both sides with both lower numbers instead: `a/b > c/d` is the same question as `a * d > c * b`. Here 36 > 35: yes. Only whole numbers, always exact. The one condition: b and d are positive. You need this for averages, ratios and slopes. (`fractions.Fraction` does the same for you.)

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

**How many rounds?** If a is at least as large as b, the remainder `a % b` is always less than half of a. (Otherwise, the first round only exchanges the two.) Either b is at most half of a, and the remainder is smaller than b. Or b is more than half, then it fits only once, and less than half is left. So after two rounds, the larger number is less than half: O(log a). A number with 18 digits can be halved about 60 times, so there are at most 120 rounds by this simple estimate. Counted more exactly, it is always fewer than 90.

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

**For many numbers,** this is too slow. Change the sieve a little: do not only strike out, but write down **by which prime** each number was struck out first. This is its smallest prime factor. Then each number is taken apart in a few steps, O(log x):

```python title="smallest_factor.py"
def smallest_factor(n):
    small = list(range(n + 1))                      # at first, each one is its own
    for p in range(2, int(n ** 0.5) + 1):
        if small[p] == p:                           # a prime
            for m in range(p * p, n + 1, p):
                if small[m] == m:
                    small[m] = p
    return small

small = smallest_factor(1000)
x, factors = 360, []
while x > 1:
    factors.append(small[x])
    x //= small[x]
print(factors)
```

```text
[2, 2, 2, 3, 3, 5]
```

**What the exponents tell.** 360 = 2³ · 3² · 5¹. A number is a **square** exactly if all exponents are even. So in the question "which pairs have a square as their product?", only one thing counts for each number: which primes have an **odd** exponent. For 360, these are 2 and 5, so its signature is 10. Two numbers fit together exactly if their signatures are the same. A dictionary, once again. (For cubes: exponents modulo 3, and the partner needs what is missing to 3.)

### All multiples of all numbers

> Choose k numbers from the list so that their greatest common divisor is as large as possible. `[12, 18, 30, 35]`, k = 3: 6. The values go up to a million.

Trying selections is hopeless. Turn the question round, as with the sieve: do not ask the numbers for their divisors, but go through every possible **divisor** g. The numbers with this divisor are its multiples g, 2g, 3g, ... Are there at least k of them in the list?

Is that not too slow, a loop in a loop? No. For g = 1 there are V multiples, for g = 2 only V/2, for g = 3 only V/3. Together V · (1 + 1/2 + 1/3 + ...), and this is about V · log V. For a million, 14 million steps in place of a thousand billion.

```python title="best_divisor.py"
def best_divisor(nums, k):
    top = max(nums)
    count = [0] * (top + 1)
    for x in nums:
        count[x] += 1
    for g in range(top, 0, -1):
        if sum(count[g::g]) >= k:               # the places g, 2g, 3g, ...
            return g
    return 0                                    # fewer than k numbers

print(best_divisor([12, 18, 30, 35], 3), best_divisor([12, 18, 30, 35], 2))
```

```text
6 6
```

**Beware:** binary search over g would be wrong here. With `[6, 6]`, g = 6 works, 5 and 4 do not, and 3 does. There is no border.

In the same way, you get the **divisors of all numbers** up to V at once: for each d, add d to the list of each multiple.

```python
V = 12
divisors = [[] for _ in range(V + 1)]
for d in range(1, V + 1):
    for m in range(d, V + 1, d):
        divisors[m].append(d)
print(divisors[12], divisors[7])
```

```text
[1, 2, 3, 4, 6, 12] [1, 7]
```

**The signal:** "divisible", "common divisor" or "multiple" for a whole list, and values up to about a million.

### Not twice: inclusion and exclusion

> How many numbers up to n are divisible by 4 **or** 6? And which is the n-th of them? (On LeetCode: 878, Nth Magical Number; 1201, Ugly Number III.)

`n // 4` numbers are divisible by 4, `n // 6` by 6. If you add them, 12, 24, 36 are counted twice. So subtract them once. They are the multiples of the **least common multiple**, 12, and not of the product 24:

```algo
title Up to 24: divisible by 4 or 6
array 4 6 8 12 16 18 20 24
step Divisible by 4: six numbers. | mark blue 0,2,3,4,6,7 | row counted: 6
step Divisible by 6: four numbers. 12 and 24 are counted a second time. | mark green 1,5; orange 3,7 | row counted: 6+4
step Subtract the multiples of 12 once. | mark green 0-7 | row counted: 6+4-2=8 | note 24//4 + 24//6 - 24//12
```

With **three** numbers: add all single ones, subtract all pairs, and add the triple again. Why? A number that is divisible by all three was added three times and subtracted three times, so it is missing now. In general: **odd groups plus, even groups minus.**

```python title="count_divisible.py"
from itertools import combinations
from math import lcm

def count_divisible(n, divisors):
    total = 0
    for size in range(1, len(divisors) + 1):
        sign = 1 if size % 2 else -1
        for group in combinations(divisors, size):
            total += sign * (n // lcm(*group))
    return total

def nth_divisible(n, divisors):
    low, high = 1, n * min(divisors)
    while low < high:                                  # the smallest x with at least n of them
        middle = (low + high) // 2
        if count_divisible(middle, divisors) >= n:
            high = middle
        else:
            low = middle + 1
    return low

print(count_divisible(24, [4, 6]), count_divisible(30, [2, 3, 5]), nth_divisible(8, [4, 6]))
```

```text
8 22 24
```

`nth_divisible` is lesson 17: finding the n-th one is difficult, counting is easy, so search the answer. **The signal:** "divisible by one of", "contains at least one of", few conditions (2ᵏ - 1 terms for k of them), and an n that is much too large to walk through.

**Exactly one of the two?** Then the common ones must go out completely, so subtract them **twice**: `n//a + n//b - 2 * (n//lcm)`. With three: single ones - 2 · pairs + 3 · triple.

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

**From which numbers does it hold that there are plenty of 2s?** Only for n!, which begins at 1. For the product of a **range**, it can be wrong: 25 · 26 = 650 has two fives, but only one 2, so one zero. So count both, each as "up to the end, minus up to before the beginning", and take the smaller one:

```python title="zeros_of_range.py"
def factors_up_to(n, p):
    """How often is the prime p in 1 * 2 * ... * n?"""
    count = 0
    while n:
        n //= p
        count += n
    return count

def zeros_of_range(low, high):
    return min(factors_up_to(high, p) - factors_up_to(low - 1, p) for p in (2, 5))

print(zeros_of_range(25, 26), zeros_of_range(1, 25))
```

```text
1 6
```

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

**"At least one"** is easier the other way round: 1 minus the probability of **none**. Independent events are multiplied. At least one six in four throws: 1 - (5/6)⁴ = 0.52.

The last one is instructive: each way consists of the same steps, only in another order. So choose at which places "down" stands. That is lesson 35 without a table, if there are no walls. In Python: `math.comb(n, k)`, `math.perm(n, k)`, `math.factorial(n)`.

**The birthday trick:** with N possible values, the first two equal ones are to be expected after about √N random attempts. Why the root? Count the **pairs**: k people form k(k-1)/2 pairs, and each pair is equal with the probability 1/N. So it becomes likely when k² is about as large as N. 23 people already form 253 pairs. That is why they are enough for 365 days (more likely than not). And a random number with 32 bits (4 billion) as an identifier already collides after about 80,000 pieces. This is why UUIDs have 122 random bits.

**The simple way for small n** is a table without any division. Thing number n is either not in the selection, or it is: `C(n, k) = C(n-1, k) + C(n-1, k-1)`. Take it or leave it, as in lesson 36. This is Pascal's triangle:

```python title="pascal.py"
def pascal(n):
    rows = [[1]]
    for _ in range(n):
        last = rows[-1]
        rows.append([1] + [a + b for a, b in zip(last, last[1:])] + [1])
    return rows

print(*pascal(5), sep="\n")
```

```text
[1]
[1, 1]
[1, 2, 1]
[1, 3, 3, 1]
[1, 4, 6, 4, 1]
[1, 5, 10, 10, 5, 1]
```

**How long must I wait?** If something succeeds with probability p each time, you need **1/p** attempts on average. A six on a die: 6 throws. This also answers: "How many packets of cereal until I have all 6 pictures?" The first packet is always new (6/6). After that, 5 of 6 are new, so 6/5 packets on average, then 6/4, and so on: 1 + 6/5 + 6/4 + 6/3 + 6/2 + 6 = 14.7.

**Averages may simply be added,** even if the events influence each other. Ten guests take their hats back in the dark. How many get their own one, on average? Each single guest gets it with probability 1/10. Ten times 1/10: exactly 1, whether there are ten guests or a thousand. That the hats depend on each other (whoever takes a wrong one takes it away from somebody) does not matter for the average. So for "how many on average?", ask each person or each pair on its own, and add up. (In mathematics: *linearity of expectation*.)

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

**From one die to another.** You only have a die with 7 sides, and need fair numbers from 1 to 10. (LeetCode 470.) Adding two throws is not fair: a 7 comes more often than a 2. But two throws together are a **number with two digits** in base 7: `(a - 1) * 7 + b` gives 1 to 49, each equally likely. 49 cannot be divided evenly among 10. So **throw away** what is above 40 and begin again. The rest is fair:

```python title="ten_from_seven.py"
import random

def ten_from_seven(seven):
    while True:
        x = (seven() - 1) * 7 + seven()             # 1 to 49
        if x <= 40:
            return x % 10 + 1

random.seed(2)
throws = [ten_from_seven(lambda: random.randint(1, 7)) for _ in range(100_000)]
print(sorted(set(throws)), min(throws.count(k) for k in range(1, 11)), max(throws.count(k) for k in range(1, 11)))
```

```text
[1, 2, 3, 4, 5, 6, 7, 8, 9, 10] 9892 10135
```

It works in 40 of 49 cases, so on average 49/40 = 1.2 rounds with two throws each. **Throw away what does not fit, and never bend it into place.** This is called rejection.

**A random point in a circle** (478) can be drawn in the same way: a point in the square, and again if it lies outside (4/π = 1.27 attempts). The tempting shortcut "random angle, random distance" is wrong: half of all points would lie within half the radius, but only a quarter of the area is there. The right distance is `radius * sqrt(random())`.

### Left or right? Points in the plane

You walk from a to b, and then on to c. Do you turn left or right?

```algo
title a, b and two possible points c on squared paper
grid _ _ c _ _ / _ _ _ b _ / _ _ _ _ _ / a _ _ _ d
names 3 2 1 0
cols 0 1 2 3 4
step From a, go 3 to the right and 2 up: this is b. | mark blue 3:0,1:3
step c is 2 to the right and 3 up. Its way is steeper than the one to b, so c lies to the left. | mark blue 3:0,1:3; green 0:2
step d is 4 to the right and 0 up. Its way is flatter than the one to b, so d lies to the right. | mark blue 3:0,1:3; orange 3:4
```

So compare two slopes, "up per step to the right". To b: 2/3. To c: 3/2. c is on the left if `3/2 > 2/3`. We have just seen how to compare fractions without dividing: `3 * 3 > 2 * 2`. In general:

`(right to b) * (up to c) - (up to b) * (right to c)`

is larger than 0 if c is on the left, smaller than 0 if it is on the right, and 0 if all three lie on one line. Here 3 · 3 - 2 · 2 = 5: left. For d: 3 · 0 - 2 · 4 = -8: right. We have looked at ways to the right only, but the formula is right in all directions, also straight up, where a slope would divide by 0. It is called the **cross product**.

**The rubber band.** Hammer a nail into the board for each point, and put a rubber band around all of them. The nails that it touches at its corners are the **convex hull**. How do you find them? Go through the nails from left to right, and build the lower half of the band. On its way, it may only turn **left**:

```algo
title The lower half of the band, from left to right
node a 5,2 "a"
node b 30,4 "b"
node c 50,2 "c"
node d 72,4 "d"
node e 95,2 "e"
node f 45,1 "f"
step From a to b, and on to f. That is a turn to the left. Fine so far. | mark green a,b,f | link a>b ; b>f
step The next one is c. From b over f to c is a turn to the right: f lies above the line from b to c. So f cannot be on the lower band. Take it away. | cut b>f | link b>c | mark red f; green a,b,c
step The next one is d. From b over c to d: to the right again. Take c away. From a over b to d: to the left. Good. | cut b>c | link b>d | mark red c; green a,b,d
step e: to the left. The lower half is finished: a, b, d, e. | link d>e | mark green a,b,d,e
step The same from right to left gives the upper half. | link e>f ; f>a | mark green a,b,d,e,f
```

Why is a point that was taken away never needed again? It lies above a line between two other points, so the band runs below it, whatever comes later.

```python title="convex_hull.py"
def turn(a, b, c):
    """> 0: to the left, < 0: to the right, 0: straight on."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def convex_hull(points):
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def half(row):
        stack = []
        for p in row:
            while len(stack) >= 2 and turn(stack[-2], stack[-1], p) <= 0:
                stack.pop()                             # this corner is not on the outside
            stack.append(p)
        return stack[:-1]                               # the last one begins the other half

    return half(points) + half(points[::-1])

print(turn((0, 0), (2, 0), (2, 1)), turn((0, 0), (1, 1), (2, 2)))
print(convex_hull([(0, 0), (4, 0), (4, 3), (2, 1), (0, 3), (2, 3), (2, 0)]))
```

```text
2 0
[(0, 0), (4, 0), (4, 3), (0, 3)]
```

Only whole numbers, no division, no special case for vertical lines. The value (without its sign) is twice the area of the triangle a, b, c.

`convex_hull` is LeetCode 587, Erect the Fence. (Hard. There, points on the edge count too: then `< 0` instead of `<= 0`, and remove duplicates at the end.) Whoever makes a right turn is thrown off the pile, exactly as in the monotonic stack (lesson 14). Then the same backwards for the upper half. O(n log n) for the sorting.

**Do two sections cross?** Section a-b and section c-d cross if c and d lie on **different sides** of the line through a and b, **and** a and b on different sides of the line through c and d. That is four times `turn`. If a turn is 0, the point lies on the line, but perhaps far outside the section. So also check whether it is within the box of the section:

```python title="sections.py"
def turn(a, b, c):                                         # as above
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def side(a, b, c):
    t = turn(a, b, c)
    return (t > 0) - (t < 0)                               # 1 left, -1 right, 0 on the line

def on_section(a, b, p):
    return (side(a, b, p) == 0 and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))

def cross(a, b, c, d):
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return True
    return on_section(a, b, c) or on_section(a, b, d) or on_section(c, d, a) or on_section(c, d, b)

print(cross((0, 0), (4, 4), (0, 4), (4, 0)), cross((0, 0), (1, 1), (0, 4), (4, 0)), cross((0, 0), (1, 1), (2, 2), (3, 3)))
```

```text
True False False
```

**Is a point inside a polygon?** Go from the point straight to the right, to infinity, and count how many edges you cross. Each crossing changes between inside and outside, and at the end you are outside. So: **odd means inside.**

**How large is a polygon?** Add `x1 * y2 - x2 * y1` for all edges, in order around the border, and take half of it without the sign. This is right for all polygons that do not cross themselves. (It is the cross product again: triangles with the origin, those on the far side count minus.)

```python title="polygon.py"
def edges(polygon):
    return zip(polygon, polygon[1:] + polygon[:1])          # each corner with the next one

def inside(polygon, x, y):
    odd = False
    for (x1, y1), (x2, y2) in edges(polygon):
        if (y1 > y) != (y2 > y):                            # the edge goes through the height y
            if x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):   # and crosses it on the right of x
                odd = not odd
    return odd

def area(polygon):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in edges(polygon))) / 2

corner = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]    # a room in the form of an L
print(inside(corner, 1, 3), inside(corner, 3, 3), area(corner))
```

```text
True False 12.0
```

`(y1 > y) != (y2 > y)` also solves the ugly case in which the ray hits a corner exactly: of the two edges at a corner, each one counts "above" or "not above" in the same way, so nothing is counted twice, and horizontal edges are left out. Points exactly **on** the border can come out either way. Test them with `on_section` first if they matter.

**One line through as many points as possible** (LeetCode 149, Max Points on a Line. Hard.) Stand at one point, and look at all others: the same **direction** means the same line. So count directions in a dictionary. As the key, `dy / dx` is tempting. But it divides by 0 for vertical lines, and rounds. Better: keep the two whole numbers, divided by their gcd. And since (1, 2) and (-1, -2) are the same line, fix the sign:

```python title="on_one_line.py"
from collections import Counter
from math import gcd

def on_one_line(points):
    best = min(len(points), 1)
    for i, (x, y) in enumerate(points):
        directions = Counter()
        for x2, y2 in points[i + 1:]:
            dx, dy = x2 - x, y2 - y
            g = gcd(dx, dy)                               # never negative
            dx, dy = dx // g, dy // g
            if dx < 0 or (dx == 0 and dy < 0):            # one of the two spellings
                dx, dy = -dx, -dy
            directions[dx, dy] += 1
        best = max(best, max(directions.values(), default=0) + 1)
    return best

print(on_one_line([(1, 1), (2, 2), (3, 3), (0, 4), (2, 0), (1, 2)]))
```

```text
3
```

(All points must be different.) Why are the points **behind** place i enough? On the best line, one point comes first in the list. When we stand at it, all others of this line are still to come. O(n²). The general idea: **a key needs exactly one spelling for everything that is the same.**

## Worked example

**Problem: Choose.** In how many ways can k of n people be chosen? Return the remainder when divided by 1,000,000,007. n is up to 200,000. (Needed in LeetCode 1569, 1916 and many others.)

1. **Formula:** n! / (k! · (n-k)!). For 5 and 2: 120 / (2 · 6) = 10.
2. **Problem:** the numbers have a million digits. So take remainders. But there is a **division** in it.
3. **The detour:** dividing by 4 is the same as multiplying by 1/4. Is there something like "1/4" among remainders? One looks for a number x with `4 * x % p == 1`. For p = 7, it is 2, since 4 · 2 = 8, remainder 1.
4. **It exists if p is a prime**, and Fermat found out how to calculate it. If p is a prime and a is not a multiple of it, then `a^(p-1) % p` is always 1. So `a * a^(p-2)` leaves 1, and `x = a^(p-2) % p` is the number we want. In Python: `pow(a, -1, p)`.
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

**When does an inverse exist?** `a` has an inverse modulo m exactly if `gcd(a, m) == 1`. If m is a prime, that is every number except multiples of m, and `pow(a, m - 2, m)` finds it. If m is **not** a prime, this formula is wrong, even if an inverse exists: modulo 8, the inverse of 3 is 3 (3 · 3 = 9 = 1), but 3⁶ mod 8 is 1. `pow(a, -1, m)` is always right, and raises an error if there is none.

How does it do that? With Euclid, read **backwards** (extended Euclid). It finds x and y with `a * x + b * y = gcd(a, b)`. If the gcd is 1 and b is the modulus, then `a * x` is 1 more than a multiple of b: x is the inverse.

```python title="extended.py"
def extended(a, b):
    """gcd g, and x and y with a * x + b * y == g"""
    if b == 0:
        return a, 1, 0
    g, x, y = extended(b, a % b)          # b * x + (a % b) * y == g
    return g, y, x - (a // b) * y         # because a % b == a - (a // b) * b

print(extended(48, 18), extended(3, 8), pow(3, -1, 8))
```

```text
(6, -1, 3) (1, 3, -1) 3
```

48 · (-1) + 18 · 3 = 6. And 3 · 3 + 8 · (-1) = 1.

### A huge board with few holes

> From the top left to the bottom right, only right and down. The board has 100,000 × 100,000 cells, but only 1,000 of them are blocked. How many ways, modulo a prime?

The table from lesson 35 would have 10¹⁰ cells. But without holes, the number of ways is a formula: C(down + right, down). So: **all ways, minus the bad ones.** A bad way may go through several holes, and must be subtracted only **once**. The idea: sort the bad ways by the **first** hole that they hit. Each bad way has exactly one first hole.

`clean[i]` = the ways to hole i that hit no other hole before = all ways to i, minus, for each earlier hole j, `clean[j]` · (all ways from j to i).

```python title="few_holes.py"
def few_holes(rows, cols, holes, p=1_000_000_007):
    top = rows + cols
    fact = [1] * top
    for i in range(1, top):
        fact[i] = fact[i - 1] * i % p
    inverse = [1] * top
    inverse[-1] = pow(fact[-1], p - 2, p)                 # only one expensive power
    for i in range(top - 1, 0, -1):
        inverse[i - 1] = inverse[i] * i % p               # 1/(i-1)! = 1/i! * i

    def ways(a, b):
        down, right = b[0] - a[0], b[1] - a[1]
        if down < 0 or right < 0:
            return 0
        return fact[down + right] * inverse[down] % p * inverse[right] % p

    points = sorted(holes) + [(rows - 1, cols - 1)]       # the goal comes last
    clean = []
    for i, here in enumerate(points):
        bad = sum(clean[j] * ways(points[j], here) for j in range(i))
        clean.append((ways((0, 0), here) - bad) % p)
    return clean[-1]

print(few_holes(3, 3, [(1, 1)]), few_holes(100_000, 100_000, [(5, 5), (70_000, 20)]))
```

```text
2 865252544
```

O(size + holes²). The two tables of factorials are worth remembering: prepared once, each `C(n, k)` afterwards costs only two multiplications. **The signal:** an enormous board, and only a few exceptions. And the thought "divide the bad cases by the **first** one that goes wrong" is useful everywhere in counting.

## For the second visit

### The two closest points

> 100,000 cafés on a map. Which two are closest to each other?

All pairs would be 5 billion. Divide and conquer: sort by x, cut in the middle, and solve both halves. Let d be the smaller of the two results. Now only pairs with one point on **each** side are left, and they matter only if they are closer than d. So both lie in a **strip** of width d on each side of the cut.

The strip can still contain all points. But go through it from bottom to top. For each point, only those less than d higher are interesting. How many can that be? On each side, the points are at least d apart, and so in a box of d · 2d there is room for only 8 points. So each point is compared with at most 7 others:

```python title="closest_pair.py"
from math import dist, inf

def closest_pair(points):
    def solve(by_x):
        """The smallest distance, and the same points sorted by y"""
        if len(by_x) <= 1:
            return inf, by_x
        middle = len(by_x) // 2
        cut = by_x[middle][0]
        d1, low = solve(by_x[:middle])
        d2, high = solve(by_x[middle:])
        d = min(d1, d2)
        by_y = sorted(low + high, key=lambda p: p[1])
        strip = [p for p in by_y if abs(p[0] - cut) < d]
        for i, p in enumerate(strip):
            for q in strip[i + 1:]:
                if q[1] - p[1] >= d:
                    break                                    # all further ones are too high
                d = min(d, dist(p, q))
        return d, by_y

    return solve(sorted(points))[0]

print(closest_pair([(0, 0), (5, 1), (9, 9), (6, 2), (2, 7)]))
```

```text
1.4142135623730951
```

O(n log n): Python's sort recognises that `low + high` consists of two sorted parts, and only merges them. `math.dist` is the distance between two points.

### More from the toolbox

- **Two remainders at once.** "x leaves 1 when divided by 4, and 3 when divided by 6": 9 fits, then 21, 33. The answers repeat every lcm(4, 6) = 12. Is there always one? Only if both rules agree on what they have in common: `gcd(4, 6) = 2` must divide the difference 3 - 1. "Remainder 1 by 4 and remainder 2 by 6" can never be true, since the first means odd, the second even. (This belongs to the *Chinese remainder theorem*.)
- **Jumps on a circle.** On a circle with n places, always jump a places further. You reach exactly the places at a distance that is a multiple of `gcd(n, a)`, so `n // gcd(n, a)` places.
- **Why the brackets are Catalan numbers.** How many correct rows are there with n pairs? All rows with n opening and n closing ones: C(2n, n). Now the bad ones. A bad row at some point has one closing bracket too many. Turn all brackets round up to and including this first one. The result has n + 1 opening and n - 1 closing brackets, and every such row comes from exactly one bad row. So there are C(2n, n - 1) bad ones, and `C(2n, n) - C(2n, n - 1)` good ones. For n = 3: 20 - 15 = 5.
- **Points on squared paper.** If all corners of a polygon have whole coordinates: area = points inside + points on the border / 2 - 1 (*Pick's formula*). An edge has `gcd(|dx|, |dy|)` points, if you count only one of its ends.
- **Primes near 10¹².** A sieve of this size does not fit into memory. But a number of up to 10¹² that is not prime has a divisor up to 10⁶. So sieve only up to a million, and divide by these 78,498 primes. For much larger numbers there is a quick test that uses chance (*Miller-Rabin*).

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
