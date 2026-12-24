"""Task 7: the end of a very long file."""


def last_lines(path, n):
    """Return the last n lines as a list of texts, without the line
    breaks. Like `tail -n`.

    The file can have 100 GB, so do not read all of it. It is UTF-8.
    Characters that are broken are replaced. A last line without a line
    break counts, too.
    """
