"""
Library Book Manager - Flask REST API.

Run with:  python app.py   (serves on http://localhost:5000)

Every response is JSON, including errors, e.g. {"error": "Title is required"}.
The only exception is DELETE, which returns 204 No Content (an empty body by definition).
"""
import math
import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from db import close_db, get_db, init_db, row_to_dict
from validation import SORT_OPTIONS, validate_book, validate_borrow, validate_list_params, validate_member

# Default database file lives next to this script. The DATABASE_PATH environment
# variable overrides it (Docker uses this to keep the file in a volume).
DEFAULT_DB_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db"),
)


def error_response(message, status):
    """Build a JSON error response like {"error": "..."}."""
    return jsonify({"error": message}), status


def find_book(book_id):
    """Return the book row with this id, or None if it does not exist."""
    return get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def find_member(member_id):
    """Return the member row with this id, or None if it does not exist."""
    return get_db().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()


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
        """
        List books, one page at a time.
        Optional query params: search (title/author), category, sort, page, page_size.
        Returns {"items": [...], "page", "page_size", "total", "pages"}.
        """
        query, error = validate_list_params(request.args)
        if error:
            return error_response(error, 400)

        # Build the WHERE part once; it is shared by the COUNT and the SELECT.
        where = " WHERE 1=1"
        params = []

        if query["search"]:
            # Escape LIKE wildcards so a search for "50%" matches literally
            escaped = (query["search"].replace("\\", "\\\\")
                       .replace("%", "\\%").replace("_", "\\_"))
            pattern = f"%{escaped}%"
            where += " AND (title LIKE ? ESCAPE '\\' OR author LIKE ? ESCAPE '\\')"
            params += [pattern, pattern]

        if query["category"]:
            where += " AND LOWER(category) = LOWER(?)"
            params.append(query["category"])

        db = get_db()

        # Total number of matching books (needed to work out the number of pages)
        total = db.execute("SELECT COUNT(*) FROM books" + where, params).fetchone()[0]

        # ORDER BY comes from a fixed whitelist (SORT_OPTIONS), never from raw user input.
        # "id" is a tie-breaker so books with the same title keep a stable order across pages.
        order_by = SORT_OPTIONS[query["sort"]] + ", id ASC"
        offset = (query["page"] - 1) * query["page_size"]
        rows = db.execute(
            "SELECT * FROM books" + where + f" ORDER BY {order_by} LIMIT ? OFFSET ?",
            params + [query["page_size"], offset],
        ).fetchall()

        return jsonify({
            "items": [row_to_dict(r) for r in rows],
            "page": query["page"],
            "page_size": query["page_size"],
            "total": total,
            "pages": max(1, math.ceil(total / query["page_size"])),  # at least 1 page, even if empty
        }), 200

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

    # ------------------------------------------------------------------
    # Concurrency-safe writes
    #
    # Delete, borrow and return put the business rule INSIDE the SQL, e.g.
    #     UPDATE books SET is_borrowed = 1 ... WHERE id = ? AND is_borrowed = 0
    # The database checks the rule and makes the change in one atomic step, so two
    # requests arriving at the same moment cannot both succeed. (Checking with a
    # SELECT first and then updating would leave a gap where both requests see
    # "available" and both borrow the book.)
    #
    # cursor.rowcount tells us how many rows changed. 0 means the rule blocked it
    # (or the book does not exist), so we re-read the row to pick 404 or 409.
    # ------------------------------------------------------------------

    @app.delete("/api/books/<int:book_id>")
    def delete_book(book_id):
        """Delete a book. Business rule: a borrowed book cannot be deleted (409)."""
        db = get_db()
        cursor = db.execute("DELETE FROM books WHERE id = ? AND is_borrowed = 0", (book_id,))
        db.commit()

        if cursor.rowcount == 0:
            if find_book(book_id) is None:
                return error_response("Book not found", 404)
            return error

    @app.post("/api/books/<int:book_id>/borrow")
    def borrow_book(book_id):
        """Mark a book as borrowed. Business rule: cannot borrow an already borrowed book (409)."""
        if find_book(book_id) is None:
            return error_response("Book not found", 404)

        member_id, error = validate_borrow(request.get_json(silent=True))

        member = find_member(member_id)

        if member is None:
            return error_response("Member not found", 404)

        if member.borrowed_count == 2:
            return error_response(f"{member['name']} has already borrowed two books", 409)

        if error:
            return error_response(error, 400)

        db = get_db()
        book_cursor = db.execute(
            "UPDATE books SET is_borrowed = 1, member_id = ? WHERE id = ? AND is_borrowed = 0",
            (member_id, book_id),
        )
        db.commit()

        if book_cursor.rowcount == 0:
            book = find_book(book_id)   # re-read: it may have been deleted or borrowed meanwhile
            if book is None:
                return error_response("Book not found", 404)
            return error_response(f"This book is already borrowed by {book['member_id']}", 409)
            member_cursor = db.execute(
                "UPDATE member SET borrowed_count = ? WHERE id = ? AND borrowed_count < 2",
                (member.id, member.borrow_count + 1),
            )
            if member_cursor.rowcount == 0:
                return error_response(f"Something bad happened", 500)
            return jsonify(row_to_dict(find_book(book_id))), 200

    @app.post("/api/books/<int:book_id>/return")
    def return_book(book_id):
        """Mark a book as returned. Returns 409 if it was not borrowed."""
        db = get_db()
        cursor = db.execute(
            "UPDATE books SET is_borrowed = 0, member_id = NULL WHERE id = ? AND is_borrowed = 1",
            (book_id,),
        )
        db.commit()

        if cursor.rowcount == 0:
            if find_book(book_id) is None:
                return error_response("Book not found", 404)
            return error_response("This book is not currently borrowed", 409)
        return jsonify(row_to_dict(find_book(book_id))), 200

    @app.get("/api/members")
    def list_members():
        """
        List members, one page at a time.
        Optional query params: search (title/author), category, sort, page, page_size.
        Returns {"items": [...], "page", "page_size", "total", "pages"}.
        """
        query, error = validate_list_params(request.args)
        if error:
            return error_response(error, 400)

        db = get_db()

        rows = db.execute(
            "SELECT * FROM members",
            [],
        ).fetchall()

        return jsonify([row_to_dict(r) for r in rows]), 200

    @app.post("/api/members")
    def create_member():
        """Add a new member. Returns 201 with the created member, or 400 on invalid input."""
        # silent=True -> returns None instead of raising on malformed JSON
        data, error = validate_member(request.get_json(silent=True))
        if error:
            return error_response(error, 400)

        db = get_db()
        cursor = db.execute(
            """INSERT INTO members (name, phone)
               VALUES (?, ?)""",
            (data["name"], data["phone"]),
        )
        db.commit()
        return jsonify(row_to_dict(find_member(cursor.lastrowid))), 201

    return app


if __name__ == "__main__":
    # HOST defaults to 127.0.0.1 (local only). Docker sets HOST=0.0.0.0 so the
    # API is reachable from outside the container.
    host = os.environ.get("HOST", "127.0.0.1")
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    create_app().run(host=host, port=5000, debug=debug)
