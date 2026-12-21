"""Task 1: fetch books from a REST API, store them in SQLite, display them.

Assumptions (the problem statement does not name an API):
  * The API is Open Library's public search endpoint, which returns JSON:
    https://openlibrary.org/search.json?q=<query>&limit=<n>
  * A book's title maps to `title`, the author to `author_name[0]` and the
    publication year to `first_publish_year`. Open Library leaves the author
    or the year out for some records, so both columns allow NULL.
  * "Display" prints the rows read back from SQLite, not the API response, so
    the printout proves the data really round-tripped through the database.

Run:
    python fetch_books.py --query django --limit 10
    python fetch_books.py --query django --limit 10 --db books.db
"""

import argparse
import json
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://openlibrary.org/search.json"
USER_AGENT = "accuknox-assignment/1.0 (student exercise)"

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT NOT NULL,
    author           TEXT,
    publication_year INTEGER,
    source_key       TEXT UNIQUE
)
"""


def fetch_books(query, limit, timeout=20.0):
    """Call the API and return a normalised list of book dicts."""
    params = urllib.parse.urlencode(
        {"q": query, "limit": limit, "fields": "title,author_name,first_publish_year,key"}
    )
    request = urllib.request.Request(f"{API_URL}?{params}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)

    books = []
    for doc in payload.get("docs", [])[:limit]:
        title = (doc.get("title") or "").strip()
        if not title:
            continue
        authors = doc.get("author_name") or []
        books.append(
            {
                "title": title,
                "author": authors[0] if authors else None,
                "publication_year": doc.get("first_publish_year"),
                "source_key": doc.get("key"),
            }
        )
    return books


def store_books(books, db_path):
    """Insert the books, updating rows that are already stored (by source_key)."""
    with sqlite3.connect(db_path) as connection:
        connection.execute(SCHEMA)
        before = connection.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        connection.executemany(
            """
            INSERT INTO books (title, author, publication_year, source_key)
            VALUES (:title, :author, :publication_year, :source_key)
            ON CONFLICT(source_key) DO UPDATE SET
                title = excluded.title,
                author = excluded.author,
                publication_year = excluded.publication_year
            """,
            books,
        )
        after = connection.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    return after - before


def display_books(db_path, limit=50):
    """Print what is actually in the database."""
    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            """
            SELECT id, title, COALESCE(author, '-'), COALESCE(publication_year, '-')
            FROM books ORDER BY id LIMIT ?
            """,
            (limit,),
        ).fetchall()

    print(f"{'id':>3}  {'year':<5} {'author':<24} title")
    print("-" * 80)
    for row in rows:
        print(f"{row[0]:>3}  {str(row[3]):<5} {row[2][:24]:<24} {row[1]}")
    print("-" * 80)
    print(f"{len(rows)} row(s) read back from {db_path}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fetch books from Open Library into SQLite and display them.")
    parser.add_argument("--query", default="django", help="search term (default: django)")
    parser.add_argument("--limit", type=int, default=10, help="how many books to fetch (default: 10)")
    parser.add_argument("--db", default="books.db", help="SQLite file (default: books.db)")
    args = parser.parse_args(argv)

    try:
        books = fetch_books(args.query, args.limit)
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"could not reach the API: {exc}", file=sys.stderr)
        return 1

    if not books:
        print("the API returned no books for that query", file=sys.stderr)
        return 1

    inserted = store_books(books, args.db)
    print(f"fetched {len(books)} book(s) for {args.query!r}, stored {inserted} new row(s) in {args.db}")
    print()
    display_books(args.db)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
