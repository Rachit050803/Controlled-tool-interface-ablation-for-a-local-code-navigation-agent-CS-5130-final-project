import unittest

from docopt import docopt


class TestDefaultsHidden(unittest.TestCase):
    def test_any_case(self):
        for word in ("default", "Default", "DEFAULT"):
            doc = "Usage: prog [--n=<n>]\n\nOptions:\n  --n=<n>  Things [%s: 5].\n" % word
            self.assertEqual(docopt(doc, argv=[])["--n"], "5")
            self.assertEqual(docopt(doc, argv=["--n=7"])["--n"], "7")
