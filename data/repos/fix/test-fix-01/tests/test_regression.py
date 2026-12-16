import unittest

from itsdangerous import TimestampSigner

class Clock(TimestampSigner):
    now = 1_000_000

    def get_timestamp(self):
        return self.now


class TestMaxAge(unittest.TestCase):
    def test_exactly_max_age_is_valid(self):
        signer = Clock("k")
        token = signer.sign("v")
        signer.now += 10
        self.assertEqual(signer.unsign(token, max_age=10), b"v")
