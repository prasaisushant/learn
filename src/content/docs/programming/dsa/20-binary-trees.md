---
title: Binary trees
description: The parts of a tree, how to build one, four ways to walk through it, with and without recursion, and the first problems.
sidebar:
  label: Binary trees
  order: 20
---

*Tested with Python 3.14.6. Time: about 95 minutes with the lab.*

```story
On the wall hangs the family of the owners. At the top stands Rosa, below her two daughters, below them their children.
"How many generations are there?" asks the guest from table 7. Lena wants to follow each line down with her finger. She begins, comes to a fork, goes left, comes to a fork...
"You don't have to," says the guest. "Ask Rosa's two daughters. Each of them tells you how many generations there are from **her** on. Then you know it, too." Lena thinks about this for a while. Then she has to sit down.
```

```guess
? The left daughter says: "From me on, there are 3 generations." The right one says: "From me on, 2." How many are there from Rosa on?
- 5
+ 4
- 3
! The larger one plus Rosa herself: max(3, 2) + 1. And how do the daughters know their number? They asked their own children. This one line is half of this lesson.
```

## The basics first

### The words

```algo
title A binary tree
tree 8 3 10 1 6 - 14
step The node at the top is the root. A tree has exactly one. | mark blue 8 | label 8=root
step 3 and 10 are the children of 8. 8 is their parent. One child is called the left one, the other the right one. | mark green 3,10; blue 8
step Nodes without children are leaves. Here: 1, 6 and 14. | mark orange 1,6,14
step 3 with everything below it is itself a tree: a subtree. This is why recursion fits so well. | mark green 3,1,6
step The height is the number of nodes on the longest way down. Here 3. | mark blue 8,3,6 | edge blue 8>3 3>6 | note height 3
```

- **Binary** means: each node has **at most two** children, `left` and `right`.
- Between two nodes, there is always exactly one way. There are no circles.
- **Depth** counts from the root down to a node, **height** from a node down to the deepest leaf. Some count nodes, some count links. Ask, or look at the example.

In Python, a node is an object with three fields, like the node of a linked list (lesson 12), but with two ways to go on:

```python title="build.py"
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

root = TreeNode(8, TreeNode(3, TreeNode(1), TreeNode(6)), TreeNode(10, None, TreeNode(14)))
print(root.val, root.left.val, root.left.right.val, root.right.left)
```

```text
8 3 6 None
```

`None` means: there is no child here. LeetCode writes this tree in **level order**, row by row, with `null` for gaps: `[8, 3, 10, 1, 6, null, 14]`. Our lab has a function that builds a tree from it: `make_tree([8, 3, 10, 1, 6, None, 14])` from `structures.py`.

One rule is easy to miss: **a missing node has no children, so nothing is written for them.** Read such a list like this: go through the nodes in order, and give each **real** node the next two entries.

```algo
title Read [1, 2, None, 3, 4, 5, None, None, 6]
tree 1
step The first entry is the root. | mark green 1
step 1 takes the next two entries: 2 on the left, None on the right. | tree 1 2 - | mark orange 1; green 2
step The next REAL node is the 2. It takes 3 and 4. The None gets nothing. | tree 1 2 - 3 4 | mark orange 2; green 3,4
step 3 takes 5 and None. | tree 1 2 - 3 4 5 - | mark orange 3; green 5
step 4 takes None and 6. So the 6 is its right child. The list is used up. | tree 1 2 - 3 4 5 - - 6 | mark orange 4; green 6
```

### How high is it?

> How many nodes are on the longest way down? (On LeetCode: 104, Maximum Depth of Binary Tree. Easy.)

An empty tree has the height 0. Any other: ask both children, take the larger answer, add yourself:

```python title="height.py"
from structures import make_tree

def height(root):
    if root is None:
        return 0
    return max(height(root.left), height(root.right)) + 1

print(height(make_tree([8, 3, 10, 1, 6, None, 14])))
```

```text
3
```

That is all. Do not try to follow all calls in your head. Trust the sentence from lesson 04: **assume that the function already works for smaller trees.** Then you only have to answer: "What do I do with both answers?"

And test for `None`, not for "is a leaf". `if root is None` as the first line handles the empty tree, a missing child, and the end of the way, all at once.

:::tip[First visit?]
The words, `height`, and the four walks are the core. Learn the walk without recursion on your second visit. If `height` feels like magic, read "How high is it?" three times, with a pencil. After that, half of all tree problems are easy.
:::

## Why this matters

The file system is a tree. So is a web page (the DOM), a JSON document, the source code inside a compiler, the menu of this site, the structure of a company, and the plan with which a database answers your query.

A backup program walked through directories and added up their sizes. It printed the size of a directory **before** it had visited the subdirectories, and always got numbers that were too small. The author had looked for the mistake in the calculation for two days. The mistake was the **order of the walk**: for sizes, the children must come first. You will learn the name for this in ten minutes: postorder.

## Objectives

After this page you can:

- name the parts of a tree, and build one
- calculate height, number and sum with recursion
- walk through a tree in four orders, and choose the right one
- walk without recursion, with a stack of your own
- go through it level by level, with a queue
- compare, turn, save and load trees

## Prerequisites

- [Recursion](/programming/dsa/04-recursion/)
- [Stacks](/programming/dsa/13-stacks/) and [Queues](/programming/dsa/15-queues/)

## Mental model

```mermaid
flowchart TB
  N["a node"] --> L["left: a whole tree"]
  N --> R["right: a whole tree"]
  L --> E1["... or nothing"]
  R --> E2["... or nothing"]
```

A tree is **nothing**, or **a node with two trees**. The definition contains itself. So does the code:

```text
def something(root):
    if root is None:
        return the answer for nothing
    a = something(root.left)
    b = something(root.right)
    return combine(root.val, a, b)
```

For most easy problems, you only have to fill in two gaps: the answer for nothing, and how to combine.

| Question | For nothing | Combine |
| --- | --- | --- |
| Height | 0 | `max(a, b) + 1` |
| How many nodes | 0 | `a + b + 1` |
| Sum | 0 | `a + b + val` |
| How many leaves | 0 | `a + b`, or 1 if both children are missing |
| Largest value | minus infinity | `max(a, b, val)` |
| Is x in it? | False | `val == x or a or b` |

## In depth

### Three orders in depth

You walk **down** first, and only then to the side. This is called **depth-first search**, DFS. When do you handle the node itself: before, between, or after its children?

```algo
title Always the same way, but a different moment
tree 8 3 10 1 6 - 14
row preorder:
row inorder:
row postorder:
step Arrive at 8. Preorder writes a node down on ARRIVAL. | mark blue 8 | row preorder: 8
step Go left. Arrive at 3. | mark blue 3; gray 8 | row preorder: 8 3
step Arrive at 1. It has no left child, so inorder writes it at once. No right child either, so we leave it: postorder writes a node when we LEAVE. | mark green 1; gray 8,3 | row preorder: 8 3 1 | row inorder: 1 | row postorder: 1
step Back at 3, from the left. Inorder writes a node BETWEEN its two children. | mark orange 3; gray 8 | row inorder: 1 3
step Arrive at 6. No children: all three write it. | mark green 6; gray 8,3 | row preorder: 8 3 1 6 | row inorder: 1 3 6 | row postorder: 1 6
step Leave 3 for good. | mark red 3; gray 8 | row postorder: 1 6 3
step Back at 8, between left and right. | mark orange 8 | row inorder: 1 3 6 8
step Arrive at 10. No left child. | mark blue 10; gray 8 | row preorder: 8 3 1 6 10 | row inorder: 1 3 6 8 10
step Arrive at 14, a leaf. | mark green 14; gray 8,10 | row preorder: 8 3 1 6 10 14 | row inorder: 1 3 6 8 10 14 | row postorder: 1 6 3 14
step Leave 10, then 8. In postorder, the root comes last. And inorder came out sorted! That is no accident, see lesson 22. | mark red 8,10 | row postorder: 1 6 3 14 10 8
```

```python title="three_orders.py"
from structures import make_tree

def walk(node, pre, ino, post):
    if node is None:
        return
    pre.append(node.val)
    walk(node.left, pre, ino, post)
    ino.append(node.val)
    walk(node.right, pre, ino, post)
    post.append(node.val)

pre, ino, post = [], [], []
walk(make_tree([8, 3, 10, 1, 6, None, 14]), pre, ino, post)
print(pre, ino, post, sep="\n")
```

```text
[8, 3, 1, 6, 10, 14]
[1, 3, 6, 8, 10, 14]
[1, 6, 3, 14, 10, 8]
```

One walk, three moments. The names say where the node stands: **pre** = before, **in** = between, **post** = after.

| Order | Good for | In everyday life |
| --- | --- | --- |
| Preorder | Copy a tree, save it, hand something down | A table of contents |
| Inorder | Search trees: sorted output | Lesson 22 |
| Postorder | The parent needs the results of the children: size, height, delete | `du`, `rm -r` |

`rm -r` deletes the files first, then the directory. It has no other choice, because only an empty directory can be removed.

### Without recursion

> Return the inorder, without recursion. (On LeetCode: 94, Binary Tree Inorder Traversal. Easy.)

If the tree is a chain of 60,000 nodes, recursion crashes in Python. So take a stack of your own (lesson 13). For **preorder**, it is simple: take one, put its children on the pile, the right one first, so that the left one is on top:

```python title="other_orders.py"
from structures import make_tree

def preorder(root):
    answer, stack = [], [root]
    while stack:
        node = stack.pop()
        if node:
            answer.append(node.val)
            stack.append(node.right)
            stack.append(node.left)
    return answer

def postorder(root):
    answer, stack = [], [root]
    while stack:
        node = stack.pop()
        if node:
            answer.append(node.val)
            stack.append(node.left)          # now the right one is on top
            stack.append(node.right)
    return answer[::-1]

root = make_tree([8, 3, 10, 1, 6, None, 14])
print(preorder(root))
print(postorder(root))
```

```text
[8, 3, 1, 6, 10, 14]
[1, 6, 3, 14, 10, 8]
```

**Postorder** is a small trick (LeetCode 145): write down node, right, left. Read from behind, this is left, right, node.

**Inorder** needs a little more. Go left as far as possible, and remember everybody on the way. Then take the last one, handle it, and do the same with its right child:

```algo
title Inorder with a pile
tree 8 3 10 1 6
row pile:
row result:
step Go left as far as possible: 8, 3, 1. All of them wait. | mark blue 8,3,1 | row pile: 8 3 1
step Nothing is left of 1. Take it: 1. It has no right child. | mark green 1; blue 8,3 | row pile: 8 3 | row result: 1
step Take the 3. Its right child is 6: again go left from there. 6 waits. | mark green 1,3; blue 8,6 | row pile: 8 6 | row result: 1 3
step Take the 6. | mark green 1,3,6; blue 8 | row pile: 8 | row result: 1 3 6
step Take the 8. Its right child is 10. 10 waits. | mark green 1,3,6,8; blue 10 | row pile: 10 | row result: 1 3 6 8
step Take the 10. The pile is empty, and nobody follows: finished. | mark green 1,3,6,8,10 | row pile: | row result: 1 3 6 8 10
```

```python title="inorder.py"
from structures import make_tree

def inorder(root):
    result, stack = [], []
    node = root
    while node or stack:
        while node:                 # left, as far as possible
            stack.append(node)
            node = node.left
        node = stack.pop()
        result.append(node.val)
        node = node.right
    return result

print(inorder(make_tree([8, 3, 10, 1, 6])))
```

```text
[1, 3, 6, 8, 10]
```

This loop is worth learning. In lesson 22, you need it to find the k-th smallest value without walking through everything.

**Inorder with O(1) extra memory** is possible, too. It is called Morris traversal. Before you go down to the left, you must remember the way back, but you have no pile. The trick: the last node of the left tree has a free link on its right. Tie it for a while to the node to which you want to return:

```algo
title The way back is tied into the tree
node a 50,0 "8"
node b 25,1 "3"
node c 75,1 "10"
node d 10,2 "1"
node e 40,2 "6"
link a b
link a c
link b d
link b e
step At 8. The last node of its left tree is 6 (once left, then always right). Its right link is free: tie it to 8. Go left. | link e>a "tied" | mark blue a; orange e
step At 3. The last node of its left tree is 1. Tie it to 3. Go left. | link e>a "tied" ; d>b "tied" | mark blue b; orange d
step At 1. Nothing on the left: write 1. Go right. That is the tied link, so we are back at 3. | mark green d; blue b | row written: 1
step At 3 again. The 1 is already tied to 3: so the left side is finished. Remove the link, write 3, go right to 6. | cut d>b | mark green d,b; blue e | row written: 1 3
step Write 6. Its tied link leads back to 8. | mark green d,b,e; blue a | row written: 1 3 6
step At 8 again. Remove the link, write 8, go right to 10. The tree is as it was before. | cut e>a | mark green d,b,e,a; blue c | row written: 1 3 6 8 | note no pile, no recursion
```

```python title="morris.py"
from structures import make_tree

def morris(root):
    result, node = [], root
    while node:
        if node.left is None:
            result.append(node.val)
            node = node.right                    # a real link or a tied one
            continue
        last = node.left                         # the last node of the left tree
        while last.right and last.right is not node:
            last = last.right
        if last.right is None:
            last.right = node                    # first visit: tie it
            node = node.left
        else:
            last.right = None                    # second visit: remove it
            result.append(node.val)
            node = node.right
    return result

print(morris(make_tree([8, 3, 10, 1, 6])))
```

```text
[1, 3, 6, 8, 10]
```

Each link is walked over only a few times, so it stays O(n). But the tree is changed for a while, so nobody else may read it at the same time. In an interview, the idea is enough.

### Level by level

> Return the values of each level in a list of its own. (On LeetCode: 102, Binary Tree Level Order Traversal. Medium.)

Not down, but **row by row**. This is **breadth-first search**, BFS, and it needs a queue instead of a stack. The trick: at the beginning of each round, exactly one level is in the line. So take out as many as are in it now:

```python title="levels.py"
from collections import deque
from structures import make_tree

def levels(root):
    result = []
    line = deque([root] if root else [])
    while line:
        level = []
        for _ in range(len(line)):          # exactly this level
            node = line.popleft()
            level.append(node.val)
            if node.left:
                line.append(node.left)
            if node.right:
                line.append(node.right)
        result.append(level)
    return result

print(levels(make_tree([8, 3, 10, 1, 6, None, 14])))
```

```text
[[8], [3, 10], [1, 6, 14]]
```

`range(len(line))` is calculated once, before the loop begins. So it does not matter that the line grows in the meantime.

**Three words that are easily mixed up:**

- **Perfect:** every level is completely full. With h levels, it has 2^h - 1 nodes, and more than half of them are leaves.
- **Complete:** all levels are full, except perhaps the last one, and that one is filled from the left. This is the shape of a heap (lesson 23).
- **Full:** each node has either 0 or 2 children. This says nothing about the height. A full tree can be a long chain with one leaf at each node.

**What else you can do with this one function:**

- **The average of each level** (LeetCode 637), and the **smallest depth** (111: stop at the first leaf).

- **Zigzag** (LeetCode 103): keep the line in order as always, and only turn around every second finished row.
- **The view from the right** (199): the last value of each row. Or with DFS: go to the right child first, and note the first value on each new depth.
- **The width of a row, gaps included** (662): give the nodes numbers as in a heap, children 2i and 2i + 1. The width is last - first + 1.
- **Columns** (314): put pairs (node, column) into the line, left -1, right +1. DFS would mix up the order from top to bottom here.

**DFS or BFS?** If the answer is **near the root** (the smallest depth, the nearest one), BFS can stop early. If you need information **from below**, take DFS. Memory: DFS needs as much as the tree is high, BFS as much as it is wide. A perfect tree has half of all its nodes in the last level.

**Level by level without a queue** (for the second visit). The follow-up of LeetCode 116 and 117: each node has an additional link `next`. Connect all nodes of a level from left to right, with O(1) extra memory. The trick: when I connect level 3, level 2 **is already connected**. So walk along level 2 by its `next` links, like along a linked list, and tie the children together:

```algo
title The upper level is the queue for the lower one
node a 50,0 "1"
node b 25,1 "2"
node c 75,1 "3"
node d 10,2 "4"
node e 40,2 "5"
node f 60,2 "6"
node g 90,2 "7"
link a b
link a c
link b d
link b e
link c f
link c g
step At 1: its two children belong together. | link b>c "next" | mark blue a; green b,c
step Go down to 2. Inside: tie 4 to 5. | link d>e "next" | mark blue b; green d,e
step Across: the right child 5 is tied to the left child of my neighbour. I know my neighbour, because level 2 is finished. | link e>f "next" | mark blue b,c; green e,f
step Go to 3 by its next link: tie 6 to 7. | link f>g "next" | mark blue c; green f,g
```

```python title="connect_levels.py"
class Node:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right, self.next = val, left, right, None

def connect_levels(root):                        # for a perfect tree
    first = root
    while first and first.left:
        node = first
        while node:                              # along the finished level
            node.left.next = node.right
            if node.next:
                node.right.next = node.next.left
            node = node.next
        first = first.left                       # one level down
    return root

root = connect_levels(Node(1, Node(2, Node(4), Node(5)), Node(3, Node(6), Node(7))))
node, row = root.left.left, []
while node:
    row.append(node.val)
    node = node.next
print(row)
```

```text
[4, 5, 6, 7]
```

If the tree has gaps (117), build each new level as a linked list with a dummy node ([lesson 12](/programming/dsa/12-linked-lists/#the-dummy-node)).

### Two trees at the same time

> Are two trees equal? (On LeetCode: 100, Same Tree. Easy.)

Walk through both at once. Both nothing: equal. Only one nothing: not equal. Otherwise compare the values and both sides:

```python title="same_tree.py"
from structures import make_tree

def same_tree(a, b):
    if a is None or b is None:
        return a is b
    return a.val == b.val and same_tree(a.left, b.left) and same_tree(a.right, b.right)

print(same_tree(make_tree([1, 2, 3]), make_tree([1, 2, 3])), same_tree(make_tree([1, 2]), make_tree([1, None, 2])))
```

```text
True False
```

`a is b` is True only if both are `None` here. Small changes give more problems: compare `a.left` with `b.right`, and you know whether a tree is a **mirror** of itself (101, Symmetric Tree). There you get only **one** tree, but the question compares two nodes. So write a helper with two parameters, and start it with `helper(root.left, root.right)`. This step is needed in many tree problems. For "is b somewhere inside a?" (572), ask `same_tree` at each node.

### Turn a tree around

> Exchange left and right at each node. (On LeetCode: 226, Invert Binary Tree. Easy.)

```python title="turn_tree.py"
from structures import make_tree, tree_values

def turn_tree(root):
    if root:
        root.left, root.right = turn_tree(root.right), turn_tree(root.left)
    return root

print(tree_values(turn_tree(make_tree([8, 3, 10, 1, 6, None, 14]))))
```

```text
[8, 10, 3, 14, None, 6, 1]
```

This problem became famous because the author of a well-known tool failed at it in an interview. It has three lines.

## Worked example

**Problem: Save and load a tree.** Turn a tree into a text, and the text into the same tree again. (On LeetCode: 297, Serialize and Deserialize Binary Tree. Hard.)

1. **First idea:** save the preorder, `8 3 1 6 10 14`. Is that enough? No: `1 2` could be a left or a right child. The **gaps** are missing.
2. **Idea:** write a `-` for each missing child. `8 3 1 - - 6 - - 10 - 14 - -`. Now the text has only one meaning.
3. **Load:** read the parts from left to right, in the same order in which they were written. A part is `-`: nothing. Otherwise: a node, then its whole left tree, then its whole right tree.
4. **How does the function know where it is in the text?** An iterator remembers it: each `next(parts)` gives the next part.

```python title="save_and_load.py"
from structures import TreeNode, make_tree, tree_values

def save(root):
    if root is None:
        return "-"
    return f"{root.val} {save(root.left)} {save(root.right)}"

def load(text):
    parts = iter(text.split())
    def build():
        part = next(parts)
        if part == "-":
            return None
        node = TreeNode(int(part))
        node.left = build()
        node.right = build()
        return node
    return build()

text = save(make_tree([8, 3, 10, 1, 6, None, 14]))
print(text)
print(tree_values(load(text)))
```

```text
8 3 1 - - 6 - - 10 - 14 - -
[8, 3, 10, 1, 6, None, 14]
```

5. **Edges:** the empty tree is `-`. Negative numbers work, because a lone `-` is something else than `-5`.
6. **Cost:** O(n), if the parts are collected in a list and joined at the end. Our short `save` copies the text of each subtree into that of the parent. For a chain, this would be O(n²). In an interview, mention it.

Why does preorder work, and inorder not? In inorder, two different trees can give the same text, even with the gaps. A 1 with the right child 2 gives `- 1 - 2 -`, and a 2 with the left child 1 gives `- 1 - 2 -` as well. Nobody can say which one it was. In preorder, the root always comes first, so it is always clear what the next part is.

## Demo lab

1. Solve `height`, `levels` and `inorder` with the judge.
2. Change `inorder` back to recursion and send it to the judge. What happens with the chain of 60,000 nodes?
3. Print a tree on its side: right part on top, each level pushed in by four spaces.

<details>
<summary>Solution for step 3</summary>

An inorder walk, but the right side first:

```python title="show_tree.py"
from structures import make_tree

def show(node, depth=0):
    if node:
        show(node.right, depth + 1)
        print("    " * depth + str(node.val))
        show(node.left, depth + 1)

show(make_tree([8, 3, 10, 1, 6, None, 14]))
```

```text
        14
    10
8
        6
    3
        1
```

Turn your head to the left, and you see the tree. This small function will help you to find mistakes in the next lessons.

In step 2 you see a `RecursionError`: each node of the chain is one more open call.

</details>

## Exercises

**Recall**

1. What is a leaf, and what is the height of a tree with one node (counted in nodes)?
2. In which order does `du` have to visit directories, and why?
3. Which structure does DFS use, which one BFS?

**Apply**

4. **Easy: Same tree.** `python3 judge.py same_tree`.
5. **Medium: View from the right.** `python3 judge.py right_view`.
6. What is the smallest depth: the number of nodes on the shortest way from the root to a **leaf**? `[1, 2]` has 2, not 1. Why is `min(left, right) + 1` wrong? (On LeetCode: 111. Easy.)

**Troubleshoot**

7. `height` of a colleague begins with `if root.left is None and root.right is None: return 1`. For which inputs does it crash?
8. In `levels`, somebody writes `while line: node = line.popleft()` without the inner loop. What is lost?
9. `turn_tree` with two lines, `root.left = turn_tree(root.right)` and `root.right = turn_tree(root.left)`, returns a strange tree. Why?

**Design**

10. How do you store a tree of categories (each with a parent) in a database table? How do you read a whole branch?
11. In a tree with n nodes, every level is completely full (a **perfect** tree). How high is it? How many nodes are in the last level?
12. You must find the first directory with the name `logs`, as near to the top as possible, in millions of directories. DFS or BFS?

<details>
<summary>Solutions</summary>

1. A node without children. 1.
2. Postorder: the size of a directory contains the sizes of its subdirectories.
3. DFS a stack (or the call stack), BFS a queue.
4. See [Two trees](#two-trees-at-the-same-time).
5. See below. The last one of each level.

   ```python title="right_view.py"
   from collections import deque

   def right_view(root):
       result = []
       line = deque([root] if root else [])
       while line:
           result.append(line[-1].val)
           for _ in range(len(line)):
               node = line.popleft()
               if node.left:
                   line.append(node.left)
               if node.right:
                   line.append(node.right)
       return result
   ```

6. For a node with only one child, the missing side gives 0, and `min` takes it. But a missing child is no leaf. With BFS it is simplest: the first leaf that you meet has the smallest depth.

   ```python title="smallest_depth.py"
   from collections import deque
   from structures import make_tree

   def smallest_depth(root):
       line = deque([(root, 1)] if root else [])
       while line:
           node, depth = line.popleft()
           if not node.left and not node.right:
               return depth
           for child in (node.left, node.right):
               if child:
                   line.append((child, depth + 1))
       return 0

   print(smallest_depth(make_tree([1, 2])), smallest_depth(make_tree([8, 3, 10, 1, 6])))
   ```

   ```text
   2 2
   ```

7. For the empty tree, and at each node with only one child, because it calls itself with `None`.
8. The borders between the levels. You get one long list.
9. After the first line, the old left tree is lost. The second line turns the new one again. Both must happen at once, as in our version, or with a helping variable.
10. A column `parent_id`. A branch is read with a recursive query (`WITH RECURSIVE`), or each row also stores its whole path as a text, such as `/food/cake/`. Then `LIKE '/food/%'` is enough, but moving a branch changes many rows.
11. About log n. About half of all nodes are in the last level: 1, 2, 4, 8, ... each level has one more than all above together.
12. BFS: it visits everything near the top first, and stops at the first hit. DFS could get lost in a deep branch. The price is a long line.

</details>

## Break-fix scenario

Time limit: 10 minutes. This function should return the levels. For `[8, 3, 10]` it is correct. For `[8, 3, 10, 1, 6, None, 14]`, it returns `[[8], [3, 10], [1, 6], [14]]`.

```python title="broken.py"
def levels(root):
    result = []
    line = [root] if root else []
    while line:
        level = []
        for node in line[:2 ** len(result)][:2]:
            line = line[1:]
            level.append(node.val)
            if node.left:
                line.append(node.left)
            if node.right:
                line.append(node.right)
        result.append(level)
    return result
```

Test it with `python3 judge.py levels broken/20.py`. What did the author believe about the number of nodes in a level?

<details>
<summary>Solution</summary>

They cut off the level after at most two nodes. And `2 ** len(result)` alone would not be better: a level has **at most** 1, 2, 4, 8 nodes, but there may be gaps. The only thing that knows the number is the line itself: `for _ in range(len(line))` with `popleft`.

And `line = line[1:]` copies the whole line each time: O(n²). A `deque` repairs this, too.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How many children does a node of a binary tree have?
- Exactly two
+ At most two
- At least one

? The tree is `[5, 2, 7, 1]` in level order. What is its height, counted in nodes? Type the number.
= 3

? What is the preorder of `[5, 2, 7]`? Type the numbers with spaces.
= 5 2 7
! The node, then left, then right.

? What is the postorder of `[5, 2, 7]`? Type the numbers with spaces.
= 2 7 5

? What is the inorder of `[5, 2, 7]`? Type the numbers with spaces.
= 2 5 7

? You want to delete a whole tree of directories. Which order?
- Preorder
- Inorder
+ Postorder
! The children must be gone before the parent.

? What does `height(None)` return?
+ 0
- 1
- An error

? Which structure do you need for level by level?
- A stack
+ A queue
- A dictionary

? A perfect tree has about 1,000,000 nodes. How many are in the last level, about?
- 20
- 1,000
+ 500,000
! Each level is as large as all above it together.

? Two trees are compared. One node is missing, the other is not. What is the answer?
+ They are different
- They are equal
- You must look further
```

## Common mistakes

- **Stopping at the leaf instead of at `None`.** One-sided nodes then crash.
- **Taking over a missing child as a leaf** (smallest depth).
- **Forgetting `return`** in front of the recursive call. Then the answer is `None`.
- **Trying to follow all calls in your head.** Trust the function for the children.
- **Recursion for very deep trees.** Python stops at 1,000 open calls by default.

## In production

- **`find`, `du`, `rm -r`, `tree`** walk through trees of directories. `find -depth` is postorder.
- **Process trees:** `pstree`, and "stop a process with all its children" is postorder as well.
- **Query plans:** `EXPLAIN` prints a tree. Read it from the inside to the outside: the children deliver to their parent.
- **Limits:** parsers for JSON and XML limit the depth, because somebody could send 100,000 nested brackets.

## The same idea in other languages

- **[Go](/programming/go/08-pointers/):** `type Node struct { Val int; Left, Right *Node }`, and `nil` instead of `None`. The stack grows by itself, so deep recursion is less of a problem.
- **[Rust](/programming/rust/16-collections/):** `Option<Box<Node>>`. LeetCode uses `Option<Rc<RefCell<TreeNode>>>`, which is hard to read. Practise trees in another language first.
- **Java, C#, TypeScript:** a class with `left` and `right`, as here.

## Oral questions

1. *Explain how you calculate the height of a tree.* Strong answer: nothing is 0, otherwise larger child plus one; trust in the recursion. ([How high is it](#how-high-is-it))
2. *Name the orders, with one use each.* Strong answer: pre: copy, save; in: sorted; post: sizes, delete; level order. ([Three orders in depth](#three-orders-in-depth))
3. *When DFS, when BFS?* Strong answer: near the root or by levels versus from below; memory: height versus width. ([Level by level](#level-by-level))
4. *How do you walk through a tree without recursion?* Strong answer: own stack, inorder with "left as far as possible"; why: depth limit. ([Without recursion](#without-recursion))
5. *How do you save a tree so that it can be loaded?* Strong answer: preorder with marks for gaps; why the gaps are needed. ([Worked example](#worked-example))

## Cheat sheet

| Task | Code |
| --- | --- |
| Skeleton | `if not root: return ...`, `a = f(root.left)`, `b = f(root.right)`, combine |
| Height | `max(a, b) + 1` |
| Preorder with a stack | Pop, handle, push right, push left |
| Inorder with a stack | Push while left, pop, handle, go right |
| Levels | `for _ in range(len(line))` with a `deque` |
| Two trees | `if not a or not b: return a is b` |
| Mirror | Compare `a.left` with `b.right` |
| Save | Preorder with `-` for gaps |
| Cost of a walk | O(n) time, DFS O(height), BFS O(width) space |

## Primary sources

- [Python tutorial: classes](https://docs.python.org/3/tutorial/classes.html)
- [PostgreSQL: recursive queries, `WITH RECURSIVE`](https://www.postgresql.org/docs/current/queries-with.html)
- [`find(1)` manual page](https://man7.org/linux/man-pages/man1/find.1.html): the option `-depth`

```next
You walk through trees in four orders, and you know which one a task needs.
"How many generations" was easy. Now the guest points at two cousins at the very bottom. "How many steps is it from one to the other, up and down again? And which two people in the family are **furthest** apart?" Rosa's daughters can't answer that with one number. Or can they?
/programming/dsa/21-tree-problems/ | Solving tree problems
```
