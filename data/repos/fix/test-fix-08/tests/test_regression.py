import unittest

from paginate import Page


class TestNextPage(unittest.TestCase):
    def test_last_page_has_no_next(self):
        self.assertIsNone(Page(list(range(30)), page=2, items_per_page=20).next_page)
