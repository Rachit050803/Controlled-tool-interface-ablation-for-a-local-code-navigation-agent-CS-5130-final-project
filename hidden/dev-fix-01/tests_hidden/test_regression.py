import unittest

from itsdangerous import BadSignature, Serializer, Signer


class TestKeyRotationHidden(unittest.TestCase):
    def test_middle_key_verifies(self):
        token = Signer("b").sign("v")
        self.assertEqual(Signer(["a", "b", "c"]).unsign(token), b"v")

    def test_newest_key_signs(self):
        self.assertEqual(Signer(["a", "b"]).sign("v"), Signer("b").sign("v"))

    def test_unknown_key_rejected(self):
        with self.assertRaises(BadSignature):
            Signer(["a", "b"]).unsign(Signer("c").sign("v"))

    def test_serializer_rotation(self):
        self.assertEqual(Serializer(["a", "b"]).loads(Serializer("a").dumps({"x": 1})), {"x": 1})
