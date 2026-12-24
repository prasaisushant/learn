"""Check lists of addresses and ports. Everything is in one file."""
import ipaddress
import sys


class TargetError(ValueError):
    """A target cannot be used."""


def parse_target(text):
    """Return address and port."""
    try:
        address, port = text.split()
        ipaddress.ip_address(address)
        return address, int(port)
    except ValueError as error:
        raise TargetError(f"{text!r}: {error}") from error


def format_target(address, port):
    """Return a target as one line."""
    return f"{address:<16}{port:>6}"


code = 0
for text in sys.argv[1:]:
    try:
        print(format_target(*parse_target(text)))
    except TargetError as error:
        print("bad:", error)
        code = 1
sys.exit(code)
