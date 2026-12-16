"""Specifications for the 45-task suite (15 dev, 30 test).

Repos (data/repos/, copied unmodified from released packages, permissive licenses):
  itsdangerous  itsdangerous 2.2.0            BSD-3-Clause
  pyjwt         PyJWT 2.7.0 (Ubuntu package)  MIT
  paginate      paginate 0.5.7                MIT
  docopt        docopt 0.6.2                  MIT

Anchors are literal substrings, never line numbers, so build_task_suite.py computes
exact answers from the files. `occ` picks the n-th match when the text is not unique.
Locate accept range = [anchor line + lo, anchor line + hi].
"""

UNITTEST = ["{python}", "-m", "unittest", "discover", "-s", "tests", "-t", "."]
UNITTEST_HIDDEN = ["{python}", "-m", "unittest", "discover", "-s", "tests_hidden", "-t", "."]
JWT_KEY = "test-secret-key-0123456789abcdef0123456789"

LOCATE = [
    # ---------------------------------------------------------------- dev
    dict(id="dev-locate-01", split="dev", repo="itsdangerous", key="BadSignature",
         prompt="In this itsdangerous repository, find the line where Signer.unsign raises an error because the "
                "signed value does not contain the separator at all.",
         file="itsdangerous/signer.py", anchor='raise BadSignature(f"No {self.sep!r} found in value")', lo=-1),
    dict(id="dev-locate-02", split="dev", repo="pyjwt", key="ExpiredSignatureError",
         prompt="In this PyJWT repository, find the line that raises ExpiredSignatureError when a token's exp claim "
                "is in the past.",
         file="jwt/api_jwt.py", anchor='raise ExpiredSignatureError("Signature has expired")', lo=-1),
    dict(id="dev-locate-03", split="dev", repo="paginate", key="page_count",
         prompt="In this paginate repository, find the line that computes page_count for a non-empty collection.",
         file="paginate/__init__.py", anchor="self.page_count = ((self.item_count - 1)"),
    dict(id="dev-locate-04", split="dev", repo="docopt", key="DocoptLanguageError",
         prompt="In this docopt repository, find the line that raises an error when the help text contains more than "
                "one 'usage:' section.",
         file="docopt.py", anchor='More than one "usage:"', lo=-1),
    dict(id="dev-locate-05", split="dev", repo="itsdangerous", key="sep",
         prompt="In this itsdangerous repository, find the line where Signer checks whether the chosen separator "
                "could also appear inside a base64-encoded signature.",
         file="itsdangerous/signer.py", anchor="if self.sep in _base64_alphabet:"),
    # ---------------------------------------------------------------- test
    dict(id="test-locate-01", split="test", repo="itsdangerous", key="SignatureExpired",
         prompt="In this itsdangerous repository, find the line in TimestampSigner.unsign that raises "
                "SignatureExpired because the signature is older than max_age (not the case where the timestamp "
                "is in the future).",
         file="itsdangerous/timed.py", anchor="if age > max_age:", hi=1),
    dict(id="test-locate-02", split="test", repo="itsdangerous", key="key_derivation",
         prompt="In this itsdangerous repository, find where the Signer class sets its default key-derivation "
                "scheme.",
         file="itsdangerous/signer.py", anchor='default_key_derivation: str = "django-concat"'),
    dict(id="test-locate-03", split="test", repo="pyjwt", key="typ",
         prompt="In this PyJWT repository, find where the default value of the 'typ' header that is put into "
                "encoded tokens is defined.",
         file="jwt/api_jws.py", anchor='header_typ = "JWT"'),
    dict(id="test-locate-04", split="test", repo="pyjwt", key="InvalidKeyError",
         prompt="In this PyJWT repository, find the raise statement where the HMAC algorithm refuses to use a PEM, "
                "SSH or DER key as an HMAC secret.",
         file="jwt/algorithms.py", anchor='"The specified key is an asymmetric key or x509 certificate and"', lo=-1),
    dict(id="test-locate-05", split="test", repo="pyjwt", key="DecodeError",
         prompt="In this PyJWT repository, find the line that raises DecodeError when a token does not have enough "
                "segments.",
         file="jwt/api_jws.py", anchor='raise DecodeError("Not enough segments")'),
    dict(id="test-locate-06", split="test", repo="paginate", key="last_page",
         prompt="In this paginate repository, find the line in the Page constructor that moves a requested page "
                "number that is past the last page back to the last page.",
         file="paginate/__init__.py", anchor="if self.page > self.last_page:", hi=1),
    dict(id="test-locate-07", split="test", repo="paginate", key="radius",
         prompt="In this paginate repository, find the line in the pager method (not link_map) that sets the "
                "default radius when the format string does not specify one.",
         file="paginate/__init__.py", anchor="radius = 2", occ=1),
    dict(id="test-locate-08", split="test", repo="paginate", key="url",
         prompt="In this paginate repository, find the line that raises an error when the url given to the pager "
                "has no $page placeholder.",
         file="paginate/__init__.py", anchor="The 'url' parameter must contain a '$page' placeholder.", lo=-1),
    dict(id="test-locate-09", split="test", repo="docopt", key="default",
         prompt="In this docopt repository, find the line that extracts the '[default: ...]' value from an "
                "option's description text.",
         file="docopt.py", anchor="matched = re.findall("),
    dict(id="test-locate-10", split="test", repo="docopt", key="version",
         prompt="In this docopt repository, find the line where the program's version is printed when --version "
                "is passed.",
         file="docopt.py", anchor="print(version)", lo=-1, hi=1),
]

TRACE = [
    # ---------------------------------------------------------------- dev
    dict(id="dev-trace-01", split="dev", repo="itsdangerous", key="salt",
         prompt="In this itsdangerous repository, if you create a Serializer with only a secret key and no salt "
                "argument, what salt does it use? Answer with the salt as plain text (no quotes, no b prefix).",
         accept=["itsdangerous"], evidence=[("itsdangerous/serializer.py", 'salt: str | bytes | None = b"itsdangerous",', 1)],
         check="from itsdangerous import Serializer\nprint(Serializer('k').salt.decode())"),
    dict(id="dev-trace-02", split="dev", repo="itsdangerous", key="BadPayload",
         prompt="In this itsdangerous repository, Serializer.loads is given a string whose signature is valid but "
                "whose payload is not valid JSON. Which exception class is raised? Answer with the class name only.",
         accept=["BadPayload"], evidence=[("itsdangerous/serializer.py", "original_error=e,", 1)],
         check=("from itsdangerous import Serializer\ns = Serializer('k')\nbad = s.make_signer().sign(b'not json')\n"
                "try:\n    s.loads(bad)\nexcept Exception as e:\n    print(type(e).__name__)")),
    dict(id="dev-trace-03", split="dev", repo="pyjwt", key="algorithm",
         prompt="In this PyJWT repository, when jwt.encode(payload, key) is called without an algorithm argument, "
                "which algorithm is used? Answer with the algorithm name only.",
         accept=["HS256"], evidence=[("jwt/api_jwt.py", 'algorithm: str | None = "HS256"', None)],
         check=f"import jwt\nprint(jwt.get_unverified_header(jwt.encode({{'a': 1}}, '{JWT_KEY}'))['alg'])"),
    dict(id="dev-trace-04", split="dev", repo="paginate", key="last_item",
         prompt="In this paginate repository, what is last_item for Page(list(range(95)), page=5, "
                "items_per_page=20)? Answer with a number.",
         accept=["95"], evidence=[("paginate/__init__.py", "self.last_item = min(", None)],
         check="from paginate import Page\nprint(Page(list(range(95)), page=5, items_per_page=20).last_item)"),
    dict(id="dev-trace-05", split="dev", repo="docopt", key="default",
         prompt=("In this docopt repository, docopt(doc, argv=[]) is called with this doc string:\n"
                 "'Usage: prog [--speed=<kn>]\\n\\nOptions:\\n  --speed=<kn>  Speed in knots [default: 10].'\n"
                 "What is the value of result['--speed']? Answer with the value only."),
         accept=["10"], evidence=[("docopt.py", "matched = re.findall(", None)],
         check=("from docopt import docopt\n"
                "print(docopt('Usage: prog [--speed=<kn>]\\n\\nOptions:\\n  --speed=<kn>  Speed in knots [default: 10].', argv=[])['--speed'])")),
    # ---------------------------------------------------------------- test
    dict(id="test-trace-01", split="test", repo="itsdangerous", key="salt",
         prompt="In this itsdangerous repository, a Signer is created with salt=None. What salt does it actually "
                "use? Answer with the salt as plain text (no quotes, no b prefix).",
         accept=["itsdangerous.Signer"], evidence=[("itsdangerous/signer.py", 'salt = b"itsdangerous.Signer"', None)],
         check="from itsdangerous import Signer\nprint(Signer('k', salt=None).salt.decode())"),
    dict(id="test-trace-02", split="test", repo="itsdangerous", key="derive_key",
         prompt="In this itsdangerous repository, with Signer's default key derivation the signing key is a hash of "
                "the salt, then a fixed byte string, then the secret key. What is that fixed byte string? Answer "
                "with the text only (no quotes, no b prefix).",
         accept=["signer"], evidence=[("itsdangerous/signer.py", 'self.salt + b"signer" + secret_key', None)],
         check=("import hashlib\nfrom itsdangerous import Signer\ns = Signer('k')\n"
                "print('signer' if hashlib.sha1(s.salt + b'signer' + b'k').digest() == s.derive_key() else 'MISMATCH')")),
    dict(id="test-trace-03", split="test", repo="itsdangerous", key="SignatureExpired",
         prompt="In this itsdangerous repository, TimestampSigner.unsign is called with max_age=60 on a value whose "
                "timestamp is in the future, so its age is negative. Which exception class is raised? Answer with "
                "the class name only.",
         accept=["SignatureExpired"], evidence=[("itsdangerous/timed.py", 'f"Signature age {age} < 0 seconds"', None)],
         check=("import time\nfrom itsdangerous import TimestampSigner\n"
                "class Future(TimestampSigner):\n    def get_timestamp(self):\n        return int(time.time()) + 1000\n"
                "tok = Future('k').sign('v')\ntry:\n    TimestampSigner('k').unsign(tok, max_age=60)\n"
                "except Exception as e:\n    print(type(e).__name__)")),
    dict(id="test-trace-04", split="test", repo="pyjwt", key="exp",
         prompt="In this PyJWT repository, a token's exp claim is exactly equal to the current time and leeway is 0. "
                "Is the token accepted or rejected by the expiration check? Answer 'accepted' or 'rejected'.",
         accept=["rejected"], evidence=[("jwt/api_jwt.py", "if exp <= (now - leeway):", None)],
         check=("from jwt.api_jwt import PyJWT\ntry:\n    PyJWT()._validate_exp({'exp': 1000}, 1000, 0)\n"
                "    print('accepted')\nexcept Exception:\n    print('rejected')")),
    dict(id="test-trace-05", split="test", repo="pyjwt", key="verify_exp",
         prompt="In this PyJWT repository, jwt.decode is called with options={'verify_signature': False} and no "
                "other options. Is the exp claim still checked? Answer yes or no.",
         accept=["no"], evidence=[("jwt/api_jwt.py", 'options.setdefault("verify_exp", False)', None)],
         check=(f"import time, jwt\ntok = jwt.encode({{'exp': int(time.time()) - 100}}, '{JWT_KEY}')\n"
                "try:\n    jwt.decode(tok, options={'verify_signature': False})\n    print('no')\n"
                "except jwt.ExpiredSignatureError:\n    print('yes')")),
    dict(id="test-trace-06", split="test", repo="pyjwt", key="algorithms",
         prompt="In this PyJWT repository, jwt.decode(token, key) is called with signature verification on but "
                "without the algorithms argument. Which exception class is raised? Answer with the class name only.",
         accept=["DecodeError"],
         evidence=[("jwt/api_jwt.py", 'It is required that you pass in a value for the "algorithms" argument', None)],
         check=(f"import jwt\ntok = jwt.encode({{'a': 1}}, '{JWT_KEY}')\ntry:\n    jwt.decode(tok, '{JWT_KEY}')\n"
                "except Exception as e:\n    print(type(e).__name__)")),
    dict(id="test-trace-07", split="test", repo="paginate", key="last_page",
         prompt="In this paginate repository, Page(list(range(100)), page=99, items_per_page=10) is created. What is "
                "its page attribute? Answer with a number.",
         accept=["10"], evidence=[("paginate/__init__.py", "if self.page > self.last_page:", None)],
         check="from paginate import Page\nprint(Page(list(range(100)), page=99, items_per_page=10).page)"),
    dict(id="test-trace-08", split="test", repo="paginate", key="page",
         prompt="In this paginate repository, Page(list(range(50)), page='abc') is created. What is its page "
                "attribute? Answer with a number.",
         accept=["1"], evidence=[("paginate/__init__.py", "self.page = int(page)", None)],
         check="from paginate import Page\nprint(Page(list(range(50)), page='abc').page)"),
    dict(id="test-trace-09", split="test", repo="paginate", key="make_html_tag",
         prompt="In this paginate repository, what string does make_html_tag('a', text='Hi', href='/x', "
                "_class='btn') return? Answer with the exact string.",
         accept=['<a class="btn" href="/x">Hi</a>'], evidence=[("paginate/__init__.py", 'key = key.lstrip("_")', None)],
         check="from paginate import make_html_tag\nprint(make_html_tag('a', text='Hi', href='/x', _class='btn'))"),
    dict(id="test-trace-10", split="test", repo="docopt", key="increment",
         prompt="In this docopt repository, docopt('Usage: prog [-v...]', argv=['-v', '-v', '-v']) is called. What "
                "is result['-v']? Answer with the value only.",
         accept=["3"], evidence=[("docopt.py", "increment = 1", None)],
         check="from docopt import docopt\nprint(docopt('Usage: prog [-v...]', argv=['-v', '-v', '-v'])['-v'])"),
]

_ITS_CLOCK = '''
class Clock(TimestampSigner):
    now = 1_000_000

    def get_timestamp(self):
        return self.now
'''

FIX = [
    # ---------------------------------------------------------------- dev
    dict(id="dev-fix-01", split="dev", repo="itsdangerous", key="secret_keys",
         prompt="itsdangerous supports key rotation: secret_key can be a list of keys, oldest to newest. But values "
                "signed with an older key in the list are now rejected. Fix the bug.",
         file="itsdangerous/signer.py", old="for secret_key in reversed(self.secret_keys):",
         new="for secret_key in self.secret_keys[-1:]:",
         visible='''import unittest

from itsdangerous import Signer


class TestKeyRotation(unittest.TestCase):
    def test_old_key_still_verifies(self):
        token = Signer("old-key").sign("value")
        self.assertEqual(Signer(["old-key", "new-key"]).unsign(token), b"value")
''',
         hidden='''import unittest

from itsdangerous import BadSignature, Serializer, Signer


class TestKeyRotationHidden(unittest.TestCase):
    def test_middle_key_verifies(self):
        token = Signer("b").sign("v")
        self.assertEqual(Signer(["a", "b", "c"]).unsign(token), b"v")

    def test_newest_key_signs(self):
        self.assertEqual(Signer(["a", "b"]).sign("v"), Signer("b").sign("v"))

    def test_unknown_key_rejected(self):
        with self.assertRaises(BadSignature):
            Signer(["a", "b"]).unsign(Signer("c").sign("v"))

    def test_serializer_rotation(self):
        self.assertEqual(Serializer(["a", "b"]).loads(Serializer("a").dumps({"x": 1})), {"x": 1})
'''),
    dict(id="dev-fix-02", split="dev", repo="pyjwt", key="leeway",
         prompt="In PyJWT, the leeway argument of jwt.decode is meant to allow a little clock skew, but tokens that "
                "expired a few seconds ago are rejected even with a large leeway. Fix the bug.",
         file="jwt/api_jwt.py", old="if exp <= (now - leeway):", new="if exp <= (now + leeway):",
         visible=f'''import time
import unittest

import jwt

KEY = "{JWT_KEY}"


class TestLeeway(unittest.TestCase):
    def test_leeway_allows_recently_expired_token(self):
        token = jwt.encode({{"exp": int(time.time()) - 5}}, KEY, algorithm="HS256")
        self.assertIn("exp", jwt.decode(token, KEY, algorithms=["HS256"], leeway=60))
''',
         hidden=f'''import time
import unittest
from datetime import timedelta

import jwt

KEY = "{JWT_KEY}"


class TestLeewayHidden(unittest.TestCase):
    def test_within_leeway(self):
        token = jwt.encode({{"exp": int(time.time()) - 5}}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"], leeway=timedelta(seconds=60))

    def test_beyond_leeway_rejected(self):
        token = jwt.encode({{"exp": int(time.time()) - 120}}, KEY, algorithm="HS256")
        with self.assertRaises(jwt.ExpiredSignatureError):
            jwt.decode(token, KEY, algorithms=["HS256"], leeway=60)

    def test_future_token_accepted(self):
        token = jwt.encode({{"exp": int(time.time()) + 120}}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"])
'''),
    dict(id="dev-fix-03", split="dev", repo="paginate", key="page_count",
         prompt="In paginate, when the number of items is an exact multiple of items_per_page, the Page reports an "
                "extra empty page at the end. Fix the bug.",
         file="paginate/__init__.py",
         old="self.page_count = ((self.item_count - 1) // self.items_per_page) + 1",
         new="self.page_count = (self.item_count // self.items_per_page) + 1",
         visible='''import unittest

from paginate import Page


class TestPageCount(unittest.TestCase):
    def test_exact_multiple(self):
        self.assertEqual(Page(list(range(40)), items_per_page=20).page_count, 2)
''',
         hidden='''import unittest

from paginate import Page


class TestPageCountHidden(unittest.TestCase):
    def test_counts(self):
        for n, per, pages in [(40, 20, 2), (41, 20, 3), (1, 20, 1), (20, 20, 1), (100, 10, 10)]:
            self.assertEqual(Page(list(range(n)), items_per_page=per).page_count, pages, (n, per))

    def test_last_page_has_no_next(self):
        page = Page(list(range(40)), page=2, items_per_page=20)
        self.assertEqual(page.last_page, 2)
        self.assertIsNone(page.next_page)
'''),
    dict(id="dev-fix-04", split="dev", repo="docopt", key="increment",
         prompt="In docopt, a repeatable flag such as -v... should count how many times it was given, but the count "
                "is wrong. Fix the bug.",
         file="docopt.py", old="increment = 1", new="increment = 0",
         visible='''import unittest

from docopt import docopt


class TestCounting(unittest.TestCase):
    def test_flag_counted(self):
        self.assertEqual(docopt("Usage: prog [-v...]", argv=["-v", "-v"]), {"-v": 2})
''',
         hidden='''import unittest

from docopt import docopt


class TestCountingHidden(unittest.TestCase):
    def test_counts(self):
        for n in (1, 2, 3):
            self.assertEqual(docopt("Usage: prog [-v...]", argv=["-v"] * n)["-v"], n)

    def test_repeated_arguments_still_collected(self):
        self.assertEqual(docopt("Usage: prog <f>...", argv=["a", "b"])["<f>"], ["a", "b"])
'''),
    dict(id="dev-fix-05", split="dev", repo="docopt", key="usage",
         prompt="docopt should find the usage section case-insensitively, but help text that starts with 'Usage:' "
                "(capital U) now fails with an error. Fix the bug.",
         file="docopt.py", old="usage_split = re.split(r'([Uu][Ss][Aa][Gg][Ee]:)', doc)",
         new="usage_split = re.split(r'(usage:)', doc)",
         visible='''import unittest

from docopt import docopt


class TestUsage(unittest.TestCase):
    def test_capitalised_usage(self):
        self.assertEqual(docopt("Usage: prog <name>", argv=["bob"]), {"<name>": "bob"})
''',
         hidden='''import unittest

from docopt import DocoptLanguageError, docopt


class TestUsageHidden(unittest.TestCase):
    def test_any_case(self):
        for word in ("Usage:", "usage:", "USAGE:"):
            self.assertEqual(docopt(word + " prog <name>", argv=["bob"]), {"<name>": "bob"})

    def test_two_usage_sections_rejected(self):
        with self.assertRaises(DocoptLanguageError):
            docopt("Usage: prog\\n\\nusage: prog2", argv=[])
'''),
    # ---------------------------------------------------------------- test
    dict(id="test-fix-01", split="test", repo="itsdangerous", key="max_age",
         prompt="In itsdangerous, TimestampSigner.unsign(value, max_age=N) should accept a signature that is exactly "
                "N seconds old, but it raises SignatureExpired. Fix the bug.",
         file="itsdangerous/timed.py", old="if age > max_age:", new="if age >= max_age:",
         visible='''import unittest

from itsdangerous import TimestampSigner
''' + _ITS_CLOCK + '''

class TestMaxAge(unittest.TestCase):
    def test_exactly_max_age_is_valid(self):
        signer = Clock("k")
        token = signer.sign("v")
        signer.now += 10
        self.assertEqual(signer.unsign(token, max_age=10), b"v")
''',
         hidden='''import unittest

from itsdangerous import SignatureExpired, TimestampSigner
''' + _ITS_CLOCK + '''

class TestMaxAgeHidden(unittest.TestCase):
    def test_boundaries(self):
        signer = Clock("k")
        token = signer.sign("v")
        signer.now += 10
        self.assertEqual(signer.unsign(token, max_age=10), b"v")
        self.assertEqual(signer.unsign(token, max_age=11), b"v")
        with self.assertRaises(SignatureExpired):
            signer.unsign(token, max_age=9)
'''),
    dict(id="test-fix-02", split="test", repo="itsdangerous", key="decompress",
         prompt="URLSafeSerializer in itsdangerous can no longer load the tokens it creates for large payloads, "
                "although small payloads still round-trip. Fix the bug.",
         file="itsdangerous/url_safe.py", old='if payload.startswith(b"."):', new='if payload.startswith(b"-"):',
         visible='''import unittest

from itsdangerous import URLSafeSerializer


class TestLargePayload(unittest.TestCase):
    def test_large_round_trip(self):
        s = URLSafeSerializer("k")
        data = {"text": "a" * 500}
        self.assertEqual(s.loads(s.dumps(data)), data)
''',
         hidden='''import unittest

from itsdangerous import URLSafeSerializer, URLSafeTimedSerializer


class TestPayloadsHidden(unittest.TestCase):
    def test_round_trips(self):
        for cls in (URLSafeSerializer, URLSafeTimedSerializer):
            s = cls("k")
            for data in ({"a": 1}, {"text": "a" * 500}, list(range(300))):
                self.assertEqual(s.loads(s.dumps(data)), data)

    def test_large_payload_is_compressed(self):
        self.assertTrue(URLSafeSerializer("k").dumps({"text": "a" * 500}).startswith("."))
'''),
    dict(id="test-fix-03", split="test", repo="itsdangerous", key="make_signer",
         prompt="In itsdangerous, Serializer.dumps(obj, salt='x') followed by Serializer.loads(token, salt='x') with "
                "the same salt fails with BadSignature. Fix the bug.",
         file="itsdangerous/serializer.py",
         old="yield self.make_signer(salt)", new="yield self.make_signer()",
         visible='''import unittest

from itsdangerous import Serializer


class TestSalt(unittest.TestCase):
    def test_custom_salt_round_trip(self):
        s = Serializer("k")
        self.assertEqual(s.loads(s.dumps({"a": 1}, salt="x"), salt="x"), {"a": 1})
''',
         hidden='''import unittest

from itsdangerous import BadSignature, Serializer


class TestSaltHidden(unittest.TestCase):
    def test_round_trip(self):
        s = Serializer("k")
        self.assertEqual(s.loads(s.dumps([1, 2], salt="activate"), salt="activate"), [1, 2])

    def test_salts_are_separate(self):
        s = Serializer("k")
        with self.assertRaises(BadSignature):
            s.loads(s.dumps({"a": 1}, salt="activate"), salt="reset")

    def test_default_salt(self):
        s = Serializer("k")
        self.assertEqual(s.loads(s.dumps("v")), "v")
'''),
    dict(id="test-fix-04", split="test", repo="pyjwt", key="nbf",
         prompt="PyJWT rejects tokens whose nbf (not before) time is already in the past, raising "
                "ImmatureSignatureError. Fix the bug.",
         file="jwt/api_jwt.py", old="if nbf > (now + leeway):", new="if nbf < (now + leeway):",
         visible=f'''import time
import unittest

import jwt

KEY = "{JWT_KEY}"


class TestNotBefore(unittest.TestCase):
    def test_past_nbf_accepted(self):
        token = jwt.encode({{"nbf": int(time.time()) - 10}}, KEY, algorithm="HS256")
        self.assertIn("nbf", jwt.decode(token, KEY, algorithms=["HS256"]))
''',
         hidden=f'''import time
import unittest

import jwt

KEY = "{JWT_KEY}"


class TestNotBeforeHidden(unittest.TestCase):
    def test_past_nbf_accepted(self):
        token = jwt.encode({{"nbf": int(time.time()) - 10}}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"])

    def test_future_nbf_rejected(self):
        token = jwt.encode({{"nbf": int(time.time()) + 100}}, KEY, algorithm="HS256")
        with self.assertRaises(jwt.ImmatureSignatureError):
            jwt.decode(token, KEY, algorithms=["HS256"])

    def test_future_nbf_within_leeway(self):
        token = jwt.encode({{"nbf": int(time.time()) + 5}}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"], leeway=30)
'''),
    dict(id="test-fix-05", split="test", repo="pyjwt", key="alg",
         prompt="In PyJWT, tokens created with jwt.encode(..., algorithm='HS512') cannot be decoded with "
                "algorithms=['HS512']; decoding fails with an algorithm error. Fix the bug.",
         file="jwt/api_jws.py", old='{"typ": self.header_typ, "alg": algorithm_}',
         new='{"typ": self.header_typ, "alg": "HS256"}',
         visible=f'''import unittest

import jwt

KEY = "{JWT_KEY}"


class TestAlgorithmHeader(unittest.TestCase):
    def test_hs512_round_trip(self):
        token = jwt.encode({{"a": 1}}, KEY, algorithm="HS512")
        self.assertEqual(jwt.decode(token, KEY, algorithms=["HS512"]), {{"a": 1}})
''',
         hidden=f'''import unittest

import jwt

KEY = "{JWT_KEY}"


class TestAlgorithmHeaderHidden(unittest.TestCase):
    def test_round_trips(self):
        for alg in ("HS256", "HS384", "HS512"):
            token = jwt.encode({{"a": 1}}, KEY, algorithm=alg)
            self.assertEqual(jwt.get_unverified_header(token)["alg"], alg)
            self.assertEqual(jwt.decode(token, KEY, algorithms=[alg]), {{"a": 1}})
'''),
    dict(id="test-fix-06", split="test", repo="pyjwt", key="require",
         prompt="In PyJWT, options={'require': [...]} does not always raise MissingRequiredClaimError when a "
                "required claim is missing from the token. Fix the bug.",
         file="jwt/api_jwt.py", old='for claim in options["require"]:', new='for claim in options["require"][1:]:',
         visible=f'''import unittest

import jwt

KEY = "{JWT_KEY}"


class TestRequire(unittest.TestCase):
    def test_missing_required_claim(self):
        token = jwt.encode({{"a": 1}}, KEY, algorithm="HS256")
        with self.assertRaises(jwt.MissingRequiredClaimError):
            jwt.decode(token, KEY, algorithms=["HS256"], options={{"require": ["exp"]}})
''',
         hidden=f'''import time
import unittest

import jwt

KEY = "{JWT_KEY}"


class TestRequireHidden(unittest.TestCase):
    def test_each_missing_claim_raises(self):
        token = jwt.encode({{"exp": int(time.time()) + 100}}, KEY, algorithm="HS256")
        for require in (["iss"], ["iss", "exp"], ["exp", "iss"]):
            with self.assertRaises(jwt.MissingRequiredClaimError):
                jwt.decode(token, KEY, algorithms=["HS256"], options={{"require": require}})

    def test_present_claims_pass(self):
        token = jwt.encode({{"exp": int(time.time()) + 100, "iss": "me"}}, KEY, algorithm="HS256")
        jwt.decode(token, KEY, algorithms=["HS256"], options={{"require": ["iss", "exp"]}})
'''),
    dict(id="test-fix-07", split="test", repo="paginate", key="last_item",
         prompt="A page footer built with paginate shows 'items 1 to 21 of 100' for the first page with 20 items "
                "per page. Fix the bug in paginate.",
         file="paginate/__init__.py",
         old="self.last_item = min(self.first_item + items_per_page - 1, self.item_count)",
         new="self.last_item = min(self.first_item + items_per_page, self.item_count)",
         visible='''import unittest

from paginate import Page


class TestLastItem(unittest.TestCase):
    def test_first_page(self):
        self.assertEqual(Page(list(range(100)), page=1, items_per_page=20).last_item, 20)
''',
         hidden='''import unittest

from paginate import Page


class TestItemsHidden(unittest.TestCase):
    def test_ranges(self):
        for n, page, per, first, last in [(100, 1, 20, 1, 20), (100, 3, 20, 41, 60), (95, 5, 20, 81, 95), (5, 1, 10, 1, 5)]:
            p = Page(list(range(n)), page=page, items_per_page=per)
            self.assertEqual((p.first_item, p.last_item), (first, last))
            self.assertEqual(len(p), last - first + 1)
'''),
    dict(id="test-fix-08", split="test", repo="paginate", key="next_page",
         prompt="On the last page, paginate's Page still reports a next_page, so the 'next' link points past the "
                "end. Fix the bug.",
         file="paginate/__init__.py", old="if self.page < self.last_page:", new="if self.page <= self.last_page:",
         visible='''import unittest

from paginate import Page


class TestNextPage(unittest.TestCase):
    def test_last_page_has_no_next(self):
        self.assertIsNone(Page(list(range(30)), page=2, items_per_page=20).next_page)
''',
         hidden='''import unittest

from paginate import Page


class TestNextPageHidden(unittest.TestCase):
    def test_next_and_previous(self):
        first = Page(list(range(30)), page=1, items_per_page=20)
        last = Page(list(range(30)), page=2, items_per_page=20)
        single = Page(list(range(5)), page=1, items_per_page=20)
        self.assertEqual((first.previous_page, first.next_page), (None, 2))
        self.assertEqual((last.previous_page, last.next_page), (1, None))
        self.assertEqual((single.previous_page, single.next_page), (None, None))
'''),
    dict(id="test-fix-09", split="test", repo="paginate", key="make_html_tag",
         prompt="paginate's make_html_tag is supposed to let callers write _class='x' to set the HTML class "
                "attribute, but the generated tag contains '_class=' literally. Fix the bug.",
         file="paginate/__init__.py", old='key = key.lstrip("_")', new='key = key.lstrip("-")',
         visible='''import unittest

from paginate import make_html_tag


class TestHtmlTag(unittest.TestCase):
    def test_class_attribute(self):
        self.assertEqual(make_html_tag("span", text="a", _class="x"), '<span class="x">a</span>')
''',
         hidden='''import unittest

from paginate import make_html_tag


class TestHtmlTagHidden(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(make_html_tag("a", text="Hi", href="/x", _class="btn"), '<a class="btn" href="/x">Hi</a>')
        self.assertEqual(make_html_tag("a", href="/y"), '<a href="/y">')
        self.assertEqual(make_html_tag("span", text="t", _for="z"), '<span for="z">t</span>')
'''),
    dict(id="test-fix-10", split="test", repo="docopt", key="default",
         prompt="docopt ignores option defaults written as '[Default: 5]' with a capital D, although defaults "
                "should be case-insensitive. Fix the bug.",
         file="docopt.py", old=r"matched = re.findall('\[default: (.*)\]', description, flags=re.I)",
         new=r"matched = re.findall('\[default: (.*)\]', description)",
         visible='''import unittest

from docopt import docopt

DOC = """Usage: prog [--n=<n>]

Options:
  --n=<n>  Number of things [Default: 5].
"""


class TestDefaults(unittest.TestCase):
    def test_capitalised_default(self):
        self.assertEqual(docopt(DOC, argv=[])["--n"], "5")
''',
         hidden='''import unittest

from docopt import docopt


class TestDefaultsHidden(unittest.TestCase):
    def test_any_case(self):
        for word in ("default", "Default", "DEFAULT"):
            doc = "Usage: prog [--n=<n>]\\n\\nOptions:\\n  --n=<n>  Things [%s: 5].\\n" % word
            self.assertEqual(docopt(doc, argv=[])["--n"], "5")
            self.assertEqual(docopt(doc, argv=["--n=7"])["--n"], "7")
'''),
]
