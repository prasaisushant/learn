---
title: Bytecode and the interpreter
description: From the text file to the running program. Syntax trees, bytecode, the stack machine, the adaptive interpreter, the story of the JIT, and an interpreter that you build yourself.
sidebar:
  label: Bytecode and the interpreter
  order: 33
---

*Tested with Python 3.14.6 on Linux. Names of instructions change from version to version. Time: about 100 minutes with the lab.*

```story
The coffee machine at the harbour is broken. The mechanic unscrews the front, and Mira looks inside for the first time. No magic: a pump, a pipe, a heater, and a small wheel that goes from step to step.
"I press a button that says *cappuccino*," she says. "And the machine only knows *water on* and *water off*."
You go home, and wonder what is behind the button that says `python3`.
```

```guess
? What does the processor of your computer do with the line `total = price * 2`?
- It reads the text and calculates
- Python translates it into machine code, and the processor runs that
+ It never sees it. It runs the interpreter, and that one works through a small list of steps
! The interpreter is a program written in C. Your program is only data for it, like a recipe. This is why Python is slower than C, and also why it can do so many things that C cannot.
```

## The basics first

### From the text to the steps

When you start a program, Python does two things. First, it **translates** the whole file into a list of tiny steps, the **bytecode**. Then the **interpreter** works through these steps, one after the other.

You can look at the steps, with the module `dis` ("disassemble"):

```python title="look.py"
import dis


def total(price, amount):
    return price * amount + 50


dis.dis(total)
```

```text title="Example run"
  4           RESUME                   0

  5           LOAD_FAST_BORROW_LOAD_FAST_BORROW 1 (price, amount)
              BINARY_OP                5 (*)
              LOAD_SMALL_INT          50
              BINARY_OP                0 (+)
              RETURN_VALUE
```

Read it like a recipe. The number on the left is the line in your file. Then comes the name of the step, and then its argument as a bare number. In brackets, `dis` writes what this number means.

- `RESUME` marks the beginning, and does nothing for you.
- `LOAD_FAST_BORROW_LOAD_FAST_BORROW`: take `price` and `amount`, and put both of them on the table.
- `BINARY_OP (*)`: take the two topmost things from the table, multiply them, and put the result back on it.
- `LOAD_SMALL_INT 50`: put 50 on the table.
- `BINARY_OP (+)`: take two, add, put back.
- `RETURN_VALUE`: hand over what is on top of the table.

### The table is a stack

This "table" is called a **stack**: things lie on top of each other, and you can only reach the topmost one. Let us calculate `390 * 2 + 50`:

```scene
title A calculation on the stack
s list 0,0.6 "the steps" "bytecode"
i gear 45,0.6 "interpreter" "the small wheel"
k box 100,0.6 "stack" "things on the table"
step LOAD price, LOAD amount. The stack now holds 390 and 2. | s>i "LOAD" blue ; i>k "390, 2" blue | hi k
step MULTIPLY takes both away, and puts one back. The stack holds 780. | s>i "*" orange ; i>k "780" orange | hi i
step LOAD 50. The stack holds 780 and 50. | s>i "LOAD" blue ; i>k "50" blue | hi k
step ADD takes both, and puts 830 back. RETURN hands it over. The stack is empty. | s>i "+" orange ; i>k "830" green | hi k
```

This is all there is to it. Loops are jumps in the list of steps, and a call puts the function and its arguments on the stack. You will build such a machine yourself in the lab. It has less than fifty lines.

### Where do the steps stay?

```bash
mkdir -p shop
echo 'def price(): return 390' > shop/prices.py
echo 'import shop.prices' > start.py
python3 start.py
ls shop/__pycache__
```

```text
prices.cpython-314.pyc
```

When a module is **imported**, Python saves its bytecode in `__pycache__`. Next time, it skips the translation, if the source file has not changed. This makes only the **start** faster, not the program. You may delete the directory at any time, and it does not belong in Git.

:::tip[First visit?]
You have now seen the heart of it. Do the lab if you feel like building something. "Four stations" and "The adaptive interpreter" are for all those who want to know exactly.
:::

## Why this matters

You will rarely read bytecode at work. But it answers questions about which people argue for hours:

- "Is `x += 1` one step, or can another thread come in between?" (Three steps. You know the [consequences](/programming/python/28-threads/).)
- "Is it faster to write it in one line?" (Look: the steps are the same.)
- "Why does my program say `UnboundLocalError`, although the variable exists?"
- "Can I just let customers type formulas into my program with `eval`?" (A team did. The next day, a "formula" had read the passwords of the server. After this page, you can do it safely.)

## Objectives

After this page you can:

- name the four stations from the text to the running program
- read simple bytecode, and use it to settle a question
- work with the syntax tree, and evaluate formulas safely
- explain why Python is slow, and what the interpreter does against it
- say what became of the JIT compiler
- build a stack machine and a small compiler

## Prerequisites

- [Functions](/programming/python/08-functions/), [Generators](/programming/python/12-generators/), [Objects and memory](/programming/python/32-memory/)

## Mental model

```mermaid
flowchart LR
  T["text<br/>price * 2"] -->|tokenizer| K["tokens<br/>price, *, 2"]
  K -->|parser| A["tree (AST)<br/>Multiply(price, 2)"]
  A -->|compiler| B["bytecode<br/>LOAD, LOAD, *"]
  B -->|interpreter| R["result<br/>780"]
```

The first three stations happen once, the last one each time the code runs.

## In depth

### Four stations

```python title="stations.py"
import ast
import io
import tokenize

text = "total = price * 2"

print([t.string for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.string.strip()])
print(ast.dump(ast.parse(text).body[0], indent=1))
code = compile(text, "bill.py", "exec")
print(code.co_code.hex(" ", 2))
names = {"price": 390}
exec(code, names)
print(names["total"])
```

```text title="Example run"
['total', '=', 'price', '*', '2']
Assign(
 targets=[
  Name(id='total', ctx=Store())],
 value=BinOp(
  left=Name(id='price', ctx=Load()),
  op=Mult(),
  right=Constant(value=2)))
8000 5d00 5e02 2c05 0000 0000 0000 0000 0000 7401 5201 2300
780
```

1. The **tokenizer** cuts the text into words. Here, spaces, brackets and quotes are examined.
2. The **parser** makes a tree of it, the **AST** (*abstract syntax tree*). The tree knows that `price * 2` belongs together, and is assigned to `total`. How to read it comes directly below. If this fails, you get a `SyntaxError`, **before** the first line has run.
3. The **compiler** goes through the tree and writes the steps. They are really only bytes: two per step, one for the instruction and one for its argument. The many zeros in between are free space, in which the interpreter takes notes while running. You will see below what for.
4. `exec` lets the interpreter run them, with a dictionary for the variables. Always hand over such a dictionary, and take the result out of it. In a function, an `exec` without one works on a copy, and the variables that it sets are lost.

`compile` has three arguments: the text, a file name that is only used in error messages, and the kind. `"exec"` is a whole program with any number of lines. `"eval"` is **one** expression that has a value.

**How to read the tree:**

```mermaid
flowchart TD
  A["Assign"] -->|targets| T["Name<br/>id='total'<br/>Store"]
  A -->|value| B["BinOp"]
  B -->|left| L["Name<br/>id='price'<br/>Load"]
  B -->|op| O["Mult"]
  B -->|right| C["Constant<br/>value=2"]
```

- Each box is a **node**, an object of a class in the module `ast`. The arrows are its attributes.
- `Assign` is an assignment. `targets` is a list, since `a = b = 5` has two targets.
- `BinOp` is an operation with two sides, a *binary operation*: `left`, the sign in `op`, and `right`.
- `Name` is a variable, and `Constant` a fixed value. `Store` and `Load` say whether the name is written or read.
- `ast.parse(text)` always gives a whole program. Its lines stand in the list `body`, therefore `.body[0]` for the first one. With `mode="eval"`, there is only one expression, and it stands in `.body` without a list.

The compiler already makes small improvements: `60 * 60 * 24` becomes 86400 at this point, and in `kind in {"ssd", "nvme"}`, the set is built once and not in every round. So write what is easier to read. `function.__code__.co_consts` shows these finished values. The code of inner functions is in there, too, since it is also a finished thing for the function around it.

### A decision that the compiler makes

```python title="unbound.py"
cups = 10


def sell():
    print(cups)
    cups = 9


try:
    sell()
except UnboundLocalError as error:
    print(error)
```

```text
cannot access local variable 'cups' where it is not associated with a value
```

The variable `cups` exists outside. But the compiler looks at the **whole** function before it runs, and sees an assignment. So it decides: `cups` is local here, everywhere in this function. You can see the decision in the bytecode: `LOAD_FAST` for local names, `LOAD_GLOBAL` for the others. Local names are numbered places in an array. Global ones are looked up in a dictionary.

### Frames: where am I?

For each call, there is a **frame**: the local variables, the stack, and the position in the bytecode. The list of frames is the call stack, which you know from every traceback. A frame can also be stopped, put aside, and continued later. **That is a generator**, and with it also a coroutine.

```python title="frames.py"
import sys


def who_called_me():
    frame = sys._getframe(1)
    return f"{frame.f_code.co_name} in line {frame.f_lineno}, with {frame.f_locals}"


def order(drink):
    size = "large"
    return who_called_me()


print(order("tea"))


def steps():
    yield 1
    yield 2


paused = steps()
next(paused)
print("the generator is stopped in line", paused.gi_frame.f_lineno)
```

```text
order in line 11, with {'drink': 'tea', 'size': 'large'}
the generator is stopped in line 18
```

- `sys._getframe(0)` is the frame of this function itself, `1` the one that has called it, `2` the caller of the caller.
- `f_code` is the code that is running there, with its name in `co_name` and its file in `co_filename`. `f_lineno` is the line, and `f_locals` are the local variables with their values.
- `gi_frame` is the frame of a generator. When the generator is finished, it is `None`.

Debuggers, `logging` (for the line number) and profilers are built on this. The underscore in `_getframe` is a warning: this is for tools, not for the logic of your program.

### Work with the tree

The AST is the most useful part of this page for your daily work. Ruff, mypy, Black and pytest all work with a tree. A small check that you could build into your own pipeline:

```python title="find_calls.py"
import ast

SOURCE = """
import subprocess

def backup(name):
    subprocess.run(f"tar cf {name}.tar data", shell=True)

def report():
    subprocess.run(["df", "-P"], timeout=5)
"""


def dangerous(source):
    """Yield the line of each call with shell=True."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if keyword.arg == "shell" and getattr(keyword.value, "value", None) is True:
                    yield node.lineno


print("shell=True in line", list(dangerous(SOURCE)))
```

```text
shell=True in line [5]
```

`ast.walk` visits all nodes of the tree. A text search for `shell=True` would also find comments, and would miss `shell = True`. The program that is examined is **not run**. For a call, `node.func` is what is called, `node.args` are the arguments without a name, and `node.keywords` those with one.

### Formulas from outside, safely

`eval(text)` runs any Python, so never use it with foreign text. Two safe ways:

- **`ast.literal_eval(text)`** understands only values: numbers, texts, lists, dictionaries. No names, no calls.
- **An evaluator of your own**, which knows only what is allowed, and refuses everything else:

```python title="formula.py"
import ast
import operator

ALLOWED = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
}


def evaluate(text, names):
    """Calculate a formula with + - * / and the given names. Refuse everything else."""
    def run(node):
        match node:
            case ast.Constant(value=int() | float() as value):
                return value
            case ast.Name(id=name) if name in names:
                return names[name]
            case ast.BinOp(left=left, op=op, right=right) if type(op) in ALLOWED:
                return ALLOWED[type(op)](run(left), run(right))
        raise ValueError(f"not allowed: {ast.unparse(node)}")

    return run(ast.parse(text, mode="eval").body)


print(evaluate("(price - 40) * 2", {"price": 390}))
for bad in ["__import__('os').getcwd()", "9 ** 9 ** 9", "secret"]:
    try:
        evaluate(bad, {"price": 390})
    except ValueError as error:
        print(error)
```

```text
700
not allowed: __import__('os').getcwd()
not allowed: 9 ** 9 ** 9
not allowed: secret
```

Two things in this program are new.

**The module `operator`** contains the signs as functions: `operator.add(2, 3)` is the same as `2 + 3`. A sign cannot stand in a dictionary, but a function can. `truediv` is `/`.

**`case ast.Constant(...)` is a pattern for objects.** Until now, you have compared values, lists and names with `match`. With a class name and brackets, a pattern asks two questions: "Is it an object of this class?", and "Do its attributes fit?" It creates nothing, although it looks like a call. Piece by piece:

| Pattern | Fits if | And then |
| --- | --- | --- |
| `ast.Name(id=name)` | It is a `Name` | The attribute `id` gets the name `name` |
| `int()` | It is a whole number. The empty brackets mean: any one | Nothing |
| `int() \| float()` | It is one of the two | Nothing |
| `ast.Constant(value=int() \| float() as value)` | It is a `Constant`, and its attribute `value` is a number | The number gets the name `value` |

With `if` after the pattern, you add a condition of any kind. If nothing fits, the `raise` below is reached.

**Why is it not enough to take everything dangerous away from `eval`?** Many have tried `eval(text, {"__builtins__": {}})`. But every object knows its class, every class its parents, and `object` knows all of its children: `().__class__.__base__.__subclasses__()` contains hundreds of loaded classes, and some of them lead to the operating system. All of this begins with an empty tuple.

**An allow list, not a forbidden list.** The last line of `run` refuses everything that you have not thought of. That is the difference between "I have excluded the dangerous things" and "I have allowed the harmless ones". For foreign text, also limit the length: very deeply nested brackets can bring the parser to its limits.

### Why is Python slow?

Look at `price * amount` again. The processor could multiply two numbers in less than a nanosecond. The interpreter has to

1. fetch the next step, and jump to the C code for it
2. take two objects from the stack, and look at their **types**: number, text, list? `*` means something different for each
3. find the right function, and unpack the numbers from the objects
4. calculate
5. create a **new object** for the result, with a counter and a type
6. count the old ones down, and clear them away if necessary

Of these, only step 4 is the actual work. In C, the compiler knew the types in advance, and all the rest falls away.

### The adaptive interpreter

Since version 3.11, the interpreter learns. If a step has seen whole numbers several times in a row, it **replaces itself** with a special version for whole numbers. This one only checks briefly whether it is still true, and then takes the short way:

```python title="adaptive.py"
import dis


def total(prices):
    result = 0
    for price in prices:
        result += price * 2
    return result


def steps(function):
    return [i.opname for i in dis.get_instructions(function, adaptive=True)]


before = steps(total)
for _ in range(50):
    total([390, 250, 410])
for old, new in zip(before, steps(total)):
    if old != new:
        print(f"{old:<16} -> {new}")
```

```text title="Example run"
RESUME           -> RESUME_CHECK
FOR_ITER         -> FOR_ITER_LIST
BINARY_OP        -> BINARY_OP_MULTIPLY_INT
BINARY_OP        -> BINARY_OP_ADD_INT
JUMP_BACKWARD    -> JUMP_BACKWARD_NO_JIT
```

Read `FOR_ITER_LIST` as "loop over a list", and `BINARY_OP_ADD_INT` as "add whole numbers". The first and the last line belong to the housekeeping of the interpreter, and do not matter here.

If a text comes along instead of a number, the special step falls back to the general one. From this follow two practical rules:

- **Do not mix types in the same place.** A list with only numbers is faster than one with numbers and texts.
- The steps are only replaced after some runs. So a measurement with a single run says little.

### And the JIT?

A **JIT compiler** ("just in time") goes one step further: it translates frequent parts into real machine code while the program is running. Java, JavaScript and PyPy owe their speed to it.

CPython had an **experimental** JIT, from version 3.13 to 3.15. In 3.14, it is part of some builds, but switched off. With `PYTHON_JIT=1` you can switch it on:

```bash
PYTHON_JIT=1 python3 -c "import sys; print(sys._jit.is_available(), sys._jit.is_enabled())"
```

```text title="Example run"
True True
```

In 2026, it was stopped. The Steering Council, which decides about the development of Python, asked for a detailed plan: who will maintain it, what does it bring, how do debuggers get along with it? In October 2026, the team withdrew its plan, since it did not have enough people for it. So do not expect it in the versions after 3.15, and be careful with articles that announce "Python with JIT". What remains is the adaptive interpreter, which gets a little faster with each version.

If you need real machine code, there are other ways: **PyPy**, a different Python with a mature JIT, **Numba** for functions with numbers, and extensions in C or Rust, which are the topic of the page [Beyond Python](/programming/python/35-extensions/).

### Watch the machine at work

Since version 3.12, programs can register for events of the interpreter, with `sys.monitoring`. So a coverage tool, which shows which lines have run, is only a few lines long:

```python title="covered.py"
import sys

TOOL = sys.monitoring.COVERAGE_ID
EVENTS = sys.monitoring.events
seen = set()


def discount(cents):
    if cents > 1000:
        return cents * 0.9
    return cents


def on_line(code, line):
    if code is discount.__code__:
        seen.add(line)
    return sys.monitoring.DISABLE


sys.monitoring.use_tool_id(TOOL, "mini coverage")
sys.monitoring.register_callback(TOOL, EVENTS.LINE, on_line)
sys.monitoring.set_events(TOOL, EVENTS.LINE)
discount(500)
sys.monitoring.set_events(TOOL, 0)
sys.monitoring.free_tool_id(TOOL)

lines = {line for _start, _end, line in discount.__code__.co_lines() if line} - {8}
print("lines of discount:", sorted(lines))
print("never run:        ", sorted(lines - seen))
```

```text
lines of discount: [9, 10, 11]
never run:         [10]
```

1. `use_tool_id` registers your tool under one of six numbers. `COVERAGE_ID` is the number that is meant for this kind.
2. `register_callback` says which function is called for which event. `LINE` is "a new line begins". Another useful one is `PY_START`, "a function begins".
3. `set_events` switches the events on, and with `0` off again.
4. `free_tool_id` gives the number back.

`return DISABLE` says: this place is known now, do not tell me again. So such tools hardly slow down the program. The `- {8}` takes out the line with `def` itself. The real `coverage` uses exactly this interface.

```fact
The idea is older than Python, Java and the PC.
In the 1970s, the computers of the universities were all different. Whoever wanted to bring the language Pascal to a new machine had to write a whole compiler. So a group in Zurich let the compiler write steps for a machine that did not exist at all: a simple stack machine. For a new computer, you only had to write a small program that plays this machine. The steps were called "p-code". Python does the same today, on everything from a watch to a supercomputer.
```

## Worked example

**Question:** a colleague says: "In a hot loop, copy `math.sqrt` into a local variable first, then it is faster." Another one: "That was only true in the past." Who is right?

1. **Look at the steps:** what is different?
2. **Measure it,** since steps alone do not give a time.

```python title="hot_loop.py"
import dis
import math
import timeit


def usual(numbers):
    return [math.sqrt(n) for n in numbers]


def copied(numbers):
    sqrt = math.sqrt
    return [sqrt(n) for n in numbers]


def loads(function):
    """Return the steps that fetch names inside the loop."""
    steps = list(dis.get_instructions(function))
    start = next(i for i, step in enumerate(steps) if step.opname == "FOR_ITER")
    end = next(i for i, step in enumerate(steps) if step.opname.startswith("JUMP_BACKWARD"))
    return [step.opname for step in steps[start:end] if step.opname.startswith("LOAD")]


numbers = list(range(1000))
for function in (usual, copied):
    best = min(timeit.repeat(lambda: function(numbers), number=2000, repeat=5)) / 2000
    print(f"{function.__name__:<8}{best * 1_000_000:6.1f} microseconds  {loads(function)}")
```

```text title="Example run"
usual     75.0 microseconds  ['LOAD_GLOBAL', 'LOAD_ATTR', 'LOAD_FAST_BORROW']
copied    71.0 microseconds  ['LOAD_FAST_BORROW']
```

3. **The answer:** both are a little right. `usual` has two steps more in each round: fetch `math` from the global names, and `sqrt` out of it. The copy still brings something, but little, since the adaptive interpreter has special versions for these steps as well.
4. **The conclusion:** write `math.sqrt`. If you really need these percent, you are in the innermost loop of a calculation, and there, NumPy brings many times more.

`number=2000` lets the function run 2,000 times for one measurement, therefore the division by 2,000. `repeat=5` makes five such measurements, and `min` takes the best value: disturbances only ever make it slower.

## Demo lab

Files are in
[`labs/programming/python/33-bytecode`](https://github.com/prasaisushant/learn/tree/main/labs/programming/python/33-bytecode).

You build a machine and a compiler for it. Write `machine.py`:

1. `run(steps, names)` works through a list of steps, beginning with step 0. It changes the dictionary `names`, and returns the value of `RETURN`, or `None` if the steps are at an end. Each step is a tuple:

| Step | What it does |
| --- | --- |
| `("CONST", value)` | puts the value on the stack |
| `("LOAD", name)` | puts the value of the variable on the stack |
| `("STORE", name)` | takes one, and saves it under the name |
| `("OP", sign)` | takes two, and puts the result back. Signs: `+ - * / < > ==` |
| `("JUMP", number)` | goes on with step `number` |
| `("JUMP_IF_FALSE", number)` | takes one. If it is false, goes on with step `number` |
| `("RETURN",)` | takes one, and ends the program with it |

2. An unknown name raises a `NameError`, an unknown step a `ValueError`.
3. `compile_expression(text)` translates a formula such as `"(price - 40) * 2"` into such steps, with `RETURN` at the end. Use `ast.parse(text, mode="eval")`. Allowed are numbers, names, the signs from the table, and brackets. For everything else, raise a `ValueError`.
4. `python3 check.py ~/python/machine.py`. Expected: `8 of 8 correct`.

Hint: the steps for `left * right` are: the steps for left, the steps for right, and then `("OP", "*")`. So a function that returns the steps of a node can call itself.

A comparison is not a `BinOp`. Look at it with `print(ast.dump(ast.parse("a < 3", mode="eval"), indent=1))`: `Compare` has `left`, and then two **lists**, `ops` and `comparators`, since Python also allows `a < b < c`. You only need to allow one of each, so refuse longer lists.

<details>
<summary>Solution</summary>

```python title="machine.py" norun
import ast
import operator

SIGNS = {
    "+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv,
    "<": operator.lt, ">": operator.gt, "==": operator.eq,
}
NODES = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
    ast.Lt: "<", ast.Gt: ">", ast.Eq: "==",
}


def run(steps, names):
    """Work through the steps with a stack. Return the value of RETURN, or None."""
    stack = []
    position = 0
    while position < len(steps):
        step = steps[position]
        position += 1
        match step:
            case ("CONST", value):
                stack.append(value)
            case ("LOAD", name):
                if name not in names:
                    raise NameError(f"name {name!r} is not defined")
                stack.append(names[name])
            case ("STORE", name):
                names[name] = stack.pop()
            case ("OP", sign) if sign in SIGNS:
                right = stack.pop()
                left = stack.pop()
                stack.append(SIGNS[sign](left, right))
            case ("JUMP", target):
                position = target
            case ("JUMP_IF_FALSE", target):
                if not stack.pop():
                    position = target
            case ("RETURN",):
                return stack.pop()
            case _:
                raise ValueError(f"unknown step: {step}")
    return None


def compile_expression(text):
    """Translate a formula into steps for the machine."""
    def steps_of(node):
        match node:
            case ast.Constant(value=int() | float() as value):
                return [("CONST", value)]
            case ast.Name(id=name):
                return [("LOAD", name)]
            case ast.BinOp(left=left, op=op, right=right) if type(op) in NODES:
                return [*steps_of(left), *steps_of(right), ("OP", NODES[type(op)])]
            case ast.Compare(left=left, ops=[op], comparators=[right]) if type(op) in NODES:
                return [*steps_of(left), *steps_of(right), ("OP", NODES[type(op)])]
        raise ValueError(f"not allowed: {ast.unparse(node)}")

    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as error:
        raise ValueError(f"not a formula: {error.msg}") from error
    return [*steps_of(tree.body), ("RETURN",)]
```

The one place to be careful is the order: the **right** value lies on top, so it is taken first. With `+`, you do not notice a mistake, but with `-` you do. The real interpreter of Python is, at its heart, the same loop, with about 200 steps instead of seven.

</details>

## Exercises

**Recall**

1. Name the four stations from the text to the result.
2. What is in `__pycache__`, and what happens if you delete it?
3. What does the adaptive interpreter do?

**Apply**

4. Compare the bytecode of `x = x + 1` and `x += 1` in a function. What is different?
5. Write a program that lists all functions of a file that have no docstring. (`ast.get_docstring`)
6. Write the steps for your machine that add up the numbers from 1 to `n`.

**Troubleshoot**

7. Your program says `SyntaxError` in line 200, but the `print` in line 1 has not appeared either. Why?
8. `UnboundLocalError: cannot access local variable 'count'`. There is a `count = 0` at the top of the file, and `count += 1` in the function. Explain it with the compiler.
9. After an update of a file on the server, the old program is still running. "It must be the `.pyc` files." What do you say?

**Design**

10. Mira wants to type rules for discounts into a web page, such as `cents > 1000 and weekday == 5`. How do you build it?
11. A company wants to deliver only `.pyc` files, "so that nobody can read our code". What do you think?
12. In your team, `requests.get` without a `timeout` is a frequent mistake. How do you prevent it automatically?

<details>
<summary>Solutions</summary>

1. Tokens, tree, bytecode, running it in the interpreter.
2. The translated steps of imported modules. Python creates it again, and the next start takes a little longer.
3. It replaces general steps with special ones, if the same types come again and again.
4. Only the argument of `BINARY_OP`: `+` against `+=`. The other steps are the same.
5. ```python title="no_docs.py"
   import ast
   import sys

   tree = ast.parse(open(sys.argv[1], encoding="utf-8").read())
   for node in ast.walk(tree):
       if isinstance(node, ast.FunctionDef) and not ast.get_docstring(node):
           print(f"{node.lineno}: {node.name}")
   ```

6. ```python norun
   [
       ("CONST", 0), ("STORE", "sum"),                                   # 0, 1
       ("CONST", 0), ("LOAD", "n"), ("OP", "<"), ("JUMP_IF_FALSE", 15),  # 2 to 5
       ("LOAD", "sum"), ("LOAD", "n"), ("OP", "+"), ("STORE", "sum"),    # 6 to 9
       ("LOAD", "n"), ("CONST", 1), ("OP", "-"), ("STORE", "n"),         # 10 to 13
       ("JUMP", 2),                                                      # 14
       ("LOAD", "sum"), ("RETURN",),                                     # 15, 16
   ]
   ```

7. The whole file is translated first. With a `SyntaxError`, there is no bytecode, so nothing runs.
8. `count += 1` is an assignment, so for the compiler, `count` is local in the whole function. Reading it comes first, and there is no value yet. `global count`, or better: hand it over and return it.
9. Hardly: Python compares time and size of the source file. More likely, the process has not been restarted. A running program does not read its files again.
10. With an evaluator over the AST, with an allow list: comparisons, `and`, `or`, numbers, and exactly the names `cents` and `weekday`. Limit the length, and test it when saving, so that errors do not appear at the till.
11. It does not protect: there are tools that turn bytecode back into quite readable Python. And it is tied to one version of Python. What must be secret stays on your own server.
12. With an AST check in the pipeline. Ruff already has one: rule `S113`. Look for a ready one first, and write your own only for what is special to your team.

</details>

## Break-fix scenario

Time limit: 25 minutes. `broken.py` in the lab directory calculates the price formulas that Mira types in:

```python title="broken.py" norun
import ast
import operator

OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.floordiv,
}


def evaluate(node, names):
    if isinstance(node, ast.Name):
        return names[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        right = evaluate(node.left, names)
        left = evaluate(node.right, names)
        return OPERATORS[type(node.op)](left, right)
    return eval(compile(ast.Expression(node), "formula", "eval"))


for text in ["price * 2", "price - 100", "(price + 45) / 2", "len(__import__('os').environ) * 0"]:
    tree = ast.parse(text, mode="eval")
    print(text, "=", evaluate(tree.body, {"price": 390}))
```

**What Lena reports:** "Multiplying works. With minus, the price is negative. And why does the last formula work at all? What is it even doing?"

The right output:

```text title="Example run"
price * 2 = 780
price - 100 = 290
(price + 45) / 2 = 217.5
len(__import__('os').environ) * 0 = REFUSED: len(__import__('os').environ)
```

<details>
<summary>Solution</summary>

1. `left` and `right` are exchanged. With `*` and `+`, nobody notices.
2. `operator.floordiv` is `//`, and throws away the part after the point. `/` is `operator.truediv`.
3. The last line of `evaluate` hands over everything unknown to `eval`. So the formula imports a module, and reads the environment of the server. Only numbers may remain, `ast.Constant` with an `int` or `float`, and everything else is refused with a `ValueError`, which the loop catches.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the interpreter work through?
- The text of your file
+ Bytecode
- Machine code
! The text was translated once before.

? Type the module that shows you the bytecode of a function.
= dis
! `dis.dis(function)`.

? What does `BINARY_OP` do with the stack?
- It puts two things on it
+ It takes two things, and puts one back
- It empties it
! The result lies on top afterwards.

? What does `__pycache__` make faster?
- Every loop
+ The start of the program
- Nothing
! The translation can be skipped.

? When does Python notice a `SyntaxError` in the last line?
+ Before the first line runs
- When it reaches the line
- Never
! The whole file is translated first.

? What is the safe way to calculate a formula that a user has typed?
- `eval`, but without `import`
- Search the text for forbidden words
+ Walk through the syntax tree, and allow only certain nodes
! An allow list. Everything unknown is refused.

? A function reads `x` and later assigns `x = 1`. What is `x` when it is read?
- The global `x`
+ A local name without a value: `UnboundLocalError`
- `None`
! The compiler decides for the whole function.

? What makes the adaptive interpreter faster?
- It translates everything into machine code
- It uses several cores
+ It replaces steps with special ones for the types that really occur
! `BINARY_OP` becomes, for example, `BINARY_OP_ADD_INT`.

? What is the state of the JIT compiler in CPython?
- It is switched on by default since 3.14
+ It was an experiment, and its development in CPython was stopped in 2026
- It replaces the interpreter since 3.15
! Do not count on it for later versions.

? What is a stopped generator, seen from the inside?
- A thread
+ A frame that was put aside, with its variables and its position
- A list of results
! It can go on at exactly this place.
```

## Common mistakes

- **Deciding about speed by counting steps.** One step can be a thousand times as expensive as another. Measure.
- **`eval` "only for the internal tool".** Internal tools get foreign data sooner than you think.
- **Relying on certain instructions.** Bytecode is not a promise, and changes with every version.

## In production

- **Containers:** if the file system is read-only, Python cannot save `__pycache__`, and translates at each start. Do it once while building: `python -m compileall -q .`.
- **Slow start?** `python -X importtime program.py` shows how long each import takes. Often, a single large library is responsible.
- **`python -O`** leaves out `assert`. So never check something important with `assert`: neither rights nor inputs.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| Go, Rust | A compiler produces machine code before the program is delivered. All types are known, and there is no interpreter on the server |
| Java | Also bytecode for a stack machine, plus a very good JIT. That is why Java programs become fast only after some time |
| JavaScript | The interpreter first, then several levels of JIT, as in V8 (Node.js) |
| Bash | No bytecode: it reads and runs line by line. So a mistake in line 200 only appears when it gets there |

## Oral questions

1. *What happens between `python3 app.py` and the first output?* Strong answer: tokens, tree, bytecode, interpreter, imports with cache. ([Four stations](#four-stations))
2. *Is Python interpreted or compiled?* Strong answer: both. Translated into bytecode, and that is interpreted. ([From the text to the steps](#from-the-text-to-the-steps))
3. *Why is Python slower than C, and what is done against it?* Strong answer: types at run time, objects, counting; adaptive interpreter, C libraries, state of the JIT. ([Why is Python slow?](#why-is-python-slow))
4. *How do you let users enter formulas?* Strong answer: AST, allow list, limits, never `eval`. ([Formulas from outside](#formulas-from-outside-safely))
5. *Explain a stack machine with `2 * 3 + 4`.* Strong answer: load, load, multiply, load, add. ([The table is a stack](#the-table-is-a-stack))

## Cheat sheet

| Task | How |
| --- | --- |
| Show the steps | `dis.dis(f)`, `python3 -m dis file.py` |
| With special steps | `dis.dis(f, adaptive=True)` |
| Show the tree | `print(ast.dump(ast.parse(text), indent=2))`, `python3 -m ast file.py` |
| Visit all nodes | `for node in ast.walk(tree):` |
| Tree back to text | `ast.unparse(node)` |
| Read values safely | `ast.literal_eval(text)` |
| Translate in advance | `python3 -m compileall -q src` |
| Where does the start lose time? | `python3 -X importtime app.py` |
| Measure small things | `python3 -m timeit "code"` |

## Primary sources

- Python documentation: [`dis`](https://docs.python.org/3/library/dis.html), [`ast`](https://docs.python.org/3/library/ast.html), [`sys.monitoring`](https://docs.python.org/3/library/sys.monitoring.html)
- [Design of the interpreter](https://github.com/python/cpython/blob/3.14/InternalDocs/interpreter.md), [PEP 659: adaptive interpreter](https://peps.python.org/pep-0659/)
- [Announcement of the Steering Council about the JIT](https://discuss.python.org/t/an-announcement-from-the-steering-council-regarding-the-jit-project/107638)

```next
You have looked behind the button, and even built a small machine of your own.
Now you know why Python is slow. But is your program slow for this reason? The monthly report takes 14 minutes, and everybody in the team suspects a different line. Nobody has measured.
/programming/python/34-performance/ | Performance
```
