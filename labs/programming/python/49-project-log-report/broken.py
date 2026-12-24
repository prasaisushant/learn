"""The slowest pages and their errors, from a small log: method, path, status, size, seconds."""

from collections import Counter, defaultdict

LOG = "\n".join(
    ["GET /menu 200 512 0.010"] * 20
    + ["GET /report 200 9000 0.900"] * 12
    + ["GET /report 200 9000 10.100"] * 2
    + ["GET /report 200 9000 2.100"]
    + ["GET /report 502 - 2.000"] * 6
    + ["cut off in the midd"]
)

times = defaultdict(list)
errors = Counter()
bad = size_total = 0

for line in LOG.splitlines():
    try:
        method, path, status, size, seconds = line.split()
        size_total += int(size)
    except ValueError:
        bad += 1
        continue
    times[path].append(seconds)
    if status.startswith("5"):
        errors[path] += 1

for path in sorted(times):
    ordered = sorted(times[path])
    p95 = float(ordered[int(0.95 * len(ordered))])
    print(f"{path} p95 {p95:.3f} s, {errors[path]} errors")
print("lines not understood:", bad)
