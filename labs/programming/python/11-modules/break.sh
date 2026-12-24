#!/usr/bin/env bash
# Creates a small project with three faults for the break-fix scenario.
set -euo pipefail
directory=${1:?Usage: ./break.sh DIRECTORY}
if [ -e "$directory" ]; then
    echo "$directory exists already. Delete it first, or choose another name." >&2
    exit 1
fi
mkdir -p "$directory/shop"
cd "$directory"
echo '"""Bills of the Blue Cup."""' > shop/__init__.py
cat > shop/__main__.py <<'PY'
from shop.price import price_of
from shop.bills import bill

print("table 4:", bill([price_of("tea"), price_of("cake")]))
PY
cat > shop/prices.py <<'PY'
import decimal

from shop.bills import TAX

NET = {"tea": decimal.Decimal("2.50"), "cake": decimal.Decimal("4.50")}


def price_of(item):
    """Return the price with tax."""
    return NET[item] * (1 + decimal.Decimal(str(TAX)))
PY
cat > shop/bills.py <<'PY'
from shop.prices import price_of

TAX = 0.10


def bill(prices):
    """Return the sum as a text with two digits."""
    return f"{sum(prices):.2f}"


def tax_in(total):
    """Return the tax that is contained in a total."""
    return float(total) * TAX / (1 + TAX)


def bill_for(items):
    """Return the bill for the names of items."""
    return bill([price_of(item) for item in items])
PY
echo 'print_me = 3.14  # just a test' > decimal.py
echo "created the project in $directory"
