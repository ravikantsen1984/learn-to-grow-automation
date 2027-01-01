"""Posts Instagram reels listed in posts.json. Uses only the Python standard library.

  check VIDEO   Instagram downloads and processes the video. Nothing is posted.
  claim         Marks the next due reel as "posting", so it can never post twice.
  publish       Posts the reel that was claimed in this run.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

API = os.environ.get("IG_API", "https://graph.instagram.com/v26.0")
ACCOUNT = "learntogrowwithdrusha"
QUEUE = "posts.json"
WAIT = float(os.environ.get("IG_WAIT", "20"))


def call(method, path, **params):
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        sys.exit("IG_ACCESS_TOKEN is missing. Add it in Settings > Secrets and variables > Actions.")
    data = urllib.parse.urlencode(params)
    url = f"{API}/{path}"
    if method == "GET" and data:
        url += "?" + data
    req = urllib.request.Request(url, data=data.encode() if method == "POST" else None, method=method,
                                 headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram refused the request ({e.code}): {e.read().decode(errors='replace')[:600]}")


def account_id():
    me = call("GET", "me", fields="user_id,username")
    if "data" in me:
        me = me["data"][0]
    if me.get("username") != ACCOUNT:
        sys.exit(f"This key belongs to @{me.get('username')}, not @{ACCOUNT}. Stopped.")
    print(f"Signed in as @{ACCOUNT}")
    return me["user_id"]


def video_url(path):
    if not os.path.isfile(path):
        sys.exit(f"Video not found: {path}")
    repo = os.environ["GITHUB_REPOSITORY"]
    ref = os.environ.get("GITHUB_SHA", "main")
    return f"https://raw.githubusercontent.com/{repo}/{ref}/{urllib.parse.quote(path)}"


def prepare(user, path, caption):
    box = call("POST", f"{user}/media", media_type="REELS", video_url=video_url(path),
               caption=caption, is_ai_generated="true")["id"]
    for _ in range(30):
        state = call("GET", box, fields="status_code,status")
        print("Video status:", state.get("status_code"))
        if state.get("status_code") == "FINISHED":
            return box
        if state.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram could not use the video: {state.get('status')}")
        time.sleep(WAIT)
    sys.exit("Instagram took too long to process the video.")


def load():
    with open(QUEUE, encoding="utf-8") as f:
        return json.load(f)


def save(posts):
    with open(QUEUE, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
        f.write("\n")


def claim(now=None):
    now = now or datetime.now(timezone.utc)
    posts, picked = load(), None
    for p in sorted(posts, key=lambda p: datetime.fromisoformat(p["when"])):
        when = datetime.fromisoformat(p["when"])
        if p["status"] != "scheduled" or when > now:
            continue
        if now - when > timedelta(hours=20):
            p["status"] = "missed"
            print("Missed, not posted:", p["id"])
        elif picked is None:
            if not os.path.isfile(p["video"]):
                sys.exit(f"Video not found: {p['video']}")
            p["status"], picked = "posting", p["id"]
    save(posts)
    print("Due now:", picked or "nothing")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"id={picked or ''}\n")
    return picked


def publish(post_id):
    posts = load()
    p = next(p for p in posts if p["id"] == post_id and p["status"] == "posting")
    user = account_id()
    box = prepare(user, p["video"], p["caption"])
    p["media_id"] = call("POST", f"{user}/media_publish", creation_id=box)["id"]
    p["status"] = "posted"
    save(posts)
    print("Posted:", post_id)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check":
        prepare(account_id(), sys.argv[2], "Test only")
        print("PASSED. Instagram accepted the video. Nothing was posted.")
    elif cmd == "claim":
        claim()
    elif cmd == "publish":
        publish(os.environ["POST_ID"])
    else:
        sys.exit(__doc__)
