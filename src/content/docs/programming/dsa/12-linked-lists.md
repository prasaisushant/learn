---
title: Linked lists
description: Nodes and links, turning a list around without losing it, the dummy node, slow and fast pointers, and finding a circle.
sidebar:
  label: Linked lists
  order: 12
---

*Tested with Python 3.14.6. Time: about 105 minutes with the lab.*

```story
Sugar cubes lie all over the café. On each is a note that says where the next one is: counter, window sill, coffee machine.
"Put a new one between the first and the second," says the guest from table 7. Lena takes a cube, puts it on the piano, and writes on it "window sill". Then she changes the note on the counter to "piano". Two notes. Nobody had to move.
"And now change the notes so that the way leads **backwards**," says the guest. "But careful. If you wipe a note too early, you will never find the rest again."
```

```guess
? You want to turn the way around. You stand at the first cube and wipe its note "window sill". What have you lost?
- Nothing
- One cube
+ The way to all other cubes
! They still lie somewhere in the café, but nobody knows where. This is **the** mistake with linked lists. So first remember where it goes on, and only then change the note.
```

## The basics first

### Nodes and links

In an array, the values lie side by side. In a **linked list**, they lie anywhere, and each one knows where the next one is. A value together with its link is a **node**:

```python title="nodes.py"
class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

third = ListNode(30)
second = ListNode(20, third)
head = ListNode(10, second)
print(head.val, head.next.val, head.next.next.val, head.next.next.next)
```

```text
10 20 30 None
```

This class is the same as on LeetCode. `next` is the link to the next node, or `None` at the end. You hold only the first node, the **head**. Everything else is reached by going from node to node. (What `class`, `self` and `__init__` mean is explained in the [Python page on classes](/programming/python/13-classes/).)

To walk through it, use a variable that moves along:

```python title="walk.py"
from structures import make_list

node = make_list([10, 20, 30])
while node:
    print(node.val)
    node = node.next
```

```text
10
20
30
```

`while node` ends when `node` is `None`. (`structures.py` lies in the [lab directory](https://github.com/prasaisushant/learn/tree/main/labs/programming/dsa). `make_list` builds a linked list from a normal one, and `list_values` turns it back. Copy the file next to your own.)

### What it can do, and what it cannot

| | Array | Linked list |
| --- | --- | --- |
| Value number 5000 | O(1) | **O(n)**, go there step by step |
| Put in or remove behind a node that you hold | O(n) | **O(1)**, change a link |
| Memory | Little, side by side | Extra for each link |
| Search for a value | O(n) | O(n) |

How much is "extra"? An entry in a Python list takes 8 bytes. A node with a value and a link takes about 50 to 100 bytes, so roughly ten times as much. (With `__slots__` in the class, it is less.)

Inserting means changing two links, **in this order**:

```algo
title Put 15 between 10 and 20
node a 10,0 "10"
node b 45,0 "20"
node c 80,0 "30"
node x 27,1 "15"
link a>b
link b>c
step You hold the node 10. The new node 15 knows nobody yet. | mark blue a; orange x
step First: the new node points to 20, the same place as the link of 10. | link x>b | mark orange x | edge green x>b
step Then: 10 points to the new node. The old link is gone. | cut a>b | link a>x | mark green x | edge green a>x x>b
```

```python norun
new.next = node.next      # 1. first tie the new one to the rest
node.next = new           # 2. then let the old one point to it
```

The other way round, `node.next` is overwritten first, and the rest is lost.

Removing the node behind you is one line: `node.next = node.next.next`. You jump over it.

### Turn it around

> Turn a linked list around. (On LeetCode: 206, Reverse Linked List. Easy. Everybody must be able to write this one without thinking.)

Three names: `before` is the finished part, `node` is where you stand, and `after` remembers the way:

```algo
title Turn 1, 2, 3 around
node a 12,0 "1"
node b 45,0 "2"
node c 78,0 "3"
link a>b
link b>c
row before:
step before is None: nothing is turned yet. We stand at 1. | label a=node | mark blue a | row before: None
step Remember the way: after = 2. Then let 1 point to before, so to nothing. | cut a>b | label b=after | mark green a; orange b | row before: None
step Move on: before is 1, node is 2. | label a=before b=node | mark green a; blue b | row before: 1
step Again: after = 3, and 2 points to 1. | cut b>c | link b>a | label c=after | mark green a,b; orange c | edge green b>a
step Move on: before is 2, node is 3. | label a= b=before c=node | mark green a,b; blue c | row before: 2 1
step 3 points to 2. node becomes None, and the loop ends. before is the new head. | link c>b | label b= c=before | mark green a,b,c | edge green c>b b>a | row before: 3 2 1
```

```python title="turn_list.py"
def turn_list(head):
    before = None
    node = head
    while node:
        after = node.next      # remember the way
        node.next = before     # turn the link
        before = node          # move both on
        node = after
    return before
```

Four lines in the loop, always in this order: **remember, turn, move, move.** Learn them like a phone number. O(n) time, O(1) memory. An empty list and a list with one node need no special case. Check it.

:::tip[First visit?]
Learn to walk, to insert, and to turn around. Then the dummy node, because it makes everything else easier. Always draw the nodes on paper. Nobody does linked lists in their head.
:::

## Why this matters

A cache kept its entries in a list, in the order of their last use. At each access, the entry went to the front: search it, take it out, put it in. With 500 entries, nobody noticed anything. With 200,000, each access moved megabytes of memory, and the cache was slower than the database that it should protect.

The repair is the most famous use of linked lists: a dictionary finds the node in O(1), and the links let you take it out and put it in front in O(1). You will build this LRU cache in lesson 42.

Honestly: in daily work, you rarely write a linked list. Arrays are nearly always quicker, because the memory likes neighbours. But interviews love them, because they show whether you can work with references without getting lost. And the operating system under your programs is full of them.

## Objectives

After this page you can:

- walk through a linked list, insert and remove, and never lose the rest
- turn a list around, completely or in part
- avoid special cases at the head with a dummy node
- find the middle and a circle with a slow and a fast pointer
- merge two sorted lists
- say honestly when a linked list is better than an array

## Prerequisites

- [Two pointers](/programming/dsa/08-two-pointers/)
- [Classes](/programming/python/13-classes/) in Python: objects and attributes
- [Lists and tuples](/programming/python/06-lists-and-tuples/): two names for one object

## Mental model

```mermaid
flowchart LR
  H(["head"]) --> A["10 | next"] --> B["20 | next"] --> C["30 | next"] --> N["None"]
```

A variable such as `node` is **a finger that points to a node**, not the node itself.

- `node = node.next` moves the finger. The list does not change.
- `node.next = other` changes the list. The finger stays.

If you mix up these two, nothing works. Before you write a line, ask: do I move a finger, or do I change a note?

## In depth

### The dummy node

> Remove all nodes with a given value. (On LeetCode: 203, Remove Linked List Elements. Easy.)

To remove a node, you need the one **before** it. But the head has nobody before it. Many programs therefore have a special case for the head, and mistakes in it. The better way: **put an extra node in front.** It is called a **dummy**. Now every real node has one before it:

```python title="remove_value.py"
from structures import ListNode, list_values, make_list

def remove_value(head, value):
    dummy = ListNode(0, head)
    node = dummy
    while node.next:
        if node.next.val == value:
            node.next = node.next.next     # jump over it, and stay here
        else:
            node = node.next
    return dummy.next

print(list_values(remove_value(make_list([7, 7, 1, 7, 2]), 7)))
```

```text
[1, 2]
```

At the end, `dummy.next` is the new head, whoever that is. Note that `node` stays where it is after removing: the next node could be a 7, too.

**Use a dummy whenever the head could change**, or whenever you build a new list.

### Merge two sorted lists

> (On LeetCode: 21, Merge Two Sorted Lists. Easy.)

You know the merge from lesson 08. Here, no new nodes are needed. Only links change:

```python title="merge_lists.py"
from structures import ListNode

def merge_lists(a, b):
    dummy = tail = ListNode()
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
```

`dummy = tail = ListNode()` gives **one** node two names. `dummy` stays at the front, `tail` moves along: it is always the last node of the finished list.

`tail.next, a = a, a.next` looks as if it broke the rule "first remember, then change". It does not, because Python reads the whole right side first. It is short for:

```python norun
after = a.next       # remember
tail.next = a        # tie the node to the finished list
a = after            # and go on
```

`a or b` gives the one that is not `None`: the rest is tied on with **one** link, and does not have to be copied. This is where linked lists are really elegant.

### Slow and fast

> Return the middle of a list, with only one walk. (On LeetCode: 876, Middle of the Linked List. Easy.)

You do not know the length. So send two fingers: one goes one step, the other one two. When the fast one arrives at the end, the slow one is in the middle:

```algo
title The slow one takes one step, the fast one two
node a 5,0 "1"
node b 28,0 "2"
node c 51,0 "3"
node d 74,0 "4"
node e 97,0 "5"
link a>b
link b>c
link c>d
link d>e
step Both begin at the head. | label a=slow,_fast | mark blue a
step slow: one step. fast: two steps. | label a= b=slow c=fast | mark blue b; orange c
step Again. fast stands on the last node and cannot make two more steps. slow is in the middle. | label b= c=slow e=fast | mark green c; orange e | note middle = 3
```

```python title="middle_value.py"
def middle_value(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    return slow.val
```

The condition `fast and fast.next` must have this order, and both parts. With an odd length, `fast` stops on the last node. With an even length, it runs onto `None`. Then there are two middles, and `slow` stands on the **second** one: on 3 for `1 2 3 4`. If you need the first one, for example to cut the list into halves (lesson 18), let `fast` start at `head.next`.

### Is there a circle?

> A list is broken: the last node points back into the middle. Whoever walks through it never comes to an end. How do you find out, with O(1) memory? (On LeetCode: 141, Linked List Cycle. Easy.)

With a set of visited nodes, it is easy, but costs O(n) memory. With slow and fast: if there is an end, the fast one reaches it. If there is a circle, both run in it forever, and the fast one **must** meet the slow one. Think of two runners on a round track. In each step, the distance gets smaller by exactly one, so the fast one cannot jump over the slow one.

```python title="circle.py"
from structures import make_list

def circle_start(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            slow = head
            while slow is not fast:
                slow = slow.next
                fast = fast.next
            return slow
    return None

head = make_list([1, 2, 3, 4, 5])
print(circle_start(head))
last = head.next.next.next.next
last.next = head.next.next          # 5 points back to 3
print(circle_start(head).val)
```

```text
None
3
```

`is` asks whether it is **the same node**, not only the same value. The second part finds the **start** of the circle (LeetCode 142, Medium): put one finger back to the head, and move both by one step. They meet at the start.

```algo
title 5 points back to 3
node a 5,0 "1"
node b 30,0 "2"
node c 55,0 "3"
node d 92,0 "4"
node e 74,1 "5"
link a>b
link b>c
link c>d
link d>e
link e>c
step Both begin at 1. | label a=slow,_fast | mark blue a
step One step and two steps. | label a= b=slow c=fast | mark blue b; orange c
step Again. fast is now inside the circle, ahead of slow. | label b= c=slow e=fast | mark blue c; orange e
step slow goes to 4. fast goes 5, 3, 4. They meet: there is a circle. | label c= e= d=both | mark red d
step Second part: slow goes back to the head. From now on, both take ONE step. | label d=fast a=slow | mark blue a; orange d
step slow at 2, fast at 5. | label a= d= b=slow e=fast | mark blue b; orange e
step Both at 3. This is where the circle begins. | label b= e= c=both | mark green c
```

:::note[Why do they meet there?]
Let the way from the head to the start of the circle be `a` steps long, and from there to the meeting point `b` steps. (In the picture: a = 2, from 1 to 3, and b = 1, from 3 to 4.) The slow one went a + b steps, the fast one twice as many. So the difference, again a + b, is a number of full rounds in the circle. If you now go `a` more steps from the meeting point, you have gone a + b beyond the start of the circle, so full rounds: you stand on the start. And somebody who goes `a` steps from the head stands there, too.
:::

This is **Floyd's algorithm**. It also works without a list, whenever each thing has exactly one successor. Two LeetCode problems are circles in disguise:

- **287, Find the Duplicate Number.** The list holds n + 1 numbers from 1 to n. Read it as "position i points to position `nums[i]`". For `[1, 3, 4, 2, 2]`: 0 → 1 → 3 → 2 → 4 → 2 → 4 and so on. Two positions hold the value 2, so two arrows point to position 2. This is exactly the start of the circle, and the answer.
- **202, Happy Number.** Each number points to the sum of the squares of its digits: 19 → 82 → 68 → 100 → 1. Either you reach 1, or you run in a circle. Slow and fast tell you which.

**A very large number of steps.** This is where the circle becomes really useful:

> Start at a place. From place i you always go to `next_place[i]`. Where are you after 10¹⁵ steps?

Nobody can walk this. But there are only n places, so after at most n steps you stand on one for the second time. From then on, everything repeats. So the walk has a piece **before** the circle, and then a circle that you may skip as often as you like:

```algo
title 0 > 1 > 2 > 3 > 4 > 2: a way of length 2, a circle of length 3
node a 5,0 "0"
node b 30,0 "1"
node c 55,0 "2"
node d 80,0 "3"
node e 67,1.4 "4"
link a>b
link b>c
link c>d
link d>e
link e>c
step Two steps lead into the circle. | mark blue a,b; green c | row steps: 100
step 98 steps are left. The circle has length 3. | mark gray a,b; green c,d,e | row steps: 98
step 98 = 32 · 3 + 2. The 32 full rounds change nothing. Only 2 steps count. | mark orange c; green d,e | row steps: 2
step From 2 on, two steps: 3, then 4. | mark green e | row steps: 0 | note 5 steps written down in place of 100
```

```python title="after_steps.py"
def after_steps(next_place, start, steps):
    order, seen_at = [], {}
    here = start
    while here not in seen_at:
        seen_at[here] = len(order)
        order.append(here)
        here = next_place[here]
    before = seen_at[here]                      # so many places lie before the circle
    if steps < before:
        return order[steps]
    circle = len(order) - before
    return order[before + (steps - before) % circle]

print(after_steps([1, 2, 3, 4, 2], 0, 100), after_steps([1, 2, 3, 4, 2], 0, 10 ** 15))
```

```text
4 4
```

If you collect something on each step (money, points), store prefix sums of the amounts along `order`. The answer is: the way before + (number of full rounds) · (sum of one round) + the rest. `divmod(steps - before, circle)` gives both numbers at once.

**The signal:** an enormous number of steps, but **few different situations**. A situation need not be a place. It can be a whole row of eight cells (LeetCode 957, Prison Cells After N Days), or a pair of numbers. What counts is that the next situation depends only on the present one.

### Two lists with a common tail

> Two lists join at some node, and from there on they are the same nodes. Find this node with O(1) memory, or None. (On LeetCode: 160, Intersection of Two Linked Lists. Easy.)

If both were equally long, two fingers would arrive at the same time. They are not. The trick: when a finger reaches the end, it goes on at the start of the **other** list. Then both walk the same distance: own part + tail + other's part.

```python title="common_node.py"
def common_node(a, b):
    x, y = a, b
    while x is not y:
        x = x.next if x else b                  # at the end: over to the other list
        y = y.next if y else a
    return x

from structures import ListNode

tail = ListNode(8, ListNode(9))
long, short = ListNode(1, ListNode(2, tail)), ListNode(5, tail)
print(common_node(long, short).val, common_node(ListNode(1), ListNode(2)))
```

```text
8 None
```

With a = 2, b = 1 and the common tail c = 2: the first finger walks 2 + 2 + 1, the second 1 + 2 + 2. Both also need one round for the step onto None, before they go over to the other list. So after 5 + 1 = 6 rounds, both stand at the first common node. If there is none, both are None at the same time, and the loop ends as well. (Compare nodes with `is`, not values.)

**A stack that remembers all its old versions.** Common tails are not only a puzzle. They can be built on purpose:

> `put(version, x)` and `take(version)` each return the number of a **new** version. All old versions can still be used.

Copying the whole stack for each version would be expensive. With links, it costs O(1). Putting something on creates **one** node that points to the old top. The old version does not notice anything. Taking away changes nothing at all: the new version simply points one node lower.

```algo
title Versions share their lower nodes
node n 10,2 "empty"
node a 35,2 "a"
node b 62,2 "b"
node c 62,1 "c"
step Version 1: put a on the empty stack. | link a>n | mark blue a | row top_of_version: 1:a
step Version 2: put b on version 1. | link b>a | mark blue a,b | row top_of_version: 1:a 2:b
step Version 3: take from version 2. No node is created. It points to a. | mark green a | row top_of_version: 1:a 2:b 3:a
step Version 4: put c on version 3. Now b and c both point to a, and version 2 still exists as before. | link c>a | mark orange c; blue a,b | row top_of_version: 1:a 2:b 3:a 4:c | note four versions, three nodes
```

```python title="VersionStack.py"
class VersionStack:
    def __init__(self):
        self.tops = [None]                         # version 0: empty. A node is (value, below)

    def put(self, version, x):
        self.tops.append((x, self.tops[version]))
        return len(self.tops) - 1

    def take(self, version):
        self.tops.append(self.tops[version][1])
        return len(self.tops) - 1

    def look(self, version):
        return self.tops[version][0]

s = VersionStack()
one = s.put(0, "a")
two = s.put(one, "b")
three = s.take(two)
four = s.put(three, "c")
print(s.look(two), s.look(three), s.look(four))
```

```text
b a c
```

The picture is a **tree**: every node knows only the one below it. So "the k-th element from the top" is the question "who is my k-th ancestor?", and lesson 21 answers it in O(log n) with [jumps](/programming/dsa/21-tree-problems/). Structures that keep all old versions like this are called *persistent*. Git stores its commits in the same way.

### A fixed distance

> Remove the n-th node from the end, with one walk. (On LeetCode: 19, Remove Nth Node From End of List. Medium.)

Send one finger ahead by n steps. Then move both together. When the first one arrives, the second one is n steps behind it. With a dummy, even the head can be removed:

```python title="remove_from_end.py"
from structures import ListNode

def remove_from_end(head, n):
    dummy = ListNode(0, head)
    ahead = behind = dummy
    for _ in range(n):
        ahead = ahead.next
    while ahead.next:
        ahead = ahead.next
        behind = behind.next
    behind.next = behind.next.next
    return dummy.next
```

`behind` must stop **before** the node that goes out. So `ahead` stops **on** the last node (`while ahead.next`), and not on `None`. Try it on paper with two nodes and n = 2.

### Turn only a part

> Turn the nodes number `left` to `right` around. `1 2 3 4 5` with 2 and 4 becomes `1 4 3 2 5`. (On LeetCode: 92, Reverse Linked List II. Medium.)

1. With a dummy, go to the node before the part. Call it `anchor`.
2. Turn `right - left + 1` nodes around, as you know it.
3. Tie both ends back on. The first node of the part is now its last one.

```python title="turn_part.py"
from structures import ListNode

def turn_part(head, left, right):
    dummy = ListNode(0, head)
    anchor = dummy
    for _ in range(left - 1):
        anchor = anchor.next

    before, node = None, anchor.next
    for _ in range(right - left + 1):
        after = node.next
        node.next = before
        before = node
        node = after

    anchor.next.next = node      # the old first node points to the rest
    anchor.next = before         # the anchor points to the new first node
    return dummy.next
```

```algo
title Turn the nodes 2 to 4
node a 5,0 "1"
node b 28,0 "2"
node c 51,0 "3"
node d 74,0 "4"
node e 97,0 "5"
link a>b
link b>c
link c>d
link d>e
step anchor stands before the part. | label a=anchor | mark orange a; blue b,c,d
step After the loop, the arrows inside point backwards. The 2 points to nothing. The 1 still points to the 2. | cut b>c ; c>d ; d>e | link c>b ; d>c | label d=before e=node | mark orange a; blue b,c,d
step First tie: anchor.next is still the 2. Let it point to node, the 5. | link b>e | mark orange a; green b,e | edge green b>e
step Second tie: the anchor points to before, the 4. | cut a>b | link a>d | mark orange a; green d | edge green a>d | note 1 4 3 2 5
```

The two last lines are the difficult ones. `anchor.next` still points to the **old** first node of the part. This is lucky, because we need it. So the order matters again. LeetCode 25 (Reverse Nodes in k-Group, Hard) is this function in a loop.

### Links in both directions

In a **doubly linked list**, each node also knows the one **before** it. This costs one more link per node, and gives something important: a node can take **itself** out in O(1), without anybody searching for the one before it:

```python norun
node.prev.next = node.next
node.next.prev = node.prev
```

With a dummy at each end, there is no special case at all. Python's `OrderedDict` works like this, and so does the LRU cache in lesson 42.

### Copy a list with extra links

> Besides `next`, each node has a link `other` to any node of the list, or to None. Make a complete copy. (On LeetCode: 138, Copy List with Random Pointer. Medium.)

The difficulty: when you copy the first node, the copy of the node to which `other` points may not exist yet. So do it in two walks: first make all copies without links, and write in a dictionary which copy belongs to which old node. Then set the links by looking up:

```python title="copy_list.py"
class Node:
    def __init__(self, val):
        self.val, self.next, self.other = val, None, None

def copy_list(head):
    copy = {None: None}                         # old node -> new node
    node = head
    while node:
        copy[node] = Node(node.val)
        node = node.next
    node = head
    while node:
        copy[node].next = copy[node.next]
        copy[node].other = copy[node.other]
        node = node.next
    return copy[head]

a, b = Node(1), Node(2)
a.next, a.other, b.other = b, b, b
c = copy_list(a)
print(c.val, c.next.val, c.other is c.next, c is a)
```

```text
1 2 True False
```

The keys of this dictionary are whole **nodes**, not values. This is allowed: an object of your own class is, if you do not say otherwise, equal only to itself. So two nodes with the same value are still two different keys, and that is exactly what we need here.

The entry `None: None` saves all questions about the end. With O(1) extra memory, there is a trick: hang each copy directly **behind** its original (1, 1', 2, 2'). Then the copy of `node.other` is simply `node.other.next`. At the end, separate the two lists again. The dictionary version is the one to write first, and the same idea copies a graph (lesson 26).

## Worked example

**Problem: Mirror list.** Do the values of a linked list read the same from both sides? With O(1) memory. (On LeetCode: 234, Palindrome Linked List. Easy, but only with a list as a copy.)

1. **Simple:** copy the values into a normal list, and use two fingers. O(n) memory. Say it first.
2. **The obstacle:** in a linked list, you cannot walk backwards.
3. **But you can turn it around.** If the second half is turned, both halves can be read forwards: one from the head, and one from the end.
4. **Pieces that you have:** find the middle (slow and fast), turn around (four lines), compare.

```python title="mirror_list.py"
def mirror_list(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next

    before = None
    while slow:
        after = slow.next
        slow.next = before
        before = slow
        slow = after

    left, right = head, before
    while right:
        if left.val != right.val:
            return False
        left, right = left.next, right.next
    return True
```

5. **Odd length:** for 1, 2, 1, the middle is the 2. It belongs to the turned half. The comparison goes 1-1, and then 2 is compared with itself. Harmless.
6. **`while right`,** not `while left`: the turned half is at most as long as the first one, and ends cleanly with `None`.
7. **A good engineer adds:** "The list is changed now. If somebody else uses it, I turn the second half back before I return."

Most linked list problems of the Medium level are like this: **three small tools, one after the other.** LeetCode 143 (Reorder List) needs the same three. **How you recognise which one:**

| The text says | Tool |
| --- | --- |
| "middle", "second half" | Slow and fast |
| "n-th from the end" | Two fingers with a fixed distance |
| "backwards", "mirror", "palindrome" | Turn (a part of) the list |
| The head may be removed, or a new list is built | Dummy node |
| "never ends", or each thing has exactly one follower | Slow and fast, until they meet |

## Demo lab

1. Solve `turn_list`, `merge_lists` and `remove_from_end` with the judge. It gives you normal lists as text, and hands linked ones to your function.
2. Write `turn_list` with recursion. What happens in the judge with 100,000 nodes, and why?
3. In `turn_list`, exchange the first two lines of the loop. What does the judge say? Draw it.
4. Compare the time of a walk through a million values in a Python list and in a linked list:

   ```python title="walk_time.py"
   import time
   from structures import make_list

   values = list(range(1_000_000))
   head = make_list(values)

   started = time.perf_counter()
   total = 0
   for x in values:
       total += x
   print(f"list:        {time.perf_counter() - started:.3f} s")

   started = time.perf_counter()
   total, node = 0, head
   while node:
       total += node.val
       node = node.next
   print(f"linked list: {time.perf_counter() - started:.3f} s")
   ```

   ```text title="Example run"
   list:        0.065 s
   linked list: 0.114 s
   ```

<details>
<summary>Solutions</summary>

2. ```python title="turn_recursive.py"
   def turn_list(head):
       if head is None or head.next is None:
           return head
       new_head = turn_list(head.next)
       head.next.next = head
       head.next = None
       return new_head
   ```

   It is right and short, but 100,000 levels deep: `RecursionError`. O(n) memory for the stack is hidden in it.

3. `node.next = before` comes first, and then `after = node.next` is already the changed link. For the first node, `after` is `None`: the loop ends after one round, and the result has one node.

</details>

## Exercises

**Recall**

1. What is the difference between `node = node.next` and `node.next = other`?
2. What is a dummy node good for?
3. Why does the fast pointer always meet the slow one in a circle?

**Apply**

4. **Easy: Middle.** `python3 judge.py middle_value`.
5. **Medium: Turn a part.** `python3 judge.py turn_part`.
6. Two numbers are given as linked lists, the last digit first: 342 is 2 → 4 → 3. Return their sum in the same form. (On LeetCode: 2, Add Two Numbers. Medium.)

**Troubleshoot**

7. `while node.next:` crashes with `AttributeError: 'NoneType' object has no attribute 'next'`. For which input?
8. A function that removes a value skips one of two neighbours with this value. What does it do after removing?
9. After `turn_list(head)`, somebody prints the list from `head`, and sees only one value. Explain it.

**Design**

10. You have k sorted linked lists. Describe two ways to merge them all, with costs. (On LeetCode: 23, Merge k Sorted Lists. Hard. Lesson 23 solves it.)
11. For which of these would you take a linked list: a text editor's lines, a playlist, the waiting tasks of an operating system, a table of prices?
12. You get a node in the middle of a singly linked list, and nothing else. Delete it. (There is a trick. When does it fail?)

<details>
<summary>Solutions</summary>

1. The first one moves the finger. The second one changes the list.
2. The head is no special case any more, because every real node has one before it. And it holds the start of a new list.
3. In the circle, the distance between them becomes smaller by one in each step. So it becomes 0 at some time, and never jumps over 0.
4. See [Slow and fast](#slow-and-fast).
5. See [Turn only a part](#turn-only-a-part).
6. As on paper, with a carry. The loop goes on as long as one of the three is left:

   ```python title="add_lists.py"
   from structures import ListNode, list_values, make_list

   def add_lists(a, b):
       dummy = tail = ListNode()
       carry = 0
       while a or b or carry:
           total = carry + (a.val if a else 0) + (b.val if b else 0)
           carry, digit = divmod(total, 10)      # total // 10 and total % 10
           tail.next = ListNode(digit)
           tail = tail.next
           a = a.next if a else None
           b = b.next if b else None
       return dummy.next

   print(list_values(add_lists(make_list([2, 4, 3]), make_list([9, 9]))))
   ```

   ```text
   [1, 4, 4]
   ```

   342 + 99 = 441. Without `or carry`, 5 + 5 would give 0.

7. For an empty list: `node` itself is `None`. Write `while node and node.next`, or begin with a dummy.
8. It moves on after removing. It must stay, because the new next node has not been checked yet.
9. The old head is now the **last** node. The new head is what the function returns: `head = turn_list(head)`.
10. One after the other: each value is touched up to k times, O(k · n) for n values in all. In pairs, like a tournament: log k rounds, O(n log k). Or a heap with the k first nodes, also O(n log k).
11. Editor lines: rather an array or a tree of pieces, because you jump to line numbers. Playlist: an array is enough. Waiting tasks: a doubly linked list. The Linux kernel does exactly this, because tasks are taken out in the middle all the time. Prices: an array or a dictionary.
12. Copy the value and the link of the next node into this one: `node.val = node.next.val`, then `node.next = node.next.next`. In truth, the **next** one is removed. It fails for the last node, and it surprises everybody who holds a finger on the next one. (LeetCode 237.)

</details>

## Break-fix scenario

Time limit: 15 minutes. This function should remove the n-th node from the end:

```python title="broken.py"
def remove_from_end(head, n):
    ahead = behind = head
    for _ in range(n):
        ahead = ahead.next
    while ahead:
        ahead = ahead.next
        behind = behind.next
    behind.next = behind.next.next
    return head
```

Test it with `python3 judge.py remove_from_end broken/12.py`. Draw the list with five nodes and n = 2, and follow the fingers. There are two mistakes. One of them shows itself only with some inputs. With which ones?

<details>
<summary>Solution</summary>

1. `while ahead` runs one step too far: `behind` stops **on** the node that should go out, and the one after it is removed. With `while ahead.next`, it stops before it.
2. If the head itself should go out (n = length), nobody stands before it. After the first repair, `ahead` is `None` in this case, and `ahead.next` crashes. With a dummy as the start of both fingers, and `return dummy.next`, everything is right.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does it cost to read value number n/2 of a linked list?
- O(1)
- O(log n)
+ O(n)
! You must go there step by step.

? You insert `new` behind `node`. Which line comes first?
+ `new.next = node.next`
- `node.next = new`
- The order does not matter
! Otherwise the rest of the list is lost.

? The four lines for turning a list: remember, ..., move, move. Type the missing word.
~ turn
~ turn the link
! `node.next = before`.

? When do you use a dummy node?
- Always when the list is sorted
+ When the head can change, or a new list is built
- Only for circles
! Then every real node has one before it.

? slow and fast begin at the head of a list with 7 nodes. On which node (counted from 1) does slow stop? Type the number.
= 4
! It is the middle.

? A list has a circle. What happens to `while node: node = node.next`?
- It ends after n steps
+ It never ends
- It raises an error
! There is no `None` any more.

? How much memory does Floyd's algorithm need to find a circle?
+ O(1)
- O(log n)
- O(n)
! Two fingers are enough.

? Why does `slow is fast` compare with `is`, and not the values?
- It is quicker
+ Different nodes can have equal values
- `==` is not allowed for nodes
! The question is whether it is the same node.

? What does a doubly linked list make possible?
- Reading at a position in O(1)
+ Taking out a node that you hold in O(1)
- Less memory
! The node knows both neighbours.

? Merge two sorted linked lists: what happens with the rest of the longer list?
- It is copied node by node
+ It is tied on with one link
- It is dropped
! `tail.next = a or b`.
```

## Common mistakes

- **Changing a link before the rest is remembered.**
- **Asking `node.next.next` without checking `node.next`.**
- **Returning the old head** although it has changed.
- **Forgetting to set the last link to `None`** when a list is rebuilt. This creates circles.
- **Working without paper.** Three nodes, drawn, solve most of these problems.

## In production

- **The Linux kernel** keeps processes and waiting tasks in doubly linked lists.
- **LRU caches** use a dictionary plus a doubly linked list (lesson 42).
- **Memory allocators** keep the free pieces of memory in linked lists.
- **Git and blockchains:** each commit points to its parent. `git log` is a walk along the links, and nobody can change an old one without changing all that follow.
- **Performance:** each step can be a jump to a far place in memory. This is why arrays win in practice even where a linked list has the better Big O.

## The same idea in other languages

- **[Go](/programming/go/08-pointers/):** a node has a field `Next *Node`. The package `container/list` has a doubly linked one, which is rarely used.
- **[Rust](/programming/rust/21-smart-pointers/):** famous for being hard. Each node may have only one owner, so a doubly linked list needs `Rc` and `Weak`. Turning around is done with `Option::take`. If you want to understand ownership, write one.
- **C:** the classic. `struct node { int val; struct node *next; }`, and you must free each node yourself, without touching it afterwards.

## Oral questions

1. *Turn a linked list around, and explain each line.* Strong answer: remember, turn, move, move; `before` is the new head; O(1) memory; edge cases without special code. ([Turn it around](#turn-it-around))
2. *How do you find a circle, and its start?* Strong answer: slow and fast, distance shrinks by one, second walk from the head, an argument for it. ([Is there a circle](#is-there-a-circle))
3. *What is a dummy node, and why do you like it?* Strong answer: no special case at the head, example of removing. ([The dummy node](#the-dummy-node))
4. *Array or linked list?* Strong answer: access by position and memory neighbours against changes at a known node; in practice mostly arrays. ([What it can do](#what-it-can-do-and-what-it-cannot))
5. *Is this list a palindrome, with O(1) memory?* Strong answer: middle, turn the second half, compare, restore. ([Worked example](#worked-example))

## Cheat sheet

| Task | Code |
| --- | --- |
| Walk | `while node: ... node = node.next` |
| Insert behind `node` | `new.next = node.next`, `node.next = new` |
| Remove the one behind `node` | `node.next = node.next.next` |
| Turn around | `after = node.next; node.next = before; before = node; node = after` |
| Dummy | `dummy = ListNode(0, head)`, at the end `return dummy.next` |
| Middle | `while fast and fast.next: slow = slow.next; fast = fast.next.next` |
| Circle | The same loop, `if slow is fast` |
| n-th from the end | One finger n steps ahead, both begin at the dummy |
| Tie on the rest | `tail.next = a or b` |

## Primary sources

- [Linux kernel: linked list API](https://docs.kernel.org/core-api/list.html)
- [NIST: linked list](https://xlinux.nist.gov/dads/HTML/linkedList.html)
- [Python: `OrderedDict`](https://docs.python.org/3/library/collections.html#collections.OrderedDict)

```next
You change links without losing the rest, and you find the middle, the end and a circle with two fingers.
Lena collects the sugar cubes and piles them up on the counter. The guest wants the one at the very bottom. Lena sighs, and takes them off one by one, the last one first. "Exactly," says the guest. "And with this pile, you can check whether a program has forgotten a bracket."
/programming/dsa/13-stacks/ | Stacks
```
