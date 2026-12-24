"""Sam's first voucher store, and a test with two tills."""

import pathlib
import sqlite3
import tempfile
import threading
from contextlib import closing

path = pathlib.Path(tempfile.mkdtemp()) / "vouchers.db"
both_have_read = threading.Barrier(2)


def meeting_point():
    """In the test, two tills wait here for each other, but at most for half a second."""
    try:
        both_have_read.wait(timeout=0.5)
    except threading.BrokenBarrierError:
        pass


with closing(sqlite3.connect(path)) as db:
    db.execute("CREATE TABLE bookings (code TEXT, key TEXT, cents INTEGER)")
    db.execute("INSERT INTO bookings VALUES ('77', 'issue', 3000)")
    db.commit()


def balance(db, code):
    return db.execute("SELECT sum(cents) FROM bookings WHERE code = ?", (code,)).fetchone()[0]


def redeem(code, key, cents):
    with closing(sqlite3.connect(path, timeout=5, isolation_level=None)) as db:
        enough = balance(db, code) >= cents
        meeting_point()
        if not enough:
            return "refused"
        db.execute("INSERT INTO bookings VALUES (?, ?, ?)", (code, key, -cents))
        return "booked"


results = []
tills = [threading.Thread(target=lambda key=key: results.append(redeem("77", key, 2000))) for key in ("station", "harbour")]
for till in tills:
    till.start()
for till in tills:
    till.join()

with closing(sqlite3.connect(path)) as db:
    print(f"two tills at once: {sorted(results)}, balance {balance(db, '77')}")
    db.execute("DELETE FROM bookings WHERE cents < 0")
    db.commit()
    redeem("77", "saturday", 1000)
    redeem("77", "saturday", 1000)
    redeem("77", "sunday", 1000)
    print(f"sent again: balance {balance(db, '77')}")
