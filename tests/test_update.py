"""Installed copies follow the release marked latest, forward and back (app/selfupdate.py). No internet: fake GitHub."""
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import selfupdate as s  # noqa: E402
import version  # noqa: E402

FAILS = []
REL = {}


def ok(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def fake(req, timeout=0):
    if req.full_url == s.API:
        v = REL["v"]
        return io.BytesIO(json.dumps({"tag_name": "v" + v, "name": v, "assets": [
            {"name": f"PDFactory-Setup-{v}.exe", "browser_download_url": "https://x/" + v, "size": 3}]}).encode())
    return io.BytesIO(b"exe")


s.urllib.request.urlopen = fake
version.VERSION = "1.2.0"
d = Path(tempfile.mkdtemp())


def files():
    return sorted(p.name for p in d.glob("*.exe"))


REL["v"] = "1.2.0"
ok("same version: nothing to do", s.check()["behind"] == 0 and s.download(d) is None and s.ready(d) == "")
REL["v"] = "1.3.0"
ok("newer version is offered", s.check()["behind"] == 1)
s.download(d)
ok("newer version is ready", s.ready(d) == "1.3.0")
REL["v"] = "1.1.0"
ok("previous version marked latest is offered", s.check()["behind"] == 1)
s.download(d)
ok("going back: only the previous version stays downloaded", files() == ["PDFactory-Setup-1.1.0.exe"])
ok("going back: the previous version is ready", s.ready(d) == "1.1.0")
version.VERSION = "1.1.0"
ok("after going back: nothing to do", s.check()["behind"] == 0 and s.ready(d) == "")
s._latest = {}
ok("before the first check an older installer is not used", s.ready(d) == "")
print("FAILS:", FAILS or "none")
sys.exit(1 if FAILS else 0)
