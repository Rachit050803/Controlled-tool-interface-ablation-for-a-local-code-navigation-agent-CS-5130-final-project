import unittest

from docopt import docopt


class TestCountingHidden(unittest.TestCase):
    def test_counts(self):
        for n in (1, 2, 3):
            self.assertEqual(docopt("Usage: prog [-v...]", argv=["-v"] * n)["-v"], n)

    def test_repeated_arguments_still_collected(self):
        self.assertEqual(docopt("Usage: prog <f>...", argv=["a", "b"])["<f>"], ["a", "b"])
