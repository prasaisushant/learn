"""The rollout from `name` to `full_name`, simulated. Guests sign up in every phase."""

import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE guests (id INTEGER PRIMARY KEY, name TEXT)")


def version_1(name):
    db.execute("INSERT INTO guests (name) VALUES (?)", (name,))


def version_2(name):
    db.execute("INSERT INTO guests (name, full_name) VALUES (?, ?)", (name, name))


def version_3(name):
    db.execute("INSERT INTO guests (full_name) VALUES (?)", (name,))


PLAN = [
    "add column",
    "start rollout of 2",
    "copy",
    "finish rollout of 2",
    "rollout of 3",
]

running = [version_1]
number = 0


def guests_sign_up():
    """Twelve new guests. Each one meets one of the copies that are running."""
    global number
    for _ in range(12):
        running[number % len(running)](f"guest {number}")
        number += 1


def show(text, column):
    total, seen = db.execute(f"SELECT count(*), count({column}) FROM guests").fetchone()
    print(f"{text} {seen} of {total} names")


for step in PLAN:
    match step:
        case "add column":
            db.execute("ALTER TABLE guests ADD COLUMN full_name TEXT")
        case "start rollout of 2":
            running = [version_1, version_2]
        case "finish rollout of 2":
            running = [version_2]
        case "copy":
            db.execute("UPDATE guests SET full_name = name WHERE full_name IS NULL")
        case "rollout of 3":
            running = [version_3]
    guests_sign_up()

show("version 3 sees", "full_name")
guests_sign_up()
show("back to version 2: it sees", "name")
