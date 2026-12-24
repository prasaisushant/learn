---
title: Solving tree problems
description: What a node asks its children, what it hands up, and what it hands down. Longest way, best path, lowest common ancestor, and building a tree again.
sidebar:
  label: Solving tree problems
  order: 21
---

*Tested with Python 3.14.6. Time: about 120 minutes with the lab.*

```story
"Who is furthest apart from whom?" Lena draws lines from cousin to cousin, and soon the picture looks like a spider's web.
"Stop," says the guest. "Each longest way has a highest point. There, it comes up on one side and goes down on the other. Let each person be that highest point once."
Lena looks at Rosa's elder daughter. Three down on the left, two down on the right. "Five," she says. "And to Rosa she only reports ... the three?"
"Exactly. What you **know** and what you **report** are two different things."
```

```guess
? A node has the height 3 on the left and 2 on the right (counted in nodes). How long is the longest way through this node, counted in links?
- 6
+ 5
- 4
! Three links down on the left, two on the right. The node itself is only the bend. To its parent, however, it reports max(3, 2) + 1 = 4, because a way that continues upwards can use only one of the sides.
```

## The basics first

### Two questions for every tree problem

Nearly every tree problem is solved by answering these two:

1. **What must my children tell me**, so that I can work out my part? (That goes **up**, with `return`.)
2. **What must I tell my children?** (That goes **down**, as an argument.)

### Upwards: is the tree balanced?

> At each node, the heights left and right may differ by at most 1. Is that true everywhere? (On LeetCode: 110, Balanced Binary Tree. Easy.)

First idea: at each node, call `height` for both sides. But `height` walks through the whole subtree. Then you go one node down, and walk through nearly the same again. For a chain, this is O(n²).

What must a child tell me? Its height. **And** whether everything in it was all right. So let it return both in one number: the height, or -1 if something was wrong:

```algo
title Each node reports its height, or -1
tree 1 2 3 4 5 - - 6
step 6 is a leaf: it reports 1. | mark green 6 | label 6=1
step 4: left 1, right 0. The difference is 1, allowed. It reports 2. 5 reports 1. | mark green 6,4,5 | label 4=2 | label 5=1
step 2: left 2, right 1. Allowed. It reports 3. 3 reports 1. | mark green 6,4,5,2,3 | label 2=3 | label 3=1
step 1: left 3, right 1. The difference is 2. Wrong! It reports -1. | mark red 1; green 2,3,4,5,6 | label 1=-1 | note not balanced
```

```python title="is_balanced.py"
from structures import make_tree

def is_balanced(root):
    def check(node):
        if node is None:
            return 0
        a = check(node.left)
        b = check(node.right)
        if a == -1 or b == -1 or abs(a - b) > 1:
            return -1
        return max(a, b) + 1

    return check(root) != -1

print(is_balanced(make_tree([1, 2, 3, None, None, 4, 5])), is_balanced(make_tree([1, 2, None, 3])))
```

```text
True False
```

One walk, O(n). `check` is a function inside a function. This is the usual form: the outer one has the name and the answer that the problem wants, the inner one reports what **you** need.

### Downwards: good nodes

> A node is good if no node on the way from the root to it is larger. How many are there? (On LeetCode: 1448, Count Good Nodes in Binary Tree. Medium.)

Here, the children can't tell me anything about it. I must tell **them**: "the largest value above you was 5":

```python title="good_nodes.py"
from structures import make_tree

def good_nodes(root):
    def count(node, largest):
        if node is None:
            return 0
        good = 1 if node.val >= largest else 0
        largest = max(largest, node.val)
        return good + count(node.left, largest) + count(node.right, largest)

    return count(root, float("-inf"))

print(good_nodes(make_tree([3, 1, 4, 3, None, 1, 5])))
```

```text
4
```

The largest value goes down, the number of good ones comes up. `float("-inf")`, minus infinity, is smaller than every number, so the root is always good.

:::tip[First visit?]
The two questions, "balanced", and "longest way" are the core. The best path, a million questions about ancestors, building a tree again, and an answer for every node are for the second visit. So is all that stands under this heading at the end of the page.
:::

## Why this matters

A cloud bill is a tree: company, departments, teams, projects, machines. Somebody writes a report: "each department with its costs, and the team with the highest costs in it". The first version starts a query for each department, and in it one for each team, and in it one for each project. 40,000 queries, 25 minutes.

One walk from below is enough: each project reports to its team **two** things: the sum, and the most expensive one. This is not a matter of the database. It is the question "what must my children tell me?"

## Objectives

After this page you can:

- decide for each tree problem what goes up and what goes down
- return more than one thing, or keep the best answer beside it
- tell apart what a node knows and what it may report
- find the lowest common ancestor
- build a tree again from two orders

## Prerequisites

- [Binary trees](/programming/dsa/20-binary-trees/): height, orders, the skeleton

## Mental model

```mermaid
flowchart BT
  L["left child: my report"] --> N["node: combines both, checks its own way for the best answer"]
  R["right child: my report"] --> N
  N --> P["parent gets only what is useful for a way upwards"]
```

Think of a company. Each boss gets a short report from two employees, works something out, and passes **one** short report on. Nobody reads the reports of the whole company.

**Four forms:**

| Form | Example | What the function returns |
| --- | --- | --- |
| The answer is the report | Height, sum, number | The answer |
| The report has a special value for "wrong" | Balanced | Height or -1 |
| Report and answer differ | Longest way, best path | The report. The answer is kept beside it |
| Information from above | Good nodes, path sum, search tree check | Often only a count or True |

## In depth

### Longest way: report and answer differ

> The longest way between any two nodes, counted in links. It need not go through the root. (On LeetCode: 543, Diameter of Binary Tree. Easy, and yet many fail.)

Each way has a highest point. So let each node be this point once:

- **It knows:** the longest way **through me** is `left height + right height`.
- **It reports:** `max(left, right) + 1`. A parent can only use one side. A way can't go down on both sides and then up as well.

```python title="longest_way.py"
from structures import make_tree

def longest_way(root):
    best = 0
    def height(node):
        nonlocal best
        if node is None:
            return 0
        a, b = height(node.left), height(node.right)
        best = max(best, a + b)            # what I know
        return max(a, b) + 1               # what I report

    height(root)
    return best

print(longest_way(make_tree([1, 2, 3, 4, 5])))
print(longest_way(make_tree([1, 2, None, 3, 4, 5, None, None, 6])))
```

```text
3
4
```

`nonlocal best` means: use the variable of the outer function, and do not create a new one. Without this word, `best = ...` makes `best` a local variable, and Python reports an `UnboundLocalError`.

In the second example, the longest way 5-3-2-4-6 does not touch the root at all.

**More than two children?** Then the two best reports of all children count, not left and right. Keep the best and the second best, and update them child by child. (LeetCode 1245, 2246.)

**Another way, without reports: walk twice.** Begin anywhere, and look for a node x that is farthest away (BFS, lesson 26). Then begin at x, and look for the farthest one from there. This second distance is the longest way in the tree. Why? In a tree, there is only one way between two nodes. From wherever you begin, the farthest node is always an end of a longest way: if a longest way ended elsewhere, you could exchange one of its ends for x without making it shorter. This only holds for trees. As soon as there are circles, it can be wrong.

### The best path

> The largest sum on a path. Values may be negative. (On LeetCode: 124, Binary Tree Maximum Path Sum. Hard.)

It is the same problem with sums. One thing is new: a side with a negative sum makes everything worse. Then leave it out, by taking 0:

```algo
title The best path in [-10, 9, 20, -, -, 15, 7]
tree -10 9 20 - - 15 7
step 15 and 7 are leaves. They report 15 and 7. | mark green 15,7 | label 15=15 | label 7=7
step 20 knows: 15 + 20 + 7 = 42. It reports 20 + 15 = 35, only the better side. | mark orange 15,20,7 | label 20=35 | note best = 42
step 9 reports 9. -10 knows: 9 - 10 + 35 = 34. That is less than 42. | mark blue 9,-10,20,15 | label 9=9 | note best = 42
```

```python title="best_path.py"
from structures import make_tree

def best_path(root):
    best = float("-inf")
    def report(node):
        nonlocal best
        if node is None:
            return 0
        a = max(report(node.left), 0)
        b = max(report(node.right), 0)
        best = max(best, a + node.val + b)
        return node.val + max(a, b)

    report(root)
    return best

print(best_path(make_tree([-10, 9, 20, None, None, 15, 7])), best_path(make_tree([-3])))
```

```text
42 -3
```

`best` begins with minus infinity, not with 0. Otherwise a tree with only negative values would get the answer 0, and there is no such path.

A "hard" problem with ten lines, if you have the sentence "what I know, what I report".

### A way with a certain sum

> Is there a way from the root down to a leaf with the sum `target`? (On LeetCode: 112, Path Sum. Easy.)

Tell the children what is **still missing**:

```python title="path_with_sum.py"
from structures import make_tree

def path_with_sum(root, target):
    if root is None:
        return False
    rest = target - root.val
    if root.left is None and root.right is None:
        return rest == 0
    return path_with_sum(root.left, rest) or path_with_sum(root.right, rest)

print(path_with_sum(make_tree([5, 4, 8, 11, None, 13, 4]), 20), path_with_sum(make_tree([1, 2]), 1))
```

```text
True False
```

Why do we ask for a leaf, and not for `None`? The second example shows it: at 1, the rest is 0, and the right child is missing. But 1 is not a leaf.

If the way may begin and end anywhere (LeetCode 437, Path Sum III), take the total up to here, and a dictionary with all totals above you. This is exactly `count_sums` from lesson 10, on a tree:

```python title="paths_with_sum.py"
from structures import make_tree

def paths_with_sum(root, goal):
    seen = {0: 1}                                  # how often each total stands above us
    def walk(node, total):
        if node is None:
            return 0
        total += node.val
        count = seen.get(total - goal, 0)          # ways that end at this node
        seen[total] = seen.get(total, 0) + 1       # visible for everything below
        count += walk(node.left, total) + walk(node.right, total)
        seen[total] -= 1                           # we leave: take it out again
        return count
    return walk(root, 0)

print(paths_with_sum(make_tree([0, 5, 3]), -2))
print(paths_with_sum(make_tree([10, 5, -3, 3, 2, None, 11]), 8))
```

```text
0
2
```

Why take the total out again? Look at the first tree, a 0 with the children 5 and 3, and the goal -2. In the left branch, the total is 5. If it stayed in the dictionary, the right branch with the total 3 would find it: 3 - 5 = -2, one way! But this "way" would lead from the 5 to the 3 without the node between them. **The dictionary may only hold totals that stand above you**, never those of a branch that is finished.

### The lowest common ancestor

> Two nodes. Which is the lowest one that has both below it? A node also counts as below itself. (On LeetCode: 236, Lowest Common Ancestor of a Binary Tree. Medium.)

What must a child report? "I have found one of them", or "I have found nothing". If **both** sides report something, then the ways meet here: it is me. If only one does, pass its report on:

```algo
title Lowest common ancestor of 6 and 2
tree 3 5 1 6 2 0 8
step 6 reports: "6". 2 reports: "2". | mark green 6,2 | label 6=6 | label 2=2
step 5 gets a report from both sides. So 5 is it. It reports "5". | mark orange 5; green 6,2 | label 5=5!
step 1 found nothing, neither did 0 and 8. | mark gray 0,8,1 | label 1=nothing
step 3 gets a report from one side only and passes it on. The answer is 5. | mark orange 5; blue 3 | label 3=5 | note 5
```

```python title="lowest_common.py"
from structures import make_tree

def lowest_common(root, a, b):
    def find(node):
        if node is None or node.val in (a, b):
            return node
        left, right = find(node.left), find(node.right)
        if left and right:
            return node
        return left or right

    return find(root).val

tree = make_tree([3, 5, 1, 6, 2, 0, 8])
print(lowest_common(tree, 6, 2), lowest_common(tree, 5, 2), lowest_common(tree, 6, 8))
```

```text
5 5 3
```

The second case: 2 lies below 5. The function stops at 5 and never sees the 2. The answer is right nevertheless, because the problem promises that both exist. On LeetCode, you get nodes instead of values, then compare with `node is a or node is b`.

Git asks the same question: the newest common commit of two branches is `git merge-base`. ([Git course](/programming/git/08-merging/))

**What if one of the two may be missing?** (LeetCode 1644.) The short program stops as soon as it finds one of them, and never notices that the other one does not exist. So always visit **both** sides first, and only then look at the node itself. Count how many of the two you have seen. Only if the count is 2 at the end is the answer valid.

**And with a million questions about the same tree?** Then O(n) for each is too much. Prepare the tree once: write down for each node its depth, and its ancestor 1, 2, 4, 8, ... steps above. The ancestor 4 steps above is simply the ancestor 2 steps above the ancestor 2 steps above. This is called **binary lifting**. A question then works in two stages:

```algo
title The common ancestor of 9 and 6
tree 0 1 2 3 4 5 6 7 8 - - - - - - 9
step 9 has the depth 4, and 6 the depth 2. | mark blue 9,6
step First, the deeper one goes up to the same depth: a jump of 2. | mark blue 3,6; gray 9
step Is a jump of 2 for both possible? Both would land on 0, the same node. That may already be too high, so do not jump. | mark blue 3,6; red 0
step A jump of 1: 1 and 2 are different nodes. So jump. | mark blue 1,2; gray 3,6
step All jumps are tried. Both stand directly below the answer: their parent. | mark green 0; blue 1,2
```

```python title="many_ancestors.py"
class Ancestors:
    def __init__(self, parent):                      # parent[i] < i, and the root 0 is its own parent
        n = len(parent)
        self.depth = [0] * n
        for i in range(1, n):
            self.depth[i] = self.depth[parent[i]] + 1
        self.up = [parent]                           # up[k][i]: the ancestor 2**k steps above i
        while 2 ** len(self.up) < n:
            last = self.up[-1]
            self.up.append([last[last[i]] for i in range(n)])

    def common(self, a, b):
        if self.depth[a] < self.depth[b]:
            a, b = b, a
        for k in reversed(range(len(self.up))):      # 1. the same depth
            if self.depth[a] - 2 ** k >= self.depth[b]:
                a = self.up[k][a]
        if a == b:
            return a
        for k in reversed(range(len(self.up))):      # 2. both jump, as long as they stay different
            if self.up[k][a] != self.up[k][b]:
                a, b = self.up[k][a], self.up[k][b]
        return self.up[0][a]

t = Ancestors([0, 0, 0, 1, 1, 2, 2, 3, 3, 7])
print(t.common(9, 6), t.common(9, 8), t.common(9, 3), t.common(5, 6))
```

```text
0 3 3 2
```

**Why from the largest jump to the smallest, and each one only once?** Every distance is a sum of different powers of two: 13 = 8 + 4 + 1. If you tried the small jumps first, you would not know how many of them you need. From the large end, it is clear: could a jump of 8 have been made twice? Then the jump of 16 would have been possible just before. So each size is needed at most once, and at the end the two nodes stand as high as possible **without** meeting. One step further up is the answer.

The preparation costs O(n log n) time and memory, each question O(log n).

### Build a tree again

> Given are preorder and inorder, without duplicates. Build the tree. (On LeetCode: 105, Construct Binary Tree from Preorder and Inorder Traversal. Medium.)

Preorder `8 3 6 10`, inorder `3 6 8 10`.

- The first one in preorder is the **root**: 8.
- Find it in inorder. Everything on its left, `3 6`, is the left tree. On its right, `10`.
- Now the same for the left tree: the next one in preorder is 3. And so on.

```algo
title Preorder says WHO comes next, inorder says WHERE
tree 8
row preorder: 8 3 6 10
row inorder: 3 6 [8] 10
step The next root is 8. In inorder, 3 and 6 stand on its left, 10 on its right. | mark green 8
step First the left side: 3 6. The next root in preorder is 3. Nothing is on its left, 6 on its right. | tree 8 3 - | mark orange 8; green 3 | row preorder: 3 6 10 | row inorder: [3] 6
step Left of 3: an empty range. So None, and nobody is taken from preorder. | mark blue 3 | row preorder: 6 10 | row inorder:
step Right of 3: only 6. The next root is 6. Both sides are empty. | tree 8 3 - - 6 | mark green 6 | row inorder: [6]
step The left side of 8 is finished. Now the right side: 10. The next root in preorder is exactly the 10. | tree 8 3 10 - 6 | mark green 10 | row preorder: 10 | row inorder: [10]
```

Why is the next root always the right one? Preorder lists the **whole** left tree before the right one. We also build the whole left tree first. So both walk in step.

Two things make it quick. A dictionary says at once where each value stands in inorder. And we don't cut lists, but hand on borders:

```python title="rebuild.py"
from structures import TreeNode, tree_values

def rebuild(preorder, inorder):
    place = {value: i for i, value in enumerate(inorder)}
    roots = iter(preorder)

    def build(lo, hi):                     # the part lo to hi - 1 of inorder
        if lo == hi:
            return None
        node = TreeNode(next(roots))
        middle = place[node.val]
        node.left = build(lo, middle)      # first left, as in preorder
        node.right = build(middle + 1, hi)
        return node

    return build(0, len(inorder))

print(tree_values(rebuild([8, 3, 6, 10], [3, 6, 8, 10])))
```

```text
[8, 3, 10, None, 6]
```

With postorder and inorder (106), read postorder from the **end**, and build the right side first. From preorder and postorder alone, the tree is not always unique: if a node has only **one** child, nobody can tell whether it is the left or the right one. (It is, if each node has 0 or 2 children, LeetCode 889.)

### An answer for every node

> For **each** node of a tree: what is the sum of the distances to all others? (On LeetCode: 834, Sum of Distances in Tree. Hard. Similar: 310, Minimum Height Trees.)

One walk per node gives O(n²). But look at two neighbours: how different can their answers be? Say, I stand at the parent and take one step down to a child. All nodes **below the child** come nearer by 1. All **others** move away by 1. Nothing else changes:

```algo
title The sum of the distances moves from node to node
node a 50,0 "0"
node b 20,1 "1"
node c 80,1 "2"
node d 55,2 "3"
node e 80,2 "4"
node f 100,2 "5"
link a b
link a c
link c d
link c e
link c f
step First walk, from below to above: how many nodes lie below each one, itself included? | mark blue a,b,c,d,e,f | label a=6 b=1 c=4 d=1 e=1 f=1
step For the root, add up directly: 1 + 1 + 2 + 2 + 2 = 8. | mark green a | label a=8 b=1 c=4
step Second walk, from above to below. Step from 0 to 2: 4 nodes come nearer, 6 - 4 = 2 move away. 8 - 4 + 2 = 6. | mark blue a; green c | edge green a-c | label a=8 c=6
step From 0 to 1: 1 comes nearer, 5 move away. 8 - 1 + 5 = 12. | mark blue a; green b | edge green a-b | label a=8 b=12 c=6
step From 2 to 3: 6 - 1 + 5 = 10. The same for 4 and 5. | mark blue c; green d,e,f | label a=8 b=12 c=6 d=10 e=10 f=10 | note two walks, O(n)
```

```python title="all_sums.py"
def all_sums(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    parent, order = [-1] * n, [0]
    for node in order:                          # the list grows: parents always before children
        for other in near[node]:
            if other != parent[node]:
                parent[other] = node
                order.append(other)

    size, result = [1] * n, [0] * n
    for node in reversed(order[1:]):            # 1. from below: children before parents
        size[parent[node]] += size[node]
        result[0] += size[node]                 # each link is walked over by all nodes below it
    for node in order[1:]:                      # 2. from above
        result[node] = result[parent[node]] - size[node] + (n - size[node])
    return result

print(all_sums(6, [[0, 1], [0, 2], [2, 3], [2, 4], [2, 5]]))
```

```text
[8, 12, 6, 10, 10, 10]
```

This is called **rerooting**: every node becomes the root once, without starting anew. The general recipe:

1. **First walk, upwards:** each node collects the reports of its children, as always.
2. **Second walk, downwards:** each parent tells each child: "this is the best of everything that does **not** lie below you".

In the second walk there is one trap. "How far is it to the **farthest** node?" The parent wants to tell the child its best report. But perhaps this best report came from the child itself. So keep the **best and the second best** one. If the best one came from this child, pass on the second:

```algo
title (best, second best) in each node. Who is farthest?
node a 50,0 "0"
node b 20,1 "1"
node c 80,1 "2"
node d 60,2 "3"
node e 100,2 "4"
link a b
link a c
link c d
link c e
step First walk, from below: 2 gets the reports 1 and 1 from its children. 0 gets 1 from node 1, and 2 from node 2. | mark blue a,b,c,d,e | label a=2,1 b=0,0 c=1,1 d=0,0 e=0,0
step 0 turns to 1. Its best, 2, came from the other side. So "beyond me, it is 2", and 1 adds one step: 3. | mark blue a; green b | edge green a-b | label a=2,1 b=3,0 c=1,1 d=0,0 e=0,0
step 0 turns to 2. Its best, 2, came from 2 itself! That way would go down and up again. So it passes on the second best, 1. Plus one step: 2. | mark orange a; green c | edge orange a-c | label a=2,1 b=3,0 c=2,1 d=0,0 e=0,0
step 2 turns to its children: its best is 2, and it came from above. Plus one step: 3 for both. | mark blue c; green d,e | edge green c-d c-e | label a=2,1 b=3,0 c=2,1 d=3,0 e=3,0 | note farthest: 2 3 2 3 3
```

In the program, `offer(node, length)` puts a new report into the pair, and keeps the two largest. The last line of the second walk says: did the parent's best come from me? Then take its second best, otherwise its best, and add one step. (And if **two** children gave the same best report? Then second and best are equal, and it does not matter which one is passed on.)

```python title="all_farthest.py"
def all_farthest(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    parent, order = [-1] * n, [0]
    for node in order:
        for other in near[node]:
            if other != parent[node]:
                parent[other] = node
                order.append(other)

    best = [[0, 0] for _ in range(n)]           # the two longest ways, in different directions
    def offer(node, length):
        best[node] = sorted(best[node] + [length])[1:]

    for node in reversed(order[1:]):
        offer(parent[node], best[node][1] + 1)
    for node in order[1:]:
        second, first = best[parent[node]]
        from_me = best[node][1] + 1             # my own report to the parent
        offer(node, (second if from_me == first else first) + 1)
    return [first for _, first in best]

print(all_farthest(6, [[0, 1], [0, 2], [2, 3], [2, 4], [2, 5]]))
```

```text
[2, 3, 2, 3, 3, 3]
```

**The signal:** a tree, and "for every node" or "which node is the best place for ...". One root is easy, all of them would be n times the work.

## Worked example

**Problem: Cameras.** Put cameras on nodes. A camera watches its node, its parent, and its children. How few cameras are enough to watch all nodes? (On LeetCode: 968, Binary Tree Cameras. Hard.)

1. **By hand:** root 0, child 0, two children below: one camera on the middle one is enough.
2. **From where?** A camera on a leaf is a waste: its parent would watch the leaf as well, and more. So begin at the bottom, and put cameras as high as possible.
3. **What must a child tell me?** One of three things: "I am **not watched**", "I am watched", or "I **have** a camera".
4. **What do I do?**
   - One child is not watched: I must take a camera.
   - Otherwise, one child has a camera: I am watched.
   - Otherwise (both are watched, without cameras): I am not watched. My parent shall do it.
   - A missing child counts as "watched": it needs nothing and gives nothing.
5. **At the end:** if the root is not watched, it needs one of its own.

```python title="cameras.py"
from structures import make_tree

def cameras(root):
    count = 0
    def report(node):
        nonlocal count
        if node is None:
            return "watched"
        reports = {report(node.left), report(node.right)}
        if "not watched" in reports:
            count += 1
            return "camera"
        return "watched" if "camera" in reports else "not watched"

    if report(root) == "not watched":
        count += 1
    return count

print(cameras(make_tree([0, 0, None, 0, 0])), cameras(make_tree([0])))
```

```text
1 1
```

6. **Cost:** O(n).

It is again only "what must my children tell me?" This time, three words were enough. In lesson 37, the reports become numbers, and the same thing is called "dynamic programming on trees".

## For the second visit

### Any fixed jump can be doubled

Binary lifting is not about trees. It works whenever each place has exactly **one** "next": `jump[k][i] = jump[k - 1][jump[k - 1][i]]`. Two jumps of 4 are a jump of 8.

> A round fence with n posts. Each painter covers a fixed range `(start, length)`. How few painters cover the whole ring?

In a row, this is greedy: from the first gap, always take the one who reaches farthest ([lesson 33](/programming/dsa/33-greedy/)). In a ring, there is no first gap, and a beginning chosen by chance can cost one painter too many. So test **all** beginnings. For each place i, "the farthest reach of all painters who cover i" is a fixed next. Write the ring twice, double the jumps, and ask from each beginning how many jumps are needed for a whole round.

The table `reach` is made in two walks. Here for n = 6 and the painters (0, 3), (2, 3), (4, 3), written twice:

```algo
title How far can I get with ONE painter who covers place i?
grid 0 1 2 3 4 5 6 7 8 9 10 11 12 / 3 1 5 3 7 5 9 7 11 9 12 11 12 / _ _ _ _ _ _ _ _ _ _ _ _ _
names place first_walk second_walk
step First walk: only the place where a painter begins knows of them. From 0 to 3, from 2 to 5, from 4 to 7. All others get no further than themselves. | mark blue 1:0,1:2,1:4,1:6,1:8,1:10
step Second walk: place 1 is covered by the painter who began at 0 and reaches 3. So each place takes over the value of its left neighbour if it is larger. | set 2:0=3 2:1=3 2:2=5 2:3=5 2:4=7 2:5=7 2:6=9 2:7=9 2:8=11 2:9=11 2:10=12 2:11=12 2:12=12 | mark green 2:1,2:3,2:5,2:7,2:9,2:11
step Begin at 0: jump to 3, from there to 5, from there to 7. That is at least 0 + 6, once round. Three painters. | mark orange 2:0,2:3,2:5; green 0:7 | note 3
```

```python title="cover_ring.py"
def cover_ring(n, painters):
    reach = list(range(2 * n + 1))                       # nobody: no progress
    for start, length in painters:
        for s in (start, start + n):
            if s <= 2 * n:
                reach[s] = max(reach[s], min(2 * n, s + length))
    for i in range(1, 2 * n + 1):                        # whoever began earlier may reach further
        reach[i] = max(reach[i], reach[i - 1])
    jump = [reach]
    while 2 ** len(jump) < n:
        last = jump[-1]
        jump.append([last[last[i]] for i in range(2 * n + 1)])

    best = float("inf")
    for i in range(n):
        place, used = i, 1
        for k in reversed(range(len(jump))):             # as many jumps as possible WITHOUT arriving
            if jump[k][place] < i + n:
                place, used = jump[k][place], used + 2 ** k
        if reach[place] >= i + n:                        # one more arrives
            best = min(best, used)
    return best if best < float("inf") else -1

print(cover_ring(6, [(0, 3), (2, 3), (4, 3)]), cover_ring(6, [(5, 4), (3, 2)]), cover_ring(6, [(0, 3)]))
```

```text
3 2 -1
```

It is the same "from the largest to the smallest" as with the ancestors, and "one more step is the answer". **The signal:** each place has a fixed next one, and many steps or many questions. (The same trick cuts a [circle into groups](/programming/dsa/17-search-the-answer/#cutting-a-circle).)

### A subtree becomes a range

> A company is a tree. Again and again: "add 5 to the whole department of x", "what is the total of the department of x?"

Trees are awkward, and lists are easy. So number the nodes in the order in which a DFS **enters** them. Then something wonderful happens: all nodes below x get numbers **directly behind x**, without a gap, because the DFS does not leave the subtree before it is finished.

```algo
title Number on entering. The subtree of B is one block
node a 45,0 "A 0"
node b 20,1 "B 1"
node c 75,1 "C 4"
node d 5,2 "D 2"
node e 35,2 "E 3"
node f 75,2 "F 5"
link a b
link a c
link b d
link b e
link c f
step The DFS enters A, B, D, E, C, F. They get the numbers 0 to 5. | mark blue a,b,d,e,c,f
step Below B lie D and E. B has the number 1, and there are 3 nodes in its subtree. | mark green b,d,e
step So the subtree of B is the range from 1 to 1 + 3 - 1 = 3. | mark green b,d,e | note a question about a tree is now a question about a range
```

With a DFS, that is one counter: `first[node]` is the counter on entering, and when leaving the node, the counter shows the first number behind its subtree. But if the tree is given as a list of parents, and each parent has a smaller number than its children, it works without recursion. First count from the back how large each subtree is. Then every node hands out numbers from the front: each child gets a whole **block**, as large as its subtree, and the next child gets the block behind it.

```python title="subtree_ranges.py"
def subtree_ranges(parent):
    """parent[i] < i, and parent[0] is -1. For each node: its first number, and the first one behind it."""
    n = len(parent)
    size = [1] * n
    for i in range(n - 1, 0, -1):                    # children first
        size[parent[i]] += size[i]
    first, free = [0] * n, [1] * n                   # free[i]: the next free number below i
    for i in range(1, n):
        p = parent[i]
        first[i] = free[p]
        free[p] += size[i]                           # this child takes a whole block
        free[i] = first[i] + 1
    return [(first[i], first[i] + size[i]) for i in range(n)]

ranges = subtree_ranges([-1, 0, 0, 1, 1, 2])         # A B C D E F
print(ranges)
a, b = ranges[1], ranges[4]
print(a[0] <= b[0] < a[1])                           # is B above E?
```

```text
[(0, 6), (1, 4), (4, 6), (2, 3), (3, 4), (5, 6)]
True
```

What you gain:

- **The sum of a subtree** is the sum of a range: prefix sums if nothing changes, a [Fenwick or segment tree](/programming/dsa/41-range-trees/) if it does. O(log n) in place of walking through the department.
- **"Is x above y?"** in O(1): the number of y lies in the range of x.

- **The common ancestor of many nodes** is the common ancestor of only two of them: the one with the smallest number and the one with the largest. All others lie between them.

If links of the tree itself change, the numbers are no longer right. (This is called an *Euler tour*.)

### If a camera sees k links far

In the [worked example](#worked-example), a camera saw only its neighbours, and three words were enough as a report. If it sees k links far, three words are no longer enough, but two numbers are:

- `near`: how far is it to the nearest camera below me?
- `far`: how far is it to the farthest node below me (or me myself) that nobody sees yet? -1 means: all are seen.

A missing child reports "no camera, nothing unseen": (infinite, -1). One level higher, both numbers grow by 1. For the node itself, this fits without an extra line: -1 + 1 = 0, "I myself am not seen yet, at a distance of 0". Then there are three cases:

1. `near + far <= k`: the camera down there also sees the farthest unseen node, by way of me. So everything is seen: (near, -1).
2. `far == k`: one level higher would be too late. Build a camera **here**: (0, -1).
3. Otherwise, wait and pass on both numbers.

```python title="cameras_far.py"
from structures import make_tree

def cameras_far(root, k):
    count = 0
    def report(node):
        nonlocal count
        if node is None:
            return float("inf"), -1
        a, b = report(node.left), report(node.right)
        near = min(a[0], b[0]) + 1
        far = max(a[1], b[1]) + 1
        if near + far <= k:
            return near, -1
        if far == k:
            count += 1
            return 0, -1
        return near, far

    if report(root)[1] >= 0:                 # something is left over at the top
        count += 1
    return count

chain = make_tree([1, 2, None, 3, None, 4, None, 5, None, 6])
print(cameras_far(chain, 1), cameras_far(chain, 2), cameras_far(make_tree([0]), 2))
```

```text
2 2 1
```

A chain of six nodes: with k = 2, the first camera is built two levels above the lowest node, and sees five of them. The root needs a second one.

## Demo lab

1. Solve `is_balanced`, `longest_way` and `lowest_common` with the judge.
2. Write a slow `is_balanced` that calls `height` at each node. Count the calls of `height` for a perfect tree with 1,023 nodes, and for a chain with 500.
3. Remove `nonlocal` from `longest_way`. Read the error message, so that you recognise it next time.

<details>
<summary>What you should see</summary>

```python title="count_calls.py"
from structures import make_tree

calls = 0
def height(node):
    global calls
    calls += 1
    return 0 if node is None else max(height(node.left), height(node.right)) + 1

def slow(node):
    if node is None:
        return True
    a, b = height(node.left), height(node.right)
    x, y = slow(node.left), slow(node.right)
    return abs(a - b) <= 1 and x and y

slow(make_tree(list(range(1023))))
print("perfect tree, 1023 nodes:", calls)
calls = 0
slow(make_tree([0] + [x for i in range(499) for x in (i, None)]))
print("chain, 500 nodes:", calls)
```

```text
perfect tree, 1023 nodes: 18434
chain, 500 nodes: 250500
```

For the perfect tree it is about n log n, for the chain about n². The version with one report needs one call per place.

Step 3: `UnboundLocalError: cannot access local variable 'best' where it is not associated with a value`.

</details>

## Exercises

**Recall**

1. Which two questions do you ask in each tree problem?
2. What does a node know in "longest way", and what does it report?
3. Why is `max(report, 0)` used in the best path?

**Apply**

4. **Easy: A way with a sum.** `python3 judge.py path_with_sum`.
5. **Medium: Build again.** `python3 judge.py rebuild`.
6. Return **all** ways from the root to a leaf, as texts such as `"1->2->5"`. (On LeetCode: 257. Easy.)

**Troubleshoot**

7. `best_path` returns 0 for the tree `[-3]`. What is wrong?
8. A colleague reports `a + b + 1` upwards in `longest_way`. Which shape of "way" do they allow by mistake?
9. In `rebuild`, somebody exchanges the lines for left and right. What happens?

**Design**

10. A tree of departments with costs at each node. For each department you want: the total, and the name of the most expensive one below it. What does each node report?
11. A thousand questions about the lowest common ancestor, for the same tree with a million nodes. How do you prepare it?
12. The tree is 100,000 nodes deep. Which of your solutions crash in Python, and what do you do?

<details>
<summary>Solutions</summary>

1. What must my children tell me? What must I tell them?
2. It knows left + right. It reports the larger one plus 1.
3. A side with a negative sum would make the path worse, so it is better to leave it out.
4. See [A way with a certain sum](#a-way-with-a-certain-sum).
5. See [Build a tree again](#build-a-tree-again).
6. Hand down the way until here:

   ```python title="all_ways.py"
   from structures import make_tree

   def all_ways(root):
       result = []
       def walk(node, way):
           if node is None:
               return
           way = way + [str(node.val)]
           if not node.left and not node.right:
               result.append("->".join(way))
           walk(node.left, way)
           walk(node.right, way)
       walk(root, [])
       return result

   print(all_ways(make_tree([1, 2, 3, None, 5])))
   ```

   ```text
   ['1->2->5', '1->3']
   ```

   `way + [...]` makes a new list. With `way.append(...)`, all branches would share one list, and you would have to take the value out again afterwards. That is the beginning of lesson 32.

7. `best` begins with 0 instead of minus infinity.
8. A fork: down on both sides and also up to the parent. This is no way, because the node would be used twice.
9. The left tree would get the roots that belong to the right one. In preorder, the left ones come first. The result is wrong, or `next` finds nothing more.
10. Three things: the total, the name of the most expensive one, and its cost: `return total, name, cost`. The parent compares both sides and itself.
11. Store the depth of each node, and its ancestor 1, 2, 4, 8, ... steps above ("binary lifting"). For a question, first bring the deeper node up to the depth of the other one: 13 steps are the jumps 8 + 4 + 1. Then let both jump together, from the largest jump to the smallest, but only if they land on **different** nodes. At the end, both stand directly below the common ancestor. So each question takes O(log n) jumps instead of a walk through a million nodes. The preparation costs O(n log n).
12. All with recursion. Use a stack of your own. Each node comes to the top **twice**: the first time, put it back with a tick, and its children on top of it. The second time, both children are finished, and you can combine their answers:

    ```python title="height_loop.py"
    from structures import make_tree

    def height_loop(root):
        heights = {None: 0}
        stack = [(root, False)]
        while stack:
            node, children_done = stack.pop()
            if node is None:
                continue
            if children_done:
                heights[node] = 1 + max(heights[node.left], heights[node.right])
            else:
                stack.append((node, True))
                stack.append((node.left, False))
                stack.append((node.right, False))
        return heights[root]

    print(height_loop(make_tree([8, 3, 10, 1, 6, None, 14])))
    ```

    ```text
    3
    ```

    `heights` holds what a recursive call would have returned. Every postorder function of this page can be rewritten like this. Or raise the limit with `sys.setrecursionlimit`, which only helps as long as the memory for the calls is enough.

</details>

## Break-fix scenario

Time limit: 10 minutes. The longest way of `[1, 2, 3, 4, 5]` is 3, and the program says so. For `[1, 2, None, 3, 4, 5, None, None, 6]`, it says 3 instead of 4.

```python title="broken.py"
def longest_way(root):
    def height(node):
        if node is None:
            return 0
        return max(height(node.left), height(node.right)) + 1

    if root is None:
        return 0
    return height(root.left) + height(root.right)
```

Test it with `python3 judge.py longest_way broken/21.py`. Draw the second tree. Where is the highest point of the longest way?

<details>
<summary>Solution</summary>

The program looks only at ways **through the root**. In the second tree, the highest point is node 2. So each node must be asked, not only the root.

You could call the function for each node: correct, but O(n²) for a chain. Better: keep `best` in the same walk that calculates the heights.

The example in the problem's text happened to have its longest way through the root. This is the case in many examples. "Need not go through the root" is in the text because somebody is meant to miss it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which two directions can information take in a tree walk?
+ Up with `return`, down as an argument
- Left and right
- In and out of the queue

? In "good nodes", what is handed down?
- The number of good nodes
+ The largest value on the way so far
- The height

? The heights left and right are 4 and 1. How long is the way through this node, in links? Type the number.
= 5

? And which height does this node report to its parent? Type the number.
= 5
! max(4, 1) + 1.

? Best path: the left side reports -5, the right one 8, the node has 2. What does the node report? Type the number.
= 10
! The left side is left out. 2 + 8.

? Why does `best` start with minus infinity in the best path?
+ All values may be negative
- To make it faster
- Because the tree may be empty

? In "lowest common ancestor", both sides report something. What is the answer?
+ The current node
- The left report
- The root

? What is the first value of the preorder?
+ The root
- The smallest value
- The leftmost leaf

? Preorder is `2 1 3`, inorder is `1 2 3`. What is the right child of the root? Type the number.
= 3

? What does `nonlocal best` do?
- It makes a new variable
+ It lets the inner function change the variable of the outer one
- It makes the variable visible in all files
```

## Common mistakes

- **Reporting upwards what one only knows** (both sides instead of one).
- **Looking only at the root**, although the best answer can be anywhere.
- **Calling `height` inside a walk:** O(n²).
- **Beginning with 0** where negative values are possible.
- **Sharing one list between branches** without taking the value out again.

## In production

- **Sums in hierarchies:** costs, sizes, head counts. One walk from below.
- **`git merge-base`** finds the common ancestor of two branches. Commits can have several parents, so it is a graph and not a tree.
- **Permissions** are handed down: a directory inherits from its parent. "Which is the nearest rule above me?" is the downward form.
- **React and other tools for user interfaces** compare two trees and change only what is different.

## The same idea in other languages

- **[Go](/programming/go/04-functions/):** a function inside a function must be declared first: `var walk func(*Node) int`. It can change `best` without a special word.
- **[Rust](/programming/rust/16-collections/):** pass `&mut best` as an argument, or return a pair.
- **Java:** a field of the class, or an `int[1]`, because a lambda can't change a local variable.

## Oral questions

1. *How do you approach a tree problem that you have never seen?* Strong answer: what do I need from the children, what must I tell them, what for nothing, then combine. ([Two questions](#two-questions-for-every-tree-problem))
2. *Explain the longest way.* Strong answer: highest point, know versus report, one walk. ([Longest way](#longest-way-report-and-answer-differ))
3. *What changes for the best path sum?* Strong answer: 0 for negative sides, begin with minus infinity. ([The best path](#the-best-path))
4. *Find the lowest common ancestor.* Strong answer: reports from both sides, one is the ancestor of the other, both must exist. ([The lowest common ancestor](#the-lowest-common-ancestor))
5. *Why can a tree be built from preorder and inorder?* Strong answer: root first, inorder splits; dictionary and borders for O(n); duplicates break it. ([Build a tree again](#build-a-tree-again))

## Cheat sheet

| Problem | Up | Beside or down |
| --- | --- | --- |
| Balanced | Height, or -1 | |
| Longest way | `max(a, b) + 1` | `best = max(best, a + b)` |
| Best path | `val + max(a, b)`, with `max(.., 0)` | `best = max(best, a + val + b)` |
| Way with a sum | True or False | Down: what is still missing |
| Good nodes | Number | Down: largest value until here |
| Common ancestor | Found node or nothing | |
| Build again | Node | `place` dictionary, borders, `iter(preorder)` |
| Cost | O(n) time, O(height) space | |

## Primary sources

- [Python: the `nonlocal` statement](https://docs.python.org/3/reference/simple_stmts.html#the-nonlocal-statement)
- [cp-algorithms: lowest common ancestor](https://cp-algorithms.com/graph/lca.html)
- [`git merge-base`](https://git-scm.com/docs/git-merge-base)

```next
You ask two questions, and even "hard" tree problems become ten lines.
Until now, the values lay in the tree anyhow. The guest takes the cards from the menu, 63 dishes, and lays them out in the shape of a tree. "Left everything that is cheaper, right everything that is more expensive. At **each** node. Now find me something for exactly 7.40. You have six looks."
/programming/dsa/22-binary-search-trees/ | Binary search trees
```
