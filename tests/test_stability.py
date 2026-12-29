"""Findings of the endurance test (27-28.12.2026), server side: python tests/test_stability.py"""
import os
import shutil
import stat
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import pdfops  # noqa: E402
import pymupdf as fitz  # noqa: E402
import tempdir  # noqa: E402

W = Path(tempfile.mkdtemp())
tempdir.init(W / "tmp")
pdfops.init_session(W / "session")
fails = []


def check(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        fails.append(name)


def make(path, pages=3, word="Page"):
    d = fitz.open()
    for i in range(pages):
        d.new_page().insert_text((72, 72), f"{word} {i + 1}")
    d.save(str(path))
    d.close()
    return path


def items(s, order=None):
    return [{"src": s.id, "page": i, "rot": 0, "uid": f"u{i}"} for i in (order or range(s.doc.page_count))]


def save(s, target, order=None, objects=None, **kw):
    doc = pdfops.compose(items(s, order), objects)
    try:
        return pdfops.save_doc(doc, str(target), **kw)
    finally:
        pdfops.discard(doc)


def error_of(fn):
    try:
        fn()
    except pdfops.UserError as e:
        return str(e)
    return None


# 1. a big file is worked on from the disk (over 2 GB PyMuPDF crashed on a stream); here "big" starts at 1 byte
normal, pdfops.BIG = pdfops.BIG, 1
f = make(W / "big.pdf", 4)
s = pdfops.open_path(str(f))
check("big: opened from our copy, not from the original", s.file and s.file.parent == W / "session")
mark = {"u0": [{"type": "shape", "kind": "rect", "x": 50, "y": 50, "w": 80, "h": 40, "stroke": "#cc0000", "width": 2}]}
save(s, f, objects=mark)
d = fitz.open(f)
check("big: saved over the original", d.page_count == 4 and len(d[0].get_drawings()) == 1)
d.close()
save(s, W / "back.pdf", order=[3, 2, 1, 0])
d = fitz.open(W / "back.pdf")
check("big: pages in the new order", d[0].get_text().strip() == "Page 4")
d.close()
check("big: no temporary copy left", not list((W / "tmp").iterdir()), list((W / "tmp").iterdir()))
pdfops.SOURCES.pop(s.id).doc.close()
check("big: reopened after a restart", pdfops.get(s.id).doc.page_count == 4)
pdfops.close(s.id)
check("big: our copy is gone after closing", not s.file.exists())
(W / "text.pdf").write_bytes(b"not a pdf")
check("big: something else is refused", error_of(lambda: pdfops.open_path(str(W / "text.pdf"))) == "This is not a PDF file.")
check("big: nothing left of a refused file", not list((W / "session").iterdir()), list((W / "session").iterdir()))
pdfops.BIG = normal

# 2. long documents: joining identical objects made this 28 s
f = make(W / "long.pdf", 10000)
s = pdfops.open_path(str(f))
t0 = time.time()
save(s, W / "long2.pdf")
check("10,000 pages are saved in under 10 s", time.time() - t0 < 10, f"{time.time() - t0:.1f} s")
pdfops.close(s.id)

# 3. digital signature: noticed while it is whole, not after our Save
f = make(W / "sig.pdf")
raw = f.read_bytes()
body = b"\n<< /Type /Sig /ByteRange [0 AAAAAAAA BBBBBBBB CCCCCCCC] /Contents "
hole = b"<" + b"00" * 50 + b">"
a = len(raw) + len(body)
b = a + len(hole)
signed = raw + body + hole + b" >>\n"
signed = signed.replace(b"AAAAAAAA", b"%08d" % a).replace(b"BBBBBBBB", b"%08d" % b).replace(b"CCCCCCCC", b"%08d" % (len(signed) - b))
check("signature is seen", pdfops._signed_in(signed))
check("signature that no longer fits is not", not pdfops._signed_in(b"%" + signed))
check("ordinary file has none", not pdfops._signed_in(raw))
f.write_bytes(signed)
check("signature is seen in a file on the disk", pdfops._signed(f))

# 4. backups: per document, two in one second, a read-only original, a limit on all together
rez = W / "rezerva"
one, two = make(W / "one.pdf", word="One"), make(W / "two.pdf", word="Two")
s1, s2 = pdfops.open_path(str(one)), pdfops.open_path(str(two))
save(s2, two, backup_dir=rez, keep=3)
for _ in range(5):
    save(s1, one, backup_dir=rez, keep=3)
names = [p.name for p in rez.iterdir()]
check("backups: the last 3 of each document", sum("one.pdf" in n for n in names) == 3 and sum("two.pdf" in n for n in names) == 1, names)
old = rez / "2026-01-01_100000_one.pdf"
shutil.copyfile(one, old)
old.chmod(stat.S_IREAD)
one.chmod(stat.S_IREAD)
r = [error_of(lambda: save(s1, one, backup_dir=rez, keep=3)) for _ in range(2)]
one.chmod(stat.S_IREAD | stat.S_IWRITE)
check("backups: read-only file never gives an unknown error", all(x is None or "locked" in x for x in r), r)
save(s1, one, backup_dir=rez, keep=3)
check("backups: an old read-only one is removed", not old.exists())
check("backups: new ones are not read-only", all(os.access(p, os.W_OK) for p in rez.iterdir()))
pdfops.BACKUP_MAX = 1
save(s1, one, backup_dir=rez, keep=3)
names = [p.name for p in rez.iterdir()]
check("backups: over the limit the newest of each stays", len(names) == 2, names)

# 5. a save that fails leaves the original and nothing else
before = one.read_bytes()
n_rez = len(list(rez.iterdir()))
real = fitz.Document.save


def full(self, *a, **k):
    if not isinstance(a[0], str):
        return real(self, *a, **k)               # tobytes(): memory, not the disk
    Path(a[0]).write_bytes(b"half")
    raise fitz.mupdf.FzErrorSystem("cannot fwrite: No space left on device")


fitz.Document.save = full
msg = error_of(lambda: save(s1, one, backup_dir=rez))
fitz.Document.save = real
check("full disk: clear message", msg and "disk is full" in msg, msg)
check("full disk: original untouched, no .pfsave", one.read_bytes() == before and not list(W.glob("*.pfsave")))
replace = os.replace


def locked(a, b):
    raise PermissionError(13, "in use") if str(b).endswith("one.pdf") else replace(a, b)


os.replace = locked
msg = error_of(lambda: save(s1, one, backup_dir=rez))
os.replace = replace
check("locked file: message, no .pfsave, no extra backup",
      msg and "locked" in msg and not list(W.glob("*.pfsave")) and len(list(rez.iterdir())) == n_rez, msg)
left = W / "one.pdf.pfsave"
left.write_bytes(b"half")
pdfops.close(pdfops.open_path(str(one)).id)
check("fresh .pfsave of a running save stays", left.exists())
os.utime(left, (1, 1))
pdfops.close(pdfops.open_path(str(one)).id)
check(".pfsave left by a crash is removed on open", not left.exists())

# 6. a badly damaged PDF: Save either gives a file that opens or changes nothing
fitz.TOOLS.mupdf_display_errors(False)
raw = make(W / "whole.pdf", 6).read_bytes()
bad = W / "bad.pdf"
opened = broken = 0
for cut in range(40, 100, 2):
    data = raw[:len(raw) * cut // 100]
    bad.write_bytes(data)
    try:
        s = pdfops.open_path(str(bad))
    except pdfops.UserError:
        continue
    opened += 1
    if s.doc.page_count and error_of(lambda: save(s, bad)) is None:
        try:
            pdfops.close(pdfops.open_path(str(bad)).id)
        except pdfops.UserError:
            broken += 1
    elif bad.read_bytes() != data:
        broken += 1
    pdfops.close(s.id)
check("damaged PDFs: nothing saved that can't be opened", opened and not broken, f"{broken} of {opened}")

# 7. inserted images: on the disk, not in memory; gone after quitting
iid = pdfops.add_image(b"picture")
check("image is not kept in memory", not pdfops.IMAGES and pdfops.image_data(iid) == b"picture")
os.utime(W / "session" / f"img_{iid}", (1, 1))
os.utime(W / "session" / f"{s1.id}.pdf", (1, 1))
pdfops.drop_session()
check("after quitting old images are removed, open files stay",
      not (W / "session" / f"img_{iid}").exists() and (W / "session" / f"{s1.id}.pdf").exists())

for sid in list(pdfops.SOURCES):
    pdfops.close(sid)
shutil.rmtree(W, ignore_errors=True)
print("FAILS:", fails or "none")
sys.exit(1 if fails else 0)
