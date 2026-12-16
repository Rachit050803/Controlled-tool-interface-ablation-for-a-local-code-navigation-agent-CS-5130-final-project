import unittest

from paginate import Page


class TestPageCount(unittest.TestCase):
    def test_exact_multiple(self):
        self.assertEqual(Page(list(range(40)), items_per_page=20).page_count, 2)
