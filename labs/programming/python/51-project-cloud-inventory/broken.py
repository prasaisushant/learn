"""Ask three invented clouds. They do not need a network."""

import asyncio
import time

SECONDS = {"north": 0.3, "blue": 0.2, "old": 0.3}


async def fetch(cloud):
    """Pretend to ask a cloud. `blue` is down today."""
    await asyncio.sleep(SECONDS[cloud])
    if cloud == "blue":
        raise ConnectionError("connection refused")
    return [f"{cloud}-{number}" for number in range({"north": 40, "old": 9}[cloud])]


async def ask(cloud):
    return cloud, await fetch(cloud), None


async def main():
    results = []
    try:
        for cloud in SECONDS:
            results.append(await ask(cloud))
    except ConnectionError:
        results = []
    for cloud, servers, problem in results:
        print(f"{cloud}: " + (f"MISSING ({problem})" if problem else f"{len(servers)} servers"))


start = time.perf_counter()
asyncio.run(main())
print("took less than 0.5 s:", time.perf_counter() - start < 0.5)
