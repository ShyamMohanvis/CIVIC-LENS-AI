"""Install the pinned Windows CUDA wheel without caching a second copy."""
from resources import fetch
import importlib.metadata
from pathlib import Path
import shutil
import subprocess
import sys

cache = Path(__file__).resolve().parent / ".local"
wheel = cache / "torch-2.7.1+cu126-cp312-cp312-win_amd64.whl"
expected = "7d897b5ff67e778de4a2a05d4528377003105e29854fd73ecbe965287533f08b"
index = "https://download.pytorch.org/whl/cu126"
url = "https://download-r2.pytorch.org/whl/cu126/" + wheel.name.replace("+", "%2B")


def require_space(amount):
    if shutil.disk_usage(cache).free < 10_000_000_000 + amount:
        sys.exit("Not enough space for CUDA while preserving 10 GB free on D:")


def install():
    if sys.version_info[:2] != (3, 12) or sys.platform != "win32" or sys.maxsize < 2**32:
        sys.exit("This installer requires Windows x64 and Python 3.12")
    cache.mkdir(exist_ok=True)
    try:
        installed = importlib.metadata.version("torch") == "2.7.1+cu126"
    except importlib.metadata.PackageNotFoundError:
        installed = False
    pip = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "--disable-pip-version-check"]
    if not installed:
        partial = wheel.with_suffix(".whl.part")
        if not wheel.exists():
            already = partial.stat().st_size if partial.exists() else 0
            require_space(8_500_000_000 - min(already, 2716918001))
        fetch(url, wheel, expected, 2716918001)
        require_space(5_700_000_000)
        subprocess.run(pip + [str(wheel)], check=True)
        wheel.unlink()
    require_space(1_200_000_000)
    subprocess.run(pip + ["--index-url", index, "--no-deps", "torchvision==0.22.1+cu126"], check=True)
    subprocess.run(pip + ["-r", "requirements.txt"], check=True)
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    subprocess.run([sys.executable, "-c", "import torch, torchvision, sklearn, open_clip, timm"], check=True)


if __name__ == "__main__":
    install()
