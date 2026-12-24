"""Stamps in a JSON file."""

import json
import pathlib


class Store:
    def __init__(self, path):
        self.path = pathlib.Path(path)

    def load(self):
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self, guest, count):
        self.path.write_text(json.dumps(self.load() | {guest: count}))


STORE = Store("stamps.json")
