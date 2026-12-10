"""VAJB uitest 1.1 - shared checks for UI tests in a real browser (Playwright). RULES.md R10, R20.

Why: a menu opened from a dialog sat UNDER the dialog for weeks (PDFactory, list of printers: menu z-index 900,
dialog overlay 1000). Tests checked what a menu contains, never that it can be seen and clicked.

    from uitest import covered, serve, sample_pdf
    with serve("app.main:app", cwd=APP_DIR) as url:           # own uvicorn on a free port
        ...
        page.click("#bPrint"); page.click(".sel-btn")
        assert not covered(page, ".menu .mi"), covered(page, ".menu .mi")

covered(page, selector) -> list of descriptions of matching elements that are hidden or covered by something
else at their centre (document.elementFromPoint). Empty list = every element is visible and on top.

cramped(page, scope="body") -> list of visible buttons and fields whose text is closer than 6 px to their own left or
right edge (UI15 "ništa se ne dodiruje"). 1.1 (10.12.2026): PDFactory's printer button had padding 0 from a general
`.row button {padding:0}` for six weeks - QA read the CSS rule, nobody measured the button.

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


_CRAMPED = """(scope) => {
  const out = [];
  for (const el of document.querySelectorAll(scope + " button, " + scope + " input:not([type=range]):not([type=checkbox]), " + scope + " select")) {
    if (!el.offsetParent) continue;
    const r = el.getBoundingClientRect(); if (r.width < 48) continue;          // icon-only squares are not text boxes
    const rg = document.createRange(); let tl = null, tr = null;
    if (el.tagName === "INPUT" || el.tagName === "SELECT") {
      const cs = getComputedStyle(el), bl = parseFloat(cs.borderLeftWidth) || 0;
      const pl = parseFloat(cs.paddingLeft) + bl, pr = parseFloat(cs.paddingRight) + bl;
      if (cs.borderLeftStyle !== "none" && bl > 0 && (pl < 6 || pr < 6)) out.push(`${el.tagName.toLowerCase()} "${el.placeholder || el.value}" padding ${pl}/${pr} px`);
      continue;
    }
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      if (!n.textContent.trim()) continue;
      rg.selectNodeContents(n);
      for (const q of rg.getClientRects()) { tl = tl === null ? q.left : Math.min(tl, q.left); tr = tr === null ? q.right : Math.max(tr, q.right); }
    }
    if (tl === null) continue;
    const cs = getComputedStyle(el);
    const boxed = cs.borderLeftStyle !== "none" && parseFloat(cs.borderLeftWidth) > 0 || cs.backgroundColor !== "rgba(0, 0, 0, 0)";
    if (!boxed) continue;                                                       // plain text links have no edge to touch
    const l = tl - r.left, rr = r.right - tr;
    if (l < 6 || rr < 6) out.push(`button "${el.textContent.trim().slice(0, 30)}" text ${Math.round(l)} px / ${Math.round(rr)} px from its edges`);
  }
  return out;
}"""


def cramped(page, scope: str = "body") -> list:
    """Buttons and fields whose text (almost) touches their own edge (UI15). Empty list = all have air."""
    return page.evaluate(_CRAMPED, scope)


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
