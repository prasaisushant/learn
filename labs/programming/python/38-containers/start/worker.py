import json
import pathlib
import time

from tabulate import tabulate

STATE = pathlib.Path("/data/state.json")


def load():
    return json.loads(STATE.read_text())["done"] if STATE.exists() else 0


def save(done):
    STATE.write_text(json.dumps({"done": done}))


def cook(number):
    time.sleep(1)
    print(tabulate([("order", number, "done")], tablefmt="plain"))


done = load()
print("starting after order", done)
while True:
    cook(done + 1)
    done += 1
    save(done)
