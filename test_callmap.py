import ast
import tempfile
import unittest
from pathlib import Path

from callmap import changes, contract, document, publish, scan, signature


class Contracts(unittest.TestCase):
    def example(self, args):
        return contract(ast.parse(f"def f({args}): pass").body[0])

    def test_boundaries(self):
        spec = self.example("x, /, y=2, *, z, **opts")
        self.assertEqual(signature(spec), "(x, /, y=..., *, z, **opts)")
        self.assertEqual(signature(self.example("*args, key=None")), "(*args, key=...)")

    def test_compatibility(self):
        for args, level in [("b, a", "risk"), ("a, b, c", "risk"),
                            ("a, b, *, c=None", "changed"), ("a, /, b", "risk")]:
            with self.subTest(args=args):
                self.assertEqual(next(changes({"f": self.example("a, b")},
                                              {"f": self.example(args)}))[0], level)

    def test_async_and_removal(self):
        item = self.example("")
        for current in [{}, {"f": dict(item, **{"async": True})}]:
            self.assertEqual(next(changes({"f": item}, current))[0], "risk")

    def test_scan_and_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("raise RuntimeError()\nclass C:\n async def run(self, key='secret'): pass\n def _hide(self): pass")
            (root / "test_app.py").write_text("def test_main(): pass")
            index = scan(root)
            self.assertEqual(list(index), ["a.py:C.run"])
            self.assertNotIn("secret", document(index))
            publish(root, index)
            publish(root, index)
            (root / "API_MAP.md").write_text("handwritten")
            with self.assertRaises(ValueError):
                publish(root, index)
            with self.assertRaises(ValueError):
                publish(root, {})

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "API_MAP.md").symlink_to(root / "missing")
            with self.assertRaises(ValueError):
                publish(root, {"a.py:f": self.example("")})
