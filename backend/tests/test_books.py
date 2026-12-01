"""
API tests. Run from the backend/ folder with:  pytest
Each test gets a fresh, empty database in a temporary folder.
"""
import pytest

from app import create_app

VALID_BOOK = {
    "title": "Clean Code",
    "author": "Robert C. Martin",
    "category": "Technology",
    "published_year": 2008,
}


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db")})
    return app.test_client()


def add_book(client, **overrides):
    """Helper: create a book and return the JSON response body."""
    response = client.post("/api/books", json={**VALID_BOOK, **overrides})
    assert response.status_code == 201
    return response.get_json()


# --- Required tests -------------------------------------------------------

def test_add_book(client):
    response = client.post("/api/books", json=VALID_BOOK)

    assert response.status_code == 201
    book = response.get_json()
    assert book["id"] > 0
    assert book["title"] == "Clean Code"
    assert book["is_borrowed"] is False
    assert book["borrower_name"] is None
    assert book["created_at"]

    # The new book shows up in the list
    books = client.get("/api/books").get_json()
    assert len(books) == 1


def test_borrow_same_book_twice_returns_409(client):
    book = add_book(client)
    url = f"/api/books/{book['id']}/borrow"

    first = client.post(url, json={"borrower_name": "Alice"})
    assert first.status_code == 200
    assert first.get_json()["is_borrowed"] is True

    second = client.post(url, json={"borrower_name": "Bob"})
    assert second.status_code == 409
    assert "already borrowed" in second.get_json()["error"]


@pytest.mark.parametrize(
    "payload, expected_error",
    [
        ({**VALID_BOOK, "title": ""}, "Title is required"),
        ({**VALID_BOOK, "author": "   "}, "Author is required"),
        ({**VALID_BOOK, "published_year": 1899}, "Published year must be between"),
        ({**VALID_BOOK, "published_year": 3000}, "Published year must be between"),
        ({**VALID_BOOK, "published_year": "abc"}, "whole number"),
        ({**VALID_BOOK, "title": 123}, "Title must be text"),
        (["not", "an", "object"], "JSON object"),
    ],
)
def test_invalid_input_returns_400(client, payload, expected_error):
    response = client.post("/api/books", json=payload)

    assert response.status_code == 400
    assert expected_error in response.get_json()["error"]


# --- Extra tests for the other rules --------------------------------------

def test_malformed_json_returns_400_not_500(client):
    response = client.post("/api/books", data="{bad json", content_type="application/json")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_cannot_delete_borrowed_book(client):
    book = add_book(client)
    client.post(f"/api/books/{book['id']}/borrow", json={"borrower_name": "Alice"})

    assert client.delete(f"/api/books/{book['id']}").status_code == 409

    # After returning it, delete works
    assert client.post(f"/api/books/{book['id']}/return").status_code == 200
    assert client.delete(f"/api/books/{book['id']}").status_code == 204
    assert client.get(f"/api/books/{book['id']}").status_code == 404


def test_return_book_that_is_not_borrowed_returns_409(client):
    book = add_book(client)
    assert client.post(f"/api/books/{book['id']}/return").status_code == 409


def test_borrow_requires_name(client):
    book = add_book(client)
    response = client.post(f"/api/books/{book['id']}/borrow", json={"borrower_name": ""})
    assert response.status_code == 400


def test_unknown_book_returns_json_404(client):
    response = client.get("/api/books/999")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Book not found"}


def test_update_book(client):
    book = add_book(client)
    response = client.put(f"/api/books/{book['id']}", json={**VALID_BOOK, "title": "New Title"})
    assert response.status_code == 200
    assert response.get_json()["title"] == "New Title"


def test_search_and_category_filter(client):
    add_book(client, title="Dune", author="Frank Herbert", category="Fiction", published_year=1965)
    add_book(client, title="Cosmos", author="Carl Sagan", category="Science", published_year=1980)

    by_title = client.get("/api/books?search=dun").get_json()
    assert [b["title"] for b in by_title] == ["Dune"]

    by_author = client.get("/api/books?search=sagan").get_json()
    assert [b["title"] for b in by_author] == ["Cosmos"]

    by_category = client.get("/api/books?category=Fiction").get_json()
    assert [b["title"] for b in by_category] == ["Dune"]
