"""
Input validation for the API.

Each function returns (cleaned_data, error_message).
If error_message is not None the caller should answer with HTTP 400.
Keeping validation here means bad input is rejected *before* it reaches
the database, so it can never cause a 500 error.
"""
from datetime import date

MIN_YEAR = 1900
MAX_TEXT_LENGTH = 200


def _clean_text(value, field_label, required):
    """Trim a text field and check its type/length. Returns (value, error)."""
    if value is None or (isinstance(value, str) and value.strip() == ""):
        if required:
            return None, f"{field_label} is required"
        return None, None

    if not isinstance(value, str):
        return None, f"{field_label} must be text"

    value = value.strip()
    if len(value) > MAX_TEXT_LENGTH:
        return None, f"{field_label} must be at most {MAX_TEXT_LENGTH} characters"
    return value, None


def _clean_year(value):
    """Check published_year is a whole number between 1900 and the current year."""
    current_year = date.today().year
    range_error = f"Published year must be between {MIN_YEAR} and {current_year}"

    if value is None or value == "":
        return None, "Published year is required"

    # bool is a subclass of int in Python, so reject it explicitly (True would become 1).
    if isinstance(value, bool):
        return None, "Published year must be a whole number"

    # Accept numbers like 2001 and numeric strings like "2001".
    try:
        year = int(value)
    except (TypeError, ValueError, OverflowError):  # OverflowError: e.g. Infinity
        return None, "Published year must be a whole number"

    # Reject decimals such as 2001.5 (int() would silently drop the .5)
    if isinstance(value, float) and not value.is_integer():
        return None, "Published year must be a whole number"

    if year < MIN_YEAR or year > current_year:
        return None, range_error
    return year, None


def validate_book(data):
    """Validate the body of POST /api/books and PUT /api/books/<id>."""
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    title, error = _clean_text(data.get("title"), "Title", required=True)
    if error:
        return None, error

    author, error = _clean_text(data.get("author"), "Author", required=True)
    if error:
        return None, error

    category, error = _clean_text(data.get("category"), "Category", required=False)
    if error:
        return None, error

    year, error = _clean_year(data.get("published_year"))
    if error:
        return None, error

    return {
        "title": title,
        "author": author,
        "category": category,
        "published_year": year,
    }, None


def validate_borrow(data):
    """Validate the body of POST /api/books/<id>/borrow."""
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    name, error = _clean_text(data.get("borrower_name"), "Borrower name", required=True)
    if error:
        return None, error
    return name, None
