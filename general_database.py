import psycopg
from urllib.parse import urlparse

class GeneralDB:

    def __init__(self, path):
        self.conn = psycopg.connect(path)
        self.conn.execute("DROP TABLE IF EXISTS title, text, pages, links")
        self.conn.execute("CREATE TABLE IF NOT EXISTS title (id SERIAL PRIMARY KEY, name VARCHAR(255))")
        self.conn.execute("CREATE TABLE IF NOT EXISTS text (id SERIAL PRIMARY KEY, content TEXT)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS pages (id SERIAL PRIMARY KEY, url VARCHAR(255), status INTEGER, title VARCHAR(255), text TEXT)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS links (id SERIAL PRIMARY KEY, from_url VARCHAR(255), to_url VARCHAR(255))")
        self.conn.execute("CREATE TABLE IF NOT EXISTS products ( id SERIAL PRIMARY KEY, site TEXT NOT NULL, url TEXT NOT NULl, name TEXT NOT NULL, "
                          "price REAL NOT NULL, in_stock BOOLEAN NOT NULL, category TEXT,UNIQUE(site, name))")
        self.conn.execute("CREATE TABLE IF NOT EXISTS quotes (id SERIAL PRIMARY KEY, url TEXT NOT NULL, text TEXT NOT NULL, author TEXT NOT NULL, tags TEXT[])")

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

    def save_product(self, product):
        site = urlparse(product["url"]).netloc
        self.conn.execute(
            "INSERT INTO products (site, url, name, price, in_stock, category) "
            "VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (site, name) DO UPDATE SET price = EXCLUDED.price, in_stock = EXCLUDED.in_stock",
            (site,
             product["url"],
             product["name"],
             product["price"],
             product["in_stock"],
             product.get("category"))
        )
        self.conn.commit()
    def save_quote(self, quote):
        self.conn.execute(
            "INSERT INTO quotes (url, text, author, tags) "
            "VALUES (%s, %s, %s, %s)",
            (quote["url"],
             quote["text"],
             quote["author"],
             quote.get("tags"))
        )
        self.conn.commit()

    def count(self, table):
        """Number of rows in that table."""
        if table not in ("categories", "books", "pages", "links"):
            raise ValueError(f"Unknown table {table}")
        result = self.conn.execute(f"SELECT COUNT(*) FROM {table}")
        return result.fetchone()[0]


    def commit(self):
        self.conn.commit()