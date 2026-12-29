"""Findings of the endurance test (27-28.12.2026), window side: python tests/ui_stability.py [chrome]
Pages read long ago give their content back and return whole; saving a signed PDF asks first."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from uitest import covered, sample_pdf, serve  # noqa: E402


def main() -> int:
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp())
    pdf = sample_pdf(tmp / "long.pdf", pages=120)
    fails = []

    def check(name, ok, info=""):
        print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
        if not ok:
            fails.append(name)
    with serve("app.main:app", cwd=ROOT) as url, sync_playwright() as pw:
        exe = os.environ.get("CHROME")
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1300, "height": 850})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.set_default_timeout(8000)
        pg.goto(url + "/")
        pg.wait_for_timeout(1000)
        pg.evaluate("""async (p) => { const r = await fetch('/api/open', {method: 'POST',
            headers: {'Content-Type': 'application/json'}, body: JSON.stringify({paths: [p]})});
            addDoc((await r.json()).docs[0]); }""", pdf)
        ready = "i => { const p = document.querySelectorAll('.page')[i], m = p.querySelector('img.pg'); return m && m.naturalWidth && p.querySelector('.tl span'); }"
        pg.wait_for_function(ready, arg=0)
        first = pg.evaluate("document.querySelectorAll('.page')[0].textContent")
        # a mark on page 1 must survive the page being emptied
        pg.evaluate("""() => { const d = D(); commit(); d.objects[d.items[0].uid] = [{ id: 'm1', type: 'mark', x: 60, y: 60, w: 90, h: 14, color: '#ffd600', opacity: 0.4 }];
            refreshOverlays(); }""")
        for i in range(0, 120, 4):
            pg.evaluate("i => scrollToPage(i)", i)
            pg.wait_for_function(ready, arg=i)
        pg.wait_for_timeout(300)
        n = pg.evaluate("document.querySelectorAll('img.pg').length")
        check("only pages near the window keep their content", n < 20, f"{n} of 120")
        check("page 1 was emptied", pg.evaluate("document.querySelectorAll('.page')[0].childElementCount") == 0)
        pg.evaluate("scrollToPage(0)")
        pg.wait_for_function(ready, arg=0)
        pg.wait_for_timeout(300)
        check("page 1 comes back whole", pg.evaluate("document.querySelectorAll('.page')[0].textContent") == first)
        check("its mark comes back", pg.evaluate("document.querySelectorAll('.page')[0].querySelectorAll('.obj.mark').length") == 1)
        check("one text layer, not two", pg.evaluate("document.querySelectorAll('.page')[0].querySelectorAll('.tl').length") == 1)
        # selected text stays, so a copy over many pages is whole
        pg.evaluate("""() => { const s = document.querySelector('.tl span'); const r = document.createRange(); r.selectNodeContents(s);
            const g = getSelection(); g.removeAllRanges(); g.addRange(r); scrollToPage(100); }""")
        pg.wait_for_function(ready, arg=100)
        pg.wait_for_timeout(300)
        check("a page with selected text stays", pg.evaluate("!!document.querySelectorAll('.page')[0].querySelector('.tl')"))
        # signed document
        asked = []
        pg.route("**/api/save", lambda r: (asked.append(1), r.fulfill(json={"cancelled": True})))
        pg.evaluate("() => { getSelection().removeAllRanges(); const d = D(); d.srcInfo[d.items[0].src].signed = true; setTimeout(() => save(false), 0); }")
        pg.wait_for_selector(".vd-overlay .vd-card")
        check("signed: the question is about the signature", "digitally signed" in pg.locator(".vd-card").inner_text())
        check("signed: buttons can be clicked", not covered(pg, ".vd-card button"), covered(pg, ".vd-card button"))
        if os.environ.get("SHOT"):
            pg.screenshot(path=os.environ["SHOT"])
        pg.locator(".vd-card button", has_text="Cancel").click()
        pg.wait_for_timeout(300)
        check("signed: Cancel does not save", not asked and pg.evaluate("D().dirty"))
        pg.evaluate("setTimeout(() => save(false), 0)")
        pg.locator(".vd-card button", has_text="Save anyway").click()
        pg.wait_for_timeout(300)
        check("signed: Save anyway saves", len(asked) == 1)
        check("no errors in the window", not errors, errors)
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("FAILS:", fails or "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
