"""Task 1: the busiest addresses."""


def top(lines, n):
    """Return the n addresses with the most lines, as a list of (address,
    number), the largest first.

    The address is the first word of a line. Lines without a word do not
    count. With the same number, the address decides, in the order of the
    alphabet. `lines` can be an open file of many gigabytes.
    """
