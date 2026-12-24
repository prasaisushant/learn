import pathlib
import sqlite3
import tempfile

PATH = pathlib.Path(tempfile.mkdtemp()) / "orders.db"
ORDERS = [
    ("station", 390, "2026-12-01"),
    ("harbour", 450, None),
    ("Mira's corner", 1200, None),
]


def save(orders):
    con = sqlite3.connect(PATH, autocommit=False)
    con.execute("CREATE TABLE IF NOT EXISTS orders (branch TEXT, cents INTEGER, paid_on TEXT)")
    for branch, cents, paid_on in orders:
        con.execute(f"INSERT INTO orders VALUES ('{branch}', {cents}, '{paid_on}')")
    con.close()


def unpaid():
    con = sqlite3.connect(PATH, autocommit=False)
    rows = con.execute("SELECT branch, cents FROM orders WHERE paid_on = NULL").fetchall()
    con.close()
    return rows


save(ORDERS)
print("not paid:")
for branch, cents in unpaid():
    print(f"  {branch}: {cents / 100:.2f}")
