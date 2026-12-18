from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parent
cache = root / ".local"
cache.mkdir(exist_ok=True)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(url, dest, expected):
    if dest.exists():
        if digest(dest) != expected:
            raise ValueError(f"Unexpected file at {dest}. Move it aside and retry.")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(dest.suffix + ".part")
    subprocess.run(["curl.exe", "-fL", "--retry", "3", "--proto", "=https",
                    "--proto-redir", "=https", "-o", str(partial), url], check=True)
    if digest(partial) != expected:
        raise ValueError(f"Checksum mismatch for {dest.name}")
    partial.rename(dest)
    return dest


def extract(archive, target):
    if target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(target.name + ".partial")
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            if not (temp / item.filename).resolve().is_relative_to(temp.resolve()):
                raise ValueError(item.filename)
        z.extractall(temp)
    temp.rename(target)


def research():
    models = root / "classifier_v3"
    revision = "48faa0fea4b08d74188b3841771aca6ff2c92852"
    archive = fetch("https://codeload.github.com/apple/ml-mobileclip/zip/" + revision,
                    cache / "apple.zip", "c012238e1babc89f359d1a91be8131492518deef213309554e795b6273638f48")
    extract(archive, cache / "apple")
    code = cache / "apple" / ("ml-mobileclip-" + revision)
    target = models / "lib/ml-mobileclip-main"
    if not target.exists():
        shutil.copytree(code, target)
    sha = "40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af"
    fetch(f"https://openaipublic.azureedge.net/clip/models/{sha}/ViT-B-32.pt", models / "clip.pt", sha)
    fetch("https://huggingface.co/apple/MobileCLIP-S0/resolve/71aa3e13dda93115871afbd017336535ba29886c/mobileclip_s0.pt",
          models / "mobile.pt", "809b408eff74f8058843e86a1f92967097d42ba782450e85b8f4867b7f0ca0b7")


def training():
    sha, filename = (root / "datasets/SHA256SUMS").read_text().split()
    archive = fetch("https://github.com/ShyamMohanvis/CIVIC-LENS-AI/releases/download/hackathon-mvp-2436/" + filename,
                    cache / filename, sha)
    extract(archive, cache / "training")
    for folder, filename, sha in [
        ("classifier_v2/weights", "mobilenet_v3_small-047dcff4.pth", "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"),
        ("vision_trial/supervised", "efficientnet_b0_rwightman-7f5810bc.pth", "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934"),
    ]:
        fetch("https://download.pytorch.org/models/" + filename, root / folder / filename, sha)


if __name__ == "__main__":
    if root.drive.upper() != "D:" or shutil.disk_usage(root).free < 13_000_000_000:
        sys.exit("Use D: with at least 13 GB free for resources")
    {"research": research, "train": training}[sys.argv[1]]()
