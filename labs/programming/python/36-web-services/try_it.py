#!/usr/bin/env python3
"""Send many guests to a service at the same time: python3 try_it.py [broken.py]"""
import pathlib
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx2

program = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "broken.py").resolve()
port = 8765
url = f"http://127.0.0.1:{port}"
server = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", f"{program.stem}:app", "--port", str(port), "--log-level", "warning"],
    cwd=program.parent,
)
try:
    for _ in range(100):
        try:
            httpx2.get(url + "/health/live")
            break
        except httpx2.TransportError:
            time.sleep(0.1)
    else:
        sys.exit("the service does not start")

    def redeem(code):
        return httpx2.post(f"{url}/redeem/{code}", timeout=60).json()["ok"]

    slowest = 0.0
    done = threading.Event()

    def watch():
        global slowest
        while not done.is_set():
            start = time.perf_counter()
            httpx2.get(url + "/health/live", timeout=60)
            slowest = max(slowest, time.perf_counter() - start)
            time.sleep(0.05)

    watcher = threading.Thread(target=watch)
    watcher.start()
    with ThreadPoolExecutor(20) as pool:
        start = time.perf_counter()
        list(pool.map(redeem, ["WELCOME"] * 20))
        seconds = time.perf_counter() - start
        done.set()
        watcher.join()
        summer = sum(pool.map(redeem, ["SUMMER"] * 20))
    print("20 guests:", "under 2 seconds" if seconds < 2 else f"{seconds:.1f} seconds")
    print("health check:", "quick" if slowest < 0.5 else f"took up to {slowest:.1f} seconds")
    print("SUMMER redeemed:", summer)
finally:
    server.terminate()
    server.wait()
