"""A file renamed while open, in a real browser: python tests/ui_renamed.py  (Playwright + Chrome; own server)
Save says so and asks where, instead of bringing the old name back."""
import shutil
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")   # Windows console: cp1252
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from uitest import sample_pdf, serve  # noqa: E402


def main():
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp())
    old = Path(sample_pdf(tmp / "old.pdf", pages=2))
    new = tmp / "new.pdf"
    fails, asked = [], []

    def check(name, ok, info=""):
        print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
        if not ok:
            fails.append(name)

    exe = shutil.which("google-chrome") or shutil.which("chromium") or None
    with serve("main:app", ROOT / "app") as url, sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.set_default_timeout(8000)

        def save_route(route):      # the Windows "Save as" window can't open in a test: answer for it
            body = route.request.post_data_json
            if body.get("ask"):
                asked.append(body)
                route.fulfill(json={"cancelled": True})
            else:
                route.continue_()

        pg.route("**/api/save", save_route)
        pg.goto(url + "/")
        pg.wait_for_timeout(1000)
        pg.evaluate("""async (p) => { const r = await fetch('/api/open', {method: 'POST',
            headers: {'Content-Type': 'application/json'}, body: JSON.stringify({paths: [p]})});
            addDoc((await r.json()).docs[0]); }""", str(old))
        pg.wait_for_selector('.page[data-i="1"]')
        old.rename(new)
        pg.keyboard.press("Control+s")
        pg.wait_for_selector(".vd-overlay")
        text = pg.inner_text(".vd-overlay")
        check("message names the file", "“old.pdf” was renamed, moved or deleted." in text, text)
        pg.get_by_role("button", name="Cancel").click()
        pg.wait_for_timeout(300)
        check("Cancel writes nothing", not old.exists() and not asked, (old.exists(), asked))
        pg.keyboard.press("Control+s")
        pg.wait_for_selector(".vd-overlay")
        pg.get_by_role("button", name="Save as…").click()
        pg.wait_for_timeout(800)
        check("Save as… asks where", len(asked) == 1 and not old.exists(), (asked, old.exists()))
        b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    print("FAILS:", fails if fails else "none")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
