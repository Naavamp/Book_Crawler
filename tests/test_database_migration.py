"""Tests for migrating older database schemas without losing data."""

import os
import unittest
import uuid
import psycopg

from dotenv import load_dotenv
from psycopg import sql
from psycopg.conninfo import make_conninfo
from book_database import BookDB
from general_database import GeneralDB

load_dotenv()

URL = os.getenv("TEST_DATABASE_URL")


@unittest.skipUnless(URL, "Set TEST_DATABASE_URL first")
class TestDatabaseMigration(unittest.TestCase):

    def setUp(self):
        self.schema = "migration_test_" + uuid.uuid4().hex

        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute(
                sql.SQL("CREATE SCHEMA {}").format(
                    sql.Identifier(self.schema)
                )
            )

        self.addCleanup(self.remove_schema)

        self.address = make_conninfo(
            URL, options=f"-c search_path={self.schema}"
        )

    def remove_schema(self):
        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(self.schema)
                )
            )

    def create_old_schema(self, duplicates=False):
        """Creates tables matching the older database structure."""

        with psycopg.connect(self.address) as conn:
            conn.execute("""
                CREATE TABLE pages (
                    id SERIAL PRIMARY KEY,
                    url VARCHAR(255),
                    status INTEGER,
                    title VARCHAR(255),
                    text TEXT
                )
            """)

            conn.execute("""
                CREATE TABLE links (
                    id SERIAL PRIMARY KEY,
                    from_url VARCHAR(255),
                    to_url VARCHAR(255)
                )
            """)

            conn.execute("""
                INSERT INTO pages(url, status, title, text)
                VALUES ('https://example.com/page', 200,
                        'Original title', 'Original text')
            """)

            conn.execute("""
                INSERT INTO links(from_url, to_url)
                VALUES ('https://example.com/page',
                        'https://example.com/other')
            """)

            if duplicates:
                conn.execute("""
                    INSERT INTO pages(url, status, title, text)
                    VALUES ('https://example.com/page', 200,
                            'Second title', 'Second text')
                """)

    def check_migration(self, database_class):
        self.create_old_schema()

        db = database_class(self.address)

        try:
            self.assertEqual(db.count("pages"), 1)
            self.assertEqual(db.count("links"), 1)

            original = db.conn.execute(
                "SELECT title, text FROM pages"
            ).fetchone()

            self.assertEqual(
                original,
                ("Original title", "Original text")
            )

            db.save_page(
                "https://example.com/page",
                200,
                "Updated title",
                "Updated text"
            )

            self.assertEqual(db.count("pages"), 1)

            long_url = "https://example.com/" + "a" * 500
            long_title = "Long title " * 50

            db.save_page(
                long_url, 200, long_title, "Long URL test"
            )

            db.save_link(long_url, long_url)
            db.commit()

            self.assertEqual(db.count("pages"), 2)
            self.assertEqual(db.count("links"), 2)

            row = db.conn.execute(
                "SELECT title FROM pages WHERE url = %s",
                (long_url,)
            ).fetchone()

            self.assertEqual(row, (long_title,))

        finally:
            db.conn.close()

    def check_duplicate_preservation(self, database_class):
        self.create_old_schema(duplicates=True)

        with self.assertRaisesRegex(
            ValueError, "duplicate page URLs"
        ):
            database_class(self.address)

        # A failed migration must not delete existing records.
        with psycopg.connect(self.address) as conn:
            rows = conn.execute(
                "SELECT title, text FROM pages ORDER BY id"
            ).fetchall()

            self.assertEqual(rows, [
                ("Original title", "Original text"),
                ("Second title", "Second text")
            ])

            links = conn.execute(
                "SELECT COUNT(*) FROM links"
            ).fetchone()[0]

            self.assertEqual(links, 1)

    def test_general_db_migrates_old_schema(self):
        self.check_migration(GeneralDB)

    def test_book_db_migrates_old_schema(self):
        self.check_migration(BookDB)

    def test_general_db_preserves_duplicate_records(self):
        self.check_duplicate_preservation(GeneralDB)

    def test_book_db_preserves_duplicate_records(self):
        self.check_duplicate_preservation(BookDB)

    def test_book_db_opens_general_db(self):
        first = GeneralDB(self.address)

        try:
            first.save_page(
                "https://example.com/page", 200, "Title", "Text"
            )
            first.commit()
        finally:
            first.conn.close()

        second = BookDB(self.address)

        try:
            self.assertEqual(second.count("pages"), 1)

            second.save_page(
                "https://example.com/page", 200, "Updated", "Text"
            )
            second.commit()

            self.assertEqual(second.count("pages"), 1)
        finally:
            second.conn.close()

    def test_general_db_opens_book_db(self):
        first = BookDB(self.address)

        try:
            first.save_page(
                "https://example.com/page", 200, "Title", "Text"
            )
            first.commit()
        finally:
            first.conn.close()

        second = GeneralDB(self.address)

        try:
            self.assertEqual(second.count("pages"), 1)

            second.save_page(
                "https://example.com/page", 200, "Updated", "Text"
            )
            second.commit()

            self.assertEqual(second.count("pages"), 1)
        finally:
            second.conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
