import asyncio
import time


async def dots():
    while True:
        try:
            print(".", flush=True)
            await asyncio.sleep(0.1)
        except:
            print("dots were disturbed")


async def ask(branch):
    time.sleep(0.3)
    if branch == "airport":
        raise ConnectionError("no route")
    return f"{branch}: fine"


async def main():
    waiting = asyncio.create_task(dots())
    for branch in ["station", "harbour", "market", "airport", "office"]:
        print(await ask(branch))
    waiting.cancel()
    await waiting


asyncio.run(main())
