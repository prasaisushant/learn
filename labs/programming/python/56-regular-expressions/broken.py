import re

LOG = """\
path="/menu" user="mira" ms=48
path="/order" user="lena" ms=1240
path="/pay" user="" ms=2300
path="/health" ms=2
"""

LINE = re.compile("path=\"(.*)\" user=\"(.+)\" ms=(\d*)")

for line in LOG.splitlines():
    found = LINE.search(line)
    path, user, ms = found.groups()
    if ms > "1000":
        print(path, user or "nobody", ms)
