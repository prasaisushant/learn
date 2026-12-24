import json
from datetime import date

import pytest

STOCK = {"cups": 5}


def take(stock, name, amount):
    if stock.get(name, 0) < amount:
        raise ValueError(f"not enough {name}")
    stock[name] -= amount
    return stock


def save(stock, path):
    path.write_text(json.dumps({"day": str(date.today()), "stock": stock}), encoding="utf-8")


def test_take_two():
    assert take(STOCK, "cups", 2) == {"cups": 3}


def test_take_all():
    assert take(STOCK, "cups", 5) == {"cups": 0}


def test_take_too_many():
    with pytest.raises(Exception):
        take(STOCK, "cups")


def test_save(tmp_path):
    save({"cups": 1}, tmp_path / "s.json")
    assert (tmp_path / "s.json").read_text() == '{"day": "2026-12-01", "stock": {"cups": 1}}'


def test_unknown_article():
    take({}, "plates", 0) == {"plates": 0}
