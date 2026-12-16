import unittest

from paginate import Page


class TestItemsHidden(unittest.TestCase):
    def test_ranges(self):
        for n, page, per, first, last in [(100, 1, 20, 1, 20), (100, 3, 20, 41, 60), (95, 5, 20, 81, 95), (5, 1, 10, 1, 5)]:
            p = Page(list(range(n)), page=page, items_per_page=per)
            self.assertEqual((p.first_item, p.last_item), (first, last))
            self.assertEqual(len(p), last - first + 1)
