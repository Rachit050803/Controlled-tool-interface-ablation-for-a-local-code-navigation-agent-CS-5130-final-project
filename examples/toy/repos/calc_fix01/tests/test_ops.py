import unittest

from calc.ops import add, mul


class TestOps(unittest.TestCase):
    def test_mul(self):
        self.assertEqual(mul(2, 3), 6)

    def test_add(self):
        self.assertEqual(add(2, 3), 5)
