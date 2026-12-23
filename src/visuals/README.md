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
