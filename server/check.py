import tempfile, os, sys, unittest, threading, concurrent.futures, io, base64, shutil, time
from pathlib import Path
from PIL import Image, ImageDraw

tmp = tempfile.TemporaryDirectory()
os.environ["CIVIC_DATA"] = tmp.name
import local as l


def image(i):
    im = Image.new("RGB", (256, 192), (100 + i, 90, 75))
    ImageDraw.Draw(im).ellipse((30 + i, 30, 140, 130), fill="navy")
    f = io.BytesIO()
    im.save(f, "PNG")
    return base64.b64encode(f.getvalue()).decode()


p = "test-only-" + l.token()


def api(a, path, **b):
    with l.lock, l.db:
        return l.api(path, b, a, "a" * 64)


def new(i, role="citizen", city="Lucknow"):
    email = f"fixture{i}@example.test"
    secret = l.create(email, p, role, city)
    if role in ("authority", "worker"):
        l.run(
            "insert into approvals(uid,t) values(?,?)",
            l.one("select id from users where login=?", l.mac(email))[0],
            l.now(),
        )
    if secret:
        try:
            api("", "login", email=email, password=p)
        except l.Problem:
            pass
        else:
            raise AssertionError()
    return api(
        "",
        "login",
        email=email,
        password=p,
        otp=l.otp(secret, l.now() // 30) if secret else "",
    )


def submit(**kw):
    return dict(
        dict(
            key=l.token(),
            category="pothole",
            address="Road A",
            description="road surface",
            photo=image(1),
            gps=[26, 81],
        ),
        **kw,
    )


def setUpModule():
    global citizen, other, authority, worker, alien, wrong, admins
    citizen, other, authority, worker, alien, wrong, *admins = [
        new(i, r, c)["access"]
        for i, (r, c) in enumerate(
            [
                ("citizen", "Lucknow"),
                ("citizen", "Lucknow"),
                ("authority", "Lucknow"),
                ("worker", "Lucknow"),
                ("authority", "Delhi"),
                ("worker", "Lucknow"),
            ]
            + [("admin", "Lucknow")] * 3
        )
    ]


def tearDownModule():
    l.db.close()
    tmp.cleanup()


class Tests(unittest.TestCase):
    def test_approval(self):
        email = "new@example.test"
        secret = l.create(email, p, "worker")
        target = l.one("select id from users where login=?", l.mac(email))[0]
        l.db.commit()
        self.assertRaises(
            l.Problem,
            api,
            "",
            "login",
            email=email,
            password=p,
            otp=l.otp(secret, l.now() // 30),
        )
        self.assertRaises(
            l.Problem, api, authority, "verifyStaff", uid=target, verified=True
        )
        api(admins[0], "verifyStaff", uid=target, verified=True)
        self.assertIn(
            "access",
            api("", "login", email=email, password=p, otp=l.otp(secret, l.now() // 30)),
        )

    def test_chain(self):
        prev = "-"
        for x in l.run("select * from audit order by id"):
            self.assertEqual(
                x["digest"],
                l.mac(f"{prev}|{x['actor']}|{x['action']}|{x['report']}|{x['t']}"),
            )
            prev = x["digest"]

    def test_dto(self):
        self.assertRaises(l.Problem, api, alien, "submit", **submit())
        self.assertRaises(
            l.Problem, l.api, "sos", dict(description="test", nonce="x"), "", None
        )
        self.assertRaises(l.Problem, api, "wrong", "dashboard")
        with l.db:
            for _ in range(10):
                l.quota("batch-test", 10, 86400)
            self.assertRaises(l.Problem, l.quota, "batch-test", 10, 86400)

    def test_lifecycle(self):
        rid = api(citizen, "submit", **submit())["id"]

        def act(u, a, **kw):
            return api(
                u,
                "action",
                id=rid,
                version=l.one("select version from reports where id=?", rid)[0],
                action=a,
                note="inspected",
                **kw,
            )

        for u in other, alien, worker:
            self.assertRaises(l.Problem, api, u, "detail", id=rid)
        self.assertRaises(l.Problem, act, citizen, "approve")
        act(authority, "review", category="pothole", priority="normal")
        api(other, "vote", id=rid)
        self.assertRaises(l.sqlite3.IntegrityError, api, other, "vote", id=rid)
        api(other, "community", id=rid, photo=image(5))
        act(authority, "assign", worker=4)
        self.assertRaises(l.Problem, act, wrong, "start")
        act(worker, "start")
        act(worker, "progress")
        for gps, im, cap in [
            ([27, 81], 2, l.now()),
            ([26, 81], 1, l.now()),
            ([26, 81], 2, 1),
        ]:
            self.assertRaises(
                l.Problem,
                act,
                worker,
                "evidence",
                gps=gps,
                photo=image(im),
                captured=cap,
            )
        act(worker, "evidence", photo=image(2), gps=[26, 81], captured=l.now())
        self.assertRaises(l.Problem, act, worker, "approve")
        act(authority, "reject")
        act(worker, "evidence", photo=image(3), gps=[26, 81], captured=l.now())
        self.assertEqual(act(authority, "approve")["state"], "resolved")
        self.assertRaises(l.Problem, act, citizen, "rate", stars=4)
        with l.db:
            l.run("update reports set resolved=resolved-86401 where id=?", rid)
        act(citizen, "rate", stars=4)
        self.assertEqual(api(citizen, "detail", id=rid)["rating"], 4)
        nxt = api(citizen, "submit", **submit())["id"]
        self.assertFalse(
            l.one("select * from candidates where report=? and parent=?", nxt, rid)
        )
        act(citizen, "dispute")

    def test_concurrent(self):
        data = submit()
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            xs = list(pool.map(lambda _: api(other, "submit", **data), range(4)))
        self.assertEqual(sum(not x["replayed"] for x in xs), 1)
        self.assertRaises(l.Problem, api, other, "submit", **dict(data, address="B"))

    def test_inputs(self):
        for args in [
            dict(photo="broken"),
            dict(gps=[500, 2]),
            dict(severity="critical"),
            dict(assigned_to=1),
            dict(category="fake"),
        ]:
            self.assertRaises(l.Problem, api, citizen, "submit", **submit(**args))
        self.assertRaises(
            l.Problem,
            api,
            "",
            "register",
            role="admin",
            email="test@example.com",
            password=p,
        )

    def test_missing(self):
        l.vision = l.VisionAdapter("absent.npz")
        try:
            rid = api(other, "submit", **submit(gps=None))["id"]
            self.assertIsNone(api(other, "detail", id=rid)["ai"]["raw_score"])
        finally:
            l.vision = None

    def test_categories(self):
        for c in l.CATEGORIES:
            rid = api(citizen, "submit", **submit(category=c))["id"]
            self.assertEqual(
                l.one("select category from reports where id=?", rid)[0], c
            )
        self.assertEqual(l.ieee(1, 20), 0.8)
        self.assertIsNone(l.ieee(1, 90))
        self.assertIsNone(l.cosine([0], [0]))
        self.assertTrue(l.one("select count(*) from candidates where ieee>.8")[0])
        self.assertFalse(l.one("select id from reports where state='linked'"))

    def test_refresh(self):
        x = new(50)
        y = api("", "refresh", refresh=x["refresh"])
        self.assertRaises(l.Problem, api, "", "refresh", refresh=x["refresh"])
        self.assertRaises(l.Problem, api, y["access"], "me")

    def test_sandbox(self):
        for _ in range(2):
            api("", "sos", description="simulation", nonce=l.token())
        self.assertRaises(
            l.Problem, api, "", "sos", description="simulation", nonce=l.token()
        )
        api(authority, "ack", id=1)

    def test_sla(self):
        rid = api(other, "submit", **submit())["id"]
        with l.db:
            l.run("update reports set created=created-180000 where id=?", rid)
        for _ in range(2):
            api(authority, "dashboard")
        self.assertEqual(
            l.one(
                "select count(*) from events where action='escalated' and report=?", rid
            )[0],
            1,
        )

    def test_storage(self):
        self.assertRaises(l.sqlite3.IntegrityError, l.run, "delete from audit")
        l.db.rollback()
        l.run("pragma query_only=1")
        try:
            self.assertRaises(l.sqlite3.Error, api, other, "submit", **submit())
        finally:
            l.run("pragma query_only=0")
        with l.sqlite3.connect(":memory:") as dest:
            l.db.backup(dest)
            self.assertEqual(dest.execute("pragma integrity_check").fetchone()[0], "ok")
            self.assertEqual(
                dest.execute("select count(*) from reports").fetchone()[0],
                l.one("select count(*) from reports")[0],
            )

    def test_duplicate_review(self):
        a = api(other, "submit", **submit())["id"]
        b = api(other, "submit", **submit())["id"]
        for rid in (a, b):
            api(
                authority,
                "action",
                id=rid,
                version=1,
                action="review",
                category="pothole",
                priority="normal",
                note="Confirmed location",
            )
        data = dict(
            id=b, version=2, action="link", parent=a, note="Human verified episode"
        )
        self.assertRaises(l.Problem, api, other, "action", **data)
        self.assertEqual(api(authority, "action", **data)["state"], "linked")
        self.assertRaises(l.Problem, api, authority, "action", **data)
        self.assertNotIn("gps", str(api(other, "dashboard")["feed"]))
        self.assertRaises(l.Problem, api, alien, "detail", id=a)

    def test_critical(self):
        rid = api(other, "submit", **submit())["id"]

        def step(actor, v, action, **payload):
            return api(
                actor,
                "action",
                id=rid,
                version=v,
                action=action,
                note="Reviewed",
                **payload,
            )

        step(authority, 1, "review", category="open_manhole", priority="critical")
        self.assertFalse(any(x["id"] == rid for x in api(citizen, "dashboard")["feed"]))
        step(authority, 2, "assign", worker=4)
        step(worker, 3, "start")
        step(worker, 4, "evidence", gps=[26, 81], photo=image(8), captured=l.now())
        self.assertRaises(l.Problem, step, authority, 5, "approve")
        self.assertEqual(
            step(new(88, "authority")["access"], 5, "approve")["state"], "resolved"
        )
        with l.db:
            l.run("update reports set resolved=resolved-1296000 where id=?", rid)
        self.assertRaises(l.Problem, step, other, 6, "dispute")

    def test_zmoderation(self):
        api(admins[0], "ban", uid=2, note="fixture")
        self.assertRaises(l.Problem, api, admins[0], "approveBan", uid=2, id=1)
        api(admins[1], "approveBan", uid=2, id=1)
        self.assertRaises(l.Problem, api, other, "dashboard")
        api(other, "appeal", note="review")
        self.assertRaises(l.Problem, api, admins[1], "restore", uid=2, id=1)
        api(admins[2], "restore", uid=2, id=1)
        api(other, "dashboard")


if __name__ == "__main__":
    unittest.main(verbosity=2)
