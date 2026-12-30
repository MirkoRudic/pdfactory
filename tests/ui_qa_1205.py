"""QA 05.12.2026, in a real browser: python tests/ui_qa_1205.py  (Playwright + Chrome; own server on a free port)
K1 going to a page shows its top (offsetTop was counted from BODY), K2 Quit asks first,
K3 a double click or a shortcut never opens a second Print / Settings dialog (two prints), nor a second Save."""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")   # Windows console: cp1252
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from uitest import sample_pdf, serve  # noqa: E402

PRINTERS = {"available": True, "printers": ["EPSON L1800 Series", "HP LaserJet"], "default": "EPSON L1800 Series"}


def main():
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp())
    pdf = sample_pdf(tmp / "t12.pdf", pages=12)
    fails, calls = [], []

    def check(name, ok, info=""):
        print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
        if not ok:
            fails.append(name)

    exe = shutil.which("google-chrome") or shutil.which("chromium") or None
    with serve("main:app", ROOT / "app") as url, sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.set_default_timeout(8000)
        pg.route("**/api/printers", lambda r: r.fulfill(json=PRINTERS))
        pg.route("**/api/print", lambda r: (calls.append("print"), r.fulfill(json={"job": "j"})))
        pg.route("**/api/print/j", lambda r: r.fulfill(json={"state": "gotovo", "done": 1, "total": 1}))
        pg.route("**/api/shutdown", lambda r: (calls.append("shutdown"), r.fulfill(json={"ok": True})))
        pg.goto(url + "/")
        pg.wait_for_timeout(1000)
        pg.evaluate("""async (p) => { const r = await fetch('/api/open', {method: 'POST',
            headers: {'Content-Type': 'application/json'}, body: JSON.stringify({paths: [p]})});
            addDoc((await r.json()).docs[0]); }""", pdf)
        pg.wait_for_selector('.page[data-i="11"]')
        pg.wait_for_timeout(1000)

        # K1: the page's top sits 24 px under the top of the strip after scrollToPage, End and Home
        top = lambda i: pg.evaluate("""(i) => { const p = document.querySelector(`.page[data-i="${i}"]`),
            h = document.querySelector('#pages'); return Math.round(p.getBoundingClientRect().top - h.getBoundingClientRect().top); }""", i)
        pg.evaluate("scrollToPage(3)"); pg.wait_for_timeout(300)
        check("K1 scrollToPage shows the top of the page", abs(top(3) - 24) <= 2, top(3))
        check("K1 footer follows the page being read (trackPage)", pg.inner_text("#fLeft").startswith("Page 4 "), pg.inner_text("#fLeft"))
        pg.locator("#pages").click(position={"x": 5, "y": 300})
        pg.keyboard.press("End"); pg.wait_for_timeout(400)
        check("K1 End shows the top of the last page", abs(top(11) - 24) <= 2, top(11))
        check("K1 footer shows the last page after End", pg.inner_text("#fLeft").startswith("Page 12 "), pg.inner_text("#fLeft"))
        pg.keyboard.press("Home"); pg.wait_for_timeout(400)
        check("K1 Home shows the top of the first page", abs(top(0) - 24) <= 2, top(0))

        # K3: a shortcut while Print is open, a double click on Print and on Settings → one dialog, one print
        pg.keyboard.press("Control+p"); pg.wait_for_selector(".vd-overlay"); pg.wait_for_timeout(300)
        pg.keyboard.press("Control+p"); pg.wait_for_timeout(600)
        check("K3 Ctrl+P while Print is open", pg.locator(".vd-overlay").count() == 1, pg.locator(".vd-overlay").count())
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelectorAll('.vd-overlay').forEach(o => o.remove())")
        pg.dblclick("#bPrint"); pg.wait_for_timeout(800)
        check("K3 double click on Print opens one dialog", pg.locator(".vd-overlay").count() == 1, pg.locator(".vd-overlay").count())
        for _ in range(2):
            if pg.locator(".vd-overlay").count():
                pg.locator(".vd-overlay").last.get_by_role("button", name="Print", exact=True).click()
                pg.wait_for_timeout(800)
        check("K3 one print", calls.count("print") == 1, calls)
        pg.evaluate("document.querySelectorAll('.vd-overlay').forEach(o => o.remove())")
        pg.wait_for_timeout(300)
        pg.dblclick("#bSettings"); pg.wait_for_timeout(800)
        check("K3 double click on Settings opens one dialog", pg.locator(".vd-overlay").count() == 1, pg.locator(".vd-overlay").count())
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelectorAll('.vd-overlay').forEach(o => o.remove())")
        pg.wait_for_timeout(300)
        pg.evaluate("setTimeout(() => settingsDlg(), 0)"); pg.wait_for_selector(".vd-overlay")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
        pg.click("#bSettings"); pg.wait_for_timeout(800)
        check("K3 Settings opens again after it was closed", pg.locator(".vd-overlay").count() == 1, pg.locator(".vd-overlay").count())
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

        # K2: Quit with nothing to save still asks; Cancel keeps the file open
        n = len(calls)
        pg.click("#bQuit"); pg.wait_for_timeout(600)
        texts = [o.inner_text() for o in pg.locator(".vd-overlay").all()]
        check("K2 Quit asks first", any("Quit PDFactory?" in t for t in texts) and "shutdown" not in calls[n:], (texts, calls[n:]))
        if texts:
            pg.locator(".vd-overlay").last.get_by_role("button", name="Cancel").click(); pg.wait_for_timeout(300)
        check("K2 Cancel keeps the file open", pg.evaluate("S.docs.length") == 1 and "shutdown" not in calls[n:])
        # P2 (fresh pass): Save is a dialog too (Save as = Windows window): a double click or two Ctrl+S → one save
        def slow_save(r):
            calls.append("save"); time.sleep(0.4); r.fulfill(json={"cancelled": True})
        pg.route("**/api/save", slow_save)
        pg.evaluate("commit(); D().items[0].rot = 90; renderAll()"); pg.wait_for_timeout(300)
        pg.dblclick("#bSave"); pg.wait_for_timeout(1200)
        check("P2 double click on Save saves once", calls.count("save") == 1, calls)
        # both keys in one go (with the sync API the route above holds the next pg call until the save answers)
        pg.evaluate("""() => { for (const sh of [false, true]) document.body.dispatchEvent(new KeyboardEvent('keydown',
            {key: sh ? 'S' : 's', ctrlKey: true, shiftKey: sh, bubbles: true})); }"""); pg.wait_for_timeout(1200)
        check("P2 Ctrl+S then Ctrl+Shift+S saves once", calls.count("save") == 2, calls)
        pg.unroute("**/api/save")
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("FAILS:", fails or "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
