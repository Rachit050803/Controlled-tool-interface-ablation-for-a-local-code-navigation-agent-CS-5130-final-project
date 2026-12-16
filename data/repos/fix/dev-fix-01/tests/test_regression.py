import unittest

from itsdangerous import Signer


class TestKeyRotation(unittest.TestCase):
    def test_old_key_still_verifies(self):
        token = Signer("old-key").sign("value")
        self.assertEqual(Signer(["old-key", "new-key"]).unsign(token), b"value")
