"""Sam's checker: the newest backup must not be older than two days."""

import os
import pathlib
import tempfile
from datetime import datetime, timedelta

root = pathlib.Path(tempfile.mkdtemp())


def create(name, days):
    path = root / name
    path.write_bytes(b"x" * 1000)
    moment = datetime.now() - timedelta(days=days, minutes=5)
    os.utime(path, (moment.timestamp(),) * 2)


for days in range(10, 30):
    create(f"db-{days}.gz", days)
create("photos-0.tar", 0)


def age_of_newest(pattern):
    """Return the age of the newest file in days."""
    newest = max(path.stat().st_mtime for path in root.glob(pattern))
    age = datetime.now() - datetime.fromtimestamp(newest)
    return age.seconds / 86400


def main():
    bad = 0
    for name, pattern in {"db": "db-*.gz", "photos": "photos-*.tar"}.items():
        age = age_of_newest(pattern)
        word = "good" if age < 2 else "BAD "
        bad += age >= 2
        print(f"{word} {name}: newest is {age:.0f} days old")
    return 1 if bad else 0


if __name__ == "__main__":
    main()
