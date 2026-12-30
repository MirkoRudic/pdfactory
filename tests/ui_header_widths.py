"""QA 05.12.2026 S1, in a real browser: python tests/ui_header_widths.py  (Playwright + Chrome; own server)
A narrow window (min. 640 px, half of a 1366 screen = 683) laid the header's side groups over Read / Edit / Pages:
a click on "Pages" hit Save and wrote over the original. For every width the header buttons must not overlap,
none may be covered (uitest.covered), and a click on Pages with a changed document opens Pages and does not save."""
import shutil
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")   # Windows console: cp1252
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from uitest import covered, sample_pdf, serve  # noqa: E402

WIDTHS = [390, 640, 683, 800, 1024, 1366]      # a click on Pages and Edit
EDGES = [390, 500, 640, 679, 680, 719, 720, 809, 810, 900, 939, 940, 1039, 1040, 1129, 1130, 1299, 1300, 1366]  # both sides of every @media
SEL = ".top button, .top .search"
RECTS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent).map(b => {
  const r = b.getBoundingClientRect(); return {n: b.id || b.dataset.mode || b.textContent.trim(),
  l: r.left, r: r.right, t: r.top, b: r.bottom, in: !!b.closest(".search") && !b.matches(".search")}; })"""


def overlaps(rs):
    out = []
    for i, a in enumerate(rs):
        if a["l"] < 0 or a["r"] > W + 0.5:
            out.append(f'{a["n"]} outside the window')
        for c in rs[i + 1:]:
            if a["in"] or c["in"]:      # the search box holds its own two buttons
                continue
            if a["l"] < c["r"] - 0.5 and c["l"] < a["r"] - 0.5 and a["t"] < c["b"] - 0.5 and c["t"] < a["b"] - 0.5:
                out.append(f'{a["n"]} x {c["n"]}')
    return out


W = 0


def main():
    global W
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp())
    shots = Path(tempfile.gettempdir()) / "hdr-shots"; shots.mkdir(exist_ok=True)   # screenshots for a look (UI3/UI15)
    fails = []

    def check(name, ok, info=""):
        print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
        if not ok:
            fails.append(name)

    exe = shutil.which("google-chrome") or shutil.which("chromium") or None
    with serve("main:app", ROOT / "app") as url, sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        for W in WIDTHS:
            pdf = sample_pdf(tmp / f"w{W}.pdf", pages=3)
            pg = b.new_page(viewport={"width": W, "height": 740})
            pg.set_default_timeout(8000)
            pg.goto(url + "/")
            pg.wait_for_timeout(800)
            pg.evaluate("""async (p) => { const r = await fetch('/api/open', {method: 'POST',
                headers: {'Content-Type': 'application/json'}, body: JSON.stringify({paths: [p]})});
                addDoc((await r.json()).docs[0]); }""", pdf)
            pg.wait_for_selector('.page[data-i="2"]')
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(shots / f"{W}.png"))
            # a changed document, then a click on the middle of "Pages": Pages opens, the file is not saved
            before = Path(pdf).stat().st_mtime_ns
            pg.evaluate("commit(); D().items[0].rot = 90; renderAll()")      # what Rotate right in the page menu does
            pg.wait_for_timeout(300)
            check(f"{W} px document is changed (Save active)", pg.evaluate("!document.querySelector('#bSave').disabled"))
            pg.wait_for_timeout(300)
            bb = pg.locator('.mode[data-mode="pages"]').bounding_box()   # where the user clicks, not a forced click
            pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
            pg.wait_for_timeout(800)
            mode = pg.evaluate("document.querySelector('.mode.on')?.dataset.mode")
            check(f"{W} px click on Pages opens Pages", mode == "pages", mode)
            check(f"{W} px click on Pages does not save", Path(pdf).stat().st_mtime_ns == before)
            pg.click('.mode[data-mode="edit"]'); pg.wait_for_timeout(500)
            sw = pg.evaluate("document.querySelector('#pages').getBoundingClientRect().width")
            check(f"{W} px Edit leaves room for the page", sw >= 120, sw)
            pg.screenshot(path=str(shots / f"{W}-edit.png"))
            if W == WIDTHS[-1]:       # the same page, every width around the @media limits
                for W in EDGES:
                    pg.set_viewport_size({"width": W, "height": 740}); pg.wait_for_timeout(150)
                    ov = overlaps(pg.evaluate(RECTS, SEL))
                    check(f"{W} px header buttons do not overlap", not ov, ov)
                    cv = [x for x in covered(pg, ".top button") if "has no size" not in x]   # hidden on purpose: Previous / Next
                    check(f"{W} px no header button is covered", not cv, cv)
                    sw = pg.evaluate("document.documentElement.scrollWidth")
                    check(f"{W} px no sideways scroll", sw <= W, sw)
            pg.close()
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("FAILS:", fails or "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
