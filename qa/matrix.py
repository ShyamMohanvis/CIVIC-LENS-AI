from pathlib import Path
import csv, json, sys, hashlib, importlib.metadata as md

here = Path(__file__).resolve().parent
root = here.parents[1]
kit = root / "LeanKit913"
sys.path.insert(0, str(root / "civic-runtime"))


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p, x):
    with p.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, x[0].keys())
        w.writeheader()
        w.writerows(x)


def matrix(src, dest, states):
    xs = read(kit / "06_ACCEPTANCE" / src)
    lines = states.strip().splitlines()
    assert len(xs) == len(lines), (len(xs), len(lines))
    for x, line in zip(xs, lines):
        x["Status"], x["Evidence"] = line.split(" ", 1)
        x["Owner"] = "Local engineering"
    write(here / dest, xs)


matrix(
    "FEATURE_TRACEABILITY.csv",
    "features.csv",
    """
PARTIAL Browser registration and staff TOTP with approval. Local identity only. No phone, social, reset or email verification.
PARTIAL Browser JPEG/PNG, manual address, GPS denial, offline receipt. Six category tests. Video and integrated map pending.
PARTIAL Scoped queue, filter, manual priority and assignment. Directions via external link. No interactive dispatch map.
PARTIAL Browser start and upload, lifecycle rejection and resubmission. Device attestation and real navigation pending.
PARTIAL Browser verifies two staff accounts. Test zmoderation covers dual control. Tenant provisioning and model config remain operator tasks.
PASS_LOCAL Adapter parity, unavailable and invalid cases. Test categories, missing and inputs. Binary advisory only.
PARTIAL Test duplicate_review, critical, categories and lifecycle. HOG or optional MobileNet, lexical text cosine. No calibrated semantic model or independent incident labels.
PARTIAL Test lifecycle and critical. City feed, votes and unverified media. No independently verified district residency or map.
SANDBOX Test sandbox. Signed browser cookie and quota, receipt and acknowledgment. No OTP, dispatch partner or secondary ingress.
PARTIAL Local speech API only, editable transcript and typed alternative. No physical microphone run.
PARTIAL English with Hindi navigation and primary intake controls. Staff screens, messages and notifications need translation.
PARTIAL Durable inbox in DB transaction. No external delivery, DND or provider retry worker.
PARTIAL Browser offline reload and retry, SQLite idempotency. Foreground sync only. No encrypted browser storage or scheduled backoff.
PARTIAL Live category counts and CSV. No geographical heatmap or long-range cohort analysis.
BLOCKED Insufficient history shown. No forecasting or backtesting pipeline.
PARTIAL See security.csv. Local sandbox only.
BLOCKED Map and directions links require user activation. Partner services disabled.
""",
)
matrix(
    "SECURITY_CONTROL_MATRIX.csv",
    "security.csv",
    """
PARTIAL sandbox and dto. Signed browser cookie and 2/hour quota. Resettable browser state, no hardware binding or SMS challenge.
PARTIAL dto and refresh. Opaque 15-minute sessions, no JWT audience or device-bound proof.
PASS_LOCAL lifecycle and duplicate_review deny other users, workers and city. Single-process application layer.
PARTIAL refresh rejects reuse and revokes family. Concurrency serialized. No distributed refresh test.
PARTIAL approval and browser. Local staff provisioning and admin approval. Domain validation relies on operator.
PASS_LOCAL inputs rejects overposted complaint fields. Submit allowlist in local.py.
PASS_LOCAL lifecycle and reviewed community handler uses score=False. No training endpoint.
BLOCKED No partner webhook endpoint enabled.
PARTIAL duplicate_review verifies no GPS in feed. No cursor API.
PASS_LOCAL concurrent sends four copies, checks one creation and conflict on payload change. Persistent unique constraint.
BLOCKED SQLite has no Postgres row-level security. Local access checks only.
PARTIAL AES-GCM profile/media/location and HMAC lookup. Vault key alongside DB. Rotation tests pending.
PARTIAL storage and chain tests. Local triggers and MAC chain, no WORM or independent verifier.
BLOCKED No boundary editing or dual-approved polygon system.
PARTIAL inputs and critical. Invalid files and independent approval exercised. Robustness suite outstanding.
BLOCKED Training disabled. No holdout governance or rollback gate.
PARTIAL categories and duplicate_review. Two policies, lexical similarity, no score-only linkage. No validated text embedding.
BLOCKED No independent false-report corpus. Moderation uses humans.
PARTIAL Private details are encrypted and access logged. No separate RLS location table.
PARTIAL critical confirms critical report hidden. Normal priority relies on reviewer judgment.
PARTIAL Local speech guard, no audio storage. Permission denial on device pending.
BLOCKED No event broker. City-scoped local inbox only.
PARTIAL Re-encoded image bytes in authorized response. No object store or signed URL infrastructure.
BLOCKED Sandbox SOS shares local process and DB.
PARTIAL dto, concurrent and browser. Sync quotas and durable retry. No background backoff.
PARTIAL lifecycle duplicate vote, city scope and daily quota. No verified proximity or bot model.
PARTIAL lifecycle tests old, reused and distant proof. Device time and location are asserted. No reverse search or forensic attestation.
PARTIAL sla verifies one 2x escalation on dashboard access. No unattended escalation worker.
PASS_LOCAL lifecycle and critical test delayed ratings, late dispute denial and independent critical approval.
PARTIAL zmoderation verifies dual approval and separate appeal reviewer. No staffed urgent queue SLA.
BLOCKED No managed key rotation or overdue alerts.
PARTIAL In-process inference after scoped endpoint authorization. No standalone network AI endpoint, mTLS or network policies.
PARTIAL restart.log proves one-user SQLite restore and login. No city-scale recovery objectives or SOS failover.
PARTIAL SBOM and npm audit receipts. No continuous release blocker or Python vulnerability database scan.
PARTIAL approval and browser exercise TOTP. No managed physical devices or certificate pinning.
PARTIAL No active government, cloud or SMS clients. No automated DPA register.
BLOCKED No scheduled retention or anonymization across backups.
BLOCKED Independent authorized penetration assessment outstanding.
""",
)
lock = json.loads((here.parent / "client/package-lock.json").read_text())
deps = [
    dict(
        package=k,
        version=v.get("version", ""),
        scope="build" if v.get("dev") else "runtime",
    )
    for k, v in lock["packages"].items()
    if k
]
for k in [
    "numpy",
    "Pillow",
    "cryptography",
    "cffi",
    "pycparser",
    "torch",
    "torchvision",
    "opencv-python",
    "opencv-python-headless",
]:
    try:
        deps.append(
            dict(
                package=k,
                version=md.version(k),
                scope="optional" if k.startswith("torch") else "runtime",
            )
        )
    except md.PackageNotFoundError:
        pass
write(here / "sbom.csv", deps)
audit = root / ".storage_audit"
models = []


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


for x in read(audit / "inventory.csv"):
    p = root / x["path"]
    if p.suffix.lower() not in {
        ".pt",
        ".pth",
        ".onnx",
        ".safetensors",
        ".gguf",
        ".npz",
        ".h5",
        ".keras",
        ".ckpt",
        ".tflite",
        ".pkl",
        ".joblib",
    }:
        continue
    if "site-packages" in x["path"] or "node_modules" in x["path"]:
        continue
    models.append(
        dict(
            path=x["path"],
            bytes=x["bytes"],
            sha256=x["sha256"] or digest(p),
            decision="keep research or uncertain",
        )
    )
for p in kit.rglob("*.npz"):
    models.append(
        dict(
            path=str(p.relative_to(root)),
            bytes=p.stat().st_size,
            sha256=digest(p),
            decision="runtime" if p.name == "hog64.npz" else "diagnostic only",
        )
    )
write(audit / "models.csv", models)
print(len(models), "model/parameter candidates")
for x in json.loads((audit / "plan913.json").read_text())["entries"]:
    if x["approved"]:
        assert (
            digest(root / x["duplicate_keeper"]) == x["sha256"]
            and not (root / x["path"]).exists()
        )
for k in [
    "ULTIMATE_CAMERA_READY_FINAL",
    "FINAL_IEEE_SUBMISSION",
    "CAMERA_READY_MASTER_FINAL",
    "ORIGINALITY_AUDIT_FINAL",
]:
    p = root / ("CivicLensAI_Paper_913_" + k + ".zip")
    print(k, digest(p))
