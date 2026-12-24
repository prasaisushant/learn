import sys
from pathlib import Path

total = 0
for path in sorted(Path(sys.argv[1]).glob("*.txt")):
    try:
        file = path.open(encoding="utf-8")
        for line in file:
            name, sales = line.split(";")
            total += int(sales)
        file.close()
    except:
        pass
print("total:", totl if total else total)
