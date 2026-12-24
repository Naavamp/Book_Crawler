import psycopg


class GeneralDB:

    def __init__(self, address):
        self.conn = psycopg.connect(address)

        try:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS title "
                "(id SERIAL PRIMARY KEY, name TEXT)"
            )

            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS text "
                "(id SERIAL PRIMARY KEY, content TEXT)"
            )

            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS pages "
                "(id SERIAL PRIMARY KEY, url TEXT, "
                "status INTEGER, title TEXT, text TEXT)"
            )

            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS links "
                "(id SERIAL PRIMARY KEY, from_url TEXT, to_url TEXT)"
            )

            # Update older tables without deleting existing data.
            self.conn.execute(
                "ALTER TABLE title ALTER COLUMN name TYPE TEXT"
            )

            self.conn.execute(
                "ALTER TABLE pages ALTER COLUMN url TYPE TEXT, "
                "ALTER COLUMN title TYPE TEXT"
            )

            self.conn.execute(
                "ALTER TABLE links ALTER COLUMN from_url TYPE TEXT, "
                "ALTER COLUMN to_url TYPE TEXT"
            )

            self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS pages_url_unique "
                "ON pages(url)"
            )

            self.conn.commit()

        except Exception:
            self.conn.rollback()
            self.conn.close()
            raise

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

    def save_title(self, title):
        self.conn.execute(
            "INSERT INTO title (name) VALUES (%s)",
            (title,)
        )
        self.conn.commit()

    def save_text(self, text):
        self.conn.execute(
            "INSERT INTO text (content) VALUES (%s)",
            (text,)
        )
        self.conn.commit()

    def count(self, table):
        """Number of rows in that table."""
        if table not in (
            "categories", "books", "pages", "links",
            "title", "text", "products"
        ):
            raise ValueError(f"Unknown table {table}")

        result = self.conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        )
        return result.fetchone()[0]

    def commit(self):
        self.conn.commit()
