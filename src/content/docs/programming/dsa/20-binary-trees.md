---
title: Binary trees
description: The parts of a tree, how to build one, four ways to walk through it, with and without recursion, and the first problems.
sidebar:
  label: Binary trees
  order: 20
---

*Tested with Python 3.14.6. Time: about 80 minutes with the lab.*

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
step Preorder: first the node, then left, then right. 8, then the whole left tree, then the right one. | mark blue 8,3,1,6,10,14 | row preorder: 8 3 1 6 10 14
step Inorder: first left, then the node, then right. In this tree, the values come out sorted! That is no accident, see lesson 22. | mark green 1,3,6,8,10,14 | row inorder: 1 3 6 8 10 14
step Postorder: first both children, then the node. The root comes last. | mark orange 1,6,3,14,10,8 | row postorder: 1 6 3 14 10 8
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

If the tree is a chain of 60,000 nodes, recursion crashes in Python. So take a stack of your own (lesson 13). For **preorder**, it is simple: take one, put its children on the pile, the right one first, so that the left one is on top.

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

From this one function come many problems: the view from the right (`level[-1]`, 199), the average of each level (637), zigzag (103), the smallest depth (111: stop at the first leaf).

**DFS or BFS?** If the answer is **near the root** (the smallest depth, the nearest one), BFS can stop early. If you need information **from below**, take DFS. Memory: DFS needs as much as the tree is high, BFS as much as it is wide. A full tree has half of all its nodes in the last level.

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

`a is b` is True only if both are `None` here. Small changes give more problems: compare `a.left` with `b.right`, and you know whether a tree is a **mirror** of itself (101, Symmetric Tree). For "is b somewhere inside a?" (572), ask `same_tree` at each node.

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

Why does preorder work, and inorder not? While loading, the node must be known **before** its children. In preorder, it comes first.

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
11. A complete tree has n nodes. How high is it? How many nodes are in the last level?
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

? A full tree has 1,000,000 nodes. How many are in the last level, about?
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
