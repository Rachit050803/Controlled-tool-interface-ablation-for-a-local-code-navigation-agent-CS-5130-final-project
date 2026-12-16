import unittest

from docopt import DocoptLanguageError, docopt


class TestUsageHidden(unittest.TestCase):
    def test_any_case(self):
        for word in ("Usage:", "usage:", "USAGE:"):
            self.assertEqual(docopt(word + " prog <name>", argv=["bob"]), {"<name>": "bob"})

    def test_two_usage_sections_rejected(self):
        with self.assertRaises(DocoptLanguageError):
            docopt("Usage: prog\n\nusage: prog2", argv=[])
