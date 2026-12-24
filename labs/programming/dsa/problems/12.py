def _vals(r, low=0, high=7, a=0, b=9):
    return [r.randint(a, b) for _ in range(r.randint(low, high))]

P("turn_list", "def turn_list(head):",
  "head is the first node of a linked list, or None. Turn the list around by changing the links. Return the new first node.",
  [(([1, 2, 3],), [3, 2, 1]), (([],), []), (([5],), [5])],
  small=lambda r: (_vals(r),), big=lambda r: (list(range(100_000)),), takes=("list",), gives="list")

P("middle_value", "def middle_value(head):",
  "Return the value of the middle node of a linked list. If there are two middles, return the second one. The list has at least one node. Walk through it only once.",
  [(([1, 2, 3, 4, 5],), 3), (([1, 2, 3, 4],), 3), (([9],), 9)],
  small=lambda r: (_vals(r, 1),), big=lambda r: (list(range(200_000)),), takes=("list",))

P("merge_lists", "def merge_lists(a, b):",
  "a and b are the first nodes of two sorted linked lists, or None. Join their nodes to one sorted list and return its first node.",
  [(([1, 4, 7], [2, 9]), [1, 2, 4, 7, 9]), (([], []), []), (([], [0]), [0])],
  small=lambda r: (sorted(_vals(r)), sorted(_vals(r))), big=lambda r: (list(range(0, 200_000, 2)), list(range(1, 200_000, 2))),
  takes=("list", "list"), gives="list")

P("remove_from_end", "def remove_from_end(head, n):",
  "Remove the n-th node from the end of a linked list (n = 1 is the last one) and return the first node. n is at least 1 and at most the length. Walk through the list only once.",
  [(([1, 2, 3, 4, 5], 2), [1, 2, 3, 5]), (([1], 1), []), (([1, 2], 2), [2])],
  small=lambda r: (lambda a: (a, r.randint(1, len(a))))(_vals(r, 1)), big=lambda r: (list(range(100_000)), 50_000),
  takes=("list", None), gives="list")

P("mirror_list", "def mirror_list(head):",
  "Return True if the values of a linked list read the same from both sides. Use O(1) extra memory. You may change the list.",
  [(([1, 2, 2, 1],), True), (([1, 2],), False), (([],), True), (([1, 2, 1],), True)],
  small=lambda r: (_vals(r, 0, 5, 0, 1),), big=lambda r: ([1] * 100_001,), takes=("list",))

P("turn_part", "def turn_part(head, left, right):",
  "Turn only the nodes number left to right around (counted from 1, both included). Return the first node. 1 <= left <= right <= length.",
  [(([1, 2, 3, 4, 5], 2, 4), [1, 4, 3, 2, 5]), (([5], 1, 1), [5]), (([1, 2], 1, 2), [2, 1])],
  small=lambda r: (lambda a: (a, *sorted((r.randint(1, len(a)), r.randint(1, len(a))))))(_vals(r, 1)), big=lambda r: (list(range(100_000)), 2, 99_999),
  takes=("list", None, None), gives="list")
