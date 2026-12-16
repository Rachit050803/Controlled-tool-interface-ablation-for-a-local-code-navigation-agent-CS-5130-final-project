import unittest

from itsdangerous import Serializer


class TestSalt(unittest.TestCase):
    def test_custom_salt_round_trip(self):
        s = Serializer("k")
        self.assertEqual(s.loads(s.dumps({"a": 1}, salt="x"), salt="x"), {"a": 1})
