import unittest
from src.main import parse_config, to_toml


class Variant14Tests(unittest.TestCase):
    def test_numbers_strings_and_dictionary(self):
        data = parse_config("table(number => -12.5, text => 'hello')")
        self.assertEqual(data, {"number": -12.5, "text": "hello"})

    def test_nested_dictionary_and_comment(self):
        source = "--[[ multi\nline ]]\ntable(server => table(port => 8080.0))"
        self.assertEqual(parse_config(source), {"server": {"port": 8080.0}})

    def test_constant_and_arithmetic(self):
        source = "def base := 10.0\ntable(a => ${base + 2.0 * 3.0})"
        self.assertEqual(parse_config(source)["a"], 16.0)

    def test_functions(self):
        source = "table(a => ${sqrt(81.0)}, b => ${mod(10.0, 3.0)})"
        self.assertEqual(parse_config(source), {"a": 9.0, "b": 1.0})

    def test_toml_output(self):
        result = to_toml({"name": "demo", "db": {"port": 5432.0}})
        self.assertIn('name = "demo"', result)
        self.assertIn("[db]", result)
        self.assertIn("port = 5432.0", result)

    def test_unknown_constant(self):
        with self.assertRaises(Exception):
            parse_config("table(a => ${missing + 1.0})")

    def test_division_by_zero(self):
        with self.assertRaises(Exception):
            parse_config("table(a => ${1.0 / 0.0})")


if __name__ == "__main__":
    unittest.main()
