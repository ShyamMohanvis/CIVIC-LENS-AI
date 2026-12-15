"""Loopback-only disposable restart and SQLite restore exercise."""

import os, sys, time, subprocess, tempfile, shutil, socket, urllib.request, json, statistics, sqlite3
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env = dict(os.environ, CIVIC_DATA=tmp, CIVIC_PORT=str(port))

    def request(path, args=None):
        req = urllib.request.Request(
            base + path,
            data=json.dumps(args).encode() if args is not None else None,
            headers={"Content-Type": "application/json", "Origin": base},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.load(r)

    creds = dict(email="restore@example.test", password=os.urandom(20).hex())
    for i in range(2):
        boot = """import sys,os,threading
sys.path.insert(0,'server')
import local as l
http=l.ThreadingHTTPServer(('127.0.0.1',int(os.environ['CIVIC_PORT'])),l.Handler)
th=threading.Thread(target=http.serve_forever)
th.start()
print('Open',os.getpid(),flush=True)
sys.stdin.readline()
http.shutdown()
th.join()
http.server_close()
l.db.close()
"""
        proc = subprocess.Popen(
            [sys.executable, "-c", boot],
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stdin=subprocess.PIPE,
        )
        try:
            pid = int(proc.stdout.readline().split()[1])
            if i == 0:
                assert request("/api/register", creds)["registered"]
            assert "access" in request("/api/login", creds)
            samples = []
            for _ in range(100):
                start = time.perf_counter()
                assert request("/health/ready")["status"] == "ok"
                samples.append((time.perf_counter() - start) * 1000)
            print(
                "loopback readiness 100 serial ms p50/p95/p99",
                *[round(sorted(samples)[x], 2) for x in (49, 94, 98)],
            )
            mem = subprocess.check_output(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"(Get-Process -Id {pid}).WorkingSet64",
                ]
            )
            print("Working set bytes without optional model", int(mem))
        finally:
            proc.communicate(input=b"stop", timeout=12)
            assert proc.returncode == 0
        if i == 0:
            with sqlite3.connect(d / "city.db") as db:
                assert db.execute("pragma integrity_check").fetchone()[0] == "ok"
                assert db.execute("pragma foreign_key_check").fetchall() == []
                db.execute("pragma wal_checkpoint(truncate)")
            db.close()
            subprocess.run(
                [sys.executable, "server/local.py", "backup"],
                cwd=root,
                env=env,
                check=True,
                stdout=subprocess.PIPE,
            )
            snap = next(d.glob("snapshot-*.db"))
            start = time.perf_counter()
            (d / "city.db").rename(d / "before.db")
            shutil.copyfile(snap, d / "city.db")
            print(
                "Single user fixture restore copy ms",
                round((time.perf_counter() - start) * 1000, 3),
            )
    print("Restart and login against restored snapshot OK")
