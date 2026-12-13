from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import date

app = Flask(__name__, template_folder=".")  # index.html is in the main folder
DB = "lostfound.db"


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,          -- 'Lost' or 'Found'
                title TEXT NOT NULL,
                description TEXT,
                location TEXT,
                contact TEXT NOT NULL,
                posted_on TEXT,
                resolved INTEGER DEFAULT 0
            )
        """)


init_db()


@app.route("/")
def home():
    search = request.args.get("q", "").strip()
    kind = request.args.get("kind", "All")
    sql = "SELECT * FROM items WHERE 1=1"
    params = []
    if search:
        sql += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        params += [f"%{search}%"] * 3
    if kind in ("Lost", "Found"):
        sql += " AND kind = ?"
        params.append(kind)
    sql += " ORDER BY resolved, id DESC"
    with get_db() as conn:
        items = conn.execute(sql, params).fetchall()
        counts = conn.execute("""
            SELECT SUM(kind='Lost'), SUM(kind='Found'), SUM(resolved)
            FROM items""").fetchone()
    return render_template("index.html", items=items, q=search,
                           kind=kind, counts=counts)


@app.route("/add", methods=["POST"])
def add():
    f = request.form
    if f.get("title") and f.get("contact"):
        with get_db() as conn:
            conn.execute(
                "INSERT INTO items (kind, title, description, location, contact, posted_on) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (f.get("kind", "Lost"), f["title"], f.get("description", ""),
                 f.get("location", ""), f["contact"], date.today().isoformat()))
    return redirect("/")


@app.route("/resolve/<int:item_id>", methods=["POST"])
def resolve(item_id):
    with get_db() as conn:
        conn.execute("UPDATE items SET resolved = 1 WHERE id = ?", (item_id,))
    return redirect("/")


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id):
    with get_db() as conn:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
