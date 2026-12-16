import unittest

from paginate import make_html_tag


class TestHtmlTagHidden(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(make_html_tag("a", text="Hi", href="/x", _class="btn"), '<a class="btn" href="/x">Hi</a>')
        self.assertEqual(make_html_tag("a", href="/y"), '<a href="/y">')
        self.assertEqual(make_html_tag("span", text="t", _for="z"), '<span for="z">t</span>')
