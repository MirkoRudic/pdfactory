"""VAJB uitest 1.0 - shared checks for UI tests in a real browser (Playwright). RULES.md R10, R20.

Why: a menu opened from a dialog sat UNDER the dialog for weeks (PDFactory, list of printers: menu z-index 900,
dialog overlay 1000). Tests checked what a menu contains, never that it can be seen and clicked.

    from uitest import covered, serve, sample_pdf
    with serve("app.main:app", cwd=APP_DIR) as url:           # own uvicorn on a free port
        ...
        page.click("#bPrint"); page.click(".sel-btn")
        assert not covered(page, ".menu .mi"), covered(page, ".menu .mi")

covered(page, selector) -> list of descriptions of matching elements that are hidden or covered by something
else at their centre (document.elementFromPoint). Empty list = every element is visible and on top.

Windows-only parts (printers, default app, registry) are tested with fake answers from the server
(page.route), so a test on Linux still opens the dialog that a Windows user sees (QUALITY_ASSURANCE.md).
"""
import contextlib
import os
import socket
import subprocess
import sys
import time
import urllib.request

_JS = """(sel) => [...document.querySelectorAll(sel)].map((el, i) => {
  const r = el.getBoundingClientRect();
  const name = `${sel}[${i}] "${(el.textContent || "").trim().slice(0, 40)}"`;
  if (!r.width || !r.height) return name + " has no size";
  const x = r.left + r.width / 2, y = r.top + r.height / 2;
  if (x < 0 || y < 0 || x > innerWidth || y > innerHeight) return name + " is outside the window";
  const top = document.elementFromPoint(x, y);
  if (!top || !(top === el || el.contains(top))) {
    const t = top ? (top.id ? "#" + top.id : top.tagName.toLowerCase() + "." + [...top.classList].join(".")) : "nothing";
    return name + " is covered by " + t;
  }
  return null;
}).filter(Boolean)"""


def covered(page, selector: str) -> list:
    """Elements matching selector that a user could not see or click (hidden, outside, under something)."""
    return page.evaluate(_JS, selector)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def serve(app: str, cwd, env=None, timeout=30):
    """Starts `uvicorn <app>` on a free 127.0.0.1 port, yields its URL, stops it after the test."""
    port = free_port()
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", app, "--host", "127.0.0.1", "--port", str(port)],
                         cwd=str(cwd), env={**os.environ, **(env or {})},
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    try:
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                urllib.request.urlopen(url + "/", timeout=1)
                break
            except Exception:
                time.sleep(0.3)
        yield url
    finally:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()


def sample_pdf(path, pages=1) -> str:
    """A small PDF with text, for tests (PyMuPDF)."""
    import pymupdf
    d = pymupdf.open()
    for i in range(pages):
        d.new_page().insert_text((72, 72), f"Test page {i + 1}")
    d.save(str(path))
    return str(path)
