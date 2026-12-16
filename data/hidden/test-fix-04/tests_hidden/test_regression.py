import time
import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestNotBeforeHidden(unittest.TestCase):
    def test_past_nbf_accepted(self):
        token = jwt.encode({"nbf": int(time.time()) - 10}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"])

    def test_future_nbf_rejected(self):
        token = jwt.encode({"nbf": int(time.time()) + 100}, KEY, algorithm="HS256")
        with self.assertRaises(jwt.ImmatureSignatureError):
            jwt.decode(token, KEY, algorithms=["HS256"])

    def test_future_nbf_within_leeway(self):
        token = jwt.encode({"nbf": int(time.time()) + 5}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"], leeway=30)
