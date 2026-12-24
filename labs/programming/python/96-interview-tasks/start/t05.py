"""Task 5: the service that stands still. Four faults. The functions
`fetch` and `store` are given to it.

`fetch(name)` is a normal function that waits for the network, for example
0.2 seconds. `await store(name, data)` saves something.
"""

import asyncio


async def copy_all(names, fetch, store, at_once=10):
    """Copy everything, at most `at_once` at the same time. Return the
    names that have failed, sorted.

    An error with one name does not disturb the others. If somebody
    cancels copy_all, everything stops.
    """
    failed = []

    async def copy(name):
        try:
            data = fetch(name)
            store(name, data)
        except BaseException:
            failed.append(name)

    for name in names:
        asyncio.create_task(copy(name))
    return sorted(failed)
