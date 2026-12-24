"""A small queue with a journal. In the middle, the power goes out."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

LEASE = 0.3


class Queue:
    def __init__(self, path):
        self.jobs = {}
        if path.exists():
            for line in path.read_text().splitlines():
                self.apply(json.loads(line))
        self.file = open(path, "a")

    def apply(self, event):
        if event["e"] == "put":
            self.jobs[event["id"]] = {"text": event["text"], "state": "waiting", "until": 0}
        elif event["e"] == "take":
            self.jobs[event["id"]]["state"] = "running"

    def write(self, event):
        self.apply(event)
        self.file.write(json.dumps(event) + "\n")

    def put(self, text):
        self.write({"e": "put", "id": len(self.jobs) + 1, "text": text})
        return "stored"

    def take(self):
        """Return a job that is waiting, or whose worker has not been heard of for too long."""
        now = time.time()
        for id, job in self.jobs.items():
            if job["state"] == "waiting" or job["until"] and job["until"] <= now:
                self.write({"e": "take", "id": id})
                job["until"] = now + LEASE
                return job["text"]
        return None


path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp() + "/journal")
if len(sys.argv) > 1:
    # the process that loses its power
    queue = Queue(path)
    for number in range(1, 4):
        queue.put(f"mail {number}")
        if number == 2:
            queue.take()
            queue.file.flush()
    os._exit(1)

subprocess.run([sys.executable, __file__, str(path)])
queue = Queue(path)
print("after the restart:", [job["text"] for job in queue.jobs.values()])
time.sleep(2 * LEASE)
print("later, taken again:", queue.take())
