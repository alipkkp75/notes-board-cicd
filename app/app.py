"""Notes Board - a small Flask web application that stores notes in PostgreSQL."""
import os
import time

import psycopg2
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "notesdb"),
    "user": os.environ.get("DB_USER", "notes"),
    "password": os.environ.get("DB_PASSWORD", "notes_pass"),
}


def get_connection():
    """Open a new connection to the database server."""
    return psycopg2.connect(connect_timeout=5, **DB_CONFIG)


def init_db(retries=30, delay=2):
    """Create the notes table. Waits until the database container accepts connections."""
    for attempt in range(1, retries + 1):
        try:
            with get_connection() as conn, conn.cursor() as cur:
                # several gunicorn workers start together: let only one create the table
                cur.execute("SELECT pg_advisory_xact_lock(42)")
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS notes ("
                    "id SERIAL PRIMARY KEY, "
                    "title VARCHAR(100) NOT NULL, "
                    "content TEXT NOT NULL DEFAULT '', "
                    "created_at TIMESTAMP NOT NULL DEFAULT NOW())"
                )
            return
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)


@app.route("/")
def index():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, title, content, created_at FROM notes ORDER BY id DESC")
        notes = cur.fetchall()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add_note():
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    if title:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notes (title, content) VALUES (%s, %s)",
                (title[:100], content),
            )
    return redirect(url_for("index"))


@app.route("/delete/<int:note_id>", methods=["POST"])
def delete_note(note_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    return redirect(url_for("index"))


@app.route("/health")
def health():
    """Report whether the application can reach its database server."""
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM notes")
            count = cur.fetchone()[0]
        return jsonify(status="ok", database="connected", notes=count)
    except psycopg2.Error as exc:
        return jsonify(status="error", database="unreachable", detail=str(exc)), 503


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
