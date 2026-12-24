import ctypes
import pathlib
import subprocess
import tempfile

here = pathlib.Path(__file__).parent
target = pathlib.Path(tempfile.mkdtemp()) / "broken.so"
subprocess.run(["gcc", "-shared", "-fPIC", "-o", target, here / "broken.c"], check=True)
box = ctypes.CDLL(str(target))

sales = [1_500_000_000, 1_200_000_000, 1_800_000_000, 7]
array = (ctypes.c_long * len(sales))(*sales)
print("first three:", box.add_up(array, 3))
print("first one:  ", box.add_up(array, 1))
