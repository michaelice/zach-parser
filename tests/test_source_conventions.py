"""Check source comments, docstrings and package naming in a checkout."""
import ast
import io
from pathlib import Path
import tokenize
import unicodedata
import unittest

ROOT = Path(__file__).resolve().parents[1]


def has_ideograph(text):
    return any("IDEOGRAPH" in unicodedata.name(ch, "") for ch in text)


class SourceConventions(unittest.TestCase):
    def test_comments_and_documentation(self):
        bad = []
        for directory in ("zach_parser", "tools", "tests"):
            for path in (ROOT / directory).rglob("*.py"):
                src = path.read_text(encoding="utf-8")
                for token in tokenize.generate_tokens(io.StringIO(src).readline):
                    if token.type == tokenize.COMMENT and has_ideograph(token.string):
                        bad.append((str(path.relative_to(ROOT)), token.start[0]))
                for node in ast.walk(ast.parse(src)):
                    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                        if isinstance(node.value.value, str) and has_ideograph(node.value.value):
                            bad.append((str(path.relative_to(ROOT)), node.lineno))
        for name in ("Dockerfile", "compose.yaml", "requirements.txt", ".dockerignore", ".gitignore",
                     "zach_parser/config/service_conf.yaml"):
            for number, line in enumerate((ROOT / name).read_text().splitlines(), 1):
                if "#" in line and has_ideograph(line.partition("#")[2]):
                    bad.append((name, number))
        self.assertEqual(bad, [])

    def test_deployment_entrypoint(self):
        self.assertTrue((ROOT / "zach_parser/app.py").is_file())
        self.assertIn('"zach_parser.app:app"', (ROOT / "Dockerfile").read_text())
