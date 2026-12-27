"""Everything the installer is built from, in exact versions, with our own copy of it (setup.yml).

    python packaging/deps.py get build/deps     our copy (GitHub release deps-<key>) if there is one, else the
                                                original addresses; every file must match its SHA-256
    python packaging/deps.py save build/deps    stores the copy as release deps-<key> (does nothing if it exists)

build/deps: the files from deps.json + wheels/ (packages of requirements.txt and build-requirements.txt; pip checks
their hashes when it installs them). <key> changes when any of the three lists changes, so every set that was ever
used keeps its own copy. The release is a prerelease: installed copies look only at the latest full release.
"""
import hashlib
import json
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LISTS = [ROOT / "requirements.txt", ROOT / "packaging" / "build-requirements.txt", ROOT / "packaging" / "deps.json"]
REPO = "MirkoRudic/pdfactory"
ZIP = "deps.zip"


def tag() -> str:
    h = hashlib.sha256()
    for p in LISTS:
        h.update(p.read_text(encoding="utf-8").encode())     # text mode: the same key with CRLF and LF
    return "deps-" + h.hexdigest()[:12]


def gh(*args) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args, "--repo", REPO], capture_output=True, text=True, encoding="utf-8")


def saved() -> bool:
    return gh("release", "view", tag()).returncode == 0


def verify(p: Path, sha: str):
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != sha:
        sys.exit(f"{p.name}: SHA-256 is {got}, expected {sha or '(none in deps.json)'}")


def get(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    files = json.loads(LISTS[2].read_text(encoding="utf-8"))["files"]
    if saved():
        r = gh("release", "download", tag(), "--pattern", ZIP, "--dir", str(out), "--clobber")
        if r.returncode:
            sys.exit(f"our copy {tag()} exists but was not downloaded: {r.stderr}")
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(out)
        (out / ZIP).unlink()
        print(f"dependencies: our copy, {tag()}")
    else:
        for f in files:
            with urllib.request.urlopen(f["url"], timeout=120) as r:
                (out / f["name"]).write_bytes(r.read())
        subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--require-hashes", "-d", str(out / "wheels"),
                        "-r", str(LISTS[0]), "-r", str(LISTS[1])], check=True)
        print(f"dependencies: original addresses (no copy {tag()} yet)")
    for f in files:
        verify(out / f["name"], f["sha256"])
    for p in sorted(out.rglob("*")):
        if p.is_file():
            print(f"  {p.relative_to(out)}  {p.stat().st_size:,}")


def save(out: Path):
    if saved():
        print(f"{tag()} is already saved")
        return
    z = out.parent / ZIP
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
        for p in sorted(out.rglob("*")):
            if p.is_file():
                f.write(p, p.relative_to(out).as_posix())
    r = gh("release", "create", tag(), str(z), "--prerelease", "--latest=false", "--title", f"Build dependencies {tag()[5:]}",
           "--notes", "Exact copies of the libraries and tools PDFactory is built from. Not an app version: "
                      "get PDFactory from the latest release.")
    if r.returncode:
        sys.exit(f"copy not saved: {r.stderr}")
    print(f"saved {tag()}: {r.stdout.strip()}")


if __name__ == "__main__":
    {"get": get, "save": save}[sys.argv[1]](Path(sys.argv[2]).resolve())
