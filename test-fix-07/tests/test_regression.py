import unittest

from paginate import Page


class TestLastItem(unittest.TestCase):
    def test_first_page(self):
        self.assertEqual(Page(list(range(100)), page=1, items_per_page=20).last_item, 20)
