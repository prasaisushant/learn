#!/usr/bin/env python3
"""Check messy.py of the lab 'Style and checks'."""
import importlib.util
import pathlib
import re
import subprocess
import sys
import tempfile

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_file():
    sys.exit("Usage: .venv/bin/python check.py messy.py")
if importlib.util.find_spec("ruff") is None:
    sys.exit(f"{sys.executable} has no ruff. Use the Python of the environment in which you installed it.")
program = pathlib.Path(sys.argv[1]).resolve()
settings = pathlib.Path(__file__).resolve().with_name("pyproject.toml")


def run(*arguments):
    result = subprocess.run([sys.executable, *arguments], capture_output=True, text=True, timeout=20)
    return result.returncode, (result.stdout + result.stderr).strip()


def ruff(*arguments):
    code, output = run("-m", "ruff", *arguments, "--config", str(settings), str(program))
    return None if code == 0 else output


def exceptions():
    found = re.search(r"#\s*(noqa|ruff:|fmt:|type:\s*ignore).*", program.read_text(encoding="utf-8"))
    return f"repair it instead of: {found[0]}" if found else None


def same_error():
    """A bad number must still give an error that names the server, with its cause."""
    with tempfile.TemporaryDirectory() as name:
        data = pathlib.Path(name) / "free.txt"
        data.write_text("beans;5\nweb1;many\n", encoding="utf-8")
        code = (
            "import importlib.util, sys\n"
            "spec = importlib.util.spec_from_file_location('messy', sys.argv[1])\n"
            "messy = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(messy)\n"
            "try:\n    messy.load(sys.argv[2])\n"
            "except Exception as error:\n"
            "    print(type(error).__name__, isinstance(error.__cause__, ValueError), 'web1' in str(error))\n"
        )
        _, output = run("-c", code, str(program), str(data))
    return None if output == "DiskError True True" else f"expected a DiskError with its cause, for web1. Got: {output}"


def output():
    _, text = run(str(program))
    wanted = "['beans']\n['db1']"
    return None if text == wanted else f"expected:\n{wanted}\ngot:\n{text}"


def handed_list():
    code = (
        "import importlib.util, sys\n"
        "spec = importlib.util.spec_from_file_location('messy', sys.argv[1])\n"
        "messy = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(messy)\n"
        "print(messy.low({'a': 1, 'b': 99}, 10, ['z']))\n"
    )
    _, text = run("-c", code, str(program))
    return None if text == "['z', 'a']" else f"low({{'a': 1, 'b': 99}}, 10, ['z']) should give ['z', 'a'], got {text}"


results = [
    ("the format is right", ruff("format", "--diff")),
    ("ruff finds nothing any more", ruff("check", "--output-format", "concise")),
    ("no rule was switched off", exceptions()),
    ("the output is right, without the hidden bug", output()),
    ("a list can still be handed in", handed_list()),
    ("a bad number is a DiskError with its cause", same_error()),
]
for name, problem in results:
    print(("ok     " if problem is None else "WRONG  ") + name)
    if problem:
        print("       " + problem.replace("\n", "\n       "))
good = sum(problem is None for _, problem in results)
print(f"{good} of {len(results)} correct")
sys.exit(good != len(results))
