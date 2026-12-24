def _same(a, got, want):
    try: return sorted(map(tuple, got)) == sorted(map(tuple, want))
    except TypeError: return False
def _same_sorted(a, got, want):
    try: return sorted(tuple(sorted(x)) for x in got) == sorted(tuple(sorted(x)) for x in want)
    except TypeError: return False

P("subsets", "def subsets(nums):",
  "Return all selections of the numbers, also the empty one, in any order. nums may contain equal numbers, but no selection may be returned twice.",
  [(([1, 2, 3],), [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]), (([1, 1],), [[], [1], [1, 1]]), (([],), [[]])],
  small=lambda r: ([r.randint(0, 4) for _ in range(r.randint(0, 6))],), big=lambda r: (list(range(15)),), accept=_same_sorted)

P("orders", "def orders(nums):",
  "All numbers are different. Return all orders in which they can stand, in any order.",
  [(([1, 2, 3],), [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]), (([5],), [[5]])],
  small=lambda r: (r.sample(range(9), r.randint(1, 5)),), big=lambda r: (list(range(8)),), accept=_same)

P("pay_exactly", "def pay_exactly(prices, money):",
  "prices are different and larger than 0. Each may be used as often as you like. Return all selections whose sum is exactly money, each only once, in any order.",
  [(([2, 3, 6, 7], 7), [[2, 2, 3], [7]]), (([2], 1), []), (([2, 3, 5], 8), [[2, 2, 2, 2], [2, 3, 3], [3, 5]])],
  small=lambda r: (r.sample(range(1, 9), r.randint(1, 4)), r.randint(1, 14)), big=lambda r: ([3, 5, 7, 11, 13, 17], 80), accept=_same_sorted)

P("all_brackets", "def all_brackets(n):",
  "Return all texts with n pairs of round brackets in which every bracket fits, in any order.",
  [((3,), ["((()))", "(()())", "(())()", "()(())", "()()()"]), ((1,), ["()"]), ((0,), [""])],
  small=lambda r: (r.randint(0, 6),), big=lambda r: (10,), accept=lambda a, got, want: isinstance(got, list) and sorted(got) == sorted(want))

P("queens", "def queens(n):",
  "In how many ways can n queens be placed on a board of n x n cells so that no two are in the same row, the same column, or on the same diagonal?",
  [((4,), 2), ((1,), 1), ((2,), 0), ((6,), 4)],
  small=lambda r: (r.randint(1, 6),), big=lambda r: (8,), rounds=8)

_FULL = [[(3 * (i % 3) + i // 3 + j) % 9 + 1 for j in range(9)] for i in range(9)]
def _puzzle(r):
    m = r.sample(range(1, 10), 9); g = [[m[x - 1] for x in row] for row in _FULL]
    for i in r.sample(range(81), r.randint(5, 46)): g[i // 9][i % 9] = 0
    return (g,)
def _solved(a, got, want):
    if not isinstance(got, list) or len(got) != 9: return False
    if any(x and x != y for p, q in zip(a[0], got) for x, y in zip(p, q)): return False
    full = set(range(1, 10))
    return all(set(row) == full for row in got) and all({got[r][c] for r in range(9)} == full for c in range(9)) and all({got[y + i // 3][x + i % 3] for i in range(9)} == full for y in (0, 3, 6) for x in (0, 3, 6))

P("sudoku", "def sudoku(board):",
  "board is a table of 9 x 9 numbers, 0 is an empty cell. Fill it so that each row, each column and each of the nine 3 x 3 boxes contains 1 to 9. Return the board. There is always a solution.",
  [(([[5, 3, 0, 0, 7, 0, 0, 0, 0], [6, 0, 0, 1, 9, 5, 0, 0, 0], [0, 9, 8, 0, 0, 0, 0, 6, 0], [8, 0, 0, 0, 6, 0, 0, 0, 3], [4, 0, 0, 8, 0, 3, 0, 0, 1], [7, 0, 0, 0, 2, 0, 0, 0, 6], [0, 6, 0, 0, 0, 0, 2, 8, 0], [0, 0, 0, 4, 1, 9, 0, 0, 5], [0, 0, 0, 0, 8, 0, 0, 7, 9]],),
    [[5, 3, 4, 6, 7, 8, 9, 1, 2], [6, 7, 2, 1, 9, 5, 3, 4, 8], [1, 9, 8, 3, 4, 2, 5, 6, 7], [8, 5, 9, 7, 6, 1, 4, 2, 3], [4, 2, 6, 8, 5, 3, 7, 9, 1], [7, 1, 3, 9, 2, 4, 8, 5, 6], [9, 6, 1, 5, 3, 7, 2, 8, 4], [2, 8, 7, 4, 1, 9, 6, 3, 5], [3, 4, 5, 2, 8, 6, 1, 7, 9]])],
  small=_puzzle, big=_puzzle, accept=_solved, rounds=15, seconds=4)
