# Library Book Manager

A small web app for a librarian to manage books and track who has borrowed them.

| Part | Tech                                   | Folder                    |
|------|----------------------------------------|---------------------------|
| API  | Python Flask + SQLite                  | [`backend/`](backend/)    |
| App  | AngularJS 1.8 + ngRoute + Bootstrap 5  | [`frontend/`](frontend/)  |

## Requirements

- Python 3.10+
- Any way to serve static files (the commands below use Python's built-in server)
- Node.js 18+ (only to run the frontend unit tests)
- Docker with Compose (optional, to run everything with one command)

## Quick start with Docker

```bash
docker compose up --build
```

- App: **http://localhost:8000**
- API: **http://localhost:5000/api**

The 10 sample books are added on the first start only; the database is kept in a Docker volume,
so your changes survive restarts. `docker compose down -v` stops everything and deletes the data.

To run without Docker, follow sections 1 and 2.

## 1. API (backend)

Run these commands from the `backend/` folder.

### Install

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Seed the database (10 sample books)

```bash
python seed.py
```

> This clears existing books and inserts the 10 sample books, so it can be re-run at any time.
> `python seed.py --if-empty` only seeds when there are no books yet (this is what Docker uses).

### Run the API

```bash
python app.py
```

The API runs at **http://localhost:5000/api**.

### Run the tests

```bash
pytest
```

## 2. App (frontend)

AngularJS and Bootstrap are loaded from a CDN, so there is nothing to install.
Start the API first, then in a second terminal:

```bash
cd frontend
python3 -m http.server 8000
```

Open **http://localhost:8000** in a browser.

> The API address is set in `frontend/js/app.js` (`API_URL`, default `http://localhost:5000/api`).
> Change it if the backend runs elsewhere.

### Run the frontend unit tests

Jest + jsdom + `angular-mocks` (no browser needed):

```bash
cd frontend
npm install
npm test
```

## API endpoints

All responses are JSON, including errors, e.g. `{"error": "Title is required"}`.

| Method | Path                       | Purpose                                   | Responses                         |
|--------|----------------------------|-------------------------------------------|-----------------------------------|
| GET    | `/api/books`               | List books, paginated (query params below) | 200, 400 on bad params           |
| POST   | `/api/books`               | Add a book                                | 201, 400                          |
| GET    | `/api/books/<id>`          | Get one book                              | 200, 404                          |
| PUT    | `/api/books/<id>`          | Edit a book                               | 200, 400, 404                     |
| DELETE | `/api/books/<id>`          | Delete a book                             | 204, 404, 409 if borrowed         |
| POST   | `/api/books/<id>/borrow`   | Borrow (body: `{"borrower_name": "..."}`) | 200, 400, 404, 409 if borrowed    |
| POST   | `/api/books/<id>/return`   | Return                                    | 200, 404, 409 if not borrowed     |

**Book fields:** `id, title, author, category, published_year, is_borrowed, borrower_name, created_at`

### Listing, sorting and pagination

`GET /api/books` accepts these optional query parameters:

| Param      | Default | Allowed values                                              |
|------------|---------|-------------------------------------------------------------|
| `search`   | –       | Text matched against title or author (case-insensitive)     |
| `category` | –       | Exact category, e.g. `Fiction`                              |
| `sort`     | `title` | `title`, `author`, `published_year` (oldest), `-published_year` (newest) |
| `page`     | `1`     | 1 or more                                                   |
| `page_size`| `10`    | 1 – 100                                                     |

It returns one page plus the numbers needed to draw the page links:

```json
{ "items": [ { "id": 1, "title": "1984", ... } ], "page": 1, "page_size": 10, "total": 23, "pages": 3 }
```

### Business rules

- Title and author are required; published year must be between 1900 and the current year.
- A book that is already borrowed cannot be borrowed again (409).
- A borrowed book cannot be deleted until it is returned (409).
- These rules are safe under concurrent requests (see design notes).

## App screens

| Route                               | Screen    | What it shows                                                              |
|-------------------------------------|-----------|----------------------------------------------------------------------------|
| `/books`                            | Book list | Search box, category filter + Filter button, sort, pagination, Borrowed/Available badge, Borrow / Return / Edit / Delete buttons |
| `/books/new` and `/books/:id/edit`  | Book form | Title, author, category, year with inline validation; Save and Cancel      |

- **Borrow** opens a modal that asks for the borrower's name.
- **Delete** opens a confirmation modal.
- The list is filtered when the **Filter** button is clicked (or Enter is pressed in the search box).
- A loading indicator and a clear error message are shown when an API call fails.
- An invalid or unknown id in `/books/:id/edit` shows an error instead of the form.
- 10 books per page, with Previous / page numbers / Next. Sorting is done by the API, so it applies
  across all pages, not just the visible one.

## Project structure

```
docker-compose.yml  Runs the API and the app together
backend/
  app.py            Flask app and all API routes
  db.py             SQLite connection helpers and table schema
  validation.py     Input validation (returns clear error messages)
  seed.py           Inserts 10 sample books
  tests/            pytest tests
  requirements.txt  Python dependencies
  Dockerfile        API image (python:3.12-slim)
frontend/
  index.html        Page shell, loads AngularJS and the app scripts
  js/app.js         Module, constants and routes (ngRoute)
  js/services/      BookService - every HTTP call lives here
  js/controllers/   List screen and form screen controllers
  views/            HTML templates for the two screens
  css/style.css     A few small styles on top of Bootstrap
  tests/            Jest unit tests for the service and controllers
  package.json      Test dependencies (Jest, angular-mocks)
  Dockerfile        App image (nginx serving the static files)
```

## Design notes

**Backend**

- **Validation lives in one place** (`validation.py`) and runs before any database call, so bad input
  returns a 400 with a readable message and never a 500. Malformed JSON is read with
  `get_json(silent=True)` for the same reason.
- **JSON error handlers** catch 404/405 and any unexpected exception so the client always gets JSON.
- **Plain `sqlite3`, no ORM**, to keep the SQL visible and the dependencies small.
- **CORS** is enabled for `/api/*` so the frontend (served on another port) can call the API.
- **Concurrency-safe borrow / return / delete.** The rule is part of the SQL statement itself, e.g.
  `UPDATE books SET is_borrowed = 1 ... WHERE id = ? AND is_borrowed = 0`. The database checks and
  changes the row in one atomic step, so two librarians borrowing the same book at the same moment
  cannot both succeed. `cursor.rowcount == 0` means the rule blocked it, and the row is re-read to
  answer 404 or 409. A pytest test fires 10 simultaneous borrows and checks exactly one wins.
- **Pagination and sorting in SQL** (`LIMIT` / `OFFSET`, `ORDER BY`). `sort` is checked against a fixed
  whitelist, so user input never reaches the `ORDER BY` clause.

**Frontend**

- Controllers never call `$http` directly; `BookService` wraps all API calls and turns failed
  responses into user-friendly messages.
- Buttons that would break a business rule (e.g. Delete on a borrowed book) are disabled in the UI,
  but the backend still enforces every rule.
- Modals are shown/hidden with `ng-if` using Bootstrap's modal CSS, so Bootstrap's JavaScript is not needed.
- **Unit tests** use Jest with jsdom (a fake browser in Node) and `angular-mocks`' `$httpBackend`
  to fake the API, so they need no browser or running backend.

## What I would improve with more time

- Disable editing while a book is borrowed: grey out the Edit button (with a tooltip explaining
  "Return the book before editing it") and have `PUT /api/books/<id>` return 409 for borrowed books.
  **Reason:** the borrower has a specific book (that title, author and edition) in hand. If the
  record changes while it is out, the library's records no longer match the physical copy
  being returned, which makes it hard to check that the right book came back.
- Borrow history (a separate `loans` table with borrow/return dates) instead of a single borrower field.
- Load categories from the API instead of a hard-coded list in the frontend.

## Use of AI tools

<!-- Edit this section so it describes honestly how you used AI tools. -->
AI tools (Claude Code) were used to help scaffold the project structure, backend, frontend and tests.
I reviewed, ran and tested all the code and can explain and change any part of it.
