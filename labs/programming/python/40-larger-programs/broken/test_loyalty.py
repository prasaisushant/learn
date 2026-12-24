import unittest

from loyalty.core import stamp


class StampTest(unittest.TestCase):
    def test_no_free_coffee_too_early(self):
        self.assertFalse(stamp("ana"))

    def test_ben_needs_two_more(self):
        self.assertFalse(stamp("ben"))
        self.assertTrue(stamp("ben"))
