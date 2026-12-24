---
title: Binary search trees
description: A tree in which smaller values are on the left and larger ones on the right. Search, insert, delete, check, and why the order of inserting decides everything.
sidebar:
  label: Binary search trees
  order: 22
---

*Tested with Python 3.14.6. Time: about 85 minutes with the lab.*

```story
63 dishes lie on the floor of the café, in the shape of a tree. Lena stands at the top card: 9.00. "7.40 is less. So left." 6.50: "More. Right." After six cards she holds a slice of leek tart in her hand.
"It is a binary search," she says. "Only that somebody has already laid out all the middles."
"And if a new dish is added?" asks the guest. Lena goes down the same way, and at the end she puts the card in the free place. No other card has to move. In the sorted list, half of them would have had to.
```

```guess
? A sorted list is searched in O(log n) as well. What can a search tree do better?
- Search faster
+ Insert and delete without moving all the others
- Use less memory
! In a list, inserting moves everything behind it: O(n). In the tree, one link is changed, after O(log n) steps down.
```

## The basics first

### The rule

A **binary search tree** (BST) is a binary tree with one rule. For **each** node:

- **all** values in its left subtree are smaller
- **all** values in its right subtree are larger

(Duplicates are usually not allowed. If they are, they always go to the same side.)

```algo
title Search for 6
tree 8 3 10 1 6 - 14
step 6 is smaller than 8. So it can only be on the left. The right half is out. | mark orange 8; gray 10,14
step 6 is larger than 3. So right. | mark orange 3; gray 8,10,14,1
step Found, after three looks. | mark green 6; gray 8,3,10,14,1 | note found
```

```python title="search.py"
from structures import make_tree

def search(node, value):
    while node and node.val != value:
        node = node.left if value < node.val else node.right
    return node

tree = make_tree([8, 3, 10, 1, 6, None, 14])
print(search(tree, 6).val, search(tree, 7))
```

```text
6 None
```

No recursion is needed, because you only ever go one way. The cost is the **height** of the tree: O(h).

### Insert

> Insert a value that is not in it yet. (On LeetCode: 701, Insert into a Binary Search Tree. Medium.)

Search it. You arrive at a gap, and exactly there it belongs:

```python title="insert_value.py"
from structures import TreeNode, make_tree, tree_values

def insert_value(root, value):
    new = TreeNode(value)
    if root is None:
        return new
    node = root
    while True:
        side = "left" if value < node.val else "right"
        child = getattr(node, side)
        if child is None:
            setattr(node, side, new)
            return root
        node = child

print(tree_values(insert_value(make_tree([8, 3, 10, 1]), 6)))
```

```text
[8, 3, 10, 1, 6]
```

`getattr(node, "left")` is the same as `node.left`, but with the name in a variable. `setattr` sets it. This saves us from writing everything twice.

**Where does a new value land?** Always directly below one of its two neighbours in size: the next smaller or the next larger one that is already there, namely the one that lies deeper. So its depth is 1 + the larger depth of the two. (The root has the depth 1 here.) An example: into the tree 8, 3, 10, 1, 6 comes a 7. Its neighbours in size are 6 (depth 3) and 8 (depth 1). So it lands below the 6, at depth 4. Why? Whoever looks for 7 must pass both, because only they can say on which side of them it lies. So one of the two lies below the other, and the lower one has a free place on this side. (If there is only one neighbour, because the new value is the smallest or the largest, then this one counts.) This is enough to calculate all depths without building the tree, if you can find the neighbours quickly.

**Equal values** are a trap. "Equal ones always to the right" makes a chain out of a thousand equal keys, and a rotation (lesson 24) can bring an equal one to the left. Better: one node per **different** key, with a counter or a list of entries. Then the height depends only on the different keys, and deleting lowers the counter first.

### The gift: inorder is sorted

Left, node, right means here: everything smaller, me, everything larger. So **an inorder walk returns the values in sorted order**. This single fact solves half of all problems with search trees.

### The catch: the height

Insert 1, 2, 3, 4, 5 one after the other. Each one is larger than all before it, so it goes to the right. The "tree" is a chain, and searching is O(n):

```python title="shapes.py"
from random import Random
from structures import TreeNode

def height_after(values):
    root, height = None, 0
    for v in values:
        depth, node, parent = 1, root, None
        while node:
            parent, node = node, (node.left if v < node.val else node.right)
            depth += 1
        if parent is None:
            root = TreeNode(v)
        elif v < parent.val:
            parent.left = TreeNode(v)
        else:
            parent.right = TreeNode(v)
        height = max(height, depth)
    return height

n = 1000
print("sorted:", height_after(range(n)))
print("random:", height_after(Random(1).sample(range(n), n)))   # all n numbers, shuffled
print("best possible:", n.bit_length())
```

```text
sorted: 1000
random: 20
best possible: 10
```

**The order of inserting decides everything.** Random order is good enough. Sorted order, the most frequent one in real life (dates, numbers of orders), is the worst. In lesson 24 you will see trees that straighten themselves.

(`Random(1)` gives the same "random" numbers in each run, so you see the same result. `sample(range(n), n)` draws all n numbers in a mixed order. `n.bit_length()` says how often n can be halved until 0 is left. That is the number of full levels you need for n nodes.)
:::tip[First visit?]
Learn the rule, searching, and "inorder is sorted". Then do the check, with its famous trap. Deleting has three cases. Read it slowly once, and come back to it.
:::

## Why this matters

"Give me all orders between the 1st and the 7th of March", "the next order number after 1,000", "the cheapest dish above 5 euros": a dictionary cannot answer any of them. It knows only "is exactly this key there?" A search tree answers them all in O(log n).

So each database stores its indexes in trees, and not in hash tables, unless you ask for it. If you know the search tree, you know why `WHERE date > ...` can use an index, and why `WHERE name LIKE '%son'` cannot: with an unknown beginning, you don't know whether to go left or right.

## Objectives

After this page you can:

- search, insert and delete in a search tree
- check whether a tree is a search tree, without falling into the trap
- find the k-th smallest, the next larger one, and a range
- build a balanced tree from a sorted list
- say when you take a dictionary, a sorted list, or a tree

## Prerequisites

- [Solving tree problems](/programming/dsa/21-tree-problems/): what goes up, what goes down
- [Binary search](/programming/dsa/16-binary-search/)

## Mental model

```mermaid
flowchart TB
  N["8: everything between -inf and +inf"] -->|smaller| L["3: between -inf and 8"]
  N -->|larger| R["10: between 8 and +inf"]
  L -->|larger| LR["6: between 3 and 8"]
```

Each node lives between a lower and an upper limit. Going left, the node becomes the new upper limit. Going right, it becomes the new lower one. In this picture lies the solution of the next problem.

## In depth

### Is it a search tree?

> (On LeetCode: 98, Validate Binary Search Tree. Medium.)

The obvious solution is **wrong**: compare each node with its two children only.

```algo
title Each child is fine, and yet it is no search tree
tree 5 3 8 - - 4 9
step 3 is smaller than 5, 8 is larger. Good. | mark green 5,3,8
step 4 is smaller than 8, 9 is larger. Also good, it seems. | mark green 8,4,9
step But 4 lies in the right subtree of 5, and there everything must be larger than 5! A search for 4 would go left and never find it. | mark red 4,5
```

The rule says **all** values below, not only the children. So hand the limits down:

```python title="is_search_tree.py"
from structures import make_tree

def is_search_tree(root):
    def check(node, low, high):
        if node is None:
            return True
        if not low < node.val < high:
            return False
        return check(node.left, low, node.val) and check(node.right, node.val, high)

    return check(root, float("-inf"), float("inf"))

print(is_search_tree(make_tree([8, 3, 10, 1, 6])), is_search_tree(make_tree([5, 3, 8, None, None, 4, 9])))
```

```text
True False
```

The second way: walk inorder, and check that each value is larger than the one before it. Both are O(n).

### The k-th smallest

> (On LeetCode: 230, Kth Smallest Element in a BST. Medium.)

Inorder is sorted, so the k-th in this order is the answer. With the loop from lesson 20, you can **stop** there, and need not walk through everything:

```python title="kth_in_tree.py"
from structures import make_tree

def kth_in_tree(root, k):
    stack, node = [], root
    while True:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        k -= 1
        if k == 0:
            return node.val
        node = node.right

print(kth_in_tree(make_tree([8, 3, 10, 1, 6]), 3))
```

```text
6
```

O(h + k). If this question comes often, store in each node how many nodes its subtree has, itself included. Then you know at each fork where to go: O(h).

```python norun
def kth(node, k):
    while True:
        left = node.left.size if node.left else 0
        if k <= left:                 # it is among the smaller ones
            node = node.left
        elif k == left + 1:           # the left ones, then me: it is me
            return node.val
        else:
            k -= left + 1             # skip the left ones and me
            node = node.right
```

Example: the left side has 3 nodes, and you want the 6th. 3 + 1 = 4 are smaller or me. So look for the 2nd one on the right. The question the other way round, "in which place is the value x?", works the same: go down to x, and each time you turn **right**, add `left + 1`. At x itself, add `left + 1` once more: its smaller ones, and x.

### Delete

> Delete a value and keep the rule. (On LeetCode: 450, Delete Node in a BST. Medium.)

There are three cases:

1. **No child:** take it off.
2. **One child:** the child moves up to its place.
3. **Two children:** now it is difficult. Who may take its place? Someone who is larger than all on the left, and smaller than all on the right. This is the **next larger value**: go right once, and then left as far as possible. Copy its value here, and delete it below. There it has no left child, so it is case 1 or 2.

```algo
title Delete 8
tree 8 3 12 1 6 10 14 - - - - 9
step 8 has two children. Who is the next larger one? Once to the right: 12. | mark red 8; blue 12
step Then left as far as possible: 10, then 9. 9 is the next larger one after 8. | mark red 8; blue 12,10; green 9
step Copy the 9 to the place of the 8, and delete the old 9. It had no left child, so that is easy. | tree 9 3 12 1 6 10 14 | mark green 9 | note the rule holds again
```

```python title="delete_value.py"
from structures import make_tree, tree_values

def delete_value(root, value):
    if root is None:
        return None
    if value < root.val:
        root.left = delete_value(root.left, value)
    elif value > root.val:
        root.right = delete_value(root.right, value)
    elif root.left is None:
        return root.right
    elif root.right is None:
        return root.left
    else:
        follower = root.right
        while follower.left:
            follower = follower.left
        root.val = follower.val
        root.right = delete_value(root.right, follower.val)
    return root

print(tree_values(delete_value(make_tree([8, 3, 12, 1, 6, 10, 14, None, None, None, None, 9]), 8)))
```

```text
[9, 3, 12, 1, 6, 10, 14]
```

The form `root.left = delete_value(root.left, value)` means: "do it down there, and hang on what comes back". So nobody has to remember the parent.

### The next larger one, and ranges

> What is the smallest value that is larger than x? (On LeetCode in similar form: 285 and 235.)

Go down as in a search. Each time you go **left**, the current node is larger than x, so it is a candidate, and a better one than the last:

```python title="next_larger.py"
from structures import make_tree

def next_larger(node, x):
    best = None
    while node:
        if node.val > x:
            best = node.val
            node = node.left
        else:
            node = node.right
    return best

def in_range(node, low, high):
    if node is None:
        return []
    result = []
    if node.val > low:
        result += in_range(node.left, low, high)
    if low <= node.val <= high:
        result.append(node.val)
    if node.val < high:
        result += in_range(node.right, low, high)
    return result

tree = make_tree([8, 3, 10, 1, 6, None, 14])
print(next_larger(tree, 6), next_larger(tree, 14))
print(in_range(tree, 5, 10))
```

```text
8 None
[6, 8, 10]
```

`in_range` only enters branches in which something can be found: with k hits, it visits O(h + k) nodes. (Joining the lists at each level copies the hits again and again. For large results, let all calls append to **one** common list.) This is what a database does with `BETWEEN`.

In a search tree, even the lowest common ancestor (235) is easy: go down as long as both values lie on the **same** side. Where they part, it is.

### A tree from a sorted list

> Build a balanced search tree. (On LeetCode: 108, Convert Sorted Array to Binary Search Tree. Easy.)

The middle one becomes the root. The left half becomes the left tree, the right half the right one:

```python title="balanced_from_sorted.py"
from structures import TreeNode, tree_values

def balanced_from_sorted(nums):
    def build(lo, hi):
        if lo >= hi:
            return None
        middle = (lo + hi) // 2
        return TreeNode(nums[middle], build(lo, middle), build(middle + 1, hi))

    return build(0, len(nums))

print(tree_values(balanced_from_sorted([1, 2, 3, 4, 5])))
```

```text
[3, 2, 5, 1, None, 4]
```

You see that binary search and the search tree are the same thing. The tree is the binary search, written down in advance.

### Which structure when?

| Task | Dictionary | Sorted list | Balanced tree |
| --- | --- | --- | --- |
| Is x in it? | **O(1)** | O(log n) | O(log n) |
| Insert, delete | **O(1)** | O(n) | O(log n) |
| Smallest, largest | O(n) | **O(1)** | O(log n) |
| Next larger, range | O(n) | O(log n) + hits | O(log n) + hits |
| Everything in order | O(n log n) | O(n) | O(n) |

Python has no tree in its library. In practice, one uses `bisect` with a list (inserting moves memory, which is very quick up to about 100,000 values), or the package `sortedcontainers`. On LeetCode, `sortedcontainers` is available.

### More questions that the order answers

- **How many keys lie between low and high?** If each node knows the size of its subtree: (number up to high) - (number below low). Two walks from the root down, O(height). The thought of prefix sums again.
- **Two keys with a given sum** (LeetCode 653): one inorder walk from the front and one from the back, as two fingers in a sorted list. Both with a pile, so O(height) memory.
- **Throw out everything outside of low to high** (669): if the node is too small, its whole left side is too small as well: go on with the right one. Too large: with the left one.
- **Build it from preorder alone** (1008): hand on an upper limit. The next value belongs here only if it is below the limit. O(n), without sorting.

- **A search tree becomes a sorted list with links in both directions,** without new nodes (426): go through it inorder, and remember the node before. Tie the two together: `before.right = node`, `node.left = before`. At the end, connect the last one with the first.
- **The largest search tree inside any tree** (333): each node reports four things: is it a search tree, how large, its smallest and its largest value.

## Worked example

**Problem: Two values were exchanged.** In a search tree, exactly two values were exchanged by mistake. Repair it, without changing the shape. (On LeetCode: 99, Recover Binary Search Tree. Medium.)

1. **Which property helps?** Inorder must be sorted. Here it is `1 2 3 4 5 6`, with two values exchanged: `1 5 3 4 2 6`.
2. **Where do you notice it?** At places where the value goes down: 5 → 3 and 4 → 2. The first wrong one is the **larger** one at the first place, 5. The second one is the **smaller** one at the last place, 2.

   ```algo
   title Inorder with two exchanged values
   array 1 5 3 4 2 6
   step The 5 is too large and stands too EARLY. So there is a drop right after it: the 5 is the larger one of this pair. | mark red 1; orange 2
   step The 2 is too small and stands too LATE. So there is a drop right before it: the 2 is the smaller one of this pair. | mark orange 3; red 4
   step Exchange them, and everything rises again. | set 1=2 4=5 | mark green 1,4 | note 1 2 3 4 5 6
   ```

3. **What if both were neighbours?** `1 3 2 4`: only one place goes down, 3 → 2. The same rule gives 3 and 2. Good, so no special case.
4. **Write it:** walk inorder, remember the node before.

```python title="recover.py"
from structures import make_tree, tree_values

def recover(root):
    first = second = before = None
    stack, node = [], root
    while node or stack:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        if before and before.val > node.val:
            first = first or before
            second = node
        before = node
        node = node.right
    first.val, second.val = second.val, first.val
    return root

print(tree_values(recover(make_tree([4, 5, 2, 1, 3, None, 6]))))
```

```text
[4, 2, 5, 1, 3, None, 6]
```

`first = first or before` sets `first` only the first time. `second` is set each time, so the last one remains.

5. **Cost:** O(n) time, O(height) space.

The tree was forgotten after step 1. It was a problem about a **sorted list with two wrong values**. With search trees, always ask: "What does the inorder say?"

## For the second visit

### From a sorted chain to a tree

> A sorted **linked list** is to become a balanced search tree. (On LeetCode: 109, Convert Sorted List to Binary Search Tree. Medium.)

With an array, you take the middle one as the root. In a linked list, finding the middle costs a walk each time, together O(n log n). But remember the gift: **inorder is sorted**. So the nodes of the list are needed in exactly the order in which inorder visits the tree. Build the tree in this order: first the left half, then the root, then the right half. Whoever builds a root takes simply the next node of the list. Only the **number** of nodes must be known beforehand:

```python title="chain_to_tree.py"
from structures import TreeNode, make_list, tree_values

def chain_to_tree(head):
    n, node = 0, head
    while node:
        n, node = n + 1, node.next
    node = head

    def build(n):
        """A tree from the next n nodes of the list"""
        nonlocal node
        if n == 0:
            return None
        left = build(n // 2)                       # uses up the first half
        root = TreeNode(node.val)                  # now it is the turn of the root
        node = node.next
        root.left, root.right = left, build(n - n // 2 - 1)
        return root

    return build(n)

print(tree_values(chain_to_tree(make_list([1, 3, 6, 8, 10]))))
```

```text
[6, 3, 10, 1, None, 8]
```

O(n), and the recursion is only O(log n) deep, because the tree is balanced.

## Demo lab

## Demo lab

1. Solve `is_search_tree`, `insert_value` and `delete_value` with the judge. For the last two, it accepts every correct search tree.
2. Run `shapes.py`. Add a third order: the values that `balanced_from_sorted` would take first (middle, then the middles of the halves...). What is the height?
3. Write a function that checks after each of 1,000 random insertions and deletions whether the inorder is sorted. So you test your own delete function.

<details>
<summary>What you should see</summary>

Step 2: 10, the best possible height. Whoever may choose the order can always get a balanced tree. In real life, you may not choose.

Step 3 is the best way to test a data structure: do random things, and check after each step a **rule that must always hold**. The judge works in the same way.

</details>

## Exercises

**Recall**

1. What is the rule of a search tree, word by word? Which word is overlooked most often?
2. What is special about the inorder?
3. Who takes the place of a deleted node with two children?

**Apply**

4. **Medium: The k-th smallest.** `python3 judge.py kth_in_tree`.
5. **Easy: From a sorted list.** `python3 judge.py balanced_from_sorted`.
6. What is the smallest difference between any two values in a search tree? `[4, 2, 6, 1, 3]` gives 1. (On LeetCode: 530. Easy.)

**Troubleshoot**

7. A search tree finds none of its customers. They were inserted with names in capital letters, and are searched in small letters. Explain.
8. A program changes `node.val` of a node in the tree directly. Why is this dangerous? How is it done right?
9. A check with `low <= node.val <= high` accepts the tree `[2, 2]`. Is that wrong?

**Design**

10. A ranking list with 5 million players. Questions: "On which place is this player?" and "Who is on the places 100 to 110?" Points change all the time. Which structure?
11. A calendar: "Is this time free?", and new bookings. Compare a sorted list and a search tree.
12. Your program keeps the last 1,000 measured values and needs the median at each moment. Two ideas?

<details>
<summary>Solutions</summary>

1. For **each** node: **all** values in the left subtree are smaller, all in the right one larger. "All", not only the children.
2. It is sorted.
3. The next larger one: once right, then left as far as possible. (The next smaller one works as well.)
4. See [The k-th smallest](#the-k-th-smallest).
5. See [A tree from a sorted list](#a-tree-from-a-sorted-list).
6. In sorted order, the closest ones are neighbours (lesson 19). So walk inorder and remember the value before:

   ```python title="smallest_gap.py"
   from structures import make_tree

   def smallest_gap(root):
       best, before = float("inf"), float("-inf")
       def walk(node):
           nonlocal best, before
           if node:
               walk(node.left)
               best = min(best, node.val - before)
               before = node.val
               walk(node.right)
       walk(root)
       return best

   print(smallest_gap(make_tree([4, 2, 6, 1, 3])))
   ```

   ```text
   1
   ```

7. Small letters come after all capital ones in the order of characters. The search goes right at every node. Use the same form when inserting and searching.
8. The new value may be on the wrong side of its parent. Then it is never found again. Delete the old one, and insert the new one.
9. It depends on what the problem says about duplicates. In LeetCode 98, all must be really smaller or larger, so `<`.
10. A balanced tree in which each node also knows how many nodes are below it. Then both questions take O(log n). Redis has this ready to use: a sorted set (`ZADD`, `ZRANK`, `ZRANGE`). Inside, it is a skip list, a relative of the tree.
11. Both look for the neighbours of the new booking in O(log n). The list moves entries when inserting, which is no problem for some thousand bookings, and it is simpler. The tree is better for very many changes.
12. A sorted list with `bisect` (1,000 values: moving is nearly free), plus a queue which tells which value is the oldest. Or two heaps, lesson 23.

</details>

## Break-fix scenario

Time limit: 10 minutes. A search tree is checked before it is saved. The check accepted the tree `[5, 3, 8, None, None, 4, 9]`, and afterwards a customer with the number 4 could not be found.

```python title="broken.py"
def is_search_tree(root):
    if root is None:
        return True
    if root.left and root.left.val >= root.val:
        return False
    if root.right and root.right.val <= root.val:
        return False
    return is_search_tree(root.left) and is_search_tree(root.right)
```

Test it with `python3 judge.py is_search_tree broken/22.py`. Where would a search for 4 go? Where does 4 lie?

<details>
<summary>Solution</summary>

The search goes left at 5. The 4 lies on the right. The check compares only parents with their children, so it does not see that a grandchild breaks the rule.

Hand the limits down (`low`, `high`), or walk inorder and compare with the value before. In general: **a check must test the same sentence that the search relies on.**

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which walk returns the values of a search tree in sorted order?
- Preorder
+ Inorder
- Postorder

? You insert 5, 2, 8, 6 into an empty search tree. Who is the parent of 6? Type the number.
= 8
! 6 is larger than 5, then smaller than 8.

? You insert 1, 2, 3, 4 in this order. What is the height, counted in nodes? Type the number.
= 4
! A chain.

? What does searching in a search tree cost?
+ O(height)
- Always O(log n)
- O(1)
! Only a balanced tree has the height log n.

? Node 8 has two children. Its right subtree contains 12, 10, 14, 9. Who takes its place when it is deleted? Type the number.
= 9
! The next larger one.

? What is wrong with comparing only parent and child when checking?
+ A deeper node can still be on the wrong side
- It is too slow
- Nothing

? Which question can a dictionary not answer quickly?
- Is the key 7 there?
- What is the value for the key 7?
+ Which is the next key larger than 7?

? The search for "the next larger one than x" stands at a node that is larger than x. What now?
+ Remember it, then go left
- Return it at once
- Go right

? How do you get a balanced tree from a sorted list?
- Insert the values from left to right
+ Take the middle as the root, and do the same with both halves
- Sort it the other way round

? `[4, 2, 6]` is a search tree. What is the k-th smallest for k = 2? Type the number.
= 4
```

## Common mistakes

- **Checking only the children.**
- **Forgetting that the height decides**, and saying "O(log n)" without "if it is balanced".
- **Not hanging on the result:** `delete_value(root.left, value)` without `root.left = `.
- **Changing a value in place.**
- **Going through the whole tree** although one side can be excluded.

## In production

- **Indexes in databases** are search trees with very many children per node (lesson 24).
- **`TreeMap` in Java, `std::map` in C++** are balanced search trees. They are used when order is needed.
- **The Linux kernel** keeps the processes that wait for a processor in a balanced search tree, sorted by when their turn should be over. So it finds the next one quickly, even among thousands.
- **Sorted input is the normal case.** Never use a simple search tree without balancing in real programs.

## The same idea in other languages

- **[Go](/programming/go/06-maps/):** there is no tree in the library. Use a sorted slice with `slices.BinarySearch`, or a package.
- **[Rust](/programming/rust/16-collections/):** `BTreeMap` and `BTreeSet`, with `range(5..10)`.
- **Java:** `TreeMap` with `floorKey`, `ceilingKey`, `subMap`.
- **C++:** `std::map` and `std::set`, with `lower_bound`.

## Oral questions

1. *What is a binary search tree, and what does it cost?* Strong answer: rule for whole subtrees; O(height); log n only if balanced. ([The rule](#the-rule))
2. *Check whether a tree is one.* Strong answer: limits handed down or inorder; example where the children are fine and the tree is not. ([Is it a search tree](#is-it-a-search-tree))
3. *Delete a node with two children.* Strong answer: next larger value, copy, delete below; why the rule still holds. ([Delete](#delete))
4. *When a tree instead of a dictionary?* Strong answer: order, ranges, next larger, smallest; worst case guaranteed. ([Which structure when](#which-structure-when))
5. *What happens with sorted input?* Strong answer: chain, O(n); balanced trees, random order, build from the middle. ([The catch](#the-catch-the-height))

## Cheat sheet

| Task | Code |
| --- | --- |
| Search | `while n and n.val != x: n = n.left if x < n.val else n.right` |
| Insert | Search, put it in the gap |
| Delete | 0 or 1 child: hang on the child. 2: copy the next larger one, delete that |
| Check | `low < val < high`, hand down limits, or inorder grows |
| k-th smallest | Inorder loop, stop at k |
| Next larger than x | `val > x`: remember, go left. Otherwise right |
| Range | Enter left only if `val > low`, right only if `val < high` |
| Common ancestor | Go down while both are on the same side |
| From a sorted list | Middle as root, halves recursively |
| Cost | O(height): log n balanced, n as a chain |

## Primary sources

- [Python package `sortedcontainers`](https://grantjenks.com/docs/sortedcontainers/)
- [Redis: sorted sets](https://redis.io/docs/latest/develop/data-types/sorted-sets/)
- [PostgreSQL: index types](https://www.postgresql.org/docs/current/indexes-types.html)

```next
You search, insert, delete and check, and you ask first: what does the inorder say?
On Sunday, forty orders come in at once. "Which one is the most urgent?" asks Mira. Lena sorts all of them. Then two more come. She sorts again. "You always want only the **one** on top," says the guest. "Why do you sort the other thirty-nine?"
/programming/dsa/23-heaps/ | Heaps and priority queues
```
