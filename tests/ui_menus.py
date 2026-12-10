"""Every menu and dropdown can be seen and clicked, also when opened from a dialog (RULES.md R10, moduli/uitest.py).
Printing is Windows-only, so the server's printer list is faked: the Print dialog opens on Linux too.
Run: python tests/ui_menus.py  (Playwright + Chrome/Chromium; starts its own server on a free port)."""
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from uitest import cramped, covered, sample_pdf, serve  # noqa: E402

PRINTERS = {"available": True, "printers": ["EPSON L1800 Series", "HP LaserJet", "Microsoft Print to PDF",
                                          "EPSONE3A23F (L8050 Series) na mreži radionice"],
            "default": "EPSON L1800 Series"}


def main():
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp())
    pdf = sample_pdf(tmp / "menus.pdf", pages=2)
    fails = []
    exe = shutil.which("google-chrome") or shutil.which("chromium") or None
    with serve("main:app", ROOT / "app") as url, sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 800})
        pg.set_default_timeout(8000)
        pg.route("**/api/printers", lambda r: r.fulfill(json=PRINTERS))
        pg.goto(url + "/")
        pg.wait_for_timeout(1200)
        pg.evaluate("""async (p) => { const r = await fetch('/api/open', {method: 'POST',
            headers: {'Content-Type': 'application/json'}, body: JSON.stringify({paths: [p]})});
            addDoc((await r.json()).docs[0]); }""", pdf)
        pg.wait_for_timeout(1200)

        # Print dialog → printer list (was under the dialog until 0.6.3)
        pg.evaluate("setTimeout(() => printDlg(), 0)")
        pg.wait_for_selector(".vd-overlay .sel-btn >> nth=0")
        pg.click(".vd-overlay .sel-btn >> nth=0")
        pg.wait_for_selector(".menu .mi")
        fails += ["print: " + c for c in covered(pg, ".menu .mi")]
        try:
            pg.locator(".menu .mi", has_text="HP LaserJet").click(timeout=3000)
            if "HP LaserJet" not in pg.locator(".vd-overlay .sel-btn").first.inner_text():
                fails.append("print: picking another printer did not change the choice")
        except Exception as e:
            fails.append("print: cannot click a printer in the list (%s)" % str(e).splitlines()[0])
        fails += ["print: " + c for c in covered(pg, ".vd-overlay .drv-btn")]
        fails += ["print: UI15 " + c for c in cramped(pg, ".vd-overlay")]
        # UI1: a long printer name wraps, it is never cut with "…" (0.6.6)
        pg.click(".vd-overlay .sel-btn >> nth=0")
        pg.locator(".menu .mi", has_text="L8050").click()
        cut = pg.evaluate("""() => [...document.querySelectorAll('.vd-overlay .sel-btn span, .vd-overlay .sel-btn')]
            .filter(e => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right >
                         e.closest('.vd-card').getBoundingClientRect().right).map(e => e.textContent.trim())""")
        fails += ["print: long printer name cut: " + c for c in cut]
        if __import__("os").environ.get("SHOT"):
            pg.locator(".vd-overlay .vd-card").screenshot(path=__import__("os").environ["SHOT"])
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)

        # right-click menu of a page thumbnail
        th = pg.locator(".thumb").first
        if th.count():
            th.click(button="right")
            pg.wait_for_timeout(300)
            fails += ["thumbnail menu: " + c for c in covered(pg, ".ctxm button")]
            pg.keyboard.press("Escape")
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("FAILS:", fails or "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
