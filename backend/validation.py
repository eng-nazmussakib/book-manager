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

def validate_member(data):
    """Validate the body of POST /api/members and PUT /api/members/<id>."""
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    name, error = _clean_text(data.get("name"), "Name", required=True)
    if error:
        return None, error

    phone, error = _clean_text(data.get("phone"), "Phone", required=False)
    if error:
        return None, error

    return {
        "name": name,
        "phone": phone,
    }, None


# Allowed values for ?sort= and the SQL ORDER BY each one maps to.
# Only these fixed strings ever reach the SQL, so user input can't inject anything.
SORT_OPTIONS = {
    "title": "title COLLATE NOCASE ASC",
    "author": "author COLLATE NOCASE ASC",
    "published_year": "published_year ASC",       # oldest first
    "-published_year": "published_year DESC",     # newest first
}
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 100
MAX_PAGE = 100000


def _positive_int(value, field_label, default, maximum=None):
    """Parse a query-string number like ?page=2. Returns (number, error)."""
    if value is None or value == "":
        return default, None
    # isdecimal (not isdigit): isdigit accepts "²", which int() cannot parse
    # The length check runs first: int() raises on strings over 4300 digits
    if not value.isdecimal() or len(value) > 9 or int(value) < 1:
        return None, f"{field_label} must be a positive whole number"
    number = int(value)
    if maximum is not None and number > maximum:
        return None, f"{field_label} must be at most {maximum}"
    return number, None


def validate_list_params(args):
    """
    Validate the query string of GET /api/books.
    `args` is request.args. Returns ({search, category, sort, page, page_size}, error).
    """
    # A cap on page stops huge numbers overflowing SQLite's integer type (which would be a 500)
    page, error = _positive_int(args.get("page"), "page", default=1, maximum=MAX_PAGE)
    if error:
        return None, error

    page_size, error = _positive_int(args.get("page_size"), "page_size",
                                    default=DEFAULT_PAGE_SIZE, maximum=MAX_PAGE_SIZE)
    if error:
        return None, error

    sort = args.get("sort", "").strip() or "title"
    if sort not in SORT_OPTIONS:
        return None, "sort must be one of: " + ", ".join(SORT_OPTIONS)

    return {
        "search": args.get("search", "").strip(),
        "category": args.get("category", "").strip(),
        "sort": sort,
        "page": page,
        "page_size": page_size,
    }, None


def validate_borrow(data):
    """Validate the body of POST /api/books/<id>/borrow."""
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    member_id, error = _clean_text(data.get("member_id"), "Member", required=True)
    if error:
        return None, error
    return name, None
