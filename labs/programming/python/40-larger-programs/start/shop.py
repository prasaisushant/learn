"""Vouchers of the Blue Cup: python3 shop.py sell ana 5000, python3 shop.py redeem CODE 700"""

import datetime
import secrets
import sqlite3
import sys


def shop(command, *arguments):
    connection = sqlite3.connect("vouchers.db")
    connection.execute("CREATE TABLE IF NOT EXISTS vouchers (code TEXT PRIMARY KEY, guest TEXT, cents INTEGER, valid_until TEXT)")
    today = datetime.date.today()
    if command == "sell":
        guest, cents = arguments[0], int(arguments[1])
        if not guest:
            sys.exit("the name of the guest is missing")
        if cents < 500 or cents > 20_000:
            sys.exit("a voucher has between 5 and 200 euros")
        code = secrets.token_hex(4)
        connection.execute("INSERT INTO vouchers VALUES (?, ?, ?, ?)", (code, guest, cents, (today + datetime.timedelta(days=365)).isoformat()))
        connection.commit()
        print(f"[mail to {guest}] Your voucher: {code}")
    elif command == "redeem":
        code, cents = arguments[0], int(arguments[1])
        row = connection.execute("SELECT cents, valid_until FROM vouchers WHERE code = ?", (code,)).fetchone()
        if row is None:
            sys.exit("there is no such voucher")
        if today.isoformat() > row[1]:
            sys.exit(f"the voucher expired on {row[1]}")
        if cents <= 0:
            sys.exit("the amount must be positive")
        if cents > row[0]:
            sys.exit(f"only {row[0] / 100:.2f} is left")
        connection.execute("UPDATE vouchers SET cents = ? WHERE code = ?", (row[0] - cents, code))
        connection.commit()
        print(f"rest: {(row[0] - cents) / 100:.2f}")
    else:
        sys.exit("sell or redeem?")


if __name__ == "__main__":
    shop(*sys.argv[1:])
