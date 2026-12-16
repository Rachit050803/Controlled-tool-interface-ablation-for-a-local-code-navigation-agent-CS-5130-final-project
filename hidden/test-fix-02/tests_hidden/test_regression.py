import unittest

from itsdangerous import URLSafeSerializer, URLSafeTimedSerializer


class TestPayloadsHidden(unittest.TestCase):
    def test_round_trips(self):
        for cls in (URLSafeSerializer, URLSafeTimedSerializer):
            s = cls("k")
            for data in ({"a": 1}, {"text": "a" * 500}, list(range(300))):
                self.assertEqual(s.loads(s.dumps(data)), data)

    def test_large_payload_is_compressed(self):
        self.assertTrue(URLSafeSerializer("k").dumps({"text": "a" * 500}).startswith("."))
