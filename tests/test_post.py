import http.server, json, os, sys, tempfile, threading, unittest
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import post

class Fake(http.server.BaseHTTPRequestHandler):
    calls, username, state = [], post.ACCOUNT, "FINISHED"
    def reply(self, d):
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(d).encode())
    def do_GET(self):
        Fake.calls.append(("GET", self.path))
        self.reply({"user_id": "9", "username": Fake.username} if "/me" in self.path else {"status_code": Fake.state})
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        Fake.calls.append(("POST", self.path, body)); self.reply({"id": "55"})
    def log_message(self, *a): pass

NOW = datetime(2027, 1, 12, 13, 33, tzinfo=timezone.utc)
def item(i, when, status="scheduled"):
    return {"id": i, "video": "v.mp4", "caption": "Hi 👂 #a & b", "when": when, "status": status}

class T(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd(); os.chdir(tempfile.mkdtemp()); open("v.mp4", "w").close()
        self.s = http.server.HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        post.API = f"http://127.0.0.1:{self.s.server_port}"; post.WAIT = 0
        os.environ.update(IG_ACCESS_TOKEN="x", GITHUB_REPOSITORY="a/b"); os.environ.pop("GITHUB_OUTPUT", None)
        Fake.calls, Fake.username, Fake.state = [], post.ACCOUNT, "FINISHED"
    def tearDown(self): self.s.shutdown(); self.s.server_close(); os.chdir(self.old)
    def published(self): return [c for c in Fake.calls if "media_publish" in c[1]]
    def test_claims_once_then_posts(self):
        post.save([item("a", "2027-01-12T19:00:00+05:30"), item("later", "2027-01-14T19:00:00+05:30")])
        self.assertEqual(post.claim(NOW), "a"); self.assertIsNone(post.claim(NOW))
        post.publish("a")
        self.assertEqual([p["status"] for p in post.load()], ["posted", "scheduled"])
        self.assertEqual(len(self.published()), 1)
        self.assertIn("is_ai_generated=true", Fake.calls[1][2])
        with self.assertRaises(StopIteration): post.publish("a")
    def test_old_reel_is_missed(self):
        post.save([item("a", "2027-01-10T19:00:00+05:30")]); self.assertIsNone(post.claim(NOW))
        self.assertEqual(post.load()[0]["status"], "missed")
    def test_wrong_account_stops(self):
        Fake.username = "other"; post.save([item("a", "2027-01-12T19:00:00+05:30", "posting")])
        with self.assertRaises(SystemExit): post.publish("a")
        self.assertEqual(self.published(), [])
    def test_bad_video_stops(self):
        Fake.state = "ERROR"; post.save([item("a", "2027-01-12T19:00:00+05:30", "posting")])
        with self.assertRaises(SystemExit): post.publish("a")
        self.assertEqual(self.published(), [])
    def test_check_never_publishes(self):
        post.prepare(post.account_id(), "v.mp4", "t"); self.assertEqual(self.published(), [])

unittest.main()
