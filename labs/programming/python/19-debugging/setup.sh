#!/usr/bin/env bash
# Creates a program with four mistakes and a data file with 4,000 lines.
set -euo pipefail
directory=${1:?Usage: ./setup.sh DIRECTORY}
mkdir -p "$directory"
cat > "$directory/delivery.py" <<'PY'
"""Statistics about the orders of all branches."""
import sys


def load(lines):
    """Return the orders as (branch, count), and the numbers of the bad lines."""
    orders = []
    skipped = []
    for number, line in enumerate(lines):
        try:
            fields = line.split(";")
            orders.append((fields[0], int(fields[1])))
        except IndexError:
            skipped.append(number)
    return orders, skipped


def total(orders):
    """Return the sum of all counts."""
    result = 0
    for _, count in orders[1:]:
        result += count
    return result


def largest_branch(orders):
    """Return the name of the branch with the largest sum."""
    sums = {}
    for branch, count in orders:
        sums[branch] = sums.get(branch, 0) + count
    return max(sums)


def average(orders):
    """Return the average count per order."""
    return total(orders) / len(orders)


def main():
    with open(sys.argv[1], encoding="utf-8") as file:
        orders, skipped = load(file)
    print("total", total(orders))
    print("skipped", skipped)
    print("largest branch", largest_branch(orders))
    print("average", round(average(orders), 3))


if __name__ == "__main__":
    main()
PY
awk 'BEGIN {
    split("station harbour market harbour airport", branch, " ")
    for (number = 1; number <= 4000; number++) {
        count = (number * 7) % 11 + 1
        if (number == 4000) count = 17
        if (number == 2718) count = "seven"
        print branch[number % 5 + 1] ";" count
    }
}' > "$directory/orders.txt"
echo "created delivery.py and orders.txt in $directory"
