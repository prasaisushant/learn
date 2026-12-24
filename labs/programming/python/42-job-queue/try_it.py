#!/usr/bin/env python3
"""Play two scenes with your queue: python3 try_it.py broken"""

import importlib
import sys

queue = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "broken")

jobs = queue.Jobs()
jobs.add("make the server run out of memory")
handed_out = 0
for now in range(0, 1000, 30):
    if jobs.take(now) is not None:
        handed_out += 1
state = jobs.jobs[1]["state"]
print(f"scene 1: handed out {handed_out} times, then {state}")

jobs = queue.Jobs()
jobs.add("mail to ana")
id, old = jobs.take(0)
_, new = jobs.take(60)
jobs.finish(id, old)
if jobs.jobs[id]["state"] == "done":
    print("scene 2: a late worker finished the job, and attempt", new, "was still running")
else:
    jobs.fail(id, old)
    if jobs.finish(id, new) and jobs.jobs[id]["state"] == "done":
        print("scene 2: late worker refused, job is done by attempt", new)
    else:
        print("scene 2: the right worker cannot finish any more")
