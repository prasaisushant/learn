"""Task 12: after the power cut."""


class Store:
    """A small database for texts, in a single file. After `set` has
    returned, the value survives any crash.

    - A crash in the middle of `set` can leave half an entry at the end.
      It is removed when opening.
    - Damage in the middle of the file is not hidden: opening raises
      ValueError.
    - Keys and values can contain any characters, also line breaks.
    - compact() makes the file small again: only the current values. A
      crash during this must not lose anything.
    """

    def __init__(self, path):
        self.path = path

    def get(self, key):
        """Return the value, or None."""

    def set(self, key, value):
        """Save a value. None deletes the key."""

    def compact(self):
        """Rewrite the file with the current values only."""

    def close(self):
        """Release the file."""
