import sys
import tomllib

from tabulate import tabulate

with open("texts.toml", "rb") as file:
    TEXTS = tomllib.load(file)


def receipt(language, items):
    words = TEXTS[language]
    rows = [(name, f"{cents / 100:.2f}") for name, cents in items.items()]
    rows.append((words["total"], f"{sum(items.values()) / 100:.2f}"))
    table = tabulate(rows, tablefmt="plain", colalign=("left", "right"), disable_numparse=True)
    return f"{words['title']}\n{table}\n{words['thanks']}"


if __name__ == "__main__":
    items = {}
    for argument in sys.argv[2:]:
        name, _, cents = argument.partition("=")
        items[name] = int(cents)
    print(receipt(sys.argv[1], items))
