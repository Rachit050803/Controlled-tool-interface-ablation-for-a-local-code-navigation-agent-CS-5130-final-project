import unittest

from paginate import make_html_tag


class TestHtmlTag(unittest.TestCase):
    def test_class_attribute(self):
        self.assertEqual(make_html_tag("span", text="a", _class="x"), '<span class="x">a</span>')
