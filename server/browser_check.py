from check import *

sys.path.append(
    str(
        l.ROOT.parent
        / "CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages"
    )
)
from playwright.sync_api import sync_playwright, expect

http = l.ThreadingHTTPServer(("127.0.0.1", 0), l.Handler)
threading.Thread(target=http.serve_forever, daemon=True).start()
url = "http://127.0.0.1:" + str(http.server_port)
seeds = {}
for role in ["authority", "worker", "admin"]:
    seeds[role] = l.create(role + "@example.test", p, role)
l.db.commit()
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    print(browser.version)

    def page(role):
        ctx = browser.new_context(
            viewport=dict(width=390 if role == "citizen" else 1260, height=870)
        )
        q = ctx.new_page()
        q.set_default_timeout(7000)
        q.on("pageerror", lambda e: errors.append(str(e)))
        q.goto(url)
        q.evaluate("()=>navigator.serviceWorker.ready.then(()=>true)")
        q.locator("[name=email]").fill(role + "@example.test")
        q.locator("[name=password]").fill(p)
        if role == "citizen":
            click(q, "Register as citizen")
            expect(q.locator("aside")).to_contain_text("Account created")
        else:
            q.locator("[name=otp]").fill(l.otp(seeds[role], l.now() // 30))
        click(q, "Sign in")
        expect(q.locator("h1")).to_have_text("Service desk")
        return q

    def click(q, label):
        q.get_by_role("button", name=label, exact=True).first.click()

    def upload(q, i):
        q.locator("[name=image]").set_input_files(
            dict(
                name="photo.png",
                mimeType="image/png",
                buffer=base64.b64decode(image(i)),
            )
        )

    def note(q):
        q.locator("[name=note]").fill("Inspected on site")

    def inspect(q):
        q.locator(".row").first.click()
        expect(q.locator("article").first).to_be_visible()
        note(q)

    def submitAction(q, label):
        click(q, label)
        expect(q.locator("h1")).to_have_text("Service desk")

    c = page("citizen")
    click(c, "New report")
    click(c, "Use GPS")
    expect(c.locator("aside")).to_contain_text("GPS unavailable")
    c.screenshot(path="qa/mobile.png", full_page=True)
    c.context.set_offline(True)
    c.reload()
    click(c, "New report")
    upload(c, 1)
    c.locator("select").select_option("pothole")
    c.locator("[name=description]").fill("Test surface")
    c.locator("[name=address]").fill("Test Street")
    c.locator('[placeholder="Latitude, longitude"]').fill("26,81")
    c.locator("#consent").check()
    click(c, "Submit report")
    expect(c.locator("aside")).to_contain_text("Queued")
    c.reload()
    expect(c.get_by_text("Retry queued reports", exact=False)).to_be_visible()
    c.context.set_offline(False)
    expect(c.locator(".row")).to_have_count(1, timeout=15000)
    assert l.one("select count(*) from reports")[0] == 1
    print("offline reload, denied GPS and sync OK", flush=True)
    m = page("admin")
    click(m, "Administration")
    m.on("dialog", lambda dialog: dialog.accept())
    for name in ["authority", "worker"]:
        click(m, "Verify " + name + "@example.test")
        expect(m.locator("h1")).to_have_text("Service desk")
        click(m, "Administration")
    a = page("authority")
    inspect(a)
    a.locator("[name=priority]").select_option("normal")
    a.screenshot(path="qa/authority.png", full_page=True)
    submitAction(a, "Confirm category and route")
    inspect(a)
    submitAction(a, "Assign worker")
    w = page("worker")
    inspect(w)
    submitAction(w, "Start work")
    inspect(w)
    w.locator('[placeholder="Latitude, longitude"]').fill("26,81")
    upload(w, 4)
    submitAction(w, "Submit evidence")
    click(a, "Refresh")
    expect(a.locator(".row")).to_contain_text("inspection")
    inspect(a)
    submitAction(a, "Approve after inspection")
    with l.lock, l.db:
        l.run("update reports set resolved=resolved-86401")
    click(c, "Refresh")
    expect(c.locator(".row")).to_contain_text("resolved")
    inspect(c)
    submitAction(c, "Rate after 24 hours")
    assert l.one("select stars from feedback")[0] == 5
    expect(m.get_by_text("Audit history")).to_be_visible()
    assert not errors, errors
    print("Four portals including delayed feedback (fixture clock) OK")
    browser.close()
http.shutdown()
http.server_close()
tearDownModule()
