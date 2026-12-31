from selectors import SelectorKey

import psycopg
from psycopg import sql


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
            self._update_column_type("title", "name")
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
        # Only change older VARCHAR columns.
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

    def search_pages(self, query, limit):
        # Assumes query is not blank. (search's search method only calls search_page if query is not blank.)
        # Returns a list of dicts
        # {"url": url, "title": title, "score": score, "preview": preview}
        # for each of the top pages

        with self.conn.cursor(row_factory=psycopg.rows.dict_row) as cursor:
            # row_factory=dict_row causes the query to return each row as a dict, not a tuple

            rows = cursor.execute(
                """
                SELECT
                    url,
                    title,
                    ts_rank(search_vector, tsquery) AS score,
                    ts_headline(
                        'english',
                        coalesce(text, ''),
                        tsquery,
                        'StartSel=<b>, StopSel=</b>, MaxFragments=2, MaxWords=20, MinWords=8'
                    ) AS preview
                FROM pages,
                    websearch_to_tsquery('english', %s) AS tsquery
                WHERE status = 200
                    AND search_vector @@ tsquery
                ORDER BY score DESC
                LIMIT %s
                """,
                (query, limit)
            ).fetchall()

        return rows

    def search_products(self, query, limit):
        # Assumes query is not blank and that query is asking for a product.
        # (search's search method only calls search_page if query is not blank and asks for a product.)
        # Returns a list of dicts
        # {"url": url, "name": name, "price": price, "in_stock": in_stock, "category": category,
        # "score": score, "preview": preview}
        # for each of the top products

        with self.conn.cursor(row_factory=psycopg.rows.dict_row) as cursor:
            # row_factory=dict_row causes the query to return each row as a dict, not a tuple

            rows = cursor.execute(
                """
                SELECT
                    url,
                    name,
                    price,
                    in_stock,
                    category,
                    ts_rank(search_vector, tsquery) AS score,
                    ts_headline(
                        'english',
                        coalesce(text, ''),
                        tsquery,
                        'StartSel=<b>, StopSel=</b>, MaxFragments=2, MaxWords=20, MinWords=8'
                    ) AS preview
                FROM products,
                    websearch_to_tsquery('english', %s) AS tsquery
                WHERE status = 200
                    AND search_vector @@ tsquery
                ORDER BY score DESC
                LIMIT %s
                """,
                (query, limit)
            ).fetchall()

        return rows

    def search_quotes(self, query, limit):
        # Assumes query is not blank and is asking for a quote.
        # (search's search method only calls search_page if query is not blank and asks for a quote.)
        # Returns a list of dicts
        # {"url": url, "text": text, "author": author, "tags": tags, "score": score, "preview": preview}
        # for each of the top quotes

        with self.conn.cursor(row_factory=psycopg.rows.dict_row) as cursor:
            # row_factory=dict_row causes the query to return each row as a dict, not a tuple

            rows = cursor.execute(
                """
                SELECT url,
                       text,
                       author,
                       tags,
                       ts_rank(search_vector, tsquery) AS score,
                       ts_headline(
                               'english',
                               coalesce(text, ''),
                               tsquery,
                               'StartSel=<b>, StopSel=</b>, MaxFragments=2, MaxWords=20, MinWords=8'
                       )                               AS preview
                FROM quotes,
                     websearch_to_tsquery('english', %s) AS tsquery
                WHERE status = 200
                  AND search_vector @@ tsquery
                ORDER BY score DESC
                    LIMIT %s
                """,
                (query, limit)
            ).fetchall()

        return rows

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
