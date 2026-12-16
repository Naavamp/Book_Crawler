import psycopg

class GeneralDB:

    def __init__(self, path):
        self.conn = psycopg.connect(path)
        self.conn.execute("DROP TABLE IF EXISTS title, text")
        self.conn.execute("CREATE TABLE IF NOT EXISTS title (id SERIAL PRIMARY KEY, name VARCHAR(255))")
        self.conn.execute("CREATE TABLE IF NOT EXISTS text (id SERIAL PRIMARY KEY, content TEXT)")
        self.conn.commit()


    def save_title(self, title):
        self.conn.execute("INSERT INTO title (name) VALUES (%s)", (title,))
        self.conn.commit()

    def save_text(self, text):
        self.conn.execute("INSERT INTO text (content) VALUES (%s)", (text,))
        self.conn.commit()

    def count(self, table):
        """Number of rows in that table."""
        if table not in ("categories", "books", "pages", "links"):
            raise ValueError(f"Unknown table {table}")
        result = self.conn.execute(f"SELECT COUNT(*) FROM {table}")
        return result.fetchone()[0]

    def commit(self):
        self.conn.commit()