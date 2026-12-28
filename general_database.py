from selectors import SelectorKey

import psycopg

class GeneralDB:

    def __init__(self, path):
        self.conn = psycopg.connect(path)
        self.conn.execute("DROP TABLE IF EXISTS title, text, pages, links")
        self.conn.execute("CREATE TABLE IF NOT EXISTS title (id SERIAL PRIMARY KEY, name VARCHAR(255))")
        self.conn.execute("CREATE TABLE IF NOT EXISTS text (id SERIAL PRIMARY KEY, content TEXT)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS pages (id SERIAL PRIMARY KEY, url VARCHAR(255), status INTEGER, title VARCHAR(255), text TEXT)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS links (id SERIAL PRIMARY KEY, from_url VARCHAR(255), to_url VARCHAR(255))")
        self.conn.commit()

    def save_page(self, url, status, title=None, text=None):
        self.conn.execute("INSERT INTO pages(url, status, title, text) VALUES (%s, %s, %s, %s)",
                          (url, status, title, text))

    def save_link(self, from_url, to_url):
        self.conn.execute("INSERT INTO links(from_url, to_url) VALUES (%s, %s)", (from_url, to_url))

    def save_title(self, title):
        self.conn.execute("INSERT INTO title (name) VALUES (%s)", (title,))
        self.conn.commit()

    def save_text(self, text):
        self.conn.execute("INSERT INTO text (content) VALUES (%s)", (text,))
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

    def count(self, table):
        """Number of rows in that table."""
        if table not in ("categories", "books", "pages", "links"):
            raise ValueError(f"Unknown table {table}")
        result = self.conn.execute(f"SELECT COUNT(*) FROM {table}")
        return result.fetchone()[0]

    def commit(self):
        self.conn.commit()

    def build_search_index(self):
        self.conn.execute("""
            ALTER TABLE pages ADD COLUMN IF NOT EXISTS search_vector tsvector
            GENERATED ALWAYS AS (
                setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
                setweight(to_tsvector('english', coalesce(text, '')), 'B')
            ) STORED
        """)
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS pages_search_vector_idx "
            "ON pages USING GIN (search_vector)")
        self.conn.commit()
