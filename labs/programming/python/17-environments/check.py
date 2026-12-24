#!/usr/bin/env python3
"""Check the project of the lab 'Environments and dependencies'."""
import pathlib
import re
import subprocess
import sys

if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
    sys.exit("Usage: python3 check.py PROJECT_DIRECTORY")
project = pathlib.Path(sys.argv[1]).resolve()
python = project / ".venv" / "bin" / "python"


def read(name):
    path = project / name
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def run(*arguments):
    return subprocess.run([str(python), *arguments], cwd=project, capture_output=True, text=True, timeout=30)


def environment():
    if not python.exists():
        return ".venv/bin/python does not exist"
    result = run("-c", "import sys; print(sys.prefix != sys.base_prefix)")
    return None if result.stdout == "True\n" else f"this is not a working environment: {result.stdout}{result.stderr}"


def wish():
    lines = [line.split("#")[0].strip() for line in read("requirements.in").splitlines()]
    lines = [line.replace(" ", "") for line in lines if line]
    if len(lines) != 1 or not re.fullmatch(r"humanize(>=4(\.0)*,<5(\.0)*|<5(\.0)*,>=4(\.0)*|~=4\.0)", lines[0]):
        return f"expected one line, humanize from 4 on and below 5, got {lines}"
    return None


def locked():
    """Return the exact version of humanize in requirements.txt, and a problem."""
    text = read("requirements.txt").replace("\\\n", " ")
    lines = [line for line in text.splitlines() if line.strip() and not line.strip().startswith(("#", "--"))]
    if not lines:
        return None, "requirements.txt is missing or empty"
    for line in lines:
        if not re.match(r"\S+==\S+", line.strip()):
            return None, f"this line has no exact version: {line.strip()[:60]}"
        if "--hash=sha256:" not in line:
            return None, f"this line has no checksum: {line.strip()[:60]}"
    match = re.search(r"(?m)^humanize==(\S+)", text)
    return (match[1], None) if match else (None, "humanize is not in requirements.txt")


def installed():
    version, _ = locked()
    if not python.exists():
        return "there is no environment"
    result = run("-c", "from importlib.metadata import version; print(version('humanize'))")
    got = result.stdout.strip() or "nothing"
    return None if got == version else f"requirements.txt says {version}, installed is {got}"


def program():
    if not python.exists():
        return "there is no environment"
    result = run("size.py", "40000000000")
    return None if result.stdout == "40.0 GB\n" else f"expected 40.0 GB, got {result.stdout}{result.stderr}"


def ignored():
    lines = [line.strip().strip("/") for line in read(".gitignore").splitlines()]
    return None if ".venv" in lines else ".gitignore has no line .venv/"


results = [
    ("the environment .venv works", environment()),
    ("requirements.in contains the wish", wish()),
    ("requirements.txt has exact versions with checksums", locked()[1]),
    ("the installed version is the locked one", installed()),
    ("the program runs in the environment", program()),
    (".venv stays out of Git", ignored()),
]
for name, problem in results:
    print(("ok     " if problem is None else "WRONG  ") + name)
    if problem:
        print("       " + problem.rstrip().replace("\n", "\n       "))
good = sum(problem is None for _, problem in results)
print(f"{good} of {len(results)} correct")
sys.exit(good != len(results))
