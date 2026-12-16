import unittest

import jwt

KEY = "test-secret-key-0123456789abcdef0123456789"


class TestAlgorithmHeaderHidden(unittest.TestCase):
    def test_round_trips(self):
        for alg in ("HS256", "HS384", "HS512"):
            token = jwt.encode({"a": 1}, KEY, algorithm=alg)
            self.assertEqual(jwt.get_unverified_header(token)["alg"], alg)
            self.assertEqual(jwt.decode(token, KEY, algorithms=[alg]), {"a": 1})
