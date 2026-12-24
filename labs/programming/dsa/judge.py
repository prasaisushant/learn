#!/usr/bin/env python3
"""A small judge in the style of LeetCode. It needs only Python 3.12 or newer, on Linux or macOS.

    python3 judge.py list                 all problems
    python3 judge.py list 08              the problems of lesson 08
    python3 judge.py new pair_with_sum    write an empty solution to ~/dsa/pair_with_sum.py
    python3 judge.py pair_with_sum        test ~/dsa/pair_with_sum.py
    python3 judge.py pair_with_sum FILE   test another file
"""
import contextlib
import copy
import importlib.util
import inspect
import io
import pathlib
import random
import signal
import sys
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
WORK = pathlib.Path.home() / "dsa"
sys.path.insert(0, str(HERE))
sys.setrecursionlimit(20_000)

import structures  # noqa: E402

PROBLEMS = {}


class CountedList(list):
    """A list that counts how many of its places are read."""

    reads = 0

    def _count(self, n):
        CountedList.reads += n

    def __getitem__(self, i):
        self._count(len(range(*i.indices(len(self)))) if isinstance(i, slice) else 1)
        return super().__getitem__(i)

    def __iter__(self):
        for value in super().__iter__():
            CountedList.reads += 1
            yield value

    def __reversed__(self):
        for value in super().__reversed__():
            CountedList.reads += 1
            yield value

    def __contains__(self, value):
        self._count(len(self))
        return super().__contains__(value)

    def index(self, *values):
        self._count(len(self))
        return super().index(*values)

    def count(self, value):
        self._count(len(self))
        return super().count(value)

    def __add__(self, other):
        self._count(len(self))
        return super().__add__(other)

    def copy(self):
        self._count(len(self))
        return super().copy()


def counted(value):
    return CountedList(map(counted, value)) if isinstance(value, list) else value


class Problem:
    """One problem: its first line, its text, and how to make tests for it.

    examples  pairs of arguments and the expected answer
    small     a function that makes one small random test
    big       a function that makes one large test, to measure the time
    seconds   the time limit for one large test
    takes     the kind of each argument: None, "list" (linked) or "tree"
    gives     the kind of the answer
    inplace   the function returns nothing and changes this argument
    accept    accept(arguments, answer, expected), if several answers are right
    design    the solution is a class, and a test is a list of calls
    reads     in a large test, at most this many places of the lists may be read
    """

    def __init__(self, lesson, name, head, text, examples, small=None, big=None, seconds=2.0,
                 takes=(), gives=None, inplace=None, accept=None, design=False, rounds=200, reads=None):
        self.lesson, self.name, self.head, self.text = lesson, name, head, text
        self.examples, self.small, self.big, self.seconds = examples, small, big, seconds
        self.takes, self.gives, self.inplace = takes, gives, inplace
        self.accept, self.design, self.rounds, self.reads = accept, design, rounds, reads
        if name in PROBLEMS:
            raise ValueError(f"two problems are called {name}")
        PROBLEMS[name] = self

    def call(self, solution, arguments):
        """Run the solution on a copy of the arguments. Return a plain answer and the seconds."""
        arguments = copy.deepcopy(arguments)
        if self.design:
            started = time.perf_counter()
            answers, thing = [], None
            for method, values in arguments:
                if thing is None:
                    thing = solution(*values)
                    answers.append(None)
                else:
                    answers.append(getattr(thing, method)(*values))
            return answers, time.perf_counter() - started
        ready = list(arguments)
        for i, kind in enumerate(self.takes):
            if kind == "list":
                ready[i] = structures.make_list(ready[i])
            elif kind == "lists":
                ready[i] = [structures.make_list(values) for values in ready[i]]
            elif kind == "tree":
                ready[i] = structures.make_tree(ready[i])
        if self.reads:
            ready = [counted(value) for value in ready]
        CountedList.reads = 0
        started = time.perf_counter()
        answer = solution(*ready)
        took = time.perf_counter() - started
        if self.inplace is not None:
            answer = ready[self.inplace]
        if self.gives == "list":
            answer = structures.list_values(answer)
        elif self.gives == "tree":
            answer = structures.tree_values(answer)
        return answer, took

    def right(self, arguments, answer, expected):
        if self.accept:
            return self.accept(arguments, answer, expected)
        if isinstance(expected, float) and isinstance(answer, (int, float)):
            return abs(answer - expected) <= 1e-6 * max(1.0, abs(expected))
        if isinstance(expected, bool) or isinstance(answer, bool):
            return answer is expected
        return answer == expected


def load_problems():
    for path in sorted((HERE / "problems").glob("[0-9]*.py")):
        lesson = path.stem[:2]
        space = {"P": lambda *a, _n=lesson, **k: Problem(_n, *a, **k), "random": random, "structures": structures}
        exec(compile(path.read_text(), str(path), "exec"), space)


def load_solution(problem, path):
    spec = importlib.util.spec_from_file_location("solution", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, problem.name):
        raise SystemExit(f"{path} has no {'class' if problem.design else 'function'} called {problem.name}")
    return getattr(module, problem.name)


class TooSlow(BaseException):
    pass


def alarm(signum, frame):
    raise TooSlow


def show(value, room=300):
    text = repr(value)
    return text if len(text) <= room else f"{text[:room]} ... ({len(text)} characters)"


def show_input(problem, arguments):
    if problem.design:
        return "\n".join(f"           {m}({', '.join(show(v, 60) for v in values)})" for m, values in arguments[:12])
    names = list(inspect.signature(load_stub(problem)).parameters)
    return "\n".join(f"  {name} = {show(value)}" for name, value in zip(names, arguments))


def load_stub(problem):
    space = {"ListNode": structures.ListNode, "TreeNode": structures.TreeNode}
    exec(problem.head + "\n    pass", space)
    return space[problem.name]


def tests(problem):
    """Yield (label, arguments, expected or None, limit)."""
    for arguments, expected in problem.examples:
        yield "example", arguments, (expected,), problem.seconds
    numbers = random.Random(problem.name)
    if problem.small:
        for _ in range(problem.rounds):
            yield "small", problem.small(numbers), None, problem.seconds
    if problem.big:
        for _ in range(3):
            yield "large", problem.big(numbers), None, problem.seconds


def judge(problem, path):
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        solution = load_solution(problem, path)
    reference = load_solution(problem, HERE / "solutions" / f"{problem.name}.py")
    signal.signal(signal.SIGALRM, alarm)
    slowest, done = 0.0, 0
    for label, arguments, expected, limit in tests(problem):
        expected = expected[0] if expected else problem.call(reference, arguments)[0]
        try:
            signal.setitimer(signal.ITIMER_REAL, limit)
            with contextlib.redirect_stdout(printed):
                answer, took = problem.call(solution, arguments)
            signal.setitimer(signal.ITIMER_REAL, 0)
        except TooSlow:
            print(f"Time limit exceeded: test {done + 1} ({label}) took more than {limit:g} seconds")
            if label != "large":
                print(show_input(problem, arguments))
            else:
                print("  The answers were right so far, but the way is too slow for large input.")
            return False
        except Exception as error:
            signal.setitimer(signal.ITIMER_REAL, 0)
            print(f"Runtime error in test {done + 1} ({label}): {type(error).__name__}: {show(str(error))}")
            for frame in traceback.extract_tb(error.__traceback__)[-6:]:
                if frame.filename == str(path):
                    print(f"  line {frame.lineno}: {frame.line}")
            print(show_input(problem, arguments))
            return False
        if not problem.right(arguments, answer, expected):
            print(f"Wrong answer in test {done + 1} ({label})")
            print(show_input(problem, arguments))
            print(f"  expected: {show(expected)}\n  got:      {show(answer)}")
            return False
        if label == "large" and problem.reads and CountedList.reads > problem.reads:
            print(f"Too many reads in test {done + 1} (large): {CountedList.reads:,} places of the list were read, {problem.reads:,} are allowed")
            print("  The answer was right, but the way looks at too much.")
            return False
        slowest = max(slowest, took)
        done += 1
    print(f"Accepted: {done} of {done} tests, the slowest took {slowest * 1000:.0f} ms")
    return True


def main(arguments):
    load_problems()
    if not arguments or arguments[0] in ("-h", "--help"):
        raise SystemExit(__doc__.strip())
    if arguments[0] == "list":
        for problem in PROBLEMS.values():
            if len(arguments) < 2 or problem.lesson == arguments[1].zfill(2):
                print(f"{problem.lesson}  {problem.name}")
        return
    new = arguments[0] == "new"
    name = arguments[1] if new and len(arguments) > 1 else arguments[0]
    if name not in PROBLEMS:
        near = [n for n in PROBLEMS if name.split("_")[0] in n]
        raise SystemExit(f"No problem is called {name}. " + (f"Do you mean: {', '.join(near)}?" if near else "Try: python3 judge.py list"))
    problem = PROBLEMS[name]
    path = pathlib.Path(arguments[1]).resolve() if not new and len(arguments) > 1 else WORK / f"{name}.py"
    if new:
        if path.exists():
            raise SystemExit(f"{path} exists already, so nothing was changed")
        WORK.mkdir(exist_ok=True)
        kinds = [k for k in ("ListNode", "TreeNode") if k.replace("Node", "").lower() in str(problem.takes) + str(problem.gives)]
        start = f"from structures import {', '.join(kinds)}\n\n\n" if kinds else ""
        lines = problem.text if len(problem.text) < 90 else problem.text.replace(". ", ".\n    ")
        path.write_text(f'{start}{problem.head}\n    """{lines}"""\n' + ("" if problem.design else "    \n"))
        print(f"Wrote {path}")
        return
    if not path.is_file():
        raise SystemExit(f"{path} does not exist. Make it with: python3 judge.py new {name}")
    sys.exit(not judge(problem, path))


if __name__ == "__main__":
    main(sys.argv[1:])
