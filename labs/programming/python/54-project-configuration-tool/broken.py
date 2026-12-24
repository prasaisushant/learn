"""Make sure that a line is in a file. Sam's version."""

import os
import pathlib
import re
import tempfile

path = pathlib.Path(tempfile.mkdtemp()) / "till.conf"
path.write_text("max_guests=40\npassword = tea\n")
path.chmod(0o600)


def ensure_line(path, match, line):
    """Replace the line that fits, or append it. Return True if something was changed."""
    lines = path.read_text().splitlines()
    places = [number for number, old in enumerate(lines) if re.search(match, old)]
    if places:
        if lines[places[0]] == line:
            return False
        lines[places[0]] = line
    else:
        lines.append(line)
    new = path.with_suffix(".new")
    new.write_text("\n".join(lines) + "\n")
    os.replace(new, path)
    return True


for number in (1, 2, 3):
    changed = ensure_line(path, r"^max_guests=", "max_guests = 60")
    print(f"run {number}:", "changed" if changed else "ok")
print(path.read_text(), end="")
print(f"rights: {path.stat().st_mode & 0o777:o}")
