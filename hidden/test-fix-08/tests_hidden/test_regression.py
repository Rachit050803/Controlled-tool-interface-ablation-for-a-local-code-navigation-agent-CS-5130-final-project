import unittest

from paginate import Page


class TestNextPageHidden(unittest.TestCase):
    def test_next_and_previous(self):
        first = Page(list(range(30)), page=1, items_per_page=20)
        last = Page(list(range(30)), page=2, items_per_page=20)
        single = Page(list(range(5)), page=1, items_per_page=20)
        self.assertEqual((first.previous_page, first.next_page), (None, 2))
        self.assertEqual((last.previous_page, last.next_page), (1, None))
        self.assertEqual((single.previous_page, single.next_page), (None, None))
