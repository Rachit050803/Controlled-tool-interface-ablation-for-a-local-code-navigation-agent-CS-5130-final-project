import time
import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestNotBefore(unittest.TestCase):
    def test_past_nbf_accepted(self):
        token = jwt.encode({"nbf": int(time.time()) - 10}, KEY, algorithm="HS256")
        self.assertIn("nbf", jwt.decode(token, KEY, algorithms=["HS256"]))
