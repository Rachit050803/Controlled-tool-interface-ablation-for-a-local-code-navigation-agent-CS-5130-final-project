import time
import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestRequireHidden(unittest.TestCase):
    def test_each_missing_claim_raises(self):
        token = jwt.encode({"exp": int(time.time()) + 100}, KEY, algorithm="HS256")
        for require in (["iss"], ["iss", "exp"], ["exp", "iss"]):
            with self.assertRaises(jwt.MissingRequiredClaimError):
                jwt.decode(token, KEY, algorithms=["HS256"], options={"require": require})

    def test_present_claims_pass(self):
        token = jwt.encode({"exp": int(time.time()) + 100, "iss": "me"}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"], options={"require": ["iss", "exp"]})
