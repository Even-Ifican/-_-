import argparse
import ast
import json
import math
import sys
from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError


GRAMMAR = r'''
start: statement*

?statement: "def" NAME ":=" value -> const_decl
          | value                -> root_value

?value: signed_number
      | STRING                   -> string
      | dictionary
      | "${" expr "}"            -> expression

signed_number: SIGN? NUMBER

dictionary: "table" "(" [pair ("," pair)* [","]] ")"
pair: NAME "=>" value

?expr: sum

?sum: sum "+" product           -> add
    | sum "-" product           -> sub
    | product

?product: product "*" unary     -> mul
        | product "/" unary     -> div
        | unary

?unary: "-" unary                -> neg
      | "+" unary                -> pos
      | atom

?atom: NUMBER                    -> number
     | NAME                      -> variable
     | "(" expr ")"
     | "sqrt" "(" expr ")"       -> sqrt
     | "mod" "(" expr "," expr ")" -> mod

SIGN: "+" | "-"
NUMBER: /\d+\.\d+/
NAME: /[a-z][a-z0-9_]*/
STRING: /'([^'\\]|\\.)*'/

COMMENT: /--\[\[[\s\S]*?\]\]/

%ignore /--\[\[[\s\S]*?\]\]/
%ignore /\s+/
'''


class ExpressionEvaluator(Transformer):
    """Вычисляет арифметические выражения."""

    def __init__(self, constants):
        super().__init__()
        self.constants = constants

    def number(self, items):
        return float(items[0])

    def variable(self, items):
        name = str(items[0])

        if name not in self.constants:
            raise ValueError(f"Неизвестная константа: {name}")

        value = self.constants[name]

        if not isinstance(value, (int, float)):
            raise ValueError(
                f"Константа {name} не является числом"
            )

        return value

    def add(self, items):
        return items[0] + items[1]

    def sub(self, items):
        return items[0] - items[1]

    def mul(self, items):
        return items[0] * items[1]

    def div(self, items):
        if items[1] == 0:
            raise ValueError("Деление на ноль")
        return items[0] / items[1]

    def neg(self, items):
        return -items[0]

    def pos(self, items):
        return +items[0]

    def sqrt(self, items):
        if items[0] < 0:
            raise ValueError(
                "Корень из отрицательного числа"
            )
        return math.sqrt(items[0])

    def mod(self, items):
        if items[1] == 0:
            raise ValueError(
                "Остаток от деления на ноль"
            )
        return items[0] % items[1]


class ValueBuilder(Transformer):
    """Преобразует синтаксическое дерево в Python-значения."""

    def __init__(self, constants):
        super().__init__()
        self.constants = constants

    def signed_number(self, items):
        number = float(items[-1])

        if items and str(items[0]) == "-":
            return -number

        return number

    def string(self, items):
        raw = str(items[0])
        return ast.literal_eval(raw)

    def pair(self, items):
        return str(items[0]), items[1]

    def dictionary(self, items):
        result = {}

        for key, value in items:
            if key in result:
                raise ValueError(
                    f"Повторяющийся ключ: {key}"
                )

            result[key] = value

        return result

    def expression(self, items):
        tree = items[0]

        return ExpressionEvaluator(
            self.constants
        ).transform(tree)

    def const_decl(self, items):
        name = str(items[0])
        value = items[1]

        if name in self.constants:
            raise ValueError(
                f"Константа {name} уже объявлена"
            )

        self.constants[name] = value
        return None

    def root_value(self, items):
        return items[0]


def parse_config(source):
    """Разбирает исходный текст конфигурации."""

    parser = Lark(
        GRAMMAR,
        parser="lalr",
        start="start"
    )

    tree = parser.parse(source)

    constants = {}
    builder = ValueBuilder(constants)
    root = None

    for statement in tree.children:
        try:
            result = builder.transform(statement)

        except VisitError as error:
            original = error

            while isinstance(original, VisitError):
                original = original.orig_exc

            raise original from error

        if result is not None:
            if root is not None:
                raise ValueError(
                    "Должен быть только один корневой словарь"
                )

            root = result

    if not isinstance(root, dict):
        raise ValueError(
            "Корневым значением должен быть table(...)"
        )

    return root


def toml_string(value):
    """Формирует строку TOML."""
    return json.dumps(value, ensure_ascii=False)


def toml_value(value):
    """Преобразует Python-значение в TOML."""

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, str):
        return toml_string(value)

    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(
                "Недопустимое число для TOML"
            )

        return repr(value)

    if isinstance(value, list):
        values = [
            toml_value(item)
            for item in value
        ]

        return "[" + ", ".join(values) + "]"

    raise ValueError(
        f"Неподдерживаемый тип: {type(value).__name__}"
    )


def to_toml(data):
    """Преобразует словарь в TOML."""

    lines = []

    def emit(table, path, is_root=False):
        if not is_root:
            if lines:
                lines.append("")

            lines.append(
                "[" + ".".join(path) + "]"
            )

        nested = []

        for key, value in table.items():
            if isinstance(value, dict):
                nested.append((key, value))
            else:
                lines.append(
                    f"{key} = {toml_value(value)}"
                )

        for key, value in nested:
            emit(
                value,
                path + [key]
            )

    emit(data, [], True)

    return "\n".join(lines) + "\n"


def main():
    """Запускает программу командной строки."""

    cli = argparse.ArgumentParser(
        description="Транслятор варианта 14"
    )

    cli.add_argument(
        "output",
        help="Путь к выходному TOML-файлу"
    )

    args = cli.parse_args()
    source = sys.stdin.read()

    try:
        data = parse_config(source)
        result = to_toml(data)

        Path(args.output).write_text(
            result,
            encoding="utf-8"
        )

    except (
        UnexpectedInput,
        ValueError,
        TypeError,
        OSError
    ) as error:
        print(
            f"Ошибка: {error}",
            file=sys.stderr
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
