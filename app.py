# app.py
from flask import Flask, g, jsonify, request, send_from_directory
import sqlite3
import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_DIR, "data", "books.db")

app = Flask(__name__, static_folder="static", static_url_path="")

# --- DB helpers ---
def get_db():
    if not hasattr(g, "db"):
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = getattr(g, "db", None)
    if db is not None:
        db.close()

def init_db():
    """Create the DB file and table if not exists."""
    os.makedirs(os.path.join(PROJECT_DIR, "data"), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS Book (
            book_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            price REAL NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

# initialize DB on start (safe to call multiple times)
init_db()

# --- API endpoints ---
@app.route("/books", methods=["GET"])
def get_books():
    db = get_db()
    rows = db.execute("SELECT book_id, title, author, price FROM Book ORDER BY book_id").fetchall()
    books = [dict(row) for row in rows]
    return jsonify(books), 200

@app.route("/books", methods=["POST"])
def add_book():
    data = request.get_json() or {}
    title = data.get("title", "").strip()
    author = data.get("author", "").strip()
    price = data.get("price", None)

    if not title or not author or price is None:
        return jsonify({"error": "title, author and price are required"}), 400

    try:
        price = float(price)
    except ValueError:
        return jsonify({"error": "price must be a number"}), 400

    db = get_db()
    cursor = db.execute(
        "INSERT INTO Book (title, author, price) VALUES (?, ?, ?)",
        (title, author, price),
    )
    db.commit()
    book_id = cursor.lastrowid
    return jsonify({"book_id": book_id, "title": title, "author": author, "price": price}), 201

# serve index.html
@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

if __name__ == "__main__":
    # Run dev server
    app.run(debug=True, port=5000)
