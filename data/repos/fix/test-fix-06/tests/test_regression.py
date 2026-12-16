import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestRequire(unittest.TestCase):
    def test_missing_required_claim(self):
        token = jwt.encode({"a": 1}, KEY, algorithm="HS256")
        with self.assertRaises(jwt.MissingRequiredClaimError):
            jwt.decode(token, KEY, algorithms=["HS256"], options={"require": ["exp"]})
