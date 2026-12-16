import unittest

from itsdangerous import SignatureExpired, TimestampSigner

class Clock(TimestampSigner):
    now = 1_000_000

    def get_timestamp(self):
        return self.now


class TestMaxAgeHidden(unittest.TestCase):
    def test_boundaries(self):
        signer = Clock("k")
        token = signer.sign("v")
        signer.now += 10
        self.assertEqual(signer.unsign(token, max_age=10), b"v")
        self.assertEqual(signer.unsign(token, max_age=11), b"v")
        with self.assertRaises(SignatureExpired):
            signer.unsign(token, max_age=9)
