import unittest

from itsdangerous import URLSafeSerializer


class TestLargePayload(unittest.TestCase):
    def test_large_round_trip(self):
        s = URLSafeSerializer("k")
        data = {"text": "a" * 500}
        self.assertEqual(s.loads(s.dumps(data)), data)
