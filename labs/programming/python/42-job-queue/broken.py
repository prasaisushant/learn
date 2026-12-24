class Jobs:
    def __init__(self):
        self.jobs = {}

    def add(self, text):
        self.jobs[len(self.jobs) + 1] = {"text": text, "state": "waiting", "attempt": 0, "until": 0}

    def take(self, now):
        for id, job in self.jobs.items():
            if job["state"] == "waiting" or job["state"] == "running" and job["until"] <= now:
                job.update(state="running", until=now + 30)
                return id, job["attempt"]

    def finish(self, id, attempt):
        self.jobs[id]["state"] = "done"

    def fail(self, id, attempt):
        job = self.jobs[id]
        job["attempt"] += 1
        job["state"] = "dead" if job["attempt"] >= 3 else "waiting"
