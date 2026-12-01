import unittest
from pathlib import Path
from unittest.mock import patch

from inventory import InventoryError, OwnedFixtures


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.fixtures = OwnedFixtures()

    def project(self, text):
        path = self.fixtures.write("case.lock", text.encode("utf-8"))
        return self.fixtures.read(path)

    def test_sorted_normalized(self):
        self.assertEqual(self.project('version=1\n[[package]]\nname="Beta"\nversion="2.0"\n'
                                      '[[package]]\nname="alpha"\nversion="1.0"\n'),
                         [{"name": "alpha", "version": "1.0"}, {"name": "beta", "version": "2.0"}])

    def test_duplicate(self):
        with self.assertRaisesRegex(InventoryError, "^DUPLICATE_PACKAGE$"):
            self.project('version=1\n[[package]]\nname="Alpha"\nversion="1.0"\n'
                         '[[package]]\nname="alpha"\nversion="1.0"\n')

    def test_invalid(self):
        cases = ['secret=[', 'version=1\n[[package]]\nname="SECRET"',
                 'version=1\npackage=[1]', 'version=1',
                 'version=1\n[[package]]\nname=42\nversion="secret"',
                 'version=1\n[[package]]\nname="alpha"\nversion=42']
        for index, text in enumerate(cases):
            with self.subTest(index=index):
                path = self.fixtures.write(f"invalid{index}.lock", text.encode())
                with self.assertRaisesRegex(InventoryError, "^INVALID_LOCK$"):
                    self.fixtures.read(path)

    def test_utf8_only(self):
        path = self.fixtures.write("bad.lock", b"\xff")
        with self.assertRaisesRegex(InventoryError, "^INVALID_LOCK$"):
            self.fixtures.read(path)

    def test_unsupported_before_projection(self):
        for index, value in enumerate(['2', 'true', '"1"']):
            path = self.fixtures.write(f"version{index}.lock", f"version={value}\npackage=[42]".encode())
            with self.assertRaisesRegex(InventoryError, "^UNSUPPORTED_LOCK_VERSION$"):
                self.fixtures.read(path)

    def test_empty(self):
        self.assertEqual(self.project('version=1\npackage=[]'), [])

    def test_ignored_fields(self):
        self.assertEqual(self.project('version=1\nrevision="ignored"\npackage=[]\nother=42'), [])

    def test_paths(self):
        with self.assertRaisesRegex(InventoryError, "^INVALID_PATH$"):
            self.fixtures.write("../escape.lock", b"")
        with self.assertRaisesRegex(InventoryError, "^INVALID_PATH$"):
            self.fixtures.read(Path(__file__))
        path = self.fixtures.write("reparse.lock", b"version=1\npackage=[]")
        with patch("inventory._plain", return_value=False):
            with self.assertRaisesRegex(InventoryError, "^INVALID_PATH$"):
                self.fixtures.read(path)

    def test_order_independent(self):
        alpha = '[[package]]\nname="alpha"\nversion="1.0"\n'
        beta = '[[package]]\nname="beta"\nversion="2.0"\n'
        first = self.fixtures.write("first.lock", ("version=1\n" + alpha + beta).encode())
        second = self.fixtures.write("second.lock", ("version=1\n" + beta + alpha).encode())
        self.assertEqual(self.fixtures.read(first), self.fixtures.read(second))


if __name__ == "__main__":
    unittest.main()
