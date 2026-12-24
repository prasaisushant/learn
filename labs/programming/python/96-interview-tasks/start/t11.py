"""Task 11: what first?"""


class Circle(Exception):
    """The services need each other in a circle. `path` shows it, for
    example ["a", "b", "a"].
    """

    def __init__(self, path):
        super().__init__(" -> ".join(path))
        self.path = path


def waves(needs):
    """Return in which order services can be started, as a list of waves.

    `needs` is for example {"shop": ["db", "cache"], "cache": ["db"]}.
    Then the answer is [["db"], ["cache"], ["shop"]]. All services of one
    wave can be started at the same time, each one as early as possible.
    Each wave is sorted. A service that only appears on the right side
    needs nothing. With a circle, raise Circle. There can be 100,000
    services in a row.
    """
