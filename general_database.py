class GeneralDB:

    def count(self, table):
        """Number of rows in that table."""
        if table not in ("categories", "books", "pages", "links"):
            raise ValueError(f"Unknown table {table}")
        result = self.conn.execute(f"SELECT COUNT(*) FROM {table}")
        return result.fetchone()[0]

    def commit(self):
        self.conn.commit()