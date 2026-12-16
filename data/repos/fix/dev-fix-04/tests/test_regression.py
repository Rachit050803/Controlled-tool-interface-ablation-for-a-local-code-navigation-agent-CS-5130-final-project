import unittest

from docopt import docopt


class TestCounting(unittest.TestCase):
    def test_flag_counted(self):
        self.assertEqual(docopt("Usage: prog [-v...]", argv=["-v", "-v"]), {"-v": 2})
