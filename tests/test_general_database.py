import os
import unittest
import uuid
import psycopg

from dotenv import load_dotenv
from psycopg import sql
from psycopg.conninfo import make_conninfo
from general_database import GeneralDB

load_dotenv()

URL = os.getenv("TEST_DATABASE_URL")


@unittest.skipUnless(URL, "Set TEST_DATABASE_URL first")
class TestGeneralDB(unittest.TestCase):

    def setUp(self):
        # Each test gets its own isolated schema.
        self.schema = "test_" + uuid.uuid4().hex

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

        self.db = GeneralDB(self.address)
        self.addCleanup(self.db.conn.close)

    def remove_schema(self):
        with psycopg.connect(URL, autocommit=True) as conn:
            conn.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(self.schema)
                )
            )

    def test_second_connection_keeps_pages(self):
        self.db.save_page(
            "https://example.com/page", 200, "Title", "Text"
        )
        self.db.commit()

        second = GeneralDB(self.address)
        try:
            self.assertEqual(second.count("pages"), 1)
        finally:
            second.conn.close()

    def test_same_url_updates_existing_page(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Old title", "Old text")
        self.db.save_page(url, 200, "New title", "New text")
        self.db.commit()

        self.assertEqual(self.db.count("pages"), 1)

        row = self.db.conn.execute(
            "SELECT title, text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(row, ("New title", "New text"))

    def test_long_url_and_title(self):
        url = "https://example.com/" + "a" * 500
        title = "Long title " * 50

        self.db.save_page(url, 200, title, "Text")
        self.db.commit()

        row = self.db.conn.execute(
            "SELECT url, title FROM pages"
        ).fetchone()

        self.assertEqual(row, (url, title))

    def test_every_link_occurrence_is_saved(self):
        source = "https://example.com/page1"
        target = "https://example.com/page2"

        self.db.save_link(source, target)
        self.db.save_link(source, target)
        self.db.commit()

        self.assertEqual(self.db.count("links"), 2)

    def test_second_connection_keeps_links(self):
        self.db.save_link(
            "https://example.com/page1",
            "https://example.com/page2"
        )
        self.db.commit()

        second = GeneralDB(self.address)
        try:
            self.assertEqual(second.count("links"), 1)
        finally:
            second.conn.close()

    def test_long_link_urls(self):
        source = "https://example.com/" + "a" * 500
        target = "https://example.com/" + "b" * 500

        self.db.save_link(source, target)
        self.db.commit()

        row = self.db.conn.execute(
            "SELECT from_url, to_url FROM links"
        ).fetchone()

        self.assertEqual(row, (source, target))

    def test_unknown_table(self):
        with self.assertRaises(ValueError):
            self.db.count("students")

    # Tests for the content hashing extra.

    def test_same_content_has_same_hash(self):
        first = self.db._content_hash(200, "Title", "Text")
        second = self.db._content_hash(200, "Title", "Text")

        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_changed_content_has_different_hash(self):
        first = self.db._content_hash(200, "Title", "Old text")
        second = self.db._content_hash(200, "Title", "New text")

        self.assertNotEqual(first, second)

    def test_unchanged_page_skips_update(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Title", "Text")
        self.db.commit()

        # PostgreSQL's xmin identifies the row's transaction version.
        before = self.db.conn.execute(
            "SELECT xmin::text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.db.save_page(url, 200, "Title", "Text")
        self.db.commit()

        after = self.db.conn.execute(
            "SELECT xmin::text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(before, after)
        self.assertEqual(self.db.count("pages"), 1)

    def test_changed_text_is_saved(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Title", "Old text")
        self.db.commit()

        self.db.save_page(url, 200, "Title", "New text")
        self.db.commit()

        row = self.db.conn.execute(
            "SELECT text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(row, ("New text",))

    def test_changed_title_is_saved(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Old title", "Text")
        self.db.commit()

        self.db.save_page(url, 200, "New title", "Text")
        self.db.commit()

        row = self.db.conn.execute(
            "SELECT title FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(row, ("New title",))

    def test_changed_status_is_saved(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Title", "Text")
        self.db.commit()

        self.db.save_page(url, 404, None, None)
        self.db.commit()

        row = self.db.conn.execute(
            "SELECT status, title, text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(row, (404, None, None))

    def test_unchanged_page_after_reconnecting(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Title", "Text")
        self.db.commit()

        before = self.db.conn.execute(
            "SELECT xmin::text FROM pages WHERE url = %s",
            (url,)
        ).fetchone()

        self.db.commit()

        second = GeneralDB(self.address)
        try:
            second.save_page(url, 200, "Title", "Text")
            second.commit()

            after = second.conn.execute(
                "SELECT xmin::text FROM pages WHERE url = %s",
                (url,)
            ).fetchone()

            self.assertEqual(before, after)
            self.assertEqual(second.count("pages"), 1)
        finally:
            second.conn.close()



    def test_hash_is_saved_and_updated(self):
        url = "https://example.com/page"

        self.db.save_page(url, 200, "Title", "Old text")
        self.db.commit()

        first = self.db.conn.execute(
            "SELECT content_hash FROM page_hashes WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(
            first[0],
            self.db._content_hash(200, "Title", "Old text")
        )

        self.db.save_page(url, 200, "Title", "New text")
        self.db.commit()

        second = self.db.conn.execute(
            "SELECT content_hash FROM page_hashes WHERE url = %s",
            (url,)
        ).fetchone()

        self.assertEqual(
            second[0],
            self.db._content_hash(200, "Title", "New text")
        )
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
