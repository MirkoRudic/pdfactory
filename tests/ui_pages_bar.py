"""QA 05.12.2026 S2, in a real browser: python tests/ui_pages_bar.py  (Playwright + Chrome; own server)
The Pages bar (.obar) had a fixed height of 56 px and wrapped: below ~740 px the second row (Delete; below 540 px also
Split / Extract selected) hung under the bar and the page grid lay over it - a click on Delete did nothing.
For every width: no bar button is covered (centre and near its bottom edge), the grid starts below the bar, and a real
mouse click on every button does what the button says. Also (UI1): a long name in Recent wraps, no sideways scroll."""
import shutil
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")   # Windows console: cp1252
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from uitest import covered, sample_pdf, serve  # noqa: E402

WIDTHS = [390, 540, 640, 683, 740, 800, 1024, 1366]
LONG = "Ugovor_o_poslovnoj_saradnji_i_izradi_video_materijala_za_drustvene_mreze_finalna_verzija_potpisano_2026.pdf"
RECENT = {"recent": [{"name": LONG, "path": "D:\\Posao\\Klijenti\\2026\\" + LONG},
                     {"name": "kratko.pdf", "path": "D:\\kratko.pdf"}]}
BOTTOM = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent).map(b => {
  const r = b.getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.bottom - 3);
  return (e === b || b.contains(e)) ? null : `${b.id} near its bottom edge is under ${e ? (e.id || e.className) : 'nothing'}`;
}).filter(Boolean)"""


def main():
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp())
    shots = Path(tempfile.gettempdir()) / "obar-shots"; shots.mkdir(exist_ok=True)   # screenshots for a look (UI3/UI15)
    fails = []

    def check(name, ok, info=""):
        print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
        if not ok:
            fails.append(name)

    def click(pg, sel):   # where the user clicks, not a forced click
        bb = pg.locator(sel).bounding_box()
        pg.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
        pg.wait_for_timeout(300)

    exe = shutil.which("google-chrome") or shutil.which("chromium") or None
    with serve("main:app", ROOT / "app") as url, sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        for W in WIDTHS:
            calls = []
            pg = b.new_page(viewport={"width": W, "height": 740})
            pg.set_default_timeout(8000)
            pg.route("**/api/recent", lambda r: r.fulfill(json=RECENT))
            pg.route("**/api/pick-open", lambda r: (calls.append("add"), r.fulfill(json={"docs": []})))
            pg.route("**/api/extract", lambda r: (calls.append("extract"), r.fulfill(json={})))
            pg.goto(url + "/")
            pg.wait_for_timeout(800)
            # start screen: a long recent name wraps (UI1), nothing goes past the window
            sw = pg.evaluate("[document.documentElement.scrollWidth, document.querySelector('#start').scrollWidth, innerWidth]")
            check(f"{W} px start screen has no sideways scroll", max(sw[0], sw[1]) <= sw[2], sw)
            rb = pg.evaluate("[...document.querySelectorAll('#recent button')].map(b => b.getBoundingClientRect().right)")
            check(f"{W} px recent entries fit the window", rb and max(rb) <= W, rb)
            pg.screenshot(path=str(shots / f"{W}-start.png"))

            pdf = sample_pdf(tmp / f"w{W}.pdf", pages=6)
            pg.evaluate("""async (p) => { const r = await fetch('/api/open', {method: 'POST',
                headers: {'Content-Type': 'application/json'}, body: JSON.stringify({paths: [p]})});
                addDoc((await r.json()).docs[0]); }""", pdf)
            pg.wait_for_selector('.page[data-i="2"]')
            click(pg, '.mode[data-mode="pages"]')
            pg.wait_for_selector("#ogrid .ocell")
            pg.wait_for_timeout(500)
            cv = covered(pg, ".obar button")
            check(f"{W} px no Pages bar button is covered", not cv, cv)
            bt = pg.evaluate(BOTTOM, ".obar button")
            check(f"{W} px Pages bar buttons are clickable to their bottom edge", not bt, bt)
            gap = pg.evaluate("""[Math.max(...[...document.querySelectorAll('.obar button')].map(b => b.getBoundingClientRect().bottom)),
                document.querySelector('.obar').getBoundingClientRect().bottom, document.querySelector('#ogrid').getBoundingClientRect().top]""")
            check(f"{W} px the grid starts below the bar", gap[0] <= gap[1] <= gap[2] + 0.5, gap)
            pg.screenshot(path=str(shots / f"{W}-pages.png"))

            sel2 = "D().osel.clear(); D().osel.add(D().items[1].uid); renderOrganizer()"
            n = lambda: pg.evaluate("D().items.length")  # noqa: E731
            click(pg, "#oAll")
            check(f"{W} px Select all selects every page", pg.evaluate("D().osel.size === D().items.length"))
            pg.evaluate(sel2)
            rot = pg.evaluate("D().items[1].rot || 0")
            click(pg, "#oRotR")
            check(f"{W} px Rotate right turns the page", pg.evaluate("D().items[1].rot || 0") % 360 == (rot + 90) % 360)
            click(pg, "#oRotL")
            check(f"{W} px Rotate left turns it back", pg.evaluate("D().items[1].rot || 0") % 360 == rot % 360)
            click(pg, "#oAdd")
            check(f"{W} px Add PDF asks for a file", "add" in calls, calls)
            pg.evaluate(sel2)
            click(pg, "#oExtract")
            check(f"{W} px Extract selected asks the server", "extract" in calls, calls)
            pg.evaluate(sel2)
            click(pg, "#oSplit")
            dlg = pg.evaluate("document.querySelector('.vd-overlay')?.textContent || ''")
            check(f"{W} px Split asks to confirm", "Split into 2 files" in dlg, dlg)
            pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
            pg.evaluate(sel2)
            before = n()
            click(pg, "#oDel")
            check(f"{W} px Delete removes the selected page", n() == before - 1, (before, n()))
            pg.close()
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("FAILS:", fails or "none")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
