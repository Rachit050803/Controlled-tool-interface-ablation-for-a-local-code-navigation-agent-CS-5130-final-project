import time
import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestLeeway(unittest.TestCase):
    def test_leeway_allows_recently_expired_token(self):
        token = jwt.encode({"exp": int(time.time()) - 5}, KEY, algorithm="HS256")
        self.assertIn("exp", jwt.decode(token, KEY, algorithms=["HS256"], leeway=60))
