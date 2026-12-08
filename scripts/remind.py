"""Send push reminders for tasks marked as reminders when their time comes (Moscow time)."""
import datetime as dt, json, os, re, tempfile, urllib.request, urllib.error
from pywebpush import webpush, WebPushException

KEY = "AIzaSyCbFdV-6h2HlYn-cwRo8u9CH40wUSZhcFQ"
PROJ = "moi-moi-e1b3d"
EMAIL = "lissa@moi-moi.app"
BASE = f"https://firestore.googleapis.com/v1/projects/{PROJ}/databases/(default)/documents/tasks"
MSK = dt.timezone(dt.timedelta(hours=3))
WINDOW = dt.timedelta(hours=6)  # do not send reminders older than this


def call(url, data=None, method=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok:
        h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=h, method=method)
    with urllib.request.urlopen(r) as f:
        return json.loads(f.read() or b"{}")


def val(f):
    return next(iter(f.values()))


def fix_pem(raw):
    """Rebuild a PEM pasted on one line or with spaces. Returns None if no usable key is inside."""
    import re, textwrap
    m = re.search(r"-----BEGIN ([A-Z ]+)-----", raw or "")
    label = m.group(1) if m else "PRIVATE KEY"
    body = re.sub(r"-----(BEGIN|END) [A-Z ]+-----", "", raw or "")
    body = re.sub(r"[^A-Za-z0-9+/=]", "", body)
    if len(body) < 100:
        return None
    return f"-----BEGIN {label}-----\n" + "\n".join(textwrap.wrap(body, 64)) + f"\n-----END {label}-----\n"


def main():
    tok = call(f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={KEY}",
               {"email": EMAIL, "password": os.environ["MM_PW"], "returnSecureToken": True})["idToken"]
    docs, pt = [], ""
    while True:
        d = call(BASE + "?pageSize=300" + (f"&pageToken={pt}" if pt else ""), tok=tok)
        for doc in d.get("documents", []):
            x = {k: val(v) for k, v in doc.get("fields", {}).items()}
            x["id"] = doc["name"].rsplit("/", 1)[1]
            docs.append(x)
        pt = d.get("nextPageToken")
        if not pt:
            break
    subs = [x for x in docs if x.get("kind") == "sub"]
    now = dt.datetime.now(MSK)
    due = []
    for t in docs:
        if t.get("kind") or not t.get("remind") or t.get("done") or t.get("notified") or not t.get("date"):
            continue
        hh, mm = (t.get("time") or "12:00").split(":")
        y, m, d = map(int, t["date"].split("-"))
        when = dt.datetime(y, m, d, tzinfo=MSK) + dt.timedelta(hours=int(hh), minutes=int(mm))
        if now - WINDOW <= when <= now:
            due.append(t)
    print(f"{len(due)} due, {len(subs)} devices")
    if not due or not subs:
        return
    raw = os.environ.get("VAPID_PRIVATE", "")
    pem_text = fix_pem(raw)
    if pem_text:  # PEM key
        pem = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False)
        pem.write(pem_text); pem.close()
        vkey = pem.name
    else:  # short one-line key (base64url of the 32-byte private number)
        vkey = re.sub(r"[^A-Za-z0-9_-]", "", raw)
        if len(vkey) != 43:
            raise SystemExit(f"VAPID_PRIVATE is not a usable key ({len(raw)} chars)")
    for t in due:
        payload = json.dumps({"title": "moi moi", "body": t.get("title", ""), "tag": t["id"]}, ensure_ascii=False)
        for s in subs:
            try:
                webpush({"endpoint": s["endpoint"], "keys": {"p256dh": s["p256dh"], "auth": s["auth"]}}, payload,
                        vapid_private_key=vkey, vapid_claims={"sub": "https://pip33.github.io/moi-moi/"}, ttl=3600)
            except WebPushException as e:
                code = getattr(e.response, "status_code", None)
                print("push failed", code)
                if code in (404, 410):  # device unsubscribed
                    call(f"{BASE}/{s['id']}", method="DELETE", tok=tok)
        call(f"{BASE}/{t['id']}?updateMask.fieldPaths=notified", {"fields": {"notified": {"booleanValue": True}}}, "PATCH", tok)


main()
