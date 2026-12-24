"""The car park behind the market branch."""


def fee(minutes, electric=False):
    """Return the parking fee in cents.

    - Up to 30 minutes are free.
    - After that, each hour that has begun costs 200 cents, counted from the start.
    - A day never costs more than 1500 cents. Nobody can stay longer than one day.
    - Electric cars pay half.
    - A negative number of minutes raises a ValueError with the word "negative".
    """
    if minutes < 0:
        raise ValueError(f"minutes must not be negative, got {minutes}")
    if minutes <= 30:
        return 0
    hours = (minutes + 59) // 60
    amount = min(hours * 200, 1500)
    if electric:
        amount //= 2
    return amount
