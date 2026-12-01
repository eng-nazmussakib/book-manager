"""
Seed script: fills the database with 10 sample books.

Usage:  python seed.py             (always resets to the 10 sample books)
        python seed.py --if-empty  (only seeds when there are no books yet)

Warning: without --if-empty it removes all existing books first, so running it
again always gives you the same clean starting data.
"""
import sys
from datetime import datetime, timezone

from app import create_app
from db import get_db

# (title, author, category, published_year, borrower_name or None)
SAMPLE_BOOKS = [
    ("To Kill a Mockingbird", "Harper Lee", "Fiction", 1960, None),
    ("1984", "George Orwell", "Fiction", 1949, "Rahim Uddin"),
    ("The Great Gatsby", "F. Scott Fitzgerald", "Fiction", 1925, None),
    ("A Brief History of Time", "Stephen Hawking", "Science", 1988, None),
    ("The Selfish Gene", "Richard Dawkins", "Science", 1976, "Ayesha Khan"),
    ("Cosmos", "Carl Sagan", "Science", 1980, None),
    ("Sapiens: A Brief History of Humankind", "Yuval Noah Harari", "History", 2011, None),
    ("Guns, Germs, and Steel", "Jared Diamond", "History", 1997, None),
    ("Clean Code", "Robert C. Martin", "Technology", 2008, None),
    ("Steve Jobs", "Walter Isaacson", "Biography", 2011, None),
]


def seed(only_if_empty=False):
    app = create_app()  # also creates the table if it does not exist
    with app.app_context():
        db = get_db()

        # --if-empty: used by Docker on every start, so existing data is kept
        if only_if_empty and db.execute("SELECT COUNT(*) FROM books").fetchone()[0] > 0:
            print("Database already has books - skipping seed")
            return

        db.execute("DELETE FROM books")
        # Reset the AUTOINCREMENT counter so ids start from 1 again
        db.execute("DELETE FROM sqlite_sequence WHERE name = 'books'")

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for title, author, category, year, borrower in SAMPLE_BOOKS:
            db.execute(
                """INSERT INTO books
                   (title, author, category, published_year, is_borrowed, borrower_name, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (title, author, category, year, 1 if borrower else 0, borrower, now),
            )
        db.commit()
        print(f"Seeded {len(SAMPLE_BOOKS)} books into {app.config['DATABASE']}")


if __name__ == "__main__":
    seed(only_if_empty="--if-empty" in sys.argv)
