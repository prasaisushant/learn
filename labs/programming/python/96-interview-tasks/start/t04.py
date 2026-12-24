"""Task 4: ask many, but not all at once."""


def ask_all(function, servers, at_once, timeout):
    """Call function(server) for each server, at most `at_once` at the
    same time.

    Return a dictionary {server: result} in the order of `servers`. If the
    function raises an exception, the exception itself is the result. If
    the whole takes longer than `timeout` seconds, return at once, with a
    TimeoutError as the result for all servers that are not finished. Do
    not start any new ones then.
    """
