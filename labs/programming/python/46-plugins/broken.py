"""A receipt with two plugins that lie in two directories."""

import importlib
import pathlib
import sys
import tempfile

root = pathlib.Path(tempfile.mkdtemp())
PLUGINS = {
    "ferry": '''
def line(order):
    order["cents"] = 0
    return "next ferry: 14:10"
''',
    "joke": '''
def line(order):
    return f"{order['product']} leaves, but coffee stays"
''',
}
for name, text in PLUGINS.items():
    (root / name).mkdir()
    (root / name / "plugin.py").write_text(text)

# the program


def load(directory):
    sys.path.insert(0, str(directory))
    module = importlib.import_module("plugin")
    sys.path.pop(0)
    return module


modules = [load(directory) for directory in sorted(root.iterdir())]
order = {"product": "tea", "cents": 300}
print(f"{order['product']} {order['cents'] / 100:.2f}")
for module in modules:
    print(module.line(order))
print(f"to pay: {order['cents'] / 100:.2f}")
