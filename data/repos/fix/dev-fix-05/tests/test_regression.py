import unittest

from docopt import docopt


class TestUsage(unittest.TestCase):
    def test_capitalised_usage(self):
        self.assertEqual(docopt("Usage: prog <name>", argv=["bob"]), {"<name>": "bob"})
