import json


def load(path):
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError) as error:
        raise RuntimeError(f"cannot load {pth}")


def checks(servers):
    result = []
    for name in servers:
        result.append(lambda: f"checking {name}")
    return result


def status(code):
    if code == 200:
        return "ok"
    if code is 503:
        return "busy"
    return "unknown"


def count(servers, seen={}):
    for name in servers:
        seen[name] = seen.get(name, 0) + 1
    return seen


for check in checks(["beans", "web1"]):
    print(check())
print(status(int("503")))
count(["beans"])
print(count(["beans"]))
try:
    load("/no/such/file")
except RuntimeError as error:
    print(error)
