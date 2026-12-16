"""OCR in its own process (0.6.30). In the app's own threads Tesseract and the 300 dpi render held the Python lock:
a 15-page scan took 101 s and for that time pages and thumbnails stayed blank (workshop, 16.12.2026).

    pythonw -c "import sys; sys.path.insert(0, APP); import ocrworker; ocrworker.main()" PDF LANG TESSDATA PAGES
PAGES is "0,3,7". One JSON line per page on stdout: {"page", "w", "h", "words": [[x0, y0, x1, y1, text], ...]}
with word boxes in OCR page points (the caller scales to the page). Runs at below-normal priority.
"""
import json
import os
import sys
from pathlib import Path


def _site():
    """Installed copy: embedded Python reads site-packages only through site.addsitedir (as PDFactory.pyw does)."""
    sp = Path(sys.executable).parent / "Lib" / "site-packages"
    if sp.is_dir() and str(sp) not in sys.path:
        import site
        site.addsitedir(str(sp))


def _low_priority():
    if sys.platform == "win32":
        try:
            import ctypes
            k = ctypes.windll.kernel32
            k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)      # BELOW_NORMAL_PRIORITY_CLASS
        except Exception:
            pass  # normal priority is still correct, only less polite


def main():
    _site()
    _low_priority()
    import pymupdf as fitz
    path, lang, tessdata, pages = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    doc = fitz.open(path)
    for i in (int(x) for x in pages.split(",") if x):
        try:
            pix = doc[i].get_pixmap(dpi=300)                     # RGB: grayscale gives no text (measured)
            op = fitz.open("pdf", pix.pdfocr_tobytes(language=lang, tessdata=tessdata))[0]
            words = [[round(w[0], 2), round(w[1], 2), round(w[2], 2), round(w[3], 2), w[4]] for w in op.get_text("words")]
            out = {"page": i, "w": op.rect.width, "h": op.rect.height, "words": words}
        except Exception as e:
            out = {"page": i, "error": f"{type(e).__name__}: {e}"}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    os._exit(0)
