"""Civic Lens desktop service. Only bind to loopback."""

import os, sys, sqlite3, time, json, hashlib, secrets, base64, math, hmac, struct, re, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import mimetypes, getpass

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT.parent / "LeanKit913"
sys.path[:0] = [str(ROOT.parent / "civic-runtime"), str(KIT / "03_MODEL_INTEGRATION")]
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from vision_adapter import VisionAdapter, MODEL, CATEGORIES
import domain, numpy as np

domain.cv2.setNumThreads(1)
home = Path(os.getenv("CIVIC_DATA", ROOT / "data"))
home.mkdir(exist_ok=True, parents=True)
key = home / "vault.key"
if not key.exists():
    if (home / "city.db").exists():
        raise RuntimeError("Restore the matching vault key")
    with key.open("xb") as f:
        f.write(secrets.token_bytes(32))
K = key.read_bytes()
aes = AESGCM(K)


def mac(s):
    return hmac.new(K, s.encode(), hashlib.sha256).hexdigest()


def pack(v):
    n = os.urandom(12)
    return n + aes.encrypt(n, json.dumps(v, ensure_ascii=False).encode(), b"civic1")


def unpack(b):
    return json.loads(aes.decrypt(b[:12], b[12:], b"civic1"))


def now():
    return int(time.time())


def token():
    return secrets.token_urlsafe(32)


lock = threading.RLock()
db = sqlite3.connect(home / "city.db", check_same_thread=False, timeout=3)
db.row_factory = sqlite3.Row
db.executescript((ROOT / "server/schema.sql").read_text(encoding="utf8"))


def run(sql, *a):
    return db.execute(sql, a)


def one(sql, *a):
    return run(sql, *a).fetchone()


def rows(sql, *a):
    return [dict(x) for x in run(sql, *a)]


class Problem(Exception):
    pass


def check(ok, msg="Access denied", code=403):
    if not ok:
        raise Problem(code, msg)


def text(v, n=500):
    check(
        isinstance(v, str) and 0 < len(v.strip()) <= n,
        "Check required text or length",
        422,
    )
    return v.strip()


def fields(b, s):
    check(set(b) <= set(s.split()), "Unexpected input field", 422)


def otp(secret, t):
    d = hmac.digest(base64.b32decode(secret), struct.pack(">Q", t), "sha1")
    i = d[-1] & 15
    return "%06d" % ((int.from_bytes(d[i : i + 4], "big") & 2147483647) % 1000000)


def password(p, salt):
    return hashlib.scrypt(p.encode(), salt=salt, n=32768, r=8, p=1, maxmem=67108864)


def create(email, p, role="citizen", city="Lucknow"):
    email = text(email, 150).lower()
    check(
        re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        and 12 <= len(text(p, 128)) <= 128,
        "Enter email and 12+ character password",
        422,
    )
    check(role in ("citizen", "authority", "worker", "admin"))
    salt = os.urandom(16)
    secret = base64.b32encode(os.urandom(20)).decode() if role != "citizen" else ""
    run(
        "insert into users(login,profile,salt,pw,role,city) values(?,?,?,?,?,?)",
        mac(email),
        pack([email, secret]),
        salt,
        password(p, salt),
        role,
        text(city, 60),
    )
    return secret


def session(uid, fam=None):
    a, r = token(), token()
    run(
        "insert into sessions values(?,?,?,?,?,?,0)",
        mac(a),
        mac(r),
        uid,
        fam or token(),
        now() + 900,
        now() + 604800,
    )
    return dict(access=a, refresh=r)


def audit(u, action, rid=0):
    prev = one("select digest from audit order by id desc limit 1")
    t = now()
    prev = prev[0] if prev else "-"
    run(
        "insert into audit(actor,action,report,t,digest) values(?,?,?,?,?)",
        u,
        action,
        rid,
        t,
        mac(f"{prev}|{u}|{action}|{rid}|{t}"),
    )


def geo(g):
    if g is None:
        return None
    check(
        isinstance(g, list)
        and len(g) == 2
        and all(
            type(x) in [float, int] and math.isfinite(x) and abs(x) <= m
            for x, m in zip(g, [90, 180])
        ),
        "Invalid position",
        422,
    )
    return g


def distance(a, b):
    if a is None or b is None:
        return None
    x, y, z, w = map(math.radians, a + b)
    return 12742000 * math.asin(
        math.sqrt(
            min(
                1,
                math.sin((z - x) / 2) ** 2
                + math.cos(x) * math.cos(z) * math.sin((w - y) / 2) ** 2,
            )
        )
    )


def ieee(c, d):
    if c is None or d is None or d > 80:
        return None
    return 0.5 * c + 0.5 / (1 + d / 30)


def cosine(a, b):
    n = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.clip(np.dot(a, b) / n, -1, 1)) if n else None


vision = None


def photo(data, score=True):
    global vision
    try:
        clean, rawhash = domain.validated_photo({"photo": data})
        raw = base64.b64decode(data.split(",")[-1], validate=True)
    except Exception:
        raise Problem(422, "Choose a valid JPEG, WebP or PNG up to 5 MB")
    out = {
        "photo": "data:image/jpeg;base64," + base64.b64encode(clean).decode(),
        "hash": hashlib.sha256(clean).hexdigest(),
    }
    if score:
        if vision is None:
            vision = VisionAdapter(os.getenv("CIVIC_MODEL", MODEL))
        out["ai"] = vision.classify(raw)
        out["descriptor"] = (
            "mobilenet-v3-small" if os.getenv("CIVIC_MOBILE") == "1" else "hog64"
        )
        try:
            if out["descriptor"] == "mobilenet-v3-small":
                from mobile import embed

                out["vector"] = embed(clean)
            elif vision.model:
                out["vector"] = np.frombuffer(
                    vision.model.infer(clean)[1], dtype="<f4"
                ).tolist()
        except Exception:
            out["descriptor"] = "unavailable"
    return out


def candidates(r, info):
    for o in rows(
        "select * from reports where city=? and id<? and state not in ('resolved','linked')",
        r["city"],
        r["id"],
    ):
        p = unpack(o["details"])
        d = distance(info["gps"], p["gps"])
        addr = " ".join(info["address"].casefold().split()) == " ".join(
            p["address"].casefold().split()
        )
        if not addr and (d is None or d > 100) and r["priority"] != "critical":
            continue
        c = (
            cosine(info["vector"], p["vector"])
            if "vector" in info
            and "vector" in p
            and info.get("descriptor") == p.get("descriptor")
            else None
        )
        u, v = [set(re.findall(r"\w+", x["description"].casefold())) for x in (p, info)]
        s = (
            0.6 * c + 0.4 * len(u & v) / math.sqrt(len(u) * len(v))
            if c is not None and u and v
            else None
        )
        i = ieee(c, d)
        run(
            "insert or replace into candidates values(?,?,?,?,?,?)",
            r["id"],
            o["id"],
            d,
            addr,
            s,
            i,
        )


def notify(uid, msg):
    run("insert into inbox(uid,msg,t) values(?,?,?)", uid, msg, now())


def broadcast(city, role, msg):
    for x in run(
        "select id from users where city=? and role=? and blocked=0", city, role
    ):
        notify(x[0], msg)


def event(uid, r, action, note=""):
    audit(uid, action, r["id"])
    run("insert into events values(?,?,?,?,?)", r["id"], uid, action, pack(note), now())
    notify(r["owner"], f"#{r['id']} · {action}")


def quota(k, n, seconds):
    check(
        one("select count(*) from limits where k=? and t>?", k, now() - seconds)[0] < n,
        "Limit reached. Try later or use official emergency channels.",
        429,
    )
    run("insert into limits values(?,?)", k, now())


def authorized(u, r):
    check(
        r
        and r["city"] == u["city"]
        and (
            u["role"] in ["authority", "admin"]
            or u["role"] == "worker"
            and r["worker"] == u["id"]
            or u["role"] == "citizen"
            and r["owner"] == u["id"]
        )
    )


def api(path, b, a, device):
    t = now()
    if path == "health":
        run("select 1").fetchone()
        return {
            "storage": "online",
            "checkpoint": Path(os.getenv("CIVIC_MODEL", MODEL)).is_file(),
        }
    if path == "register":
        fields(b, "email password")
        create(b.get("email"), b.get("password"))
        return {"registered": True}
    if path == "login":
        fields(b, "email password otp")
        email = mac(text(b.get("email"), 150).lower())
        quota("login" + email, 12, 300)
        db.commit()
        u = one("select * from users where login=?", email)
        check(
            u
            and hmac.compare_digest(
                u["pw"], password(text(b.get("password"), 128), u["salt"])
            ),
            "Invalid credentials",
            401,
        )
        if u["role"] != "citizen":
            if u["role"] != "admin":
                check(
                    one("select uid from approvals where uid=?", u["id"]),
                    "Staff verification pending",
                )
            tick = t // 30
            check(
                tick > u["tick"]
                and hmac.compare_digest(
                    otp(unpack(u["profile"])[1], tick), str(b.get("otp", ""))
                ),
                "New authenticator code required",
                401,
            )
            run("update users set tick=? where id=?", tick, u["id"])
        audit(u["id"], "login")
        return session(u["id"])
    if path == "refresh":
        s = one("select * from sessions where refresh=?", mac(text(b.get("refresh"))))
        check(s and s["expires"] > t, "Sign in again", 401)
        if s["used"]:
            run("delete from sessions where family=?", s["family"])
            db.commit()
            raise Problem(401, "Session revoked")
        run("update sessions set used=1 where refresh=?", s["refresh"])
        return session(s["uid"], s["family"])
    u = one(
        "select users.*,family from sessions join users on uid=users.id where access=? and used=0 and until>?",
        mac(a),
        t,
    )
    if path == "sos":
        fields(b, "description gps nonce")
        check(device and re.fullmatch("[a-f0-9]{64}", device))
        city = u["city"] if u else "Lucknow"
        quota(device, 2, 3600)
        rid = run(
            "insert into sos(city,uid,payload,nonce,t) values(?,?,?,?,?)",
            city,
            u["id"] if u else None,
            pack([text(b.get("description")), geo(b.get("gps"))]),
            mac(text(b.get("nonce"), 100)),
            t,
        ).lastrowid
        broadcast(city, "authority", f"Sandbox SOS #{rid}")
        return {"receipt": rid, "dispatch": "disabled"}
    check(u, "Sign in again", 401)
    uid, role, city = u["id"], u["role"], u["city"]
    if path == "logout":
        run("delete from sessions where family=?", u["family"])
        return {}
    if path == "me":
        return dict(
            id=uid,
            role=role,
            city=city,
            blocked=u["blocked"],
            categories=domain.CATEGORIES,
        )
    if path == "appeal":
        check(u["blocked"])
        run(
            "insert into appeals(uid,note,t) values(?,?,?)",
            uid,
            pack(text(b.get("note"))),
            t,
        )
        broadcast(city, "admin", "Urgent appeal • review within 2 hours")
        audit(uid, "appeal")
        return {}
    check(not u["blocked"], "Suspended account. Appeal is available.")
    if path == "preview":
        check(role == "citizen")
        quota("preview" + str(uid), 40, 3600)
        return photo(b.get("photo"))["ai"]
    if path == "submit":
        check(role == "citizen")
        fields(b, "key photo gps address description category")
        key = text(b.get("key"), 100)
        check(len(key) >= 12, "Request ID too short", 422)
        sig = mac(json.dumps(b, sort_keys=True))
        old = one("select * from reports where owner=? and request=?", uid, key)
        if old:
            check(
                old["signature"] == sig,
                "Request ID already used with other content",
                409,
            )
            return {"id": old["id"], "replayed": True}
        quota("submit" + str(uid), 10, 86400)
        cat = b.get("category")
        check(cat in CATEGORIES, "Choose category", 422)
        info = dict(
            address=text(b.get("address"), 220),
            description=text(b.get("description"), 1500),
            gps=geo(b.get("gps")),
            **photo(b.get("photo")),
        )
        rid = run(
            "insert into reports(city,owner,request,signature,details,category,created,changed) values(?,?,?,?,?,?,?,?)",
            city,
            uid,
            key,
            sig,
            pack(info),
            cat,
            t,
            t,
        ).lastrowid
        r = one("select * from reports where id=?", rid)
        run("insert into photos values(?,?,?)", (info["hash"]), rid, "source")
        candidates(r, info)
        event(uid, r, "submitted")
        broadcast(city, "authority", f"New report #{rid}")
        return {"id": rid, "replayed": False}
    return workflow(path, b, u)


def workflow(path, b, u):
    uid, role, city = u["id"], u["role"], u["city"]
    t = now()
    admin = role == "admin"
    staff = role == "authority"
    if path == "verifyStaff":
        check(admin)
        target = b.get("uid")
        check(
            one(
                "select id from users where id=? and role in ('authority','worker') and city=?",
                target,
                city,
            )
        )
        check(b.get("verified") is True, "Verify credentials independently first")
        run("insert into approvals values(?,?,?)", target, uid, t)
        audit(uid, "verified staff " + str(target))
        return {}
    if path == "dashboard":
        if staff:
            for item in rows(
                "select * from reports where city=? and escalated=0 and state not in ('resolved','linked') and ?-created>=2*(case priority when 'critical' then 3600 else 86400 end)",
                city,
                t,
            ):
                run("update reports set escalated=1 where id=?", item["id"])
                event(uid, item, "escalated")
                broadcast(city, "admin", f"Escalation #{item['id']}")
        scope = {"citizen": "owner", "worker": "worker"}.get(role)
        q = "select id,category,department,created,changed,state,priority,worker,version,escalated,parent from reports where city=?"
        items = rows(
            q + (" and " + scope + "=?" if scope else "") + " order by id desc",
            city,
            *([uid] if scope else []),
        )
        result = dict(
            items=items,
            notifications=rows(
                "select msg,t from inbox where uid=? order by id desc limit 30", uid
            ),
        )
        if role == "citizen":
            result["feed"] = rows(
                "select id,category,state,(select count(*) from votes where report=id) votes from reports where city=? and state in ('reviewed','assigned','working','inspection','resolved') and (state='resolved' or priority='normal')",
                city,
            )
        if staff:
            result["workers"] = rows(
                "select id from users where city=? and blocked=0 and role='worker'",
                city,
            )
            result["alerts"] = rows(
                "select id,uid,ack,payload,t from sos where city=? order by id desc limit 50",
                city,
            )
            for x in result["alerts"]:
                x["payload"] = unpack(x["payload"])
        if admin:
            result["users"] = rows(
                "select id,role,blocked from users where city=?", city
            )
            result["pending"] = [
                dict(id=x["id"], role=x["role"], email=unpack(x["profile"])[0])
                for x in run(
                    "select * from users where city=? and role in ('authority','worker') and id not in (select uid from approvals)",
                    city,
                )
            ]
            for table in ["bans", "appeals"]:
                result[table] = rows(
                    f"select x.* from {table} x join users u on u.id=x.uid where u.city=?",
                    city,
                )
                for x in result[table]:
                    x["note"] = unpack(x["note"])
            result["audit"] = rows(
                "select a.id,a.actor,a.action,a.report,a.t from audit a join users u on u.id=a.actor where u.city=? order by a.id desc limit 60",
                city,
            )
        return result
    if path == "ack":
        check(
            staff
            and run(
                "update sos set ack=? where city=? and id=? and ack is null",
                uid,
                city,
                b.get("id"),
            ).rowcount
        )
        audit(uid, "sandbox acknowledgment")
        return {}
    if path in ("ban", "approveBan", "restore"):
        check(admin)
        target = b.get("uid")
        check(
            one(
                "select id from users where id=? and city=? and role='citizen'",
                target,
                city,
            )
        )
        if path == "ban":
            run(
                "insert into bans(uid,author,note) values(?,?,?)",
                target,
                uid,
                pack(text(b.get("note"))),
            )
        elif path == "approveBan":
            check(
                run(
                    "update bans set approver=? where id=? and uid=? and author!=? and approver is null",
                    uid,
                    b.get("id"),
                    target,
                    uid,
                ).rowcount
            )
            run("update users set blocked=1 where id=?", target)
        else:
            check(
                not one(
                    "select id from bans where uid=? and (author=? or approver=?)",
                    target,
                    uid,
                    uid,
                )
            )
            check(
                run(
                    "update appeals set reviewer=? where id=? and uid=? and reviewer is null",
                    uid,
                    b.get("id"),
                    target,
                ).rowcount
            )
            run("update users set blocked=0 where id=?", target)
        audit(uid, path + " user " + str(target))
        return {}
    rid = b.get("id")
    r = one("select * from reports where id=?", rid)
    if path in ("vote", "community"):
        check(
            role == "citizen"
            and r
            and r["city"] == city
            and (
                r["state"] == "resolved"
                or r["priority"] == "normal"
                and r["state"] in ("reviewed", "assigned", "working", "inspection")
            )
        )
        if path == "vote":
            quota("vote" + str(uid), 50, 86400)
            run("insert into votes values(?,?)", rid, uid)
        else:
            quota("community" + str(uid), 10, 86400)
            run(
                "insert into community(report,uid,photo) values(?,?,?)",
                rid,
                uid,
                pack(photo(b.get("photo"), False)["photo"]),
            )
        audit(uid, path, rid)
        return {}
    authorized(u, r)
    info = unpack(r["details"])
    if path == "detail":
        audit(uid, "view private report", rid)
        info.pop("vector", None)
        info["history"] = rows(
            "select action,t,note from events where report=? order by rowid", rid
        )
        for x in info["history"]:
            x["note"] = unpack(x["note"])
        info["proof"] = [
            unpack(x[0])
            for x in run("select media from proof where report=? order by id desc", rid)
        ]
        info["rating"] = one("select stars from feedback where report=?", rid)
        if info["rating"]:
            info["rating"] = info["rating"][0]
        if staff or admin:
            info["matches"] = rows(
                "select c.*,r.category,r.state from candidates c join reports r on r.id=c.parent where report=? and r.state not in ('resolved','linked')",
                rid,
            )
            info["community"] = [
                unpack(x[0])
                for x in run("select photo from community where report=?", rid)
            ]
        return info
    check(path == "action", "Unknown endpoint", 404)
    fields(
        b,
        "id version action category priority worker parent photo gps captured note stars",
    )
    check(r["version"] == b.get("version"), "Reload this report", 409)
    act = b.get("action")
    state = r["state"]
    note = text(b.get("note"))
    change = {}
    if staff and state == "submitted" and act == "review":
        cat = b.get("category")
        pr = b.get("priority")
        check(cat in CATEGORIES and pr in ("critical", "normal", "unknown"))
        change.update(
            state="reviewed",
            category=cat,
            department=domain.CATEGORIES[cat],
            priority=pr,
        )
        candidates({**dict(r), **change}, info)
    elif staff and state == "reviewed" and act == "link":
        parent = b.get("parent")
        check(
            one(
                "select id from reports where city=? and id=? and id<? and category=? and state in ('reviewed','assigned','working','inspection') and exists(select 1 from candidates where report=? and parent=?)",
                city,
                parent,
                rid,
                r["category"],
                rid,
                parent,
            )
        )
        check(not one("select id from reports where parent=?", rid))
        change.update(parent=parent, state="linked")
    elif staff and state in ("reviewed", "assigned", "working") and act == "assign":
        w = b.get("worker")
        check(
            one(
                "select id from users where id=? and city=? and role='worker' and blocked=0",
                w,
                city,
            )
        )
        change.update(state="assigned", worker=w, assigned=t)
        notify(w, f"Assigned #{rid}")
    elif role == "worker" and state == "assigned" and act == "start":
        change["state"] = "working"
    elif role == "worker" and state == "working" and act == "progress":
        pass
    elif role == "worker" and state == "working" and act == "evidence":
        g = geo(b.get("gps"))
        dist = distance(g, info["gps"])
        check(
            g and dist is not None and dist <= 50,
            "Verified report location and proof within 50 m required",
            422,
        )
        cap = b.get("captured")
        check(
            type(cap) == int and r["assigned"] <= cap <= t,
            "Capture after assignment required",
            422,
        )
        p = photo(b.get("photo"), False)
        check(
            not one("select hash from photos where hash=?", p["hash"]),
            "Image already used",
            409,
        )
        run("insert into photos values(?,?,?)", p["hash"], rid, "proof")
        run(
            "insert into proof(report,worker,media,t) values(?,?,?,?)",
            rid,
            uid,
            pack(dict(**p, gps=g, distance=dist, captured=cap)),
            t,
        )
        change["state"] = "inspection"
        broadcast(city, "authority", f"Review evidence #{rid}")
    elif (
        staff
        and act == "locate"
        and state in ("submitted", "reviewed", "assigned", "working")
    ):
        g = geo(b.get("gps"))
        check(g)
        info["gps"] = g
        change["details"] = pack(info)
        run("delete from candidates where report=?", rid)
        candidates(r, info)
    elif staff and state == "inspection" and act in ("approve", "reject"):
        check(
            uid != r["worker"]
            and one(
                "select id from proof where report=? and worker=?", rid, r["worker"]
            )
        )
        if act == "approve":
            if r["priority"] == "critical":
                check(
                    not one(
                        "select actor from events where report=? and actor=? and action in ('assign','review')",
                        rid,
                        uid,
                    ),
                    "A separate inspector is required",
                )
            change.update(state="resolved", resolved=t)
        else:
            change["state"] = "working"
    elif role == "citizen" and state == "resolved" and act == "rate":
        stars = b.get("stars")
        check(
            type(stars) == int and 1 <= stars <= 5 and t - r["resolved"] >= 86400,
            "Rating opens after 24 hours",
            422,
        )
        run("insert into feedback values(?,?,?)", rid, stars, pack(note))
    elif role == "citizen" and state == "resolved" and act == "dispute":
        check(t - r["resolved"] <= 14 * 86400, "Dispute window closed", 422)
        change.update(state="reviewed", resolved=None, worker=None)
        broadcast(city, "authority", f"Dispute #{rid}")
    else:
        raise Problem(403, "Action not allowed in this role or state")
    if change.get("state", state) != state:
        change["changed"] = t
    change["version"] = r["version"] + 1
    run(
        "update reports set " + ",".join(k + "=?" for k in change) + " where id=?",
        *change.values(),
        rid,
    )
    event(uid, r, act, note)
    return {"state": change.get("state", state)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, obj, status=200, mime="application/json", cookie=None):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(status)
        if cookie:
            self.send_header(
                "Set-Cookie",
                cookie + "; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400",
            )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def valid(self):
        return self.headers.get("Host") in [
            f"{s}:{self.server.server_port}" for s in ("127.0.0.1", "localhost")
        ]

    def do_GET(self):
        if not self.valid():
            return self.send({}, 403)
        if self.path in ("/health/live", "/health/ready"):
            try:
                with lock:
                    run("select count(*) from reports").fetchone()
                return self.send({"status": "ok"})
            except sqlite3.Error:
                return self.send({"status": "unavailable"}, 503)
        root = (ROOT / "client/dist").resolve()
        path = (root / (urlparse(self.path).path.lstrip("/") or "index.html")).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            return self.send({}, 404)
        cookie = None
        if path.name == "index.html" and not self.device():
            v = token()
            cookie = f"device={v}.{mac(v)}"
        self.send(
            path.read_bytes(),
            200,
            "text/javascript"
            if path.suffix == ".js"
            else mimetypes.guess_type(str(path))[0] or "application/octet-stream",
            cookie,
        )

    def device(self):
        m = re.search(
            r"(?:^|; )device=([\w-]+)\.([a-f0-9]{64})(?:;|$)",
            self.headers.get("Cookie", ""),
        )
        return m[2] if m and hmac.compare_digest(mac(m[1]), m[2]) else None

    def do_POST(self):
        try:
            check(
                self.valid()
                and self.headers.get("Origin") == "http://" + self.headers["Host"]
                and self.path.startswith("/api/")
            )
            check(
                self.headers.get_content_type() == "application/json",
                "JSON required",
                415,
            )
            n = int(self.headers.get("Content-Length", "0"))
            check(0 < n < 7100000, "Request size", 413)
            self.connection.settimeout(15)
            payload = json.loads(self.rfile.read(n))
            check(type(payload) == dict, "Object required", 422)
            action = self.path[5:]
            with lock, db:
                run("begin immediate")
                result = api(
                    action,
                    payload,
                    self.headers.get("Authorization", "").removeprefix("Bearer "),
                    self.device(),
                )
            self.send(
                result, 201 if action == "submit" and not result["replayed"] else 200
            )
        except Problem as e:
            self.send({"error": e.args[1]}, e.args[0])
        except sqlite3.IntegrityError:
            self.send({"error": "Conflict or duplicate"}, 409)
        except sqlite3.Error:
            self.send({"error": "Database unavailable. Retry safely."}, 503)
        except (KeyError, ValueError, TypeError, OverflowError, RecursionError):
            self.send({"error": "Invalid request"}, 422)
        except Exception:
            self.send({"error": "Service unavailable"}, 503)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "provision":
        with db:
            secret = create(
                input("Verified email: "),
                getpass.getpass("Password: "),
                input("Role (admin/authority/worker): "),
                input("City [Lucknow]: ") or "Lucknow",
            )
            print(
                "Enroll authenticator privately (TOTP SHA1, 6 digits, 30 seconds):",
                secret,
            )
    elif len(sys.argv) > 1 and sys.argv[1] == "backup":
        dest = home / ("snapshot-" + str(now()) + ".db")
        with sqlite3.connect(dest) as out:
            db.backup(out)
            assert out.execute("pragma integrity_check").fetchone()[0] == "ok"
        print(dest)
    else:
        port = int(os.getenv("CIVIC_PORT", "9130"))
        print(f"Open http://127.0.0.1:{port}", flush=True)
        ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
