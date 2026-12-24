---
title: Balanced trees and B-trees
description: Rotations, a tree that straightens itself, red-black trees, and why every database uses trees that are wide instead of high.
sidebar:
  label: Balanced trees
  order: 24
---

*Tested with Python 3.14.6. Time: about 95 minutes with the lab.*

```story
The line of cards reaches from the counter to the door. "Each new dish is more expensive than the last," says Lena. "So they all go to the right."
The guest takes the card in the middle and lifts it, as one lifts a chain. The cards before it hang down on the left, those after it on the right. "I have not broken the rule," she says. "Everything cheaper is still on the left. I have only changed who hangs on whom."
```

```guess
? 1, then 2 to its right, then 3 to the right of 2. The guest lifts the 2. Does the tree still obey the rule of a search tree?
+ Yes: 1 is on the left of 2, and 3 on the right
- No, 1 was the root before
- Only if 1 is inserted again
! The rule speaks about smaller and larger, not about who is on top. This one movement, a rotation, is the whole secret of balanced trees.
```

## The basics first

### Rotation: turning without breaking the rule

A chain is a legal search tree, but a bad one. We may change its shape, as long as the inorder stays the same. The smallest such change is the **rotation**:

```algo
title Rotate to the right around 4
tree 4 2 5 1 3
step The left side of 4 is heavy. The 2 shall go up. | mark orange 2; blue 4
step 2 becomes the root. 4 becomes its right child. | tree 2 1 4 - - 3 5 | mark orange 2; blue 4
step And the 3? It was to the right of 2 and to the left of 4: larger than 2, smaller than 4. Now it hangs on the left of 4. It is the only subtree that moves to the other side. | mark green 3; orange 2; blue 4 | note inorder before and after: 1 2 3 4 5
```

```python title="rotate_tree.py"
from structures import make_tree, tree_values

def rotate_tree(root):
    if root is None or root.left is None:
        return root
    new = root.left
    root.left = new.right          # the 3 changes its parent
    new.right = root
    return new

print(tree_values(rotate_tree(make_tree([4, 2, 5, 1, 3]))))
```

```text
[2, 1, 4, None, None, 3, 5]
```

Three links change, no matter how large the tree is: **O(1)**. If the weight lies on the outside, as here, the left side becomes shorter by one, and the right one longer by one. (If it lies on the inside, one rotation does not help. That is the "bend" below.) To the left, it is the mirror image.

### A tree that straightens itself

The idea of all balanced trees:

1. Insert as in a normal search tree.
2. On the way back up, look at each node: is one side **too** heavy?
3. If so, rotate.

"Too heavy" in the oldest version: the heights left and right differ by more than 1. This is called an **AVL tree**, after its inventors Adelson-Velsky and Landis (1962). With this rule, the height is at most about 1.44 · log n. For a million values, this is less than 30, whatever the order of inserting.

:::tip[First visit?]
Understand the rotation and the B-tree. The names red-black and AVL, and what they guarantee, belong to general knowledge. The full code of an AVL tree and the treap are for the second visit. Hardly any interview asks you to write it.
:::

## Why this matters

A table with 100 million customers. `SELECT * FROM customers WHERE id = 73512009`. Without an index, the database reads everything: minutes. With an index, it reads **four pages** of 8 KB each: less than a millisecond.

Why four, and not 27, which is log₂ of 100 million? Because the index is not a binary tree. This page shows what it is instead. It explains why an index makes reading faster and writing slower, why random keys (UUIDs) are more expensive than ascending ones, and why the order of the columns in an index matters.

## Objectives

After this page you can:

- rotate a tree, and say why the rule survives
- explain how AVL trees and red-black trees keep themselves balanced
- build a balanced tree from an unbalanced one
- explain a B-tree, and calculate how many pages are read
- say which structure is behind the index, the `TreeMap`, and the kernel

## Prerequisites

- [Binary search trees](/programming/dsa/22-binary-search-trees/)
- [Big O](/programming/dsa/02-big-o/): log n

## Mental model

```mermaid
flowchart LR
  A["Binary tree, balanced: 2 ways per node, 27 levels for 100 million"] --> B["In memory: fine"]
  C["B-tree: hundreds of ways per node, 4 levels for 100 million"] --> D["On disk: each level is one slow read"]
```

**In memory**, each step costs little, so two ways per node are enough. **On disk**, each step costs a read. So make each step decide more: not "left or right", but "which of the 300 doors".

## In depth

### An AVL tree

Each node remembers its height, so that nobody has to calculate it again. Look at `fix`: this is the only new part.

```python title="BalancedSet.py"
class Node:
    def __init__(self, val):
        self.val, self.left, self.right, self.height = val, None, None, 1

def high(node):
    return node.height if node else 0

def update(node):
    node.height = max(high(node.left), high(node.right)) + 1

def rotate_right(node):
    new = node.left
    node.left, new.right = new.right, node
    update(node)
    update(new)
    return new

def rotate_left(node):
    new = node.right
    node.right, new.left = new.left, node
    update(node)
    update(new)
    return new

def fix(node):
    update(node)
    if high(node.left) > high(node.right) + 1:
        if high(node.left.left) < high(node.left.right):
            node.left = rotate_left(node.left)       # a bend: straighten it first
        return rotate_right(node)
    if high(node.right) > high(node.left) + 1:
        if high(node.right.right) < high(node.right.left):
            node.right = rotate_right(node.right)
        return rotate_left(node)
    return node

class BalancedSet:
    def __init__(self):
        self.root = None

    def insert(self, x):
        def put(node):
            if node is None:
                return Node(x)
            if x < node.val:
                node.left = put(node.left)
            elif x > node.val:
                node.right = put(node.right)
            return fix(node)
        self.root = put(self.root)

    def contains(self, x):
        node = self.root
        while node and node.val != x:
            node = node.left if x < node.val else node.right
        return node is not None

    def height(self):
        return high(self.root)

if __name__ == "__main__":
    s = BalancedSet()
    for i in range(1000):
        s.insert(i)
    print(s.height())
```

```text
10
```

A thousand values in sorted order, the worst case of lesson 22, and the height is 10 instead of 1,000.

**Why the "bend"?** Sometimes one rotation is not enough:

```algo
title The heavy side has a bend: 3, 1, 2
tree 3 1 - - 2
step The left side of 3 is too heavy. But the weight is in the MIDDLE, at 2. | mark red 3; blue 1; orange 2
step If you rotate 3 to the right at once, the 2 changes to the other side, and the tree is still crooked. | tree 1 - 3 2 | mark red 1; blue 3; orange 2
step So first rotate the 1 to the left. Now the weight lies outside, in one line. | tree 3 2 - 1 | mark orange 2; blue 1; red 3
step And then the 3 to the right. Finished. | tree 2 1 3 | mark green 2,1,3
```

**Is one repair enough?** When inserting: yes. The rotation gives the subtree exactly the height that it had before, so nobody further up notices anything. When **deleting**, it is different. The subtree became lower, and after the repair it can still be one level lower than before. Then the parent may be crooked now, and its parent as well. So go on up to the root: up to O(log n) repairs. (Deleting itself works as in lesson 22: a node with two children is replaced by its next larger one.)

**Why is an AVL tree so low?** Ask for the thinnest one. With h levels it needs a root, one side with h - 1 levels, and the other one with only h - 2: N(h) = 1 + N(h-1) + N(h-2). This gives 1, 2, 4, 7, 12, 20, 33. The number at least doubles with every two levels, so the height can only be O(log n).

### Red-black trees

An AVL tree is very exact, and so it rotates often. **Red-black trees** are a bit more relaxed. Each node has a colour, and there are these rules:

- The root is black.
- A red node has no red child.
- On **each** way from a node down to a gap, there are equally many black nodes.

What follows from this? The shortest way has only black nodes. The longest one has red ones in between, but never two in a row, so it is at most **twice as long**. So the height is at most 2 · log n. When inserting, most changes are only new colours, and at most two rotations are needed.

```algo
title Red nodes are red, black ones are gray
tree 8 4 12 2 6 10 14 1
step Check the rules. The way 8, 12, 10 has two black nodes: 8 and 12 are black, 10 is red. | mark gray 8,12,2,6; red 4,1,10,14
step The way 8, 4, 2, 1 is longer: four nodes in place of three. But 4 and 1 are red, so it has two black nodes as well. All rules hold. | mark gray 8,12,2,6; red 4,1,10,14
step Insert 15. New nodes are red, so no way gets an additional black one. But now 14 and 15 are red, one below the other. Broken! | tree 8 4 12 2 6 10 14 1 - - - - - - 15 | mark gray 8,12,2,6; red 4,1,10; orange 14,15
step The repair needs only colours: 10 and 14 become black, their parent 12 becomes red. | mark gray 8,2,6,10,14; red 4,1,12,15
step Count again: 8, 12, 14, 15 has two black ones, 8 and 14. The other ways, too. No rotation was needed. | mark gray 8,2,6,10,14; red 4,1,12,15 | note balanced
```

You need not write one. You should know where they are: `TreeMap` in Java, `std::map` in C++, and the process scheduler of the Linux kernel.

### Make it straight afterwards

> A search tree is crooked. Balance it. (On LeetCode: 1382, Balance a Binary Search Tree. Medium.)

You need no rotations for this. The inorder is sorted (lesson 22), and from a sorted list you can build a balanced tree (lesson 22, too):

```python title="balance_tree.py"
from structures import TreeNode, make_tree, tree_values

def balance_tree(root):
    values, stack, node = [], [], root
    while node or stack:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        values.append(node.val)
        node = node.right

    def build(lo, hi):
        if lo >= hi:
            return None
        middle = (lo + hi) // 2
        return TreeNode(values[middle], build(lo, middle), build(middle + 1, hi))

    return build(0, len(values))

print(tree_values(balance_tree(make_tree([1, None, 2, None, 3]))))
```

```text
[2, 1, 3]
```

O(n). Databases do the same with `REINDEX`: write everything out in order, and build a new, compact tree.

### B-trees: wide instead of high

A database reads from the disk not single values, but **pages**, for example of 8 KB. Reading one value costs as much as reading the page with it. So put as many keys as possible into one page:

```algo
title Search 25 in a B-tree
node r 50,0 "10 20"
node a 15,1 "3 7"
node b 50,1 "12 15"
node c 85,1 "25 30"
link r a "<10"
link r b
link r c ">20"
step One page holds several keys, sorted. Two keys mean three ways down. | mark blue r
step 25 is larger than 20: take the last way. | mark blue r; orange c | edge orange r-c
step Search in this page: 25 is there. Two pages were read. | mark green c | note 2 pages
```

```python title="pages_read.py"
from bisect import bisect_left

def pages_read(page, key):
    count = 0
    while page:
        keys, children = page
        count += 1
        i = bisect_left(keys, key)              # binary search inside the page
        if i < len(keys) and keys[i] == key:
            return [True, count]
        page = children[i] if children else None
    return [False, count]

# a page is [its keys, its children]. A leaf has no children: []
tree = [[10, 20], [
    [[3, 7], []],           # child 0: everything below 10
    [[12, 15], []],         # child 1: between 10 and 20
    [[25, 30], []],         # child 2: above 20
]]
print(pages_read(tree, 25), pages_read(tree, 20), pages_read(tree, 8))
```

```text
[True, 2] [True, 1] [False, 2]
```

Why is `children[i]` the right way down? i keys on this page are smaller than what you look for. So it lies behind key number i - 1 and before key number i, and there hangs exactly child i.

If a page holds 300 keys, how many rows can a tree of a certain height hold?

| Levels | Rows, about |
| --- | --- |
| 1 | 300 |
| 2 | 90,000 |
| 3 | 27 million |
| 4 | 8 billion |

The upper levels are nearly always in memory already. So a search in billions of rows needs one or two reads from the disk.

**How does it stay balanced?** It does not grow downwards, but **upwards**. All leaves are at the same depth, always. If a page is full, it splits into two halves, and the key in the middle moves up to the parent. If the parent is full, it splits as well. Only when the root splits does the tree become one level higher.

```algo
title Insert 40 (at most 3 keys per page)
grid _ _ _ 20 _ _ _ _ _ _ / 5 9 _ _ 25 30 35 _ _ _
names root leaves
step The root has one key, so two pages hang below it: 5 9 and 25 30 35. The 40 belongs into the right one. But this one is full. | mark red 1:4-1:6
step Split it. The middle key, 30, goes up into the root. 25 stays on the left. | set 0:7=30 1:5=_ 1:6=_ | mark orange 0:7; blue 1:4
step 35 and the new 40 form a new page on the right of 30. | set 1:8=35 1:9=40 | mark green 1:8,1:9; orange 0:7
step The root now has two keys and three pages below it. All leaves are still at the same depth. | mark blue 0:3,0:7; green 1:0,1:1,1:4,1:8,1:9 | note balanced
```

**And deleting?** The same backwards. If a page becomes too empty (less than half full), it first asks its neighbour:

```algo
title At least 2 and at most 4 keys per page. Only the root may have fewer. Delete 25, then 20
grid _ _ 20 _ _ _ 40 _ _ _ / 5 9 12 _ 25 30 _ 45 50 _
names parent pages
step Delete 25. Only the 30 is left on its page: too few. | set 1:4=30 1:5=_ | mark red 1:4
step The left neighbour has three keys and can spare one. But 12 must not simply move over: the 20 lies between them. So 12 goes UP, and 20 comes DOWN. | set 0:2=12 1:2=_ 1:4=20 1:5=30 | mark orange 0:2; green 1:4,1:5
step Delete 20. Again only the 30 is left. Now both neighbours have only two keys and cannot spare any. | set 1:4=30 1:5=_ | mark red 1:4; blue 1:0,1:1,1:7,1:8
step So two pages become one, together with the key between them: 5 9 12 30. The parent loses the 12. It has only one key left, but it is the root, so this is allowed. | set 0:2=_ 1:2=12 1:3=30 1:4=_ | mark green 1:0-1:3; orange 0:6
```

If the parent becomes too empty now, the same happens one level higher. Only when the root loses its last key does the tree become one level lower. So all leaves always stay at the same depth.

**B+ trees:** in databases, the rows (or the pointers to them) are only in the leaves, and the leaves are linked with each other. So `BETWEEN` finds the beginning, and then walks along the leaves like a linked list.

### A red-black tree is a B-tree in disguise

Now the rules for red and black make sense, too. Take the red-black tree from above, and draw each **red** node at the height of its black parent. Then one black node and its red children (at most two) form a single wide node with 1 to 3 keys. The result is a small B-tree:

```algo
title The tree from above, red nodes drawn beside their black parent
grid _ _ 4 8 _ _ _ _ _ / 1 2 _ 6 _ 10 12 14 _
names top below
step 8 is black, and its red child 4 stands beside it. Below: 2 with its red child 1, then 6 alone, then 12 with 10 and 14. | mark gray 0:3,1:1,1:3,1:6; red 0:2,1:0,1:5,1:7
step "Equally many black nodes on each way" means: all pages at the bottom are equally deep. | mark blue 0:2-0:3,1:0-1:1,1:3,1:5-1:7
step Insert 15. It belongs into the page 10 12 14, but this one is full: three keys. | mark red 1:5-1:7
step So the page splits, and the key in the middle, 12, goes up. In the red-black tree, this was the recolouring: 10 and 14 became black, 12 red. | grid _ 4 8 12 _ _ _ _ _ / 1 2 _ 6 _ 10 _ 14 15 | mark orange 0:3; green 1:5,1:7,1:8 | note the same step, two drawings
```

And if there is still **space** in the page? Then the keys only have to be arranged inside it: the middle one becomes black, the outer ones red. That is a **rotation**. After it, the work is finished. A split can go on further up, because the page above may be full as well.

### What follows for your indexes

- **An index makes writing slower:** each `INSERT` changes each index of the table.
- **Order of the columns:** an index on `(city, name)` is sorted by city first. It helps with `city = 'Bern'` and with `city = 'Bern' AND name = 'Ana'`, but hardly with `name = 'Ana'` alone. It is a telephone book: you do not find anyone by first name.
- **`LIKE 'An%'`** can use the index, a known beginning is a range. `LIKE '%na'` can't.

**Random or growing keys?** If keys come in random order, each one lands in some page in the middle. Pages split everywhere, and afterwards they are only about two thirds full. Growing keys (1, 2, 3, ...) always land in the **last** page, so the pages behind it stay well filled, and only a few pages must be in memory. That speaks for growing numbers as ids. What speaks against them: with many writers at the same time, all of them want the same last page, and everybody can guess the next id. This is why there are ids that begin with the time and end with chance (UUID version 7).

## Worked example

**Problem: Which index?** The query `WHERE customer = 7 AND day BETWEEN '2026-03-01' AND '2026-03-07' ORDER BY day` is slow. The table has 200 million rows, each customer has about 1,000. Which index, and what does it cost?

In plain words, for readers who do not know databases yet: a **table** is a long list of rows, here orders, in no particular order. The query asks for the orders of customer 7 from the first week of March, sorted by day. An **index** is a sorted copy of some columns, stored as a B-tree. Each entry has a pointer to its row in the table. An index on `(customer, day)` is sorted like this, first by customer, then by day:

```algo
title The index on (customer, day)
grid 6 6 7 7 7 7 8 / 02-27 03-09 02-20 03-02 03-05 03-11 03-01
names customer day
step Everything of customer 7 stands side by side, and within it, the days are sorted. | mark blue 0:2-1:5
step Go down the tree to (7, 03-01). The first entry that is not smaller is (7, 03-02). | mark green 0:3-1:3
step Walk on until the day is after 03-07. Two hits, already sorted. Only one entry too many was read, the one that says stop. | mark green 0:3-1:4; red 0:5-1:5 | note 2 entries
```

1. **Index on `(day)`:** the seven days contain perhaps 4 million rows of all customers. All of these must be looked through. Bad.
2. **Index on `(customer)`:** 1,000 rows, then filter by day, then sort. Good, but it reads up to 1,000 pages of the table, because the rows of one customer lie scattered.
3. **Index on `(customer, day)`:** go down to (7, 1st of March), then walk along the leaves up to the 7th. Only the hits are read, perhaps 5, and they are **already sorted** by day. No sorting step.
4. **Index on `(day, customer)`:** the same columns, and much worse. It begins with the day, so it is a range over all customers.
5. **Rule:** first the columns with `=`, then the one with the range or the sorting.
6. **Check:** `EXPLAIN ANALYZE` must show `Index Scan`, and no `Sort`.

You did not need to know any trick of a database for this. You only had to know that an index is a **sorted tree**.

## For the second visit

You will not have to write any of this in an interview. But it is good to know what exists.

**What may a node store?** Everything that it can calculate **from its two children and its own value**: size, sum, largest value, height. Then it stays right after rotations. The depth cannot be stored, because one rotation changes it for thousands of nodes.

**Interval tree.** An example of this: a tree of ranges, sorted by their beginning. Each node also stores the **largest end** of all ranges in its subtree. "Which range contains the point 4?"

```algo
title Sorted by the beginning. Below each node: its range, and the largest end in its subtree
tree 10 5 20 3 7
step The root is the range 10 to 15. First look at the node itself: 4 does not lie in it. | mark orange 10 | label 10=10-15,max_22 5=5-6,max_12 20=20-22,max_22 3=3-12,max_12 7=7-9,max_9
step The largest end on the left is 12, at least 4. So go to the left. | mark gray 10; orange 5 | label 10=10-15,max_22 5=5-6,max_12 20=20-22,max_22 3=3-12,max_12 7=7-9,max_9
step 5 to 6 does not contain the 4 either. The largest end on its left is 12: go to the left again. | mark gray 10,5; orange 3 | label 10=10-15,max_22 5=5-6,max_12 20=20-22,max_22 3=3-12,max_12 7=7-9,max_9
step 3 to 12 contains the 4. | mark gray 10,5; green 3 | label 10=10-15,max_22 5=5-6,max_12 20=20-22,max_22 3=3-12,max_12 7=7-9,max_9 | note found
```

Why may the other side be forgotten each time?

- **The largest end on the left is smaller than p:** nobody on the left reaches p. So go to the right.
- **It is at least p:** go to the left. Perhaps no range there contains p after all, because the one with this large end begins behind p. But then all ranges on the right begin even later, so nobody there contains p either.

The rest are only names that you should have heard once:

- **A treap by position:** take "how many nodes are on my left?" as the key. Then it is a list in which you can cut out a whole block, and put it in somewhere else, in O(log n) (three times `split`, three times `join`, see [below](#a-tree-that-is-balanced-by-luck-the-treap)). Turning a block round is a note at its top node: "exchange left and right, and pass this on".
- **Join two AVL trees** with a key between them: go down on the inner side of the higher one, until a subtree is about as high as the other tree. Hang the key above both, and repair on the way up.
- **Deleting in a red-black tree:** a red leaf may simply go. If a black one goes, its ways have one black node too few. If the sibling has a red child, rotate: that is "asking the neighbour" from above. Otherwise the sibling becomes red, and the problem moves one level up: that is "two pages become one".

- **Keep all old versions:** when changing something, copy only the nodes on the way from the root, O(log n), and share all others. Each version has its own root.
- **B+ trees that never overwrite a page** (LMDB): write new pages for the whole way, and at the end exchange only the root. Whoever is reading keeps the old tree. After a power failure, either the old or the new one is valid.
- **Splay tree:** each key that was looked for is rotated to the root. Good if a few keys are asked for all the time. But even reading changes the tree, so several threads need a lock.
- **Without any rotation:** if one child holds more than 70% of the nodes, build this subtree anew, perfectly straight. This is rare enough: O(log n) per insertion on average.

### A tree that is balanced by luck: the treap

Each key also gets a **random priority**. By the keys, it is a search tree. By the priorities, it is a heap: the smaller priority stands above. There is exactly one tree that is both. It has the same shape as if the keys had been inserted into a simple search tree in the order of their priorities, so in random order. So on average it is O(log n) deep, whatever order the keys really come in.

```algo
title Insert the key 4. It draws the priority 1
tree 6 3 8 - 4
step The numbers below the nodes are the priorities. First hang in the 4 as in every search tree: as a leaf. | mark orange 4 | label 6=2 3=4 8=5 4=1
step 1 is smaller than the 4 of its parent. So rotate it up. | tree 6 4 8 3 | mark orange 4 | label 6=2 3=4 8=5 4=1
step 1 is also smaller than the 2 of the root. Rotate again. Now each parent has a smaller priority than its children. | tree 4 3 6 - - - 8 | mark green 4 | label 6=2 3=4 8=5 4=1 | note no colours, no heights
```

It can be programmed without any rotation, with two short functions. `split` cuts a tree at a key into two trees. `join` puts two trees together, if all keys of the first are smaller. Each of them only walks down **one** way, so O(log n) on average.

`split` is the harder one. Split this tree at 7:

```algo
title Split at 7: all smaller keys to one tree, all others to a second one
node a 50,0 "4"
node b 25,1 "2"
node c 75,1 "8"
node d 60,2 "6"
node e 92,2 "9"
link a>b
link a>c
link c>d
link c>e
step The root 4 is smaller than 7. So 4 and everything on its left, the 2, belong to the first tree. On its right, there may be both kinds. Split that side. | mark blue a,b
step There, the 8 is not smaller than 7. So 8 and everything on its right, the 9, belong to the second tree. On its left, there may be both kinds: split that side. | cut a>c | mark blue a,b; orange c,e
step The 6 is smaller than 7: it belongs to the first tree. It has nothing below it. | cut c>d | mark blue a,b,d; orange c,e
step On the way back, the part with the smaller keys is hung on the right of the 4. | link a>d | mark blue a,b,d; orange c,e | note two trees: 2 4 6 and 8 9
```

The priorities need not be looked at. A node only gets children that were below it before, and those had larger priorities anyway:

```python title="treap.py"
import random

class Node:
    def __init__(self, key):
        self.key, self.priority = key, random.random()
        self.left = self.right = None

def split(node, key):
    """Two trees: all keys smaller than key, and all others."""
    if node is None:
        return None, None
    if node.key < key:                              # the node and its left side go to the left tree
        node.right, rest = split(node.right, key)
        return node, rest
    rest, node.left = split(node.left, key)
    return rest, node

def join(a, b):
    """All keys in a are smaller than all keys in b."""
    if a is None or b is None:
        return a or b
    if a.priority < b.priority:                     # a stands on top, b goes into its right side
        a.right = join(a.right, b)
        return a
    b.left = join(a, b.left)
    return b

def insert(root, key):
    left, right = split(root, key)
    return join(join(left, Node(key)), right)

def delete_range(root, low, high):
    """Take out all keys from low up to, but not including, high."""
    left, rest = split(root, low)
    _, right = split(rest, high)
    return join(left, right)

def keys(node):
    return keys(node.left) + [node.key] + keys(node.right) if node else []

root = None
for key in range(1, 11):
    root = insert(root, key)
root = delete_range(root, 4, 8)
print(keys(root))
```

```text
[1, 2, 3, 8, 9, 10]
```

That is the strength of the treap: whole ranges are cut out, or put in elsewhere, in O(log n). A red-black tree cannot do this so easily.

## Demo lab

1. Solve `rotate_tree` and `balance_tree` with the judge.
2. Copy the AVL tree, and remove the two lines with the "bend". Insert 1,000 values in this order: 0, 999, 1, 998, 2, 997, ... What is the height with and without the bend?
3. Calculate: a B-tree has pages of 8,192 bytes. A key with its pointer needs 24 bytes. How many levels do you need for 500 million rows?

<details>
<summary>Solutions for steps 2 and 3</summary>

2. With the bend: 12. Without it: 13, and at some nodes the heights now differ by 3 instead of at most 1. That does not look dramatic. But the rule of the AVL tree no longer holds, and with it the promise about the height is gone. For the three values 3, 1, 2 you can see it with your own eyes: the tree stays a crooked line, however often it is rotated.

   ```python title="zigzag.py"
   from solutions.BalancedSet import BalancedSet

   s = BalancedSet()
   for i in range(500):
       s.insert(i)
       s.insert(999 - i)
   print(s.height())
   ```

   ```text
   12
   ```

   Save it next to `judge.py`.

3. 8,192 / 24 is about 340 per page. 340² = 115,600. 340³ = 39 million. 340⁴ = 13 billion. So four levels.

</details>

## Exercises

**Recall**

1. Which nodes change their parent in a rotation to the right?
2. Why is a red-black tree at most twice as high as the best possible one?
3. Why do databases use B-trees and not binary trees?

**Apply**

4. **Medium: Balance.** `python3 judge.py balance_tree`.
5. **Hard: A balanced set.** `python3 judge.py BalancedSet`. Try it without looking at the solution, only with the pictures.
6. Draw a B-tree with at most 3 keys per page. Insert 1 to 10 in order. How many levels does it have?

**Troubleshoot**

7. After `rotate_tree`, a value is missing. The code says `new.right = root` first, and then `root.left = new.right`. What happened?
8. An index on `(status, created)` exists. The query `WHERE created > now() - interval '1 hour'` does not use it. Why?
9. Inserting into a table becomes slower from month to month, although the table has only one index. The key is a random UUID. Explain.

**Design**

10. You need "the next larger key" and "all keys from a to b" in memory, with many changes, in Python. What do you take?
11. A colleague proposes a B-tree with pages of 1 MB, "then two levels are enough". What speaks against it?
12. Hash index or B-tree index? Name one query for each in which it is better.

<details>
<summary>Solutions</summary>

1. The left child becomes the root, the old root becomes its right child, and the subtree between both changes from the child to the old root.
2. All ways have equally many black nodes, and between two black ones there is at most one red. So the longest way has at most twice as many nodes as the shortest.
3. Each step down is a read from the disk. With hundreds of ways per page, 4 steps are enough instead of 27.
4. See [Make it straight afterwards](#make-it-straight-afterwards).
5. See [An AVL tree](#an-avl-tree).
6. Three levels, if a full page is split first and its middle key moves up, as in the picture:

   - `1 2 3` is full. When the 4 comes, the 2 moves up. Later the 4 and the 6 move up in the same way. After the 9: root `2 4 6`, leaves `1`, `3`, `5`, `7 8 9`.
   - The 10 belongs into the leaf `7 8 9`. It is full, so the 8 moves up. But the root is full, too, and splits: the 4 becomes the new root.
   - Result: `4` on top, `2` and `6 8` below it, then the leaves `1`, `3`, `5`, `7`, `9 10`.

   If you split only **after** inserting and move the third of four keys up, you get two levels with the root `3 6 9`. Both are correct B-trees: all leaves are at the same depth.
7. `new.right` was overwritten before it was read. The subtree between them is lost, and `root.left` now points to `root` itself: a circle. As with linked lists: first save, then change.
8. The index is sorted by status first. The times are sorted only **within** each status. Without a condition on status, it is hardly of use. (Newer versions of PostgreSQL can jump from status to status, if there are only few different ones.)
9. Each new key hits a random leaf. As long as the index fits into memory, this is fine. Once it becomes larger, nearly each insertion needs a read from the disk first. Use ascending keys.
10. `sortedcontainers.SortedDict`, or a sorted list with `bisect` for up to about 100,000 keys.
11. To find or change one key, 1 MB must be read and written. For reading ranges it would be good, for single rows it is bad. 4 to 16 KB have proved to be a good middle.
12. Hash: `WHERE token = '...'`, exactly one key. B-tree: everything with order: `<`, `BETWEEN`, `ORDER BY`, the beginning of a text. Because a B-tree is hardly slower for `=`, it is the default.

</details>

## Break-fix scenario

Time limit: 10 minutes. A function for rotating to the right works for `[2, 1]`. For `[4, 2, 5, 1, 3]`, the 3 disappears.

```python title="broken.py"
from structures import TreeNode

def rotate_tree(root):
    if root is None or root.left is None:
        return root
    new = root.left
    root.left = None
    new.right = root
    return new
```

Test it with `python3 judge.py rotate_tree broken/24.py`. Which rule could you have checked after each rotation to notice this at once?

<details>
<summary>Solution</summary>

The right subtree of `new` is overwritten, without being hung on anywhere. `root.left = new.right` must stand there instead of `None`.

**The rule to check:** the inorder before and after must be the same. This is one line in a test, and it finds every mistake that one can make in a rotation.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a rotation leave unchanged?
- The root
+ The inorder
- The height

? What does a rotation cost?
+ O(1)
- O(log n)
- O(n)

? The heights left and right are 4 and 2. Is this allowed in an AVL tree?
- Yes
+ No, they may differ by at most 1

? What is the height of a balanced binary tree with 1,000,000 values, about? Type the number.
= 20

? Why are the nodes of a B-tree so large?
+ Reading a whole page from the disk costs as much as reading one value
- To save memory
- So that inserting is simpler

? A page of a B-tree has 5 keys. How many children does it have, if it is not a leaf? Type the number.
= 6

? In which direction does a B-tree grow in height?
- Downwards, at the leaves
+ Upwards, when the root splits

? The index is on `(city, name)`. Which condition can hardly use it?
- `city = 'Bern'`
- `city = 'Bern' AND name = 'Ana'`
+ `name = 'Ana'`

? How do you make a crooked search tree straight in O(n)?
+ Inorder into a list, then build from the middle
- Rotate the root n times
- Insert all values again in sorted order

? Which language structure is a red-black tree?
- `dict` in Python
+ `TreeMap` in Java
- `map` in Go
```

## Common mistakes

- **Losing the middle subtree** when rotating.
- **Forgetting to update the heights**, first of the lower node, then of the upper one.
- **Not returning the new root.** After a rotation, somebody else is on top.
- **Saying "log n" for a database index and thinking of two ways.** It is log to the base of some hundred.
- **An index for each column.** Each one makes writing slower.

## In production

- **PostgreSQL, MySQL, SQLite, Oracle:** the usual index is a B-tree. MySQL (InnoDB) and SQLite also keep the table itself in such a tree. PostgreSQL and normally Oracle keep the rows beside it, in no order. **File systems** (XFS, Btrfs, ext4 in part) use B-trees as well.
- **LSM trees** (RocksDB, Cassandra) are the alternative for very many writes. You meet them in lesson 43.
- **Unused indexes:** `pg_stat_user_indexes` shows how often each one was used. Delete what is never used, but not the ones that guarantee unique values: they work even if nobody reads them. And look at the replicas first, they count separately.
- **Skip lists** reach the same goal as balanced trees, with random heights instead of rotations. Redis uses them.

## The same idea in other languages

- **[Rust](/programming/rust/16-collections/):** `BTreeMap` is a B-tree **in memory**. With up to 11 keys per node, it is quicker than a binary tree, because neighbours lie side by side in the processor's fast memory.
- **Java:** `TreeMap`, red-black. **C++:** `std::map`, red-black in all common implementations.
- **[Go](/programming/go/06-maps/) and Python** have none in the library. For databases in Go, see `bbolt`: a B+ tree in one file, used by etcd.

## Oral questions

1. *What is a rotation, and why may you do it?* Strong answer: three links, inorder stays; sketch. ([Rotation](#rotation-turning-without-breaking-the-rule))
2. *Compare AVL and red-black trees.* Strong answer: strict versus relaxed, height 1.44 and 2 times log n, reading versus writing. ([Red-black trees](#red-black-trees))
3. *Why does a database use a B-tree?* Strong answer: pages, number of reads, 300 to the power of levels; range queries along the leaves. ([B-trees](#b-trees-wide-instead-of-high))
4. *How does a B-tree stay balanced?* Strong answer: splitting, the middle key goes up, grows at the root. ([B-trees](#b-trees-wide-instead-of-high))
5. *In which order do you put the columns of an index?* Strong answer: equality first, then range or sorting; telephone book. ([What follows for your indexes](#what-follows-for-your-indexes))

## Cheat sheet

| Term | Meaning |
| --- | --- |
| Rotation right | `new = root.left; root.left = new.right; new.right = root` |
| AVL | Heights differ by at most 1, height up to 1.44 log n |
| Red-black | No red under red, equal black number, height up to 2 log n |
| Bend | Rotate the child first, then the node |
| B-tree | Many keys per page, all leaves equally deep, splits upwards |
| B+ tree | Data only in the leaves, leaves linked |
| Levels | log to the base (keys per page) of n |
| Index `(a, b)` | Helps with a, and with a and b, not with b alone |
| Balance afterwards | Inorder, then build from the middle, O(n) |

## Primary sources

- [PostgreSQL: B-tree indexes](https://www.postgresql.org/docs/current/btree.html)
- [Linux kernel: red-black trees](https://docs.kernel.org/core-api/rbtree.html)
- [Use The Index, Luke](https://use-the-index-luke.com/): a free book about indexes
- [RFC 9562: UUIDs, version 7](https://www.rfc-editor.org/rfc/rfc9562)

```next
You know how trees keep themselves in shape, and you look at an index with other eyes.
Lena types "te" into the till. At once it proposes: tea, team breakfast, tender beans. After "tea" only two are left. "It has 5,000 articles," she says. "Does it look through all of them after each letter?" The guest writes one letter on the napkin, then a second one below it. "What do tea and team have in common?"
/programming/dsa/25-tries/ | Tries
```
