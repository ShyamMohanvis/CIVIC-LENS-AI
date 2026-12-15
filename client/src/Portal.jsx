import React, { useState as state, useEffect as effect } from "react";
import { createRoot } from "react-dom/client";
import "./portal.css";
const auth = sessionStorage;
const names = (s) => String(s).replaceAll("_", " ");
let refresh;
async function api(path, data = {}, retry = true) {
  const res = await fetch("/api/" + path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + (auth.access || ""),
    },
    body: JSON.stringify(data),
  });
  if (
    res.status === 401 &&
    retry &&
    auth.refresh &&
    !["login", "refresh"].includes(path)
  ) {
    refresh ??= api("refresh", { refresh: auth.refresh }, false)
      .then((r) => Object.assign(auth, r))
      .finally(() => (refresh = null));
    await refresh;
    return api(path, data, false);
  }
  const x = await res.json();
  if (!res.ok) throw Object.assign(new Error(x.error), { status: res.status });
  return x;
}
const db = new Promise((resolve, reject) => {
  const q = indexedDB.open("CivicOutbox", 1);
  q.onupgradeneeded = () =>
    q.result.createObjectStore("jobs", { keyPath: "key" });
  q.onsuccess = () => resolve(q.result);
  q.onerror = () => reject(q.error);
});
async function queue(op, p) {
  const t = (await db).transaction("jobs", "readwrite"),
    s = t.objectStore("jobs");
  const req = op === "getAll" ? s.getAll() : s[op](p);
  return new Promise((yes, no) => {
    t.oncomplete = () => yes(req.result);
    t.onabort = () => no(t.error);
  });
}
function photo(f) {
  return new Promise((yes, no) => {
    if (!f?.size || f.size > 5242880)
      return no(Error("Select a photo up to 5 MB"));
    const r = new FileReader();
    r.onload = () => yes(r.result);
    r.onerror = () => no(Error("File unavailable"));
    r.readAsDataURL(f);
  });
}
const gps = () =>
  new Promise((yes, no) =>
    navigator.geolocation.getCurrentPosition(
      (p) => yes([p.coords.latitude, p.coords.longitude]),
      () => no(Error("GPS unavailable. Enter an address or coordinates.")),
      { enableHighAccuracy: true, timeout: 9000 },
    ),
  );
function App() {
  const [me, user] = state(auth.profile ? JSON.parse(auth.profile) : null),
    [d, dash] = state({}),
    [r, select] = state(),
    [info, detail] = state(),
    [msg, say] = state(""),
    [busy, wait] = state(false),
    [mode, show] = state("Home"),
    [hi, hindi] = state(localStorage.lang === "hi"),
    [filter, search] = state(""),
    [pending, count] = state(0),
    [pos, pin] = state(""),
    [preview, view] = state(),
    [ai, advise] = state(),
    [online, net] = state(navigator.onLine);
  const tr = (a, b) => (hi ? b : a),
    role = me?.role,
    C = role === "citizen",
    A = role === "authority",
    W = role === "worker",
    M = role === "admin";
  async function job(fn) {
    wait(true);
    say("");
    try {
      await fn();
    } catch (e) {
      say(e.message);
    } finally {
      wait(false);
    }
  }
  async function load() {
    const m = await api("me");
    auth.profile = JSON.stringify(m);
    user(m);
    if (!m.blocked) dash(await api("dashboard"));
  }
  function go(x) {
    show(x);
    say("");
    view(null);
    advise(null);
    pin("");
    detail(null);
    select(null);
    search("");
  }
  async function sync() {
    for (const q of await queue("getAll"))
      if (q.uid === me.id) {
        try {
          const x = await api("submit", q.data);
          await queue("delete", q.key);
          say("Synced #" + x.id);
        } catch (e) {
          say("Pending sync · " + e.message);
          if (!e.status || e.status === 429) break;
        }
      }
    await load();
  }
  effect(() => {
    if (!me) return;
    const update = async () =>
      count((await queue("getAll")).filter((x) => x.uid === me.id).length);
    update();
    const on = () => {
        net(true);
        job(sync).finally(update);
      },
      off = () => net(false);
    if (navigator.onLine) on();
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, [me?.id]);
  async function open(x) {
    const data = await api("detail", { id: x.id });
    go("Report #" + x.id);
    select(x);
    detail(data);
  }
  const form = (fn) => (e) => {
    e.preventDefault();
    const f = e.currentTarget;
    job(() =>
      fn(
        Object.fromEntries(new FormData(f)),
        f,
        e.nativeEvent.submitter?.value,
      ),
    );
  };
  const location = () => {
    if (!pos.trim()) return null;
    const v = pos.split(",");
    if (
      v.length !== 2 ||
      v.some((x) => !x.trim() || !Number.isFinite(Number(x)))
    )
      throw Error("Enter latitude, longitude");
    return v.map(Number);
  };
  const position = (
    <>
      <label>
        {tr("Coordinates · optional", "निर्देशांक · वैकल्पिक")}
        <input
          placeholder="Latitude, longitude"
          value={pos}
          onChange={(e) => pin(e.target.value)}
        />
      </label>
      <button
        type="button"
        className="light"
        onClick={() => job(async () => pin((await gps()).join(", ")))}
      >
        {tr("Use GPS", "GPS लें")}
      </button>
      {pos.split(",").length === 2 && (
        <a
          href={
            "https://www.openstreetmap.org/?mlat=" +
            encodeURIComponent(pos.split(",")[0]) +
            "&mlon=" +
            encodeURIComponent(pos.split(",")[1])
          }
          target="_blank"
          rel="noreferrer"
        >
          Open map ↗
        </a>
      )}
    </>
  );
  const cats = (v = "") => (
    <select name="category" aria-label="Category" defaultValue={v} required>
      <option disabled value="">
        {tr("Choose category", "श्रेणी चुनें")}
      </option>
      {Object.keys(me?.categories || {}).map((k, i) => (
        <option key={k} value={k}>
          {hi
            ? [
                "गड्ढा",
                "कचरा",
                "खराब स्ट्रीट लाइट",
                "पानी का रिसाव",
                "खुला मैनहोल",
                "क्षतिग्रस्त ढांचा",
              ][i]
            : names(k)}
        </option>
      ))}
    </select>
  );
  const file = (
    <input
      aria-label="Photo"
      type="file"
      name="image"
      accept="image/jpeg,image/png,image/webp"
      required
      onChange={(e) => {
        const f = e.target.files[0];
        job(async () => {
          advise(null);
          const p = await photo(f);
          view(p);
          if (mode === "New report" && online)
            advise(await api("preview", { photo: p }));
        });
      }}
    />
  );
  const note = (
    <textarea
      placeholder={tr("Reason or update", "कारण या विवरण")}
      name="note"
      required
    />
  );
  const btn = (value, label = value) => (
    <button key={value} value={value}>
      {names(label)}
    </button>
  );
  const speech = () =>
    job(async () => {
      const R = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!R || !("processLocally" in R.prototype))
        throw Error("Local speech unavailable. Type your description.");
      const s = new R();
      s.lang = hi ? "hi-IN" : "en-IN";
      s.processLocally = true;
      s.onerror = () => say("Speech unavailable. Type instead.");
      s.onresult = (e) =>
        (document.querySelector("[name=description]").value =
          e.results[0][0].transcript);
      s.start();
    });
  const nav =
    me && !me.blocked
      ? [
          "Home",
          ...(C ? ["New report", "Community"] : []),
          ...(A || M ? ["Analytics"] : []),
          ...(M ? ["Administration"] : []),
          "Inbox",
          "SOS",
        ]
      : ["Home", "SOS"];
  const labels = [
    "होम",
    "नई शिकायत",
    "समुदाय",
    "आँकड़े",
    "प्रशासन",
    "सूचनाएं",
    "आपातकाल",
  ];
  const title = (x) =>
    hi
      ? labels[
          [
            "Home",
            "New report",
            "Community",
            "Analytics",
            "Administration",
            "Inbox",
            "SOS",
          ].indexOf(x)
        ] || x
      : x;
  const st = r?.state,
    items = d.items || [];
  async function finish(path, data) {
    await api(path, data);
    await load();
    go("Home");
    say("Saved");
  }
  return (
    <>
      <header>
        <strong>
          ◉ Civic Lens <small>AI</small>
        </strong>
        <span>
          {online ? "Local" : "Offline"} · {me ? role + " #" + me.id : "Guest"}
        </span>
        <button
          onClick={() => {
            localStorage.lang = hi ? "en" : "hi";
            hindi(!hi);
            document.documentElement.lang = !hi ? "hi" : "en";
          }}
        >
          {hi ? "English" : "हिन्दी"}
        </button>
        {me && (
          <button
            onClick={() =>
              job(async () => {
                if (online) await api("logout").catch(() => {});
                auth.clear();
                user(null);
                dash({});
                go("Home");
              })
            }
          >
            Sign out
          </button>
        )}
      </header>
      <nav>
        {nav.map((x) => (
          <button
            key={x}
            className={mode === x ? "active" : ""}
            onClick={() => go(x)}
          >
            {title(x)}
          </button>
        ))}
      </nav>
      <main>
        <p className="eyebrow">
          {me?.city || "Lucknow"} / {tr("Municipal services", "नगर सेवाएं")}
        </p>
        <h1>
          {mode === "Home"
            ? me
              ? tr("Service desk", "सेवा केंद्र")
              : tr("Report a civic issue", "नागरिक समस्या दर्ज करें")
            : title(mode)}
        </h1>
        {msg && <aside role="status">{msg}</aside>}
        {busy && <p>Working…</p>}
        {me && pending > 0 && (
          <button
            onClick={() =>
              job(async () => {
                await sync();
                count(
                  (await queue("getAll")).filter((x) => x.uid === me.id).length,
                );
              })
            }
          >
            Retry queued reports ({pending})
          </button>
        )}
        <fieldset disabled={busy}>
          {mode === "SOS" ? (
            <form
              onSubmit={form(async (b) => {
                const x = await api("sos", {
                  ...b,
                  gps: location(),
                  nonce: crypto.randomUUID(),
                });
                say(
                  "Sandbox receipt #" +
                    x.receipt +
                    ". No emergency service contacted.",
                );
              })}
            >
              <aside>
                Simulation only. For emergencies call local emergency services
                directly.
              </aside>
              <textarea
                name="description"
                required
                placeholder="What happened?"
              />
              {position}
              <button>Record sandbox SOS</button>
            </form>
          ) : !me ? (
            <form
              onSubmit={form(async (b, f, v) => {
                if (v === "register") {
                  await api("register", {
                    email: b.email,
                    password: b.password,
                  });
                  say("Account created. Sign in.");
                  return;
                }
                Object.assign(auth, await api("login", b));
                await load();
              })}
            >
              <h2>{tr("Account access", "खाता प्रवेश")}</h2>
              <label>
                {tr("Email", "ईमेल")}
                <input
                  type="email"
                  required
                  name="email"
                  autoComplete="username"
                />
              </label>
              <label>
                {tr("Password · 12+ characters", "पासवर्ड · 12+ अक्षर")}
                <input
                  type="password"
                  required
                  name="password"
                  autoComplete="current-password"
                />
              </label>
              <label>
                Authenticator · staff only
                <input
                  name="otp"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                />
              </label>
              <div>
                {btn("login", tr("Sign in", "लॉग इन"))}
                {btn("register", tr("Register as citizen", "नागरिक पंजीकरण"))}
              </div>
            </form>
          ) : me.blocked ? (
            <form
              onSubmit={form(async (b) => {
                await api("appeal", b);
                say("Appeal recorded");
              })}
            >
              <h2>Suspended · independent review</h2>
              {note}
              <button>Appeal</button>
            </form>
          ) : mode === "New report" ? (
            <form
              onSubmit={form(async (b, f) => {
                const consent = f.querySelector("#consent").checked;
                const p = {
                  key: f.dataset.key || crypto.randomUUID(),
                  address: b.address,
                  description: b.description,
                  category: b.category,
                  gps: location(),
                  photo: await photo(b.image),
                };
                f.dataset.key = p.key;
                if (consent)
                  await queue("put", { key: p.key, uid: me.id, data: p });
                let x;
                try {
                  x = await api("submit", p);
                } catch (e) {
                  if (!consent) throw e;
                  if (e.status && e.status !== 429 && e.status < 500) {
                    await queue("delete", p.key);
                    throw e;
                  }
                  count(pending + 1);
                  go("Home");
                  say("Queued on this device. No receipt until synced.");
                  return;
                }
                if (consent) await queue("delete", p.key);
                go("Home");
                say("Receipt #" + x.id);
                await load();
              })}
            >
              <label>
                {tr("Photo · up to 5 MB", "फ़ोटो · 5 MB तक")}
                {file}
              </label>
              {preview && <img src={preview} />}
              <p>
                {ai?.suggested_category
                  ? "Possible pothole · " + ai.raw_score
                  : "Choose manually. Human review required."}
              </p>
              {cats()}
              <input
                required
                name="address"
                placeholder={tr("Street or landmark", "पता या स्थान")}
              />
              {position}
              <textarea
                required
                name="description"
                placeholder={tr("Describe the issue", "समस्या का विवरण")}
              />
              <button type="button" onClick={speech} className="light">
                Dictate locally
              </button>
              <label>
                <input id="consent" type="checkbox" /> Allow offline storage
                including photo and location on this device until sync
              </label>
              <button>{tr("Submit report", "शिकायत दर्ज करें")}</button>
            </form>
          ) : mode === "Home" ? (
            <>
              <div className="stats">
                {[
                  ["Total", items.length],
                  [
                    "Active",
                    items.filter(
                      (x) => !["resolved", "linked"].includes(x.state),
                    ).length,
                  ],
                  [
                    "Resolved",
                    items.filter((x) => x.state === "resolved").length,
                  ],
                ].map(([k, v]) => (
                  <article key={k}>
                    {k}
                    <b>{v}</b>
                  </article>
                ))}
              </div>
              <div>
                {C && (
                  <button onClick={() => go("New report")}>
                    {title("New report")} +
                  </button>
                )}
                <button className="light" onClick={() => job(load)}>
                  Refresh
                </button>
              </div>
              <input
                placeholder="Filter by ID, category, status or priority"
                value={filter}
                onChange={(e) => search(e.target.value)}
              />
              {!items.length && <p>No reports in your queue.</p>}
              {items
                .filter((x) =>
                  names([x.id, x.category, x.state, x.priority, x.department])
                    .toLowerCase()
                    .includes(filter.toLowerCase()),
                )
                .map((x) => (
                  <button
                    className="row"
                    key={x.id}
                    onClick={() => job(() => open(x))}
                  >
                    <span>
                      #{x.id} · {names(x.category)}
                      <small>
                        {x.department || "Awaiting review"}{" "}
                        {x.escalated ? " • Escalated" : ""}
                      </small>
                    </span>
                    <strong>{x.state} →</strong>
                  </button>
                ))}
              {d.alerts?.map((x) => (
                <article key={x.id}>
                  Sandbox SOS #{x.id} · {x.uid ? "Account" : "Unverified"} ·{" "}
                  {x.payload[0]} {x.payload[1]?.join(", ")}{" "}
                  {x.ack ? (
                    "Acknowledged"
                  ) : (
                    <button
                      onClick={() => job(() => finish("ack", { id: x.id }))}
                    >
                      Acknowledge
                    </button>
                  )}
                </article>
              ))}
            </>
          ) : mode === "Inbox" ? (
            d.notifications?.map((x, i) => (
              <article key={i}>
                {new Date(x.t * 1000).toLocaleString()} · {x.msg}
              </article>
            ))
          ) : mode === "Community" ? (
            d.feed?.map((x) => (
              <form
                key={x.id}
                onSubmit={form(async (b) =>
                  finish("community", {
                    id: x.id,
                    photo: await photo(b.image),
                  }),
                )}
              >
                #{x.id} · {names(x.category)} · {x.state}
                <button
                  type="button"
                  onClick={() => job(() => finish("vote", { id: x.id }))}
                >
                  Upvote ({x.votes})
                </button>
                {file}
                <button>Send unverified contribution</button>
              </form>
            ))
          ) : mode === "Analytics" ? (
            <article>
              <h2>Reports by category</h2>
              {Object.keys(me.categories).map((k) => {
                const n = items.filter((x) => x.category === k).length;
                return (
                  <p key={k}>
                    {names(k)} · {n} <meter max={items.length || 1} value={n} />
                  </p>
                );
              })}
              <a
                download="counts.csv"
                href={URL.createObjectURL(
                  new Blob([
                    "category,count\n" +
                      Object.keys(me.categories)
                        .map(
                          (k) =>
                            k +
                            "," +
                            items.filter((x) => x.category === k).length,
                        )
                        .join("\n"),
                  ]),
                )}
              >
                Export aggregate CSV
              </a>
              <h2>Predictive maintenance</h2>Insufficient validated history for
              forecasting. No forecast issued.
            </article>
          ) : mode === "Administration" ? (
            <>
              <form
                onSubmit={form((b) =>
                  finish("ban", { uid: +b.uid, note: b.note }),
                )}
              >
                <h2>Moderation</h2>
                <select name="uid">
                  {d.users
                    ?.filter((x) => x.role === "citizen")
                    .map((x) => (
                      <option key={x.id} value={x.id}>
                        Citizen #{x.id}
                      </option>
                    ))}
                </select>
                {note}
                <button>Propose suspension</button>
              </form>
              {["bans", "appeals"].map((k) =>
                d[k]
                  ?.filter((x) => !(x.approver || x.reviewer))
                  .map((x) => (
                    <article key={k + x.id}>
                      {k} · #{x.uid} · {x.note}
                      <button
                        onClick={() =>
                          job(() =>
                            finish(k === "bans" ? "approveBan" : "restore", {
                              uid: x.uid,
                              id: x.id,
                            }),
                          )
                        }
                      >
                        {k === "bans"
                          ? "Approve suspension"
                          : "Restore on appeal"}
                      </button>
                    </article>
                  )),
              )}
              <h2>Staff approvals</h2>
              {d.pending?.map((x) => (
                <article key={x.id}>
                  {x.role} #{x.id}{" "}
                  <button
                    onClick={() => {
                      if (
                        confirm(
                          "Have you independently verified the official domain, staff identity and city?",
                        )
                      )
                        job(() =>
                          finish("verifyStaff", { uid: x.id, verified: true }),
                        );
                    }}
                  >
                    Verify {x.email}
                  </button>
                </article>
              ))}
              <h2>Audit history</h2>
              {d.audit?.map((x) => (
                <p key={x.id}>
                  {new Date(x.t * 1000).toLocaleString()} · #{x.actor}{" "}
                  {x.action} {x.report || ""}
                </p>
              ))}
            </>
          ) : (
            info && (
              <>
                <article>
                  <h2>
                    {names(r.category)} · {st}
                  </h2>
                  {r.department} {r.parent && "Linked to #" + r.parent}
                  <p>{info.description}</p>
                  <p>
                    {info.address} · {info.gps?.join(", ") || "No GPS"}
                  </p>
                  {info.gps && (
                    <a
                      target="_blank"
                      rel="noreferrer"
                      href={
                        "https://www.openstreetmap.org/?mlat=" +
                        info.gps[0] +
                        "&mlon=" +
                        info.gps[1]
                      }
                    >
                      View position ↗
                    </a>
                  )}{" "}
                  {W && info.gps && (
                    <a
                      target="_blank"
                      rel="noreferrer"
                      href={
                        "https://www.google.com/maps/dir/?api=1&destination=" +
                        info.gps.join(",")
                      }
                    >
                      Directions ↗
                    </a>
                  )}
                  <p>
                    Elapsed / in state ·{" "}
                    {[r.created, r.changed]
                      .map(
                        (x) =>
                          Math.floor((Date.now() / 1000 - x) / 60) + " min",
                      )
                      .join(" / ")}{" "}
                    · {r.priority}
                  </p>
                  <img src={info.photo} />
                  <p>
                    HOG64 · binary pothole advisory ·{" "}
                    {info.ai.raw_score ?? "unavailable"} · manual review
                  </p>
                  {info.matches?.map((x) => (
                    <p key={x.parent}>
                      Candidate #{x.parent} · {names(x.category)} ·{" "}
                      {x.distance?.toFixed(1) ?? "—"} m · Original{" "}
                      {x.original?.toFixed(3) ?? "—"}{" "}
                      {x.original >= 0.8 ? "✓" : ""} · IEEE{" "}
                      {x.ieee?.toFixed(3) ?? "—"} {x.ieee > 0.8 ? "✓" : ""} ·{" "}
                      {info.descriptor}
                    </p>
                  ))}
                  {info.proof.map((x, i) => (
                    <div key={i}>
                      <p>
                        Evidence · {x.distance.toFixed(1)} m ·{" "}
                        {new Date(x.captured * 1000).toLocaleString()}
                      </p>
                      <img src={x.photo} />
                    </div>
                  ))}
                  {info.community?.map((x, i) => (
                    <div key={i}>
                      Unverified contribution
                      <img src={x} />
                    </div>
                  ))}
                  {info.history.map((x, i) => (
                    <p key={i}>
                      {x.action} · {x.note}
                    </p>
                  ))}
                </article>
                {((A &&
                  [
                    "submitted",
                    "reviewed",
                    "assigned",
                    "working",
                    "inspection",
                  ].includes(st)) ||
                  (W && ["assigned", "working"].includes(st)) ||
                  (C && st === "resolved")) && (
                  <form
                    onSubmit={form(async (b, f, action) => {
                      const data = {
                        action,
                        id: r.id,
                        version: r.version,
                        note: b.note,
                      };
                      if (action === "review")
                        Object.assign(data, {
                          category: b.category,
                          priority: b.priority,
                        });
                      if (action === "link") {
                        if (!confirm("Confirm same unresolved incident?"))
                          return;
                        data.parent = +b.parent;
                      }
                      if (action === "assign") data.worker = +b.worker;
                      if (action === "rate") data.stars = +b.stars;
                      if (action === "locate") data.gps = location();
                      if (action === "evidence")
                        Object.assign(data, {
                          photo: await photo(b.image),
                          gps: location(),
                          captured: Math.floor(b.image.lastModified / 1000),
                        });
                      await finish("action", data);
                    })}
                  >
                    {note}
                    {A && st === "submitted" && (
                      <>
                        {cats(r.category)}
                        <select name="priority">
                          <option>unknown</option>
                          <option>normal</option>
                          <option>critical</option>
                        </select>
                        {btn("review", "Confirm category and route")}
                      </>
                    )}
                    {A && st !== "inspection" && (
                      <>
                        {position}
                        {btn("locate", "Verify position")}
                      </>
                    )}
                    {A && ["reviewed", "assigned", "working"].includes(st) && (
                      <>
                        <select name="worker">
                          {d.workers?.map((x) => (
                            <option key={x.id} value={x.id}>
                              Worker #{x.id}
                            </option>
                          ))}
                        </select>
                        {btn("assign", "Assign worker")}
                      </>
                    )}
                    {A && st === "reviewed" && info.matches?.length > 0 && (
                      <>
                        <select name="parent">
                          {info.matches.map((x) => (
                            <option key={x.parent}>{x.parent}</option>
                          ))}
                        </select>
                        {btn("link", "Confirm duplicate")}
                      </>
                    )}
                    {W && st === "assigned" && btn("start", "Start work")}
                    {W && st === "working" && (
                      <>
                        {position}
                        <input type="file" name="image" accept="image/*" />
                        {btn("progress", "Save progress")}
                        {btn("evidence", "Submit evidence")}
                      </>
                    )}
                    {A && st === "inspection" && (
                      <>
                        {btn("reject", "Return for correction")}
                        {btn("approve", "Approve after inspection")}
                      </>
                    )}
                    {C && st === "resolved" && (
                      <>
                        <select name="stars">
                          {[5, 4, 3, 2, 1].map((x) => (
                            <option key={x}>{x}</option>
                          ))}
                        </select>
                        {btn("rate", "Rate after 24 hours")}
                        {btn("dispute", "Dispute within 14 days")}
                      </>
                    )}
                  </form>
                )}
              </>
            )
          )}
        </fieldset>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
if ("serviceWorker" in navigator)
  navigator.serviceWorker.register("/local-sw.js");
