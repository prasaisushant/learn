def _und(r, n, m):
    out = {tuple(sorted(r.sample(range(n), 2))) for _ in range(m)} if n > 1 else set()
    l = [list(x) for x in sorted(out)]; r.shuffle(l); return l
def _dir(r, n, m):
    return [list(x) for x in {(r.randrange(n), r.randrange(n)) for _ in range(m)} if x[0] != x[1]]

P("two_teams", "def two_teams(n, dislikes):",
  "Each pair [a, b] does not want to be in the same team. Can all n people be split into two teams, so that every pair is separated? (One team may be empty.)",
  [((4, [[0, 1], [1, 2], [2, 3], [3, 0]]), True), ((3, [[0, 1], [1, 2], [2, 0]]), False), ((5, [[0, 1], [2, 3], [3, 4], [4, 2]]), False), ((1, []), True)],
  small=lambda r: (lambda n: (n, _und(r, n, r.randint(0, n))))(r.randint(1, 7)), big=lambda r: (100_000, [[i, i + 1] for i in range(99_999)]))

P("weak_links", "def weak_links(n, links):",
  "The links work in both directions. There may be two links between the same nodes: then the other one is still there if one fails. Return all links whose failure would split a connected part of it into two. Each as [smaller, larger], the list sorted.",
  [((5, [[0, 1], [1, 2], [2, 0], [1, 3], [3, 4]]), [[1, 3], [3, 4]]), ((3, [[0, 1], [1, 2], [2, 0]]), []), ((2, [[0, 1]]), [[0, 1]]), ((5, [[0, 1], [1, 2], [2, 0], [2, 3], [3, 4], [4, 2]]), []), ((3, [[0, 1], [0, 1], [1, 2]]), [[1, 2]])],
  small=lambda r: (lambda n: (n, _und(r, n, r.randint(0, n + 2)) + _und(r, n, r.randint(0, 1))))(r.randint(1, 7)), big=lambda r: (50_000, [[i, i + 1] for i in range(49_999)] + [[0, 25_000]]))

P("strong_groups", "def strong_groups(n, links):",
  "One-way links. Two nodes belong to the same strong group if each can reach the other. Return the groups, each sorted, and sorted among themselves.",
  [((5, [[0, 1], [1, 2], [2, 0], [2, 3], [3, 4]]), [[0, 1, 2], [3], [4]]), ((2, [[0, 1], [1, 0]]), [[0, 1]]), ((1, []), [[0]])],
  small=lambda r: (lambda n: (n, _dir(r, n, r.randint(0, 2 * n))))(r.randint(1, 7)), big=lambda r: (50_000, [[i, i + 1] for i in range(49_999)] + [[49_999, 10_000]]))

def _tickets(r):
    here = "A"; out = []
    for _ in range(r.randint(1, 8)):
        there = r.choice([c for c in "ABCD" if c != here]); out.append([here, there]); here = there
    r.shuffle(out); return (out, "A")

P("use_all_tickets", "def use_all_tickets(tickets, start):",
  "Each ticket [from, to] must be used exactly once. Return the row of places, beginning with start. There is always a solution. If there are several, return the one that is first in the alphabet when read as a list.",
  [(([["Bern", "Rome"], ["Oslo", "Bern"], ["Rome", "Oslo"]], "Oslo"), ["Oslo", "Bern", "Rome", "Oslo"]), (([["A", "C"], ["A", "B"], ["C", "A"]], "A"), ["A", "C", "A", "B"])],
  small=_tickets, big=lambda r: ([["A", "B"], ["B", "A"]] * 25_000, "A"))

P("largest_flow", "def largest_flow(n, pipes, source, goal):",
  "Each pipe [a, b, litres] lets at most that many litres per second flow from a to b. How much can flow from source to goal at most?",
  [((4, [[0, 1, 3], [0, 2, 2], [1, 2, 1], [1, 3, 2], [2, 3, 3]], 0, 3), 5), ((2, [], 0, 1), 0), ((2, [[0, 1, 7]], 0, 1), 7),
   ((8, [[0, 1, 1], [1, 2, 1], [2, 7, 1], [0, 3, 1], [3, 4, 1], [4, 2, 1], [1, 5, 1], [5, 6, 1], [6, 7, 1]], 0, 7), 2)],
  small=lambda r: (lambda n: (n, [[a, b, r.randint(1, 9)] for a, b in _dir(r, n, r.randint(0, 3 * n))], 0, n - 1))(r.randint(2, 6)), big=lambda r: (80, [[a, b, r.randint(1, 50)] for a, b in _dir(r, 80, 900)], 0, 79), seconds=4)
