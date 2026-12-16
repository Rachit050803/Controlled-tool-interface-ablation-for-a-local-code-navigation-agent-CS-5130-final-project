import time
import unittest
from datetime import timedelta

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestLeewayHidden(unittest.TestCase):
    def test_within_leeway(self):
        token = jwt.encode({"exp": int(time.time()) - 5}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"], leeway=timedelta(seconds=60))

    def test_beyond_leeway_rejected(self):
        token = jwt.encode({"exp": int(time.time()) - 120}, KEY, algorithm="HS256")
        with self.assertRaises(jwt.ExpiredSignatureError):
            jwt.decode(token, KEY, algorithms=["HS256"], leeway=60)

    def test_future_token_accepted(self):
        token = jwt.encode({"exp": int(time.time()) + 120}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"])
