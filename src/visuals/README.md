# Pictures in the notes

`render.mjs` turns these code blocks in Markdown into pictures and cards:

- `scene`: devices, links and arrows. With `step` lines, it becomes a story with a Next button.
- `cards`, `boxes`, `bars`: icon cards, a divided row, simple bars.
- `tree`: a tree with icons, for directories or processes. One line: `icon label | text`, two spaces more for each level.
- `guess`, `story`, `fact`, `next`: a question before the answer, the running story, a surprising fact, the end of a page.
- `route`: the overview of all pages with ticks. Ticks stay in the browser of the reader.
- `try`: a small tool (`binary`, `street`, `download`, `subnet`, `chmod`, `cron`, `load`, `exit`, `pipeline`).

```text
title What the picture shows
pc laptop 10,0 "Laptop" "192.168.1.11"
r router 90,0 "Router"
group "Your home" pc,r
pc -- r "cable"
step The laptop asks. | pc>r "Who are you?" blue | hi pc
```

A device is `name icon x,y "label" "small text" color`. `x` goes from 0 to 100, and `y` counts rows.
Links: `--` cable, `..` radio, `==` tunnel, `-x` cut. Several arrows in one step are separated by `;`.

## Data structures that change: `algo`

```text
title Binary search for 23
array 2 5 8 12 16 23 38
step Look in the middle. | at lo=0 hi=6 mid=3 | mark blue 3
step 12 is too small. Drop the left half. | at lo=4 hi=6 mid=5 | mark gray 0-3; green 5 | note found
```

The first lines draw one of these:

- `array 3 1 2`: cells with their indexes. `at i=0` puts a named arrow under a cell.
- `tree 8 3 10 - 6`: a binary tree in level order, `-` is a missing child. A second node with the same value is `#4`, its place in the order of drawing.
- `node a 0,0 "text"` and `link a b "4"` or `link a>b`: a graph or a linked list. `x` goes from 0 to 100, and `y` counts rows.
- `grid 1 0 / 0 1`, with `cols a b` and `names x y`: a table. A cell is `row:column`, an area is `0:0-1:1`.

`row stack: 1 2` adds a named row of values below. After the caption, a step can hold these parts, separated by ` | `:
`at`, `mark colour cells; colour cells`, `edge colour a-b`, `note text` (for this step only), and
`array`, `tree`, `grid`, `set 3=7`, `row`, `label a=5`, `link a>b`, `cut a>b` (these stay for the next steps).
`_` is an empty cell, and `a_b` shows as "a b".
