import importlib.util
import os
import unittest

# Load Database.py directly so the test does not need the optional dependencies
# that INEX/__init__.py imports.
_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "INEX", "Database.py")
_spec = importlib.util.spec_from_file_location("inex_database", _PATH)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
Database = _module.Database


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.assertTrue(
            self.db.create_table(
                "users",
                {
                    "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
                    "username": "TEXT NOT NULL",
                    "email": "TEXT",
                    "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
                },
            )
        )
        for name, email in (("ann", "ann@example.com"), ("bob", "bob@example.com")):
            self.db.connection.execute("INSERT INTO users (username, email) VALUES (?, ?)", (name, email))

    def test_fetch_all_without_where(self):
        rows = self.db.fetch("users", columns=["username", "email"], type="all")
        self.assertEqual([r["username"] for r in rows], ["ann", "bob"])

    def test_fetch_one_with_bound_value_as_in_readme(self):
        row = self.db.fetch("users", columns=["*"], where=["email = ?", "bob@example.com"], type="one")
        self.assertEqual(row["username"], "bob")

    def test_where_value_is_bound_not_interpolated(self):
        rows = self.db.fetch("users", where=["email = ?", "x' OR '1'='1"], type="all")
        self.assertEqual(rows, [])

    def test_table_name_must_be_an_identifier(self):
        with self.assertRaises(ValueError):
            self.db.fetch("users; DROP TABLE users", type="all")
        with self.assertRaises(ValueError):
            self.db.create_table("t (x INTEGER); DROP TABLE users; --", {"id": "INTEGER"})
        self.assertEqual(len(self.db.fetch("users", type="all")), 2)

    def test_column_names_and_types_are_checked(self):
        with self.assertRaises(ValueError):
            self.db.fetch("users", columns=["username FROM users; --"], type="all")
        with self.assertRaises(ValueError):
            self.db.create_table("t2", {"a b": "TEXT"})
        with self.assertRaises(ValueError):
            self.db.create_table("t3", {"a": "TEXT); DROP TABLE users; --"})


if __name__ == "__main__":
    unittest.main()
