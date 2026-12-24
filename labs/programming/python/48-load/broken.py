"""A cache for the menu. The clock is simulated, the requests are real tasks."""

import asyncio

MENU = {"tea": 300, "cake": 450}
questions = 0
now = 0
cache = {}


async def database(name):
    """Return the price, or None if there is no such dish."""
    global questions
    questions += 1
    await asyncio.sleep(0.01)
    return MENU.get(name)


async def get(name):
    value, until = cache.get(name, (None, 0))
    if value is None or until <= now:
        value = await database(name)
        cache[name] = value, now + 60
    return value


async def requests(text, action):
    global questions
    questions = 0
    await action
    print(f"{text}: database asked {questions} times")


async def one_after_another(name, count):
    for _ in range(count):
        assert await get(name) == MENU.get(name)


async def main():
    global now
    await requests("50 requests for tea", asyncio.gather(*(get("tea") for _ in range(50))))
    await requests("20 requests for unicorn", one_after_another("unicorn", 20))
    now = 3600
    await requests("an hour later", one_after_another("tea", 20))


asyncio.run(main())
