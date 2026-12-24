"""Task 6: try again, politely."""


def retry(times, on, pause=0.5, longest=30, sleep=None):
    """A decorator with settings.

    Call the function at most `times` times, as long as it raises one of
    the exceptions in `on` (one class or a tuple). All others pass at
    once. After the last attempt, its exception passes. Wait between the
    attempts: before the second one a random time between 0 and `pause`,
    before the third one between 0 and 2 * pause, then 4 * pause and so
    on, but never more than `longest`. `sleep` is used for waiting. None
    means time.sleep. The function keeps its name and its documentation.
    """
