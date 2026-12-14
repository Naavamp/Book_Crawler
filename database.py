#Naava

# What you're doing: store what the crawler finds - pages, links, books and categories -
#   in a SQLite database file, in the four tables from the README.
# One way to do it:
#   1. __init__ and count first: then test_starts_empty passes.
#   2. save_page, save_link, commit.
#   3. save_book last (it needs the category id).
#
# You're finished when:
#   [ ] python -m unittest tests/test_part5_database.py -v  shows OK
#   [ ] Your branch part-5-database has a pull request, reviewed by someone with another part
#   [ ] Next, once the crawler says ok: move from books.db to the class's hosted database
#
# Test this part:  python -m unittest tests/test_part5_database.py -v
#
# Steps for the whole class (look up each one):
# 1. import sqlite3. self.conn = sqlite3.connect(path) opens (or makes) the file.
# 2. self.conn.execute(sql, values) runs one statement. Put ? where a value goes
#    and pass the values as a tuple: execute("INSERT INTO pages VALUES (?, ?)", (url, status))
#    Never build SQL with f-strings.
# 3. DROP TABLE IF EXISTS name - so each run starts empty.
# 4. The four CREATE TABLE statements are in the README. Copy them exactly.
# 5. INSERT OR IGNORE - skips a row whose primary key (or UNIQUE column) is already there.
# 6. cursor = self.conn.execute("SELECT ..."); cursor.fetchone() gives back one row as a tuple.
# 7. self.conn.commit() saves everything to the file.


class BookDB:
    def __init__(self, path):
        """Opens the database and creates the four tables (dropping old ones).
        Steps: connect (1), then for each of the four tables DROP TABLE IF EXISTS (3)
        and CREATE TABLE (4)."""

    def save_page(self, url, status):
        """One row in pages. Use INSERT OR IGNORE so the same url twice doesn't crash."""

    def save_link(self, from_url, to_url):
        """One row in links."""

    def save_book(self, book):
        """Insert the category if it is new, look up its id, then save the book with that id.
        Steps:
        1. INSERT OR IGNORE INTO categories (name) VALUES (?)  with book["category"]
        2. SELECT id FROM categories WHERE name = ?  then fetchone()[0]
        3. INSERT OR IGNORE INTO books (...) VALUES (?, ?, ?, ?, ?, ?, ?)
           with upc, title, price, rating, in_stock, url and the category id."""

    def count(self, table):
        """Number of rows in that table.
        SELECT COUNT(*) FROM <table>, then fetchone()[0].
        (A table name can't be a ? value, so check it's one of the four names first,
        then put it in the string.)"""

    def commit(self):
        """self.conn.commit()"""
