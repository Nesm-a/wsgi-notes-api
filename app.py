"""Notes API as a plain WSGI app (standard library only).

GET /notes?tag=x    list notes, optionally filtered by tag
POST /notes         {"title": "...", "body": "...", "tags": ["a"]}
GET /notes/<id>     one note
DELETE /notes/<id>  remove a note
"""
import json, re, sqlite3
from wsgiref.simple_server import make_server
from urllib.parse import parse_qs

def make_db(path=":memory:"):
    con = sqlite3.connect(path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript("""
      CREATE TABLE IF NOT EXISTS note (id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS tag (note_id INTEGER REFERENCES note(id) ON DELETE CASCADE, name TEXT NOT NULL);
    """)
    con.execute("PRAGMA foreign_keys = ON")
    return con

def note_json(con, row):
    tags = [t["name"] for t in con.execute("SELECT name FROM tag WHERE note_id = ? ORDER BY name", (row["id"],))]
    return {"id": row["id"], "title": row["title"], "body": row["body"], "tags": tags}

def make_app(con):
    def respond(start, status, payload=None):
        body = b"" if payload is None else json.dumps(payload).encode()
        start(status, [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
        return [body]

    def app(environ, start):
        method, path = environ["REQUEST_METHOD"], environ["PATH_INFO"]
        query = parse_qs(environ.get("QUERY_STRING", ""))
        if path == "/notes" and method == "GET":
            if "tag" in query:
                rows = con.execute("SELECT n.* FROM note n JOIN tag t ON t.note_id = n.id WHERE t.name = ? ORDER BY n.id", (query["tag"][0],)).fetchall()
            else:
                rows = con.execute("SELECT * FROM note ORDER BY id").fetchall()
            return respond(start, "200 OK", [note_json(con, r) for r in rows])
        if path == "/notes" and method == "POST":
            try:
                size = int(environ.get("CONTENT_LENGTH") or 0)
                data = json.loads(environ["wsgi.input"].read(size))
                title = data["title"].strip()
                tags = [str(t).strip().lower() for t in data.get("tags", []) if str(t).strip()]
                if not title: raise ValueError
            except (ValueError, KeyError, TypeError, AttributeError):
                return respond(start, "400 Bad Request", {"error": "title is required"})
            cur = con.execute("INSERT INTO note(title, body) VALUES (?, ?)", (title, str(data.get("body", ""))))
            con.executemany("INSERT INTO tag VALUES (?, ?)", [(cur.lastrowid, t) for t in sorted(set(tags))])
            con.commit()
            row = con.execute("SELECT * FROM note WHERE id = ?", (cur.lastrowid,)).fetchone()
            return respond(start, "201 Created", note_json(con, row))
        m = re.fullmatch(r"/notes/(\d+)", path)
        if m:
            row = con.execute("SELECT * FROM note WHERE id = ?", (int(m.group(1)),)).fetchone()
            if not row:
                return respond(start, "404 Not Found", {"error": "no such note"})
            if method == "GET":
                return respond(start, "200 OK", note_json(con, row))
            if method == "DELETE":
                con.execute("DELETE FROM note WHERE id = ?", (row["id"],)); con.commit()
                return respond(start, "204 No Content")
        return respond(start, "404 Not Found", {"error": "not found"})
    return app

if __name__ == "__main__":
    print("serving on http://127.0.0.1:8000")
    make_server("127.0.0.1", 8000, make_app(make_db("notes.db"))).serve_forever()
