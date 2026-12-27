#Naava
import psycopg
from psycopg import sql


class BookDB:
    def __init__(self, path):
        """Opens the database and creates missing tables without deleting data."""
        self.conn = psycopg.connect(path)

        try:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS categories "
                "(id SERIAL PRIMARY KEY, name TEXT UNIQUE)"
            )

            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS books "
                "(upc TEXT PRIMARY KEY, title TEXT, "
                "price REAL, rating INTEGER, in_stock BOOLEAN, url TEXT, "
                "category_id INTEGER REFERENCES categories(id))"
            )

            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS pages "
                "(url TEXT PRIMARY KEY, status INTEGER, title TEXT, text TEXT)"
            )

            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS links "
                "(from_url TEXT, to_url TEXT)"
            )

            # Support tables created by older versions of the crawler.
            self._update_column_type("pages", "url")
            self._update_column_type("pages", "title")
            self._update_column_type("links", "from_url")
            self._update_column_type("links", "to_url")

            self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS pages_url_unique "
                "ON pages(url)"
            )

            self.conn.commit()

        except psycopg.errors.UniqueViolation as error:
            self.conn.rollback()
            self.conn.close()

            raise ValueError(
                "Cannot migrate database: duplicate page URLs exist. "
                "Existing records were preserved."
            ) from error

        except Exception:
            self.conn.rollback()
            self.conn.close()
            raise

    def _update_column_type(self, table, column):
        """Changes older VARCHAR columns to TEXT without deleting data."""

        row = self.conn.execute(
            """
            SELECT data_type
            FROM information_schema.columns
            WHERE table_schema = current_schema()
                AND table_name = %s
                AND column_name = %s
            """,
            (table, column)
        ).fetchone()

        if row and row[0] == "character varying":
            self.conn.execute(
                sql.SQL(
                    "ALTER TABLE {} ALTER COLUMN {} TYPE TEXT"
                ).format(
                    sql.Identifier(table),
                    sql.Identifier(column)
                )
            )

    def save_page(self, url, status, title=None, text=None):
        self.conn.execute(
            """
            INSERT INTO pages(url, status, title, text)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (url) DO UPDATE SET
                status = EXCLUDED.status,
                title = EXCLUDED.title,
                text = EXCLUDED.text
            """,
            (url, status, title, text)
        )

    def save_link(self, from_url, to_url):
        self.conn.execute(
            "INSERT INTO links(from_url, to_url) VALUES (%s, %s)",
            (from_url, to_url)
        )

    def save_book(self, book):
        self.conn.execute(
            "INSERT INTO categories(name) VALUES (%s) "
            "ON CONFLICT (name) DO NOTHING",
            (book["category"],)
        )

        curr = self.conn.execute(
            "SELECT id FROM categories WHERE name = %s",
            (book["category"],)
        )

        category_id = curr.fetchone()[0]

        self.conn.execute(
            "INSERT INTO books "
            "(upc, title, price, rating, in_stock, url, category_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (upc) DO NOTHING",
            (
                book["upc"], book["title"], book["price"],
                book["rating"], book["in_stock"],
                book["url"], category_id
            )
        )

    def count(self, table):
        """Number of rows in that table."""
        if table not in ("categories", "books", "pages", "links"):
            raise ValueError(f"Unknown table {table}")

        result = self.conn.execute(f"SELECT COUNT(*) FROM {table}")
        return result.fetchone()[0]

    def commit(self):
        self.conn.commit()
