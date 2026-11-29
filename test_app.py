import io, json, unittest
from app import make_app, make_db

def call(app, method, path, body=None, query=""):
    raw = json.dumps(body).encode() if body is not None else b""
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": query,
           "CONTENT_LENGTH": str(len(raw)), "wsgi.input": io.BytesIO(raw)}
    seen = {}
    out = app(env, lambda status, headers: seen.update(status=status))
    data = b"".join(out)
    return int(seen["status"][:3]), (json.loads(data) if data else None)

class T(unittest.TestCase):
    def setUp(self): self.app = make_app(make_db())

    def test_create_and_get(self):
        code, note = call(self.app, "POST", "/notes", {"title": " Plan ", "body": "x", "tags": ["Study", "study", "uni"]})
        self.assertEqual(code, 201)
        self.assertEqual((note["title"], note["tags"]), ("Plan", ["study", "uni"]))
        self.assertEqual(call(self.app, "GET", f"/notes/{note['id']}")[1]["body"], "x")

    def test_filter_by_tag(self):
        call(self.app, "POST", "/notes", {"title": "a", "tags": ["x"]})
        call(self.app, "POST", "/notes", {"title": "b", "tags": ["y"]})
        self.assertEqual([n["title"] for n in call(self.app, "GET", "/notes", query="tag=y")[1]], ["b"])
        self.assertEqual(len(call(self.app, "GET", "/notes")[1]), 2)

    def test_delete(self):
        _, n = call(self.app, "POST", "/notes", {"title": "a", "tags": ["x"]})
        self.assertEqual(call(self.app, "DELETE", f"/notes/{n['id']}")[0], 204)
        self.assertEqual(call(self.app, "GET", f"/notes/{n['id']}")[0], 404)

    def test_validation(self):
        self.assertEqual(call(self.app, "POST", "/notes", {"body": "no title"})[0], 400)
        self.assertEqual(call(self.app, "POST", "/notes", {"title": "  "})[0], 400)
        self.assertEqual(call(self.app, "GET", "/nope")[0], 404)
if __name__ == "__main__": unittest.main()
