import unittest

from ifablate.parsing import ParseError, parse_tool_call


class TestParsing(unittest.TestCase):
    def test_json_format(self):
        c = parse_tool_call('ok\n<tool_call>\n{"name": "view", "arguments": {"path": "a.py"}}\n</tool_call>')
        self.assertEqual((c.name, c.arguments, c.n_calls), ("view", {"path": "a.py"}, 1))

    def test_xml_format(self):
        text = ("<tool_call>\n<function=edit>\n<parameter=path>\na.py\n</parameter>\n<parameter=new_text>\n"
                "    return a + b\n</parameter>\n</function>\n</tool_call>")
        c = parse_tool_call(text)
        self.assertEqual(c.name, "edit")
        self.assertEqual(c.arguments, {"path": "a.py", "new_text": "    return a + b"})

    def test_thinking_is_ignored(self):
        text = '<think>maybe <tool_call>{"name": "x"}</tool_call></think>\n<tool_call>{"name": "list_dir", "arguments": {}}</tool_call>'
        self.assertEqual(parse_tool_call(text).name, "list_dir")
        self.assertEqual(parse_tool_call('thinking...</think><tool_call>{"name": "run_tests"}</tool_call>').name,
                         "run_tests")

    def test_multiple_calls_counted(self):
        t = '<tool_call>{"name": "a", "arguments": {}}</tool_call><tool_call>{"name": "b", "arguments": {}}</tool_call>'
        c = parse_tool_call(t)
        self.assertEqual((c.name, c.n_calls), ("a", 2))

    def test_string_arguments_and_unclosed_tag(self):
        c = parse_tool_call('<tool_call>{"name": "view", "arguments": "{\\"path\\": \\"b.py\\"}"}')
        self.assertEqual(c.arguments, {"path": "b.py"})

    def test_fenced_fallback(self):
        c = parse_tool_call('```json\n{"name": "submit", "arguments": {"answer": "30"}}\n```')
        self.assertEqual(c.arguments["answer"], "30")

    def test_malformed(self):
        for bad in ["I will look at the file.", "<tool_call>{name: view}</tool_call>",
                    '<tool_call>{"arguments": {}}</tool_call>']:
            with self.assertRaises(ParseError):
                parse_tool_call(bad)
