"""Task 3: how full was it?"""


def most_guests(visits):
    """Return (number, minute): the largest number of guests at the same
    time, and when this was reached first.

    `visits` is a list of (came, left) in minutes. Whoever leaves at 30 is
    no longer there at 30. Without visits, the answer is (0, None). There
    can be a million visits.
    """
