#Naava

class BookDB:
    def __init__(self, path):
        """Opens the database and creates the four tables (dropping old ones)."""

    def save_page(self, url, status): ...
    def save_link(self, from_url, to_url): ...
    def save_book(self, book):
        """Insert the category if it is new, look up its id, then save the book with that id."""
    def count(self, table):
        """Number of rows in that table."""
    def commit(self): ...