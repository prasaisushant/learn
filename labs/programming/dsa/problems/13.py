P("brackets_fit", "def brackets_fit(text):",
  "text contains only the characters ()[]{}. Return True if each bracket is closed by one of the same kind and in the right order.",
  [(("([]){}",), True), (("([)]",), False), (("",), True), (("(",), False), ((")",), False)],
  small=lambda r: ("".join(r.choice("()[]") for _ in range(r.randint(0, 6))),),
  big=lambda r: ("([" * 50_000 + "])" * 50_000,))

P("MinStack", "class MinStack:",
  "A stack with push(x), pop(), top() and smallest(). Each method takes O(1). pop returns nothing. pop, top and smallest are called only if the stack is not empty.",
  [(([("MinStack", ()), ("push", (3,)), ("push", (1,)), ("push", (1,)), ("smallest", ()), ("pop", ()), ("smallest", ()), ("pop", ()), ("smallest", ()), ("top", ())]), [None, None, None, None, 1, None, 1, None, 3, 3])],
  small=lambda r: _stack_calls(r, 12), big=lambda r: [("MinStack", ())] + [("push", (-i,)) for i in range(50_000)] + [("smallest", ()), ("pop", ())] * 49_000, design=True)

def _stack_calls(r, n):
    calls, size = [("MinStack", ())], 0
    for _ in range(n):
        if size == 0 or r.random() < .5:
            calls.append(("push", (r.randint(-3, 5),))); size += 1
        else:
            m = r.choice(["pop", "top", "smallest", "smallest"])
            calls.append((m, ())); size -= m == "pop"
    return calls

P("calculate", "def calculate(text):",
  "Calculate a text with whole numbers, + - * /, and spaces, but without brackets. * and / come before + and -. Division cuts off towards zero. The text is correct, and nobody divides by zero. Do not use eval.",
  [(("3 + 2 * 4",), 11), (("14 - 3 / 2",), 13), (("7",), 7), (("0 - 7 / 2",), -3), (("2*3*4-10/5",), 22)],
  small=lambda r: ("".join(f"{r.choice(['', ' '])}{r.randint(1, 20)}{r.choice(['', ' '])}{op}" for op in [r.choice("+-*/") for _ in range(r.randint(0, 5))]) + str(r.randint(1, 9)),),
  big=lambda r: ("+".join(["12*3"] * 40_000),))

P("unpack", "def unpack(text):",
  "3[ab] means ababab. Such pieces can be nested: 2[a3[b]] means abbbabbb. Return the unpacked text. The text is correct, and digits are used only as numbers in front of [.",
  [(("3[ab]c",), "abababc"), (("2[a3[b]]",), "abbbabbb"), (("",), ""), (("12[x]",), "x" * 12)],
  small=lambda r: (_pack(r, 0),), big=lambda r: ("1[" * 500 + "ab" * 50_000 + "]" * 500,), seconds=6)

def _pack(r, d):
    return "".join(r.choice("abc") if d > 2 or r.random() < .6 else f"{r.randint(1, 3)}[{_pack(r, d + 1)}]" for _ in range(r.randint(0, 3)))

P("clean_path", "def clean_path(path):",
  "Shorten an absolute Linux path: . means here, .. means one directory up, several slashes count as one. The result begins with /, and has no slash at the end (except / itself).",
  [(("/home//mira/./x/../logs/",), "/home/mira/logs"), (("/../",), "/"), (("/",), "/"), (("/...",), "/...")],
  small=lambda r: ("/" + "/".join(r.choice(["a", "b", ".", "..", "", "..."]) for _ in range(r.randint(0, 7))),),
  big=lambda r: ("/a/b/.." * 40_000,))
