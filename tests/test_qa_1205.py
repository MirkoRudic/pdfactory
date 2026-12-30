"""QA 05.12.2026, server side: python tests/test_qa_1205.py
L1 a damaged PDF from a double click says so and the good files still open, L2 /api/ugasi and /api/uninstall quit,
B1 a request from another web page is refused for every method (localguard 1.2)."""
import sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")   # Windows console: cp1252
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
W = Path(tempfile.mkdtemp())
from fastapi.testclient import TestClient
import main, winsetup, pdfops, localguard
import pymupdf as fitz
c = TestClient(main.app, base_url="http://127.0.0.1", raise_server_exceptions=False)
fails = []
def check(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        fails.append(name)

# L1: a cut PDF (opens, but its page count can't be read) between two good ones
def pdf(p, n):
    d = fitz.open()
    for i in range(n):
        pg = d.new_page(); pg.insert_text((72, 72), f"Strana {i + 1} " * 20)
        if n > 1:
            pg.insert_image(fitz.Rect(50, 100, 500, 700), pixmap=fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 300, 300), 0))
    d.save(p)
    return str(p)
a, cc = pdf(W / "a.pdf", 1), pdf(W / "c.pdf", 1)
big = pdf(W / "big.pdf", 40)
cut = W / "odsecen.pdf"; cut.write_bytes(Path(big).read_bytes()[:5000])
before = set(pdfops.SOURCES)
for p in (a, str(cut), cc):
    c.post("/api/open-external", json={"path": p})
r = c.get("/api/inbox")
j = r.json() if r.status_code == 200 else {}
check("L1 inbox answers 200 with a damaged file", r.status_code == 200, (r.status_code, r.text[:200]))
check("L1 the good files open", sorted(d["name"] for d in j.get("docs", [])) == ["a.pdf", "c.pdf"], j.get("docs"))
check("L1 the user sees 'damaged file'", any("odsecen.pdf" in e and "damaged" in e for e in j.get("errors", [])), j.get("errors"))
r = c.post("/api/open", json={"paths": [str(cut)]})
check("L1 open of a damaged file says so", r.status_code == 400 and "damaged" in r.text, (r.status_code, r.text[:200]))
names = [s.name for k, s in pdfops.SOURCES.items() if k not in before]
check("L1 a damaged file is not kept as a source", "odsecen.pdf" not in names, names)
for k in set(pdfops.SOURCES) - before:
    pdfops.close(k)

# L2: Settings → Uninstall and the tray's quit go through the same shutdown as the Quit button
stops = []
real_stop, real_uninstall = main._stop, winsetup.uninstall
main._stop = lambda keep: stops.append(keep)
winsetup.uninstall = lambda: "none"
try:
    for url in ("/api/ugasi", "/api/uninstall"):
        stops.clear()
        r = c.post(url)
        import time; time.sleep(0.2)
        check(f"L2 {url} answers 200", r.status_code == 200, (r.status_code, r.text[:200]))
        check(f"L2 {url} quits (window too)", stops == [False], stops)
    stops.clear()
    c.post("/api/shutdown", json={"keep_window": True}); time.sleep(0.2)
    check("L2 restart keeps the window", stops == [True], stops)
finally:
    main._stop, winsetup.uninstall = real_stop, real_uninstall

# B1: another web page may not use the API with GET either (GET /api/inbox ends the Save question, /api/start drops files)
H = "127.0.0.1:8802"
check("B1 cross-site GET refused", localguard.check(H, "GET", None, "cross-site") is not None)
check("B1 same-site GET refused", localguard.check(H, "GET", None, "same-site") is not None)
check("B1 foreign Origin on GET refused", localguard.check(H, "GET", "http://evil.example", None) is not None)
check("B1 own window GET allowed", localguard.check(H, "GET", None, "same-origin") is None)
check("B1 typed address / launcher GET allowed", localguard.check(H, "GET", None, "none") is None and localguard.check(H, "GET", None, None) is None)
check("B1 own Origin POST allowed", localguard.check(H, "POST", "http://127.0.0.1:8802", "same-origin") is None)
main.DIRTY["v"] = True
r = c.get("/api/inbox?dirty=0", headers={"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Dest": "image"})
check("B1 cross-site GET /api/inbox → 403", r.status_code == 403, r.status_code)
check("B1 ... and does not change the window state", main.DIRTY["v"] is True)
r = c.get("/api/inbox?dirty=1", headers={"Sec-Fetch-Site": "same-origin"})
check("B1 own window still polls", r.status_code == 200, r.status_code)
main.DIRTY["v"] = False
check("B1 own page loads", c.get("/", headers={"Sec-Fetch-Site": "none"}).status_code == 200)

print("FAILS:", fails if fails else "none")
sys.exit(1 if fails else 0)
