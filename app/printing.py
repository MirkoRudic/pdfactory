"""Printing on Windows through GDI (pywin32). The app shows its own print window (UI4). The one Windows
window it opens on request is the printer driver's own settings ("Printer settings"): presets such as
sublimation paper and colour profiles exist only there."""
import io
import sys
import threading

import pymupdf as fitz

import applog
import pdfops

log = applog.get("print")
JOBS: dict[str, dict] = {}
DRIVER: dict = {}      # printer name -> DEVMODEW bytes chosen in the driver's own window (until PDFactory quits)


def available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import win32print  # noqa: F401
        return True
    except ImportError:
        return False


def printers() -> dict:
    if not available():
        return {"printers": [], "default": None}
    import win32print
    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    names = [p[2] for p in win32print.EnumPrinters(flags)]
    try:
        default = win32print.GetDefaultPrinter()
    except Exception:
        default = names[0] if names else None
    return {"printers": names, "default": default}


def _docprops():
    import ctypes
    from ctypes import wintypes
    f = ctypes.WinDLL("winspool.drv").DocumentPropertiesW
    f.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
    f.restype = ctypes.c_long
    return f


def properties(name: str, owner=None) -> bool:
    """Opens the printer driver's settings window (DocumentProperties with DM_IN_PROMPT), starting from what
    was chosen last time. OK keeps the result for the next prints on that printer. Returns True on OK.
    Through ctypes, not pywin32: win32print.DocumentProperties keeps the Python lock (GIL) while the window is
    open, so the whole app stopped - server, window and the driver window itself (L18050, workshop 08.12.2026).
    ctypes lets go of the lock during the call."""
    import ctypes
    import win32print
    h = win32print.OpenPrinter(name)
    try:
        f = _docprops()
        size = f(None, int(h), name, None, None, 0)
        if size <= 0:
            raise OSError(f"DocumentProperties size {size}")
        out = ctypes.create_string_buffer(max(size, len(DRIVER.get(name, b""))))
        old = DRIVER.get(name)
        inbuf = ctypes.create_string_buffer(old, len(old)) if old else None
        mode = 2 | 4 | (8 if inbuf else 0)          # DM_OUT_BUFFER | DM_IN_PROMPT | DM_IN_BUFFER
        ret = f(owner or None, int(h), name, out, inbuf, mode)
    finally:
        win32print.ClosePrinter(h)
    if ret == 1:                                   # IDOK
        DRIVER[name] = bytes(out.raw[:size])
        log.info("printer settings chosen for %s", name)
        return True
    return False


def _dc_from_devmode(name: str, dm: bytes):
    """HDC for the printer with the driver's own DEVMODE bytes (copies forced to 1: copies are printed by us)."""
    import ctypes
    import struct
    from ctypes import wintypes
    b = bytearray(dm)
    struct.pack_into("<h", b, 86, 1)                                  # dmCopies
    struct.pack_into("<I", b, 72, struct.unpack_from("<I", b, 72)[0] | 0x100)   # dmFields |= DM_COPIES
    buf = ctypes.create_string_buffer(bytes(b), len(b))
    g = ctypes.WinDLL("gdi32").CreateDCW
    g.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p]
    g.restype = ctypes.c_void_p
    hdc = g("WINSPOOL", name, None, buf)
    if not hdc:
        raise OSError("printer: CreateDC failed")
    return hdc


def start(job_id: str, doc: fitz.Document, opts: dict):
    JOBS[job_id] = {"state": "radi", "done": 0, "total": doc.page_count, "error": None}
    threading.Thread(target=_run, args=(job_id, doc, opts), name="stampa", daemon=True).start()


def _run(job_id, doc, o):
    j = JOBS[job_id]
    try:
        import win32con
        import win32gui
        import win32print
        import win32ui
        from PIL import Image, ImageWin
        name = o["printer"]
        own = name in DRIVER and o.get("driver")
        if own:                                     # the driver's own settings: colour, sides, paper come from there
            hdc_raw = _dc_from_devmode(name, DRIVER[name])
        else:
            h = win32print.OpenPrinter(name)
            try:
                dm = win32print.GetPrinter(h, 2)["pDevMode"]
            finally:
                win32print.ClosePrinter(h)
            if dm is not None:
                dm.Copies = 1
                dm.Color = 1 if o.get("gray") else 2                  # DMCOLOR_MONOCHROME / COLOR
                dm.Duplex = 2 if o.get("duplex") else 1               # DMDUP_VERTICAL (long edge) / SIMPLEX
                dm.Fields |= win32con.DM_COLOR | win32con.DM_DUPLEX | win32con.DM_COPIES
            hdc_raw = win32gui.CreateDC("WINSPOOL", name, dm)
        dc = win32ui.CreateDCFromHandle(hdc_raw)
        pw, ph = dc.GetDeviceCaps(win32con.HORZRES), dc.GetDeviceCaps(win32con.VERTRES)
        dpix, dpiy = dc.GetDeviceCaps(win32con.LOGPIXELSX), dc.GetDeviceCaps(win32con.LOGPIXELSY)
        offx, offy = dc.GetDeviceCaps(win32con.PHYSICALOFFSETX), dc.GetDeviceCaps(win32con.PHYSICALOFFSETY)
        copies = max(1, int(o.get("copies", 1)))
        j["total"] = doc.page_count * copies
        dc.StartDoc(o.get("title", "PDFactory"))
        for _ in range(copies):
            for page in doc:
                landscape_page = page.rect.width > page.rect.height
                landscape_paper = pw > ph
                rot = 90 if (landscape_page != landscape_paper and o.get("autorotate", True)) else 0
                render_dpi = min(300, max(dpix, dpiy))
                pix = page.get_pixmap(dpi=render_dpi, colorspace=fitz.csGRAY if o.get("gray") else fitz.csRGB, alpha=False)
                im = Image.open(io.BytesIO(pix.tobytes("png")))
                if rot:
                    im = im.rotate(90, expand=True)
                if o.get("fit", True):
                    k = min(pw / im.width, ph / im.height)
                    w, hgt = int(im.width * k), int(im.height * k)
                else:  # actual size: points -> printer pixels
                    w = int(im.width / render_dpi * dpix)
                    hgt = int(im.height / render_dpi * dpiy)
                x = (pw - w) // 2 if o.get("fit", True) else max(0, (pw - w) // 2)
                y = (ph - hgt) // 2 if o.get("fit", True) else max(0, (ph - hgt) // 2)
                dc.StartPage()
                ImageWin.Dib(im).draw(dc.GetHandleOutput(), (x, y, x + w, y + hgt))
                dc.EndPage()
                j["done"] += 1
        dc.EndDoc()
        dc.DeleteDC()
        j["state"] = "gotovo"
        log.info("printed %d pages on %s (offset %s,%s)", j["done"], name, offx, offy)
    except Exception as e:
        log.exception("print failed")
        j["state"] = "greška"
        j["error"] = "Printing failed. Check that the printer is on." if "printer" in str(e).lower() else \
            "Printing failed. Details are in the log."
    finally:
        pdfops.discard(doc)
