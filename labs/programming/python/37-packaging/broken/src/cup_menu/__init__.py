"""The menu of the Blue Cup."""

import tomllib
from importlib import resources

from tabulate import tabulate


def main():
    menu = tomllib.loads(resources.files(__name__).joinpath("menu.toml").read_text())
    print("Menu of the Blue Cup")
    print(tabulate(menu.items(), tablefmt="plain"))
