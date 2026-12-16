import unittest

from paginate import Page


class TestPageCountHidden(unittest.TestCase):
    def test_counts(self):
        for n, per, pages in [(40, 20, 2), (41, 20, 3), (1, 20, 1), (20, 20, 1), (100, 10, 10)]:
            self.assertEqual(Page(list(range(n)), items_per_page=per).page_count, pages, (n, per))

    def test_last_page_has_no_next(self):
        page = Page(list(range(40)), page=2, items_per_page=20)
        self.assertEqual(page.last_page, 2)
        self.assertIsNone(page.next_page)
