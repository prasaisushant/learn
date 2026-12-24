"""Task 10: five holes. Repair them, without changing what honest guests
see.
"""

import pickle
import sqlite3
import subprocess
from pathlib import Path


def find_guest(connection: sqlite3.Connection, name):
    """Return the numbers of all guests with this name."""
    return [row[0] for row in connection.execute(f"SELECT number FROM guests WHERE name = '{name}' ORDER BY number")]


def read_menu(directory, name):
    """Return the text of a menu from the directory, for example
    read_menu("/srv/menus", "monday.txt").

    Everything that is not in the directory raises a ValueError.
    """
    return (Path(directory) / name).read_text()


def count_lines(path):
    """Return the number of lines, with the program wc."""
    return int(subprocess.run(f"wc -l < {path}", shell=True, capture_output=True, text=True).stdout)


def load_basket(cookie: bytes):
    """Return the basket that the browser has sent back to us. It was made
    by save_basket. Anything else: ValueError.
    """
    return pickle.loads(cookie)


def save_basket(basket: dict) -> bytes:
    return pickle.dumps(basket)


def is_admin(token, right_token):
    """Is it the right token? If none is set (None or empty), nobody is an
    administrator.
    """
    return token == right_token
