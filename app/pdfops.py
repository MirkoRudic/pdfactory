"""PDF work: sources (open files), rendering, text, composing a workspace into a new PDF, OCR.

Coordinates exchanged with the UI are DISPLAY points: the page as it is shown, with its rotation
applied, 1 unit = 1 pt, origin top-left. They are converted to PDF space with page.derotation_matrix.
"""
import atexit
import errno
import io
import json
import math
import mmap
import os
import sys
import re
import shutil
import stat
import threading
import time
import uuid
from pathlib import Path

import pymupdf as fitz

import applog
import fonts
import tempdir

log = applog.get("pdf")

SOURCES: dict[str, "Source"] = {}
IMAGES: dict[str, bytes] = {}
_lock = threading.RLock()
# Open files and inserted images are also kept in data/session, so a restarted server (update while the
# window is closed) still knows them by the same id and unsaved work isn't lost (QA 27.11.2026).
SESSION: Path | None = None
SESSION_DAYS = 7
USED_IMAGES: set[str] = set()     # inserted images read or added in this run (kept on disk, not in memory)
START = time.time()
# From this size on a PDF is opened from its copy on disk, not from memory: PyMuPDF crashes the whole process
# (access violation) on a stream over 2 GB, and smaller ones cost several times their size in memory (28.12.2026).
BIG = 512 * 2 ** 20


CLOSED: set[str] = set()     # closed in this run: never reloaded from a copy (a request still in flight)


def _sid(name: str) -> str:
    """Id a session file belongs to: <id>.pdf, <id>.json, img_<id>."""
    return name.split(".")[0].removeprefix("img_")


def init_session(folder):
    """At startup: remember the folder and drop what nobody used for SESSION_DAYS. A source's .pdf and .json go
    together, by the newer of the two (a .pdf without its .json can't be reopened)."""
    global SESSION
    SESSION = Path(folder)
    SESSION.mkdir(parents=True, exist_ok=True)
    atexit.register(touch_session)
    old = time.time() - SESSION_DAYS * 86400
    groups: dict[str, list[Path]] = {}
    for f in SESSION.iterdir():
        groups.setdefault(_sid(f.name), []).append(f)
    for sid, files in groups.items():
        try:
            names = {f.name for f in files}
            orphan = f"{sid}.pdf" in names and f"{sid}.json" not in names
            if orphan or max(f.stat().st_mtime for f in files) < old:
                for f in files:
                    f.unlink()
        except OSError:
            log.warning("session files not removed: %s", sid)


def touch_session():
    """Before the server stops: what is open now counts as used now (a server running for weeks keeps its work)."""
    if SESSION is None:
        return
    for sid in list(SOURCES) + [f"img_{i}" for i in list(USED_IMAGES)]:
        for name in (f"{sid}.pdf", f"{sid}.json") if not sid.startswith("img_") else (sid,):
            try:
                os.utime(SESSION / name)
            except OSError:
                pass  # copy not written (disk error was logged then): nothing to keep


def drop_session():
    """PDFactory was quit with X, so the window starts empty: copies from before this run have no use any more
    (inserted images piled up here for 7 days)."""
    if SESSION is None:
        return
    for f in SESSION.iterdir():
        try:
            if f.stat().st_mtime < START and _sid(f.name) not in SOURCES:
                f.unlink()
        except OSError:
            log.warning("session file not removed: %s", f.name)


def _keep(name: str, data: bytes) -> bool:
    if SESSION is None:
        return False
    tmp = SESSION / (name + ".part")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, SESSION / name)
        return True
    except OSError:
        log.exception("session copy not written: %s", name)
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass  # removed with the old session files
        return False


def _drop(name: str):
    if SESSION is not None:
        try:
            (SESSION / name).unlink(missing_ok=True)
        except OSError:
            log.warning("session copy not removed: %s", name)      # still being read: goes with the old ones


def image_data(iid: str) -> bytes | None:
    data = IMAGES.get(iid)
    if data is None and SESSION is not None and re.fullmatch(r"[0-9a-f]{10}", iid or ""):
        f = SESSION / f"img_{iid}"
        if f.exists():
            data = f.read_bytes()
            USED_IMAGES.add(iid)
    return data


def add_image(data: bytes) -> str:
    iid = uuid.uuid4().hex[:10]
    USED_IMAGES.add(iid)
    if not _keep(f"img_{iid}", data):
        IMAGES[iid] = data                       # no copy on disk: memory is the only place left
    return iid


class UserError(Exception):
    """Short message for the user (L4); details go to the log."""


class Source:
    def __init__(self, data: bytes | None, path: str | None, name: str, sid: str | None = None,
                 file: Path | None = None):
        """data: the PDF in memory; file: a big PDF, read from this copy of ours in data/session (see BIG)."""
        self.id = sid or uuid.uuid4().hex[:10]
        self.path = path
        self.name = name
        self.file = file
        self.signed = _signed(file) if file else _signed_in(data)
        self.doc = fitz.open(str(file), filetype="pdf") if file else fitz.open("pdf", data)
        if self.doc.needs_pass:
            self.doc.close()
            raise UserError("The PDF is password protected.")
        self.lock = threading.RLock()
        self.ocr = None  # progress dict while OCR runs
        self.ocr_proc = None  # ocrworker process while it runs (killed when the document closes)

    def info(self):
        pages = []
        for p in self.doc:
            r = p.rect
            pages.append({"w": round(r.width, 2), "h": round(r.height, 2), "rot": p.rotation,
                          "forms": bool(p.first_widget)})
        return {"id": self.id, "name": self.name, "path": self.path, "pages": pages, "signed": self.signed,
                "hasText": any(len(p.get_text("text").strip()) > 20 for p in self.doc),
                # a page with a picture and (almost) no text is a scan: recognized in the background
                "needsOcr": any(_needs_ocr(p) for p in self.doc)}


def _signed_in(buf) -> bool:
    """Does it carry a digital signature that still belongs to these bytes? /ByteRange [0 a b c] leaves out exactly
    the <signature>; after a rewrite (our Save) the hole is somewhere else and there is nothing left to lose."""
    for m in re.finditer(rb"/ByteRange\s*\[\s*0\s+(\d+)\s+(\d+)\s+(\d+)\s*\]", buf):
        a, b, c = (int(x) for x in m.groups())
        if 0 < a < b and b + c <= len(buf) and buf[a:a + 1] == b"<" and buf[b - 1:b] == b">":
            return True
    return False


def _signed(file: Path) -> bool:
    with open(file, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        return _signed_in(m)


def _needs_ocr(p) -> bool:
    """A scan: a picture and (almost) no visible text, and no invisible OCR layer yet. Counting all text
    re-recognized pages that already had a short OCR layer (one more layer on every open + save); counting
    none skipped scans with a printed header or page number (QA 27.11.2026)."""
    if not p.get_images():
        return False
    visible = invisible = 0
    for sp in p.get_texttrace():
        n = sum(1 for c in sp["chars"] if chr(c[0]).strip())
        if sp["type"] == 3:
            invisible += n
        else:
            visible += n
    return visible < 20 and invisible == 0


# ---------- opening ----------

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff", ".webp")
DAMAGED = "The PDF can't be opened (damaged file)."


def open_path(path: str) -> Source:
    p = Path(path)
    if not p.exists():
        raise UserError("The file doesn't exist.")
    _clean_leftover(p)
    if p.suffix.lower() not in IMAGE_EXT and p.stat().st_size >= BIG:
        return _add_big(lambda f: shutil.copyfile(p, f), p.stat().st_size, str(p), p.name)
    data = p.read_bytes()
    return _add(data, str(p), p.name)


def open_bytes(data: bytes, name: str) -> Source:
    if Path(name).suffix.lower() not in IMAGE_EXT and len(data) >= BIG:
        return _add_big(lambda f: f.write_bytes(data), len(data), None, name)
    return _add(data, None, name)


def _work_dir() -> Path:
    return SESSION or tempdir.root()


DISK_FULL = "The disk is full. Free some space and try again."


def _disk_full(e: Exception) -> bool:
    return getattr(e, "errno", 0) == errno.ENOSPC or "No space left" in str(e)     # Python's own / MuPDF's error


def _need_space(folder: Path, size: int):
    if shutil.disk_usage(folder).free < size * 1.05:
        raise UserError("There is not enough free disk space for a file this big.")


def _add_big(write, size: int, path, name) -> Source:
    sid = uuid.uuid4().hex[:10]
    f = _work_dir() / f"{sid}.pdf"
    _need_space(f.parent, size)
    try:
        write(f)
        with open(f, "rb") as h:
            if b"%PDF" not in h.read(1024):
                raise UserError("This is not a PDF file.")
        return _register(lambda: Source(None, path, name, sid=sid, file=f))
    except BaseException as e:
        f.unlink(missing_ok=True)
        if isinstance(e, OSError):
            log.exception("copy of a big file failed: %s", name)
            raise UserError("The file can't be read. Details are in the log.")
        raise


def _add(data: bytes, path, name) -> Source:
    if Path(name).suffix.lower() in IMAGE_EXT:
        data = image_to_pdf(data)
        name = Path(name).stem + ".pdf"
        path = None
    elif not data[:1024].lstrip().startswith(b"%PDF") and b"%PDF" not in data[:1024]:
        raise UserError("This is not a PDF file.")
    s = _register(lambda: Source(data, path, name))
    _keep(f"{s.id}.pdf", data)
    return s


def _register(make) -> Source:
    s = None
    try:
        s = make()
        for _ in s.doc:
            pass                                 # every page can be reached (a damaged page tree fails here)
    except UserError:
        raise
    except Exception:
        log.exception("open failed")
        if s:
            s.doc.close()
        raise UserError(DAMAGED)
    with _lock:
        SOURCES[s.id] = s
    _keep(f"{s.id}.json", json.dumps({"path": s.path, "name": s.name}).encode())
    log.info("open %s (%d pages) id=%s", s.path or s.name, s.doc.page_count, s.id)
    return s


def image_to_pdf(data: bytes) -> bytes:
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im.load()
    if im.mode not in ("RGB", "L"):
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[3])
        im = bg
    dpi = im.info.get("dpi", (150, 150))[0] or 150
    w, h = im.width * 72 / dpi, im.height * 72 / dpi
    buf = io.BytesIO()
    im.save(buf, "PNG" if im.mode == "L" else "JPEG", quality=92)
    d = fitz.open()
    pg = d.new_page(width=w, height=h)
    pg.insert_image(pg.rect, stream=buf.getvalue())
    return d.tobytes()


def get(src_id: str) -> Source:
    s = SOURCES.get(src_id) or _reload(src_id)
    if not s:
        raise UserError("The document is no longer open. Open it again.")
    return s


def _reload(src_id: str):
    """A source opened before the server restarted, from its session copy (same id)."""
    if SESSION is None or not re.fullmatch(r"[0-9a-f]{10}", src_id or ""):
        return None
    f = SESSION / f"{src_id}.pdf"
    with _lock:
        if src_id in SOURCES:
            return SOURCES[src_id]
        if src_id in CLOSED or not f.exists():
            return None
        try:
            meta = json.loads((SESSION / f"{src_id}.json").read_text(encoding="utf-8"))
            big = f.stat().st_size >= BIG
            s = Source(None if big else f.read_bytes(), meta.get("path"), meta.get("name") or "document.pdf",
                       sid=src_id, file=f if big else None)
        except Exception:
            log.exception("session copy not reopened: %s", src_id)
            return None
        SOURCES[src_id] = s
        for name in (f.name, f"{src_id}.json"):
            os.utime(SESSION / name)
    log.info("reopened after restart: %s id=%s", s.path or s.name, src_id)
    return s


def close(src_id: str):
    with _lock:
        s = SOURCES.pop(src_id, None)
        CLOSED.add(src_id)
    if s:
        p = s.ocr_proc
        if p and p.poll() is None:
            p.kill()                                 # no recognition left running for a closed file
            p.wait(10)                               # Windows deletes the copy only when nobody reads it
        with s.lock:
            s.doc.close()
    _drop(f"{src_id}.pdf")
    _drop(f"{src_id}.json")


# ---------- rendering & text ----------

def render(src_id: str, page: int, width_px: int, extra_rot: int = 0, gray=False) -> bytes:
    s = get(src_id)
    with s.lock:
        p = s.doc[page]
        rot = (p.rotation + extra_rot) % 360
        rect = p.rect if extra_rot % 180 == 0 else fitz.Rect(0, 0, p.rect.height, p.rect.width)
        zoom = max(0.05, min(8.0, width_px / rect.width))
        m = fitz.Matrix(zoom, zoom).prerotate(extra_rot)
        pix = p.get_pixmap(matrix=m, alpha=False, colorspace=fitz.csGRAY if gray else fitz.csRGB)
        return pix.tobytes("png")


def page_text(src_id: str, page: int):
    """Words (for selection/search) and spans (for 'fix text'), in display coordinates."""
    s = get(src_id)
    with s.lock:
        p = s.doc[page]
        rm = p.rotation_matrix
        words = []
        for w in p.get_text("words", sort=True):
            r = fitz.Rect(w[:4]) * rm
            words.append([round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2), w[4]])
        spans, lines = [], []
        d = p.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
        for b in d["blocks"]:
            for line in b.get("lines", []):
                ls = [sp for sp in line["spans"] if sp["text"].strip()]
                if ls:   # "fix text" works on a whole line: PDFs often split a line into many spans (fonts, edits)
                    main = max(ls, key=lambda sp: len(sp["text"].strip()))
                    r = fitz.Rect()
                    for sp in ls:
                        r |= fitz.Rect(sp["bbox"])
                    r = r * rm
                    c = main["color"]
                    dx, dy = line.get("dir", (1, 0))
                    vertical = (abs(dy) > abs(dx)) != (p.rotation % 180 == 90)   # runs top-to-bottom on screen
                    lines.append({"bbox": [round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2)],
                                  "vertical": vertical,
                                  "text": "".join(sp["text"] for sp in line["spans"]).strip(),
                                  "size": round(main["size"], 1), "font": fonts.match(main["font"]), "pdfFont": main["font"],
                                  "bold": bool(main["flags"] & 16) or "bold" in main["font"].lower(),
                                  "italic": bool(main["flags"] & 2) or "italic" in main["font"].lower(),
                                  "color": "#%06x" % c})
                for sp in line["spans"]:
                    if not sp["text"].strip():
                        continue
                    r = fitz.Rect(sp["bbox"]) * rm
                    c = sp["color"]
                    spans.append({"bbox": [round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2)],
                                  "text": sp["text"], "size": round(sp["size"], 1),
                                  "font": fonts.match(sp["font"]), "pdfFont": sp["font"],
                                  "bold": bool(sp["flags"] & 16) or "bold" in sp["font"].lower(),
                                  "italic": bool(sp["flags"] & 2) or "italic" in sp["font"].lower(),
                                  "color": "#%06x" % c})
        links = []                                   # clickable links of the page (read mode)
        for ln in p.get_links():
            r = fitz.Rect(ln["from"]) * rm
            box = [round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2)]
            if ln.get("kind") == fitz.LINK_URI and ln.get("uri"):
                links.append({"bbox": box, "uri": ln["uri"]})
            elif ln.get("kind") in (fitz.LINK_GOTO, fitz.LINK_NAMED) and ln.get("page", -1) >= 0:
                links.append({"bbox": box, "page": ln["page"]})
        return {"words": words, "spans": spans, "lines": lines, "links": links}


def ocr_rect(src_id: str, page: int, rect, lang: str, tessdata: str) -> str:
    """What the text in a rectangle LOOKS like (OCR of the rendered page). Used for 'fix text': many PDFs map
    their glyphs to wrong letters (č shown, 'c' extracted; 'ž' -> 'f'), so the extracted text can't be trusted."""
    s = get(src_id)
    with s.lock:
        p = s.doc[page]
        r = fitz.Rect(rect) * p.derotation_matrix
        r.normalize()
        r = (r + (-2, -2, 2, 2)) & p.rect
        pix = p.get_pixmap(dpi=300, clip=r)
    # a margin around the line helps Tesseract
    from PIL import Image
    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    big = Image.new("RGB", (pix.width + 80, pix.height + 80), "white")
    big.paste(im, (40, 40))
    buf = io.BytesIO()
    big.save(buf, "PNG")
    pm = fitz.Pixmap(buf.getvalue())
    pm.set_dpi(300, 300)
    d = fitz.open("pdf", pm.pdfocr_tobytes(language=lang, tessdata=tessdata))
    return " ".join(d[0].get_text("text").split())


def page_forms(src_id: str, page: int):
    s = get(src_id)
    out = []
    with s.lock:
        p = s.doc[page]
        rm = p.rotation_matrix
        for w in p.widgets() or []:
            r = w.rect * rm
            out.append({"name": w.field_name, "type": w.field_type_string, "value": w.field_value,
                        "options": w.choice_values or [], "on": w.on_state() if w.field_type in (2, 5) else None,
                        "rect": [round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2)]})
    return out


def search(src_id: str, q: str):
    s = get(src_id)
    hits = []
    with s.lock:
        for i, p in enumerate(s.doc):
            rm = p.rotation_matrix
            for r in p.search_for(q, quads=False):
                r = r * rm
                hits.append({"page": i, "rect": [round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2)]})
            if len(hits) > 2000:
                break
    return hits


# ---------- composing a workspace ----------

def _rgb(hexcol, default=(0, 0, 0)):
    if not hexcol:
        return None
    try:
        h = hexcol.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except (ValueError, AttributeError):
        return default


def _to_pdf(page, rect):
    r = fitz.Rect(rect) * page.derotation_matrix
    r.normalize()
    return r


def compose(items: list[dict], objects: dict | None = None, forms: dict | None = None) -> fitz.Document:
    """items: [{src, page, rot, uid}] -> new document with edits applied.
    objects: {uid: [object, ...]} in display coordinates of that item. forms: {uid: {field: value}}."""
    if not items:
        raise UserError("There are no pages.")
    objects, forms = objects or {}, forms or {}
    out = _pages(items)
    try:
        _changes(out, items, objects, forms)
    except BaseException:
        discard(out)
        raise
    return out


def _clone(s: Source) -> fitz.Document:
    """A copy to change. Of a big file on disk (its temporary file goes away with discard()), otherwise in memory."""
    if not s.file:
        return fitz.open("pdf", s.doc.tobytes())
    _need_space(tempdir.root(), s.file.stat().st_size)
    tmp = tempdir.file(".pdf", "compose")
    try:
        s.doc.save(str(tmp))
        out = fitz.open(str(tmp), filetype="pdf")
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    out.work_file = tmp
    return out


def discard(doc: fitz.Document):
    """Closes a document from compose() and removes its temporary file."""
    tmp = getattr(doc, "work_file", None)
    if not doc.is_closed:
        doc.close()
    if tmp:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            log.warning("temporary copy not removed: %s", tmp)     # data/tmp is emptied at the next start


def _pages(items: list[dict]) -> fitz.Document:
    """The pages of the workspace, without changes."""
    out = None
    try:
        out = _join(items)
        if out.page_count != len(items):
            raise ValueError(f"{out.page_count} pages instead of {len(items)}")
        return out
    except UserError:
        raise
    except Exception as e:
        log.exception("compose failed")
        if out is not None:
            discard(out)
        if _disk_full(e):
            raise UserError(DISK_FULL)
        raise UserError("This PDF is too damaged for that. The file on the disk was not changed.")


def _join(items: list[dict]) -> fitz.Document:
    first = items[0]["src"]
    identity = (all(it["src"] == first and it["page"] == i and not it.get("rot") for i, it in enumerate(items))
                and len(items) == get(first).doc.page_count)
    if identity:
        s = get(first)
        with s.lock:
            out = _clone(s)
    elif len({it["src"] for it in items}) == 1 and len({it["page"] for it in items}) == len(items):
        # pages of one file (deleted, reordered, rotated): select() keeps the outline, metadata and
        # internal links; page-by-page insert_pdf drops all three (QA 27.11.2026)
        s = get(first)
        with s.lock:
            out = _clone(s)
        out.select([it["page"] for it in items])
        for p, it in zip(out, items):
            if it.get("rot"):
                p.set_rotation((p.rotation + it["rot"]) % 360)
    else:
        out = fitz.open()
        with get(first).lock:
            meta = get(first).doc.metadata
        out.set_metadata({k: v for k, v in meta.items() if k not in ("format", "encryption") and v})
        for it in items:
            s = get(it["src"])
            with s.lock:
                out.insert_pdf(s.doc, from_page=it["page"], to_page=it["page"], annots=True, widgets=True)
            p = out[-1]
            if it.get("rot"):
                p.set_rotation((p.rotation + it["rot"]) % 360)
    return out


def _changes(out: fitz.Document, items: list[dict], objects: dict, forms: dict):
    # forms first (widgets live in PDF space and are not affected by redactions below)
    for i, it in enumerate(items):
        vals = forms.get(it.get("uid", ""))
        if vals:
            _apply_forms(out[i], vals)
    every = [o for objs in objects.values() for o in objs if o.get("type") == "image" and o.get("allPages")]
    first_new = out.xref_length()
    for i, it in enumerate(items):
        objs = [o for o in objects.get(it.get("uid", ""), []) if not (o.get("type") == "image" and o.get("allPages"))]
        _apply_objects(out[i], objs + every)
    _space_not_nbsp(out, first_new)


def _space_not_nbsp(doc, first_xref: int):
    """Text we added reads back with spaces, not non-breaking spaces. Fonts like Arial (Windows) draw both with
    one glyph; MuPDF's ToUnicode then maps that glyph to U+00A0, so copied text and words had "999\xa0RSD"
    (Windows CI, 10.12.2026). Only fonts embedded by this compose are touched."""
    for x in range(first_xref, doc.xref_length()):
        try:
            k = doc.xref_get_key(x, "ToUnicode")
            if k[0] != "xref":
                continue
            tx = int(k[1].split()[0])
            data = doc.xref_stream(tx)
            new = re.sub(rb"(<[0-9A-Fa-f]+>\s*)<00[Aa]0>", rb"\1<0020>", data)
            if new != data:
                doc.update_stream(tx, new)
        except Exception:
            log.exception("ToUnicode %s", x)


def _apply_forms(page, vals: dict):
    for w in page.widgets() or []:
        # a merged file with an already used field name gets it renamed by insert_pdf ("Text1 [13]")
        name = w.field_name if w.field_name in vals else re.sub(r" \[\d+\]$", "", w.field_name)
        if name in vals:
            v = vals[name]
            try:
                if w.field_type == 5 and isinstance(v, str):  # radio: the chosen option's on-state
                    # set /AS directly: field_value + update() leave every option of the group on
                    on = w.on_state()
                    doc = page.parent
                    doc.xref_set_key(w.xref, "AS", "/" + on if v == on else "/Off")
                    par = doc.xref_get_key(w.xref, "Parent")
                    if par[0] == "xref" and (v == on or v == "Off"):
                        doc.xref_set_key(int(par[1].split()[0]), "V", "/" + (on if v == on else "Off"))
                    continue
                elif w.field_type in (2, 5):  # checkbox (radio saved by an older version: True/False)
                    w.field_value = w.on_state() if v else "Off"
                else:
                    w.field_value = str(v)
                w.update()
            except Exception:
                log.exception("form field %s", w.field_name)


def _apply_objects(page, objs: list[dict]):
    # 1. text corrections: remove the old text first (only text, images and lines stay)
    fixes = [o for o in objs if o.get("type") == "fix"]
    for o in fixes:
        x0, y0, x1, y1 = o["orig"]
        inset = (y1 - y0) * 0.18      # line boxes overlap the lines above/below; don't take their letters
        page.add_redact_annot(_to_pdf(page, (x0, y0 + inset, x1, y1 - inset)), fill=False)
    if fixes:
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE)
    # 2. everything in drawing order
    for o in objs:
        t = o.get("type")
        try:
            if t in ("text", "fix"):
                _text(page, o)
            elif t == "image":
                _image(page, o)
            elif t == "shape":
                _shape(page, o)
            elif t == "mark":
                _mark(page, o)
        except UserError:
            raise
        except Exception:
            log.exception("object %s failed on page %s", t, page.number)
            raise UserError("One of the changes can't be written to the PDF. Details are in the log.")


def _css_font(o) -> tuple[str, fitz.Archive]:
    fam = o.get("font") or fonts.default_family()
    arch = fitz.Archive()
    faces, dirs = [], set()
    for key, weight, style in (("r", "normal", "normal"), ("b", "bold", "normal"),
                               ("i", "normal", "italic"), ("bi", "bold", "italic")):
        f = fonts.file_for(fam, key)
        if not f:
            continue
        d = str(Path(f).parent)
        if d not in dirs:
            arch.add(d)
            dirs.add(d)
        faces.append(f'@font-face{{font-family:"F";font-weight:{weight};font-style:{style};src:url("{Path(f).name}");}}')
    return "".join(faces), arch


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _text(page, o):
    text = o.get("text", "")
    if not text.strip():
        return
    faces, arch = _css_font(o)
    deco = " ".join(x for x, on in (("underline", o.get("underline")), ("line-through", o.get("strike"))) if on) or "none"
    css = (faces + "body{margin:0;padding:0}"
           f'p{{margin:0;padding:0;font-family:"F",sans-serif;font-size:{float(o.get("size", 12))}px;'
           f'line-height:{float(o.get("lineHeight", 1.2))};color:{o.get("color", "#000000")};'
           f'font-weight:{"bold" if o.get("bold") else "normal"};font-style:{"italic" if o.get("italic") else "normal"};'
           f'text-decoration:{deco};text-align:{o.get("align", "left")};white-space:pre-wrap;}}')
    html = "".join(f"<p>{_esc(line) or '&#160;'}</p>" for line in text.split("\n"))
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]
    if o.get("type") == "fix":
        # a corrected line stays one line: as wide as the new text needs (measured with the real font)
        css = css.replace("white-space:pre-wrap", "white-space:pre")
        f = fonts.file_for(o.get("font") or fonts.default_family(), "bi" if o.get("bold") and o.get("italic")
                           else "b" if o.get("bold") else "i" if o.get("italic") else "r")
        try:
            need = max(fitz.Font(fontfile=f).text_length(line, float(o.get("size", 12))) for line in text.split("\n"))
            w = max(w, need * 1.04 + 2)
        except Exception:
            log.exception("text width")
    disp_h = page.rect.height if page.rotation % 180 == 0 else page.rect.width
    bottom = disp_h
    for grow in (1.0, 1.15, 1.4, 2.0, None):
        hh = (bottom - y) if grow is None else h * grow
        rect = _to_pdf(page, (x, y, x + w * (1.02 if grow else 1), y + hh))
        spare, _ = page.insert_htmlbox(rect, html, css=css, archive=arch, rotate=page.rotation,
                                       scale_low=1 if grow else 0)
        if spare >= 0:
            return


def _image(page, o):
    from PIL import Image
    data = image_data(o.get("img", ""))
    if data is None:
        raise UserError("The image is no longer available. Insert it again.")
    im = Image.open(io.BytesIO(data))
    im.load()
    im = im.convert("RGBA")
    c = o.get("crop") or {}
    if any(c.get(k) for k in ("l", "t", "r", "b")):
        W, H = im.size
        box = (int(W * c.get("l", 0)), int(H * c.get("t", 0)), int(W * (1 - c.get("r", 0))), int(H * (1 - c.get("b", 0))))
        if box[2] > box[0] and box[3] > box[1]:
            im = im.crop(box)
    if o.get("flipH"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if o.get("flipV"):
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]
    ang = float(o.get("angle", 0)) % 360
    cx, cy = x + w / 2, y + h / 2
    if ang:
        im = im.rotate(-ang, expand=True, resample=Image.BICUBIC)
        a = math.radians(ang)
        bw = abs(w * math.cos(a)) + abs(h * math.sin(a))
        bh = abs(w * math.sin(a)) + abs(h * math.cos(a))
        x, y, w, h = cx - bw / 2, cy - bh / 2, bw, bh
    op = float(o.get("opacity", 1))
    if op < 1:
        alpha = im.split()[3].point(lambda v: int(v * op))
        im.putalpha(alpha)
    buf = io.BytesIO()
    if im.getextrema()[3][0] == 255:  # fully opaque: JPEG keeps files small for photos
        im.convert("RGB").save(buf, "JPEG", quality=90)
    else:
        im.save(buf, "PNG", optimize=True)
    page.insert_image(_to_pdf(page, (x, y, x + w, y + h)), stream=buf.getvalue(), keep_proportion=False,
                      rotate=page.rotation, overlay=not o.get("behind"))


def _shape(page, o):
    kind = o.get("kind", "rect")
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]
    dm = page.derotation_matrix
    sh = page.new_shape()
    stroke = _rgb(o.get("stroke"))
    fill = _rgb(o.get("fill")) if kind in ("rect", "ellipse") else None
    width = float(o.get("width", 2))
    if kind == "rect":
        sh.draw_rect(_to_pdf(page, (x, y, x + w, y + h)))
    elif kind == "ellipse":
        sh.draw_oval(_to_pdf(page, (x, y, x + w, y + h)))
    else:
        p1, p2 = fitz.Point(x, y), fitz.Point(x + w, y + h)
        sh.draw_line(p1 * dm, p2 * dm)
        if kind == "arrow":
            ang = math.atan2(p2.y - p1.y, p2.x - p1.x)
            ln = max(9, width * 4)
            for d in (0.45, -0.45):
                q = fitz.Point(p2.x - ln * math.cos(ang + d), p2.y - ln * math.sin(ang + d))
                sh.draw_line(p2 * dm, q * dm)
    op = float(o.get("opacity", 1))
    sh.finish(color=stroke, fill=fill, width=width if stroke else 0, stroke_opacity=op, fill_opacity=op,
              lineCap=1, lineJoin=1, closePath=kind in ("rect", "ellipse"))
    sh.commit(overlay=True)


def _mark(page, o):
    """Highlighter: translucent band over the text."""
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]
    sh = page.new_shape()
    sh.draw_rect(_to_pdf(page, (x, y, x + w, y + h)))
    sh.finish(color=None, fill=_rgb(o.get("color", "#ffd600")), fill_opacity=float(o.get("opacity", 0.4)), width=0)
    sh.commit(overlay=True)


# ---------- saving ----------

SAVING: set[str] = set()          # .pfsave files being written right now
BACKUP_MAX = 5 * 2 ** 30          # all backups together; the newest one of each document stays in any case


def _leftover(t: Path) -> Path:
    return t.with_name(t.name + ".pfsave")


def _clean_leftover(t: Path):
    """An unfinished save stays next to the document when the app or the computer is switched off in the middle."""
    tmp = _leftover(t)
    try:
        if str(tmp) not in SAVING and tmp.exists() and tmp.stat().st_mtime < START:
            tmp.unlink()
            log.info("unfinished save removed: %s", tmp)
    except OSError:
        log.warning("unfinished save not removed: %s", tmp)


def _back_up(t: Path, folder: Path) -> Path:
    """Copies the old version. Contents and time only: a read-only mark would stop the next backup and cleanup."""
    folder.mkdir(parents=True, exist_ok=True)
    when = time.strftime("%Y-%m-%d_%H%M%S")
    b, n = folder / f"{when}_{t.name}", 1
    while b.exists():
        n += 1
        b = folder / f"{when}-{n}_{t.name}"
    try:
        shutil.copyfile(t, b)
        st = t.stat()
        os.utime(b, (st.st_atime, st.st_mtime))
    except BaseException:
        b.unlink(missing_ok=True)
        raise
    return b


def _prune_backups(folder: Path, keep: int):
    """The last `keep` versions of each document, and no more than BACKUP_MAX together (the oldest go first)."""
    by_name: dict[str, list[Path]] = {}
    for f in sorted(folder.glob("*.pdf"), key=_backup_key):
        m = _BACKUP.fullmatch(f.name)
        if m:
            by_name.setdefault(m[3].lower(), []).append(f)
    drop = [f for files in by_name.values() for f in files[:-keep]]
    rest = sorted((f for files in by_name.values() for f in files[-keep:-1]), key=_backup_key)
    size = sum(f.stat().st_size for files in by_name.values() for f in files[-keep:])
    while rest and size > BACKUP_MAX:
        size -= rest[0].stat().st_size
        drop.append(rest.pop(0))
    for f in drop:
        try:
            f.chmod(stat.S_IWRITE | stat.S_IREAD)     # backups made before 0.6.34 can be read-only
            f.unlink()
        except OSError:
            log.warning("old backup not removed: %s", f.name)      # in use: goes at the next save


_BACKUP = re.compile(r"(\d{4}-\d\d-\d\d_\d{6})(?:-(\d+))?_(.+)", re.S)


def _backup_key(f: Path):
    m = _BACKUP.fullmatch(f.name)
    return (m[1], int(m[2] or 1)) if m else ("", 0)


def _write_checked(doc: fitz.Document, tmp: Path):
    """Writes the file and reads it back: a damaged PDF can turn into one that nobody opens (28.12.2026)."""
    # garbage=3 also joins identical objects, but compares each with each: 28 s for 10,000 pages instead of 0.1 s
    for garbage in (3 if doc.xref_length() <= 5000 else 2, 0):
        try:
            doc.save(str(tmp), garbage=garbage, deflate=True)
        except fitz.mupdf.FzErrorSystem:
            raise                                    # the disk, not the document
        except Exception:
            log.exception("save with garbage=%d", garbage)
            continue
        with open(tmp, "r+b") as f:
            os.fsync(f.fileno())                     # on the disk before it takes the place of the old file
        chk = None
        try:
            chk = fitz.open(str(tmp), filetype="pdf")
            if chk.page_count == doc.page_count and sum(1 for _ in chk) == doc.page_count:
                return
            log.warning("saved with garbage=%d: %d pages instead of %d", garbage, chk.page_count, doc.page_count)
        except Exception:
            log.exception("saved with garbage=%d can't be read", garbage)
        finally:
            if chk is not None:
                chk.close()
    raise UserError("This PDF is too damaged to be saved. The file on the disk was not changed.")


def save_doc(doc: fitz.Document, target: str, backup_dir: Path | None = None, keep=20):
    t = Path(target)
    if t.suffix.lower() != ".pdf":
        t = t.with_suffix(".pdf")
    tmp = _leftover(t)
    backup = None
    SAVING.add(str(tmp))
    try:
        _write_checked(doc, tmp)
        if backup_dir and t.exists():
            backup = _back_up(t, backup_dir)
        os.replace(tmp, t)
    except BaseException as e:
        for f in (tmp, backup):
            try:
                if f:
                    f.unlink(missing_ok=True)
            except OSError:
                log.warning("not removed after a failed save: %s", f)
        if isinstance(e, UserError) or not isinstance(e, Exception):
            raise
        log.exception("save failed %s", t)
        if isinstance(e, PermissionError):
            raise UserError("The file is open in another program or locked. Close it and try again.")
        if _disk_full(e):
            raise UserError(DISK_FULL)
        if "Permission denied" in str(e):
            raise UserError("PDFactory can't write to this folder. Use Save as… and choose another one.")
        raise UserError("Saving failed. Details are in the log.")
    finally:
        SAVING.discard(str(tmp))
    if backup:
        _prune_backups(backup_dir, keep)
    log.info("saved %s (%d pages, %d KB)", t, doc.page_count, t.stat().st_size // 1024)
    return str(t)


def parse_ranges(text: str, n: int) -> list[int]:
    """'sve' / '' -> all; '1-3, 5, 8-' -> 0-based page list."""
    t = (text or "").strip().lower()
    if t in ("", "sve", "sva", "all"):
        return list(range(n))
    out = []
    for part in re.split(r"[,;\s]+", t):
        if not part:
            continue
        m = re.fullmatch(r"(\d*)\s*-\s*(\d*)", part)
        if m:
            a = int(m.group(1) or 1)
            b = int(m.group(2) or n)
            out += list(range(max(1, a), min(n, b) + 1))
        elif part.isdigit() and 1 <= int(part) <= n:
            out.append(int(part))
        else:
            raise UserError(f"Can't read “{part}” in the page list.")
    return [p - 1 for p in out]


def n_up(doc: fitz.Document, per_sheet: int) -> fitz.Document:
    if per_sheet <= 1:
        return doc
    out = fitz.open()
    W, H = fitz.paper_size("a4-l")
    for i in range(0, doc.page_count, 2):
        sheet = out.new_page(width=W, height=H)
        for k in range(2):
            if i + k < doc.page_count:
                cell = fitz.Rect(k * W / 2 + 12, 12, (k + 1) * W / 2 - 12, H - 12)
                sheet.show_pdf_page(cell, doc, i + k, keep_proportion=True)
    return out


# ---------- OCR ----------

def find_tessdata(configured: str = "") -> str | None:
    """Folder with *.traineddata. PyMuPDF has Tesseract built in and only needs the language files."""
    cands = [configured, str(Path(__file__).resolve().parents[1] / "tessdata"), os.environ.get("TESSDATA_PREFIX", "")]
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", ""),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if base:
            cands.append(os.path.join(base, "Tesseract-OCR", "tessdata"))
    cands += ["/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tesseract-ocr/4.00/tessdata", "/usr/share/tessdata"]
    exe = shutil.which("tesseract")
    if exe:
        cands.append(str(Path(exe).resolve().parent / "tessdata"))
    for c in cands:
        if c and Path(c).is_dir() and any(Path(c).glob("*.traineddata")):
            return str(Path(c))
    # other VAJB apps may carry their own copy (searched two levels deep)
    vajb = Path(__file__).resolve().parents[2]
    for p in list(vajb.glob("*/tessdata")) + list(vajb.glob("*/*/tessdata")) + list(vajb.glob("*/*/*/tessdata")):
        if any(p.glob("*.traineddata")):
            return str(p)
    return None


def tess_langs(tessdata: str | None) -> list[str]:
    if not tessdata:
        return []
    return sorted(p.stem for p in Path(tessdata).glob("*.traineddata") if p.stem != "osd")


def _looks_like_text(words) -> bool:
    """Drawings and photos give Tesseract "words" like |, ~, il, Wh: such a page gets no text layer."""
    real = [w[4] for w in words if len(w[4]) >= 3 and sum(ch.isalpha() for ch in w[4]) >= 0.7 * len(w[4])]
    return len(real) >= 1 and len(real) >= 0.5 * len(words)


def _ocr_pages(s, pages, lang, tessdata):
    """Yields (page, ocr_w, ocr_h, words) from ocrworker in its own process (see ocrworker.py)."""
    import json
    import subprocess
    import tempfile
    src = SESSION / f"{s.id}.pdf" if SESSION else None
    tmp = None
    if not (src and src.exists()):
        with s.lock:
            data = s.doc.tobytes()
        fd, tmp = tempfile.mkstemp(suffix=".pdf", dir=str(SESSION) if SESSION else None)
        os.write(fd, data)
        os.close(fd)
        src = Path(tmp)
    exe = Path(sys.executable)
    if exe.stem.lower() not in ("python", "pythonw") and (exe.parent / "pythonw.exe").exists():
        exe = exe.parent / "pythonw.exe"              # PDFactory.exe copy: run the plain interpreter
    code = "import sys; sys.path.insert(0, %r); import ocrworker; ocrworker.main()" % str(Path(__file__).resolve().parent)
    p = subprocess.Popen([str(exe), "-c", code, str(src), lang, tessdata, ",".join(map(str, pages))],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                         creationflags=0x08000000 if sys.platform == "win32" else 0)
    s.ocr_proc = p
    try:
        for line in p.stdout:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("error"):
                log.warning("ocr page %s: %s", r.get("page"), r["error"])
                yield r["page"], 1, 1, []
            else:
                yield r["page"], r["w"], r["h"], r["words"]
        p.wait(timeout=30)
    finally:
        if p.poll() is None:
            p.kill()
        s.ocr_proc = None
        if tmp:
            Path(tmp).unlink(missing_ok=True)


def ocr_source(src_id: str, lang: str, tessdata: str, fontfile: str | None):
    """Adds an invisible text layer to scanned pages. Recognition runs in its own process (ocrworker), so the app
    keeps rendering at full speed; only inserting the words takes the page lock. Progress in s.ocr."""
    s = get(src_id)
    if s.ocr and s.ocr.get("state") == "radi":
        return
    s.ocr = {"done": 0, "total": s.doc.page_count, "state": "radi", "added": 0}
    t0 = last = time.time()
    try:
        with s.lock:
            # only pages without any text: a page with an OCR layer from an earlier save is not recognized again
            todo = [i for i in range(s.doc.page_count) if _needs_ocr(s.doc[i])]
        s.ocr["done"] = s.doc.page_count - len(todo)
        for i, ow, oh, words in _ocr_pages(s, todo, lang, tessdata):
            if s.id not in SOURCES:                        # closed meanwhile
                break
            if words and _looks_like_text(words):
                with s.lock:
                    p = s.doc[i]
                    prect = p.rect
                    sx, sy = prect.width / ow, prect.height / oh
                    rm_inv = p.derotation_matrix
                    for w in words:
                        r = fitz.Rect(w[0] * sx, w[1] * sy, w[2] * sx, w[3] * sy)  # display space
                        txt = w[4] + " "
                        fs = max(3.0, r.height * 0.82)
                        # baseline-left corner of the word in display space -> PDF space
                        pt = fitz.Point(r.x0, r.y1 - r.height * 0.18) * rm_inv
                        kw = {"fontfile": fontfile, "fontname": "ocrf"} if fontfile else {"fontname": "helv"}
                        try:
                            tl = fitz.get_text_length(txt, fontname="helv", fontsize=fs)
                            morph = None
                            if tl > 0:
                                k = r.width / tl
                                # morph works in PDF space: on a /Rotate 90/270 page the word runs along y
                                mk = fitz.Matrix(1, k) if p.rotation % 180 else fitz.Matrix(k, 1)
                                morph = (pt, mk) if 0.2 < k < 5 else None
                            p.insert_text(pt, txt, fontsize=fs, render_mode=3, rotate=p.rotation, morph=morph, **kw)
                        except Exception:
                            p.insert_text(pt, txt, fontsize=fs, render_mode=3, rotate=p.rotation, **kw)
                s.ocr["added"] += 1
            elif words:
                log.info("ocr %s page %d: no real words (drawing or photo), no text layer", s.name, i + 1)
            s.ocr["done"] += 1
            if time.time() - last > 60:
                log.info("ocr %s: %d/%d", s.name, s.ocr["done"], s.doc.page_count)
                last = time.time()
        s.ocr["state"] = "gotovo"
        if s.ocr["added"]:
            with _lock, s.lock:
                if s.id in SOURCES:                      # closed meanwhile: no copy left behind
                    if not s.file:                       # the text layer survives a restart too
                        _keep(f"{s.id}.pdf", s.doc.tobytes())
                    elif s.doc.can_save_incrementally():
                        s.doc.saveIncr()                 # the document is that copy: added to its end
        log.info("ocr %s done: %d pages got text (%d s)", s.name, s.ocr["added"], int(time.time() - t0))
    except Exception:
        log.exception("ocr failed %s", s.name)
        s.ocr["state"] = "greška"
