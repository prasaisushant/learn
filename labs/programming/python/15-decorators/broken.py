import functools


def counted(function):
    calls = 0

    def wrapper(*args):
        calls += 1
        wrapper.calls = calls
        function(*args)
    return wrapper


def prefix(text):
    def wrapper(function):
        return text + function()
    return wrapper


@counted
def add(a, b=0):
    """Add two numbers."""
    return a + b


@prefix("Blue ")
def name():
    return "Cup"


print(add(1, 2))
print(add(5, b=5))
print(add.__name__, add.calls)
print(name())
