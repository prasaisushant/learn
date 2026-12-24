"""Task 9: everybody asks for the same."""

import time


class Cache:
    """Remember the results of load(key) for `keep` seconds. Used by many
    threads.

    - If ten threads ask for the same missing key at the same time, load
      is called once, and all get the result.
    - A slow load for one key does not hold up the questions for others.
    - If load raises an exception, all who are waiting get it. It is not
      remembered: the next question tries again.
    """

    def __init__(self, load, keep, clock=time.monotonic):
        self.load, self.keep, self.clock = load, keep, clock

    def get(self, key):
        """Return the value."""
