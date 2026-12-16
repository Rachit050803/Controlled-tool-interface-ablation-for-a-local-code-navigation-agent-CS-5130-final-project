import unittest

from itsdangerous import BadSignature, Serializer


class TestSaltHidden(unittest.TestCase):
    def test_round_trip(self):
        s = Serializer("k")
        self.assertEqual(s.loads(s.dumps([1, 2], salt="activate"), salt="activate"), [1, 2])

    def test_salts_are_separate(self):
        s = Serializer("k")
        with self.assertRaises(BadSignature):
            s.loads(s.dumps({"a": 1}, salt="activate"), salt="reset")

    def test_default_salt(self):
        s = Serializer("k")
        self.assertEqual(s.loads(s.dumps("v")), "v")
