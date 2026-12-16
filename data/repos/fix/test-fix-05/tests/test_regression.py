import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestAlgorithmHeader(unittest.TestCase):
    def test_hs512_round_trip(self):
        token = jwt.encode({"a": 1}, KEY, algorithm="HS512")
        self.assertEqual(jwt.decode(token, KEY, algorithms=["HS512"]), {"a": 1})
