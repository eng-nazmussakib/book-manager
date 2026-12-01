"""
Library Book Manager - Flask REST API.

Run with:  python app.py   (serves on http://localhost:5000)

Every response is JSON, including errors, e.g. {"error": "Title is required"}.
The only exception is DELETE, which returns 204 No Content (an empty body by definition).
"""
import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from db import close_db, get_db, init_db, row_to_dict
from validation import validate_book, validate_borrow

# Default database file lives next to this script.
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")


def error_response(message, status):
    """Build a JSON error response like {"error": "..."}."""
    return jsonify({"error": message}), status


def find_book(book_id):
    """Return the book row with this id, or None if it does not exist."""
    return get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def create_app(config=None):
    """
    Application factory.
    Tests call create_app({"DATABASE": <temp file>}) to use a throwaway database.
    """
    app = Flask(__name__)
    app.config["DATABASE"] = DEFAULT_DB_PATH
    if config:
        app.config.update(config)

    # Allow the AngularJS frontend (served from another port) to call /api/*
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Close the DB connection after every request
    app.teardown_appcontext(close_db)

    # Make sure the table exists before the first request
    with app.app_context():
        init_db()

    # ------------------------------------------------------------------
    # Error handlers - turn every error into JSON instead of HTML
    # ------------------------------------------------------------------
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        # Covers 404 (unknown URL / non-numeric id), 405 (wrong method), etc.
        return error_response(e.description, e.code)

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        # Last safety net: log the real error, but never leak details to the client.
        app.logger.exception("Unexpected error")
        return error_response("Internal server error", 500)

    # ------------------------------------------------------------------
    # Routes
    # ------------------------------------------------------------------
    @app.get("/api/books")
    def list_books():
        """List books. Optional query params: search (title/author), category."""
        search = request.args.get("search", "").strip()
        category = request.args.get("category", "").strip()

        sql = "SELECT * FROM books WHERE 1=1"
        params = []

        if search:
            # Escape LIKE wildcards so a search for "50%" matches literally
            escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{escaped}%"
            sql += " AND (title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')"
            params += [pattern, pattern]

        if category:
            sql += " AND LOWER(category) = LOWER(?)"
            params.append(category)

        sql += " ORDER BY title COLLATE NOCASE"
        rows = get_db().execute(sql, params).fetchall()
        return jsonify([row_to_dict(r) for r in rows]), 200

    @app.post("/api/books")
    def create_book():
        """Add a new book. Returns 201 with the created book, or 400 on invalid input."""
        # silent=True -> returns None instead of raising on malformed JSON
        data, error = validate_book(request.get_json(silent=True))
        if error:
            return error_response(error, 400)

        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        db = get_db()
        cursor = db.execute(
            """INSERT INTO books (title, author, category, published_year, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (data["title"], data["author"], data["category"], data["published_year"], created_at),
        )
        db.commit()
        return jsonify(row_to_dict(find_book(cursor.lastrowid))), 201

    @app.get("/api/books/<int:book_id>")
    def get_book(book_id):
        """Return one book, or 404."""
        book = find_book(book_id)
        if book is None:
            return error_response("Book not found", 404)
        return jsonify(row_to_dict(book)), 200

    @app.put("/api/books/<int:book_id>")
    def update_book(book_id):
        """Edit title/author/category/year. Borrow status is changed only via borrow/return."""
        if find_book(book_id) is None:
            return error_response("Book not found", 404)

        data, error = validate_book(request.get_json(silent=True))
        if error:
            return error_response(error, 400)

        db = get_db()
        db.execute(
            """UPDATE books SET title = ?, author = ?, category = ?, published_year = ?
               WHERE id = ?""",
            (data["title"], data["author"], data["category"], data["published_year"], book_id),
        )
        db.commit()
        return jsonify(row_to_dict(find_book(book_id))), 200

    @app.delete("/api/books/<int:book_id>")
    def delete_book(book_id):
        """Delete a book. Business rule: a borrowed book cannot be deleted (409)."""
        book = find_book(book_id)
        if book is None:
            return error_response("Book not found", 404)
        if book["is_borrowed"]:
            return error_response("Cannot delete a borrowed book. Mark it as returned first.", 409)

        db = get_db()
        db.execute("DELETE FROM books WHERE id = ?", (book_id,))
        db.commit()
        return "", 204

    @app.post("/api/books/<int:book_id>/borrow")
    def borrow_book(book_id):
        """Mark a book as borrowed. Business rule: cannot borrow an already borrowed book (409)."""
        book = find_book(book_id)
        if book is None:
            return error_response("Book not found", 404)

        borrower_name, error = validate_borrow(request.get_json(silent=True))
        if error:
            return error_response(error, 400)

        if book["is_borrowed"]:
            return error_response(f"This book is already borrowed by {book['borrower_name']}", 409)

        db = get_db()
        db.execute(
            "UPDATE books SET is_borrowed = 1, borrower_name = ? WHERE id = ?",
            (borrower_name, book_id),
        )
        db.commit()
        return jsonify(row_to_dict(find_book(book_id))), 200

    @app.post("/api/books/<int:book_id>/return")
    def return_book(book_id):
        """Mark a book as returned. Returns 409 if it was not borrowed."""
        book = find_book(book_id)
        if book is None:
            return error_response("Book not found", 404)
        if not book["is_borrowed"]:
            return error_response("This book is not currently borrowed", 409)

        db = get_db()
        db.execute(
            "UPDATE books SET is_borrowed = 0, borrower_name = NULL WHERE id = ?",
            (book_id,),
        )
        db.commit()
        return jsonify(row_to_dict(find_book(book_id))), 200

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=True)
