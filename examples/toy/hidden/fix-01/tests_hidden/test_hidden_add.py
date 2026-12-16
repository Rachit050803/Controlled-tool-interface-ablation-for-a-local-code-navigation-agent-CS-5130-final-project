import unittest

from calc.ops import add


class TestHiddenAdd(unittest.TestCase):
    def test_add_negative(self):
        self.assertEqual(add(-2, 5), 3)
