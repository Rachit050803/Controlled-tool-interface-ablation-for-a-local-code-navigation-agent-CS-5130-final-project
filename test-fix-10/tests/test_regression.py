import unittest

from docopt import docopt

DOC = """Usage: prog [--n=<n>]

Options:
  --n=<n>  Number of things [Default: 5].
"""


class TestDefaults(unittest.TestCase):
    def test_capitalised_default(self):
        self.assertEqual(docopt(DOC, argv=[])["--n"], "5")
