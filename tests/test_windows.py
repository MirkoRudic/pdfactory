"""Windows-only checks, run by GitHub Actions on windows-latest (.github/workflows/testovi.yml).

Covers what Linux tests cannot: registry and Windows calls, the printer driver path through ctypes, the crash
report machinery, quitting with .NET (pythonnet) loaded, and the real launcher: start with a PDF, health, quit.
Each check prints OK/FAIL; the script exits 1 if any failed. Nothing is printed on paper.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "tests"))
FAILS = []
try:
    sys.stdout.reconfigure(encoding="utf-8")        # report lines carry emoji; the CI console is cp1252
except Exception:
    pass  # older stream without reconfigure: emoji may print as ?


def check(name, fn):
    try:
        r = fn()
        print(f"OK    {name}" + (f": {r}" if r not in (None, True) else ""))
    except Exception as e:
        FAILS.append(name)
        print(f"FAIL  {name}: {type(e).__name__}: {e}")


def need(cond, msg):
    if not cond:
        raise AssertionError(msg)


# ---------------------------------------------------------------- printing (ctypes path, 0.6.21)
def printers():
    import win32print
    names = [p[2] for p in win32print.EnumPrinters(win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS)]
    need(names, "no printers on this machine")
    return names


def driver_devmode():
    """DocumentPropertiesW without the prompt: the same call properties() makes, minus the window."""
    import ctypes
    import win32print
    import printing
    name = printers()[0]
    h = win32print.OpenPrinter(name)
    try:
        f = printing._docprops()
        size = f(None, int(h), name, None, None, 0)
        need(size > 0, f"size {size}")
        out = ctypes.create_string_buffer(size)
        ret = f(None, int(h), name, out, None, 2)          # DM_OUT_BUFFER
        need(ret == 1, f"DocumentPropertiesW returned {ret}")
    finally:
        win32print.ClosePrinter(h)
    printing.DRIVER[name] = bytes(out.raw[:size])
    hdc = printing._dc_from_devmode(name, printing.DRIVER[name])
    need(hdc, "CreateDCW with the driver DEVMODE failed")
    import ctypes as c
    c.WinDLL("gdi32").DeleteDC(c.c_void_p(hdc))
    return f"{name}, DEVMODE {size} B"


def gil_free_while_native():
    """A ctypes call into Windows lets other Python threads run (pywin32's DocumentProperties did not)."""
    import ctypes
    ticks = []
    stop = threading.Event()

    def worker():
        while not stop.is_set():
            ticks.append(1)
            time.sleep(0.01)
    t = threading.Thread(target=worker, daemon=True)
    t.start()
    ctypes.windll.kernel32.Sleep(800)                       # native call, 0.8 s
    stop.set()
    need(len(ticks) > 20, f"other thread ran only {len(ticks)} times during the native call")
    return f"{len(ticks)} ticks"


# ---------------------------------------------------------------- winsetup
def open_with_helper_imports():
    """The Open-with dialog runs in its own process (0.6.14): that process must be able to import winsetup."""
    import winsetup
    code = "import sys; sys.path.insert(0, %r); import winsetup; sys.exit(0)" % str(ROOT / "app")
    r = subprocess.run([winsetup.pythonw(), "-c", code], timeout=60)
    need(r.returncode == 0, f"helper exit {r.returncode}")


def register_and_read_default():
    import winsetup
    winsetup.register()
    return f"default now: {winsetup.current_default()}"


def folder_dialog_builds():
    """Split asks for a folder: the dialog structure must build (TypeError in 0.6.30, workshop 16.12)."""
    import winsetup
    os.environ["VAJB_TEST_NO_DIALOG"] = "1"
    try:
        need(winsetup.ask_folder(None) is None, "unexpected folder")
    finally:
        os.environ.pop("VAJB_TEST_NO_DIALOG", None)


# ---------------------------------------------------------------- crashreport
def crashreport_cycle():
    import applog
    import crashreport as c
    d = Path(tempfile.mkdtemp())
    (d / "logs").mkdir()
    applog.setup(d / "logs", "pdfactory")
    sent = []
    c._call = lambda token, method, **p: (sent.append((method, p.get("text", ""))), {"message_id": 1})[1]
    c.init("PDFactory", "test", d, "pdfactory", lambda: {"token": "x", "chat": 1})
    down, when = c._windows_down_after(time.time() - 3600)   # must run (wevtutil) without error
    # a fresh CI machine has its own shutdown events in the log: the crash path is checked without them
    c._windows_down_after = lambda t: (False, None)
    (d / "crashreport").mkdir()
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    (d / "running.json").write_text(json.dumps({"pid": dead.pid, "started": time.time() - 120,
                                                "alive": time.time() - 60, "version": "test"}))
    c._check(c._read_marker())
    need(sent and "pad" in sent[-1][1], f"no crash report for a dead pid: {sent}")
    return f"event log read (down since 1 h: {down}), report: {sent[-1][1].splitlines()[0]}"


def hardexit_with_dotnet():
    """Quitting from another thread while .NET is loaded must not crash (access violation, laptop 09.12)."""
    code = ("import sys, threading, time; sys.path.insert(0, %r)\n"
            "import pythonnet; pythonnet.load('netfx'); import clr\n"
            "import hardexit\n"
            "threading.Thread(target=lambda: (time.sleep(0.5), hardexit.exit(0))).start()\n"
            "time.sleep(15); sys.exit(3)\n") % str(ROOT / "app")
    r = subprocess.run([sys.executable, "-X", "faulthandler", "-c", code], capture_output=True, text=True, timeout=60)
    need(r.returncode == 0, f"exit {r.returncode}: {r.stderr[-400:]}")


def webview2_window():
    """The app window's engine (WebView2 updates itself): a real window loads a page and runs its script."""
    code = ("import sys, tempfile, webview\n"
            "r = []\n"
            "w = webview.create_window('test', html='<p id=a>x</p>')\n"
            "def go():\n"
            "    w.events.loaded.wait(60)\n"
            "    r.append(w.evaluate_js('document.getElementById(\"a\").textContent + navigator.userAgent'))\n"
            "    w.destroy()\n"
            "webview.start(go, gui='edgechromium', private_mode=False, storage_path=tempfile.mkdtemp())\n"
            "print(r)\n"
            "sys.stdout.flush()\n"
            "import os; os._exit(0 if r and str(r[0]).startswith('x') else 4)\n")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    need(r.returncode == 0, f"exit {r.returncode}: {(r.stdout + r.stderr)[-500:]}")
    return r.stdout.strip()[-60:]


# ---------------------------------------------------------------- the real launcher
def launcher_end_to_end():
    from uitest import sample_pdf, free_port
    port = free_port()
    pdf = sample_pdf(Path(tempfile.mkdtemp()) / "win test.pdf", pages=2)
    env = {**os.environ, "PDFACTORY_PORT": str(port)}
    crash = ROOT / "data" / "logs" / "crash.log"
    before = crash.stat().st_size if crash.exists() else 0
    p = subprocess.Popen([sys.executable, str(ROOT / "PDFactory.pyw"), pdf], cwd=ROOT, env=env)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(120):
            try:
                with urllib.request.urlopen(base + "/health", timeout=1) as r:
                    h = json.loads(r.read())
                break
            except Exception:
                time.sleep(0.5)
        else:
            raise AssertionError("server did not answer /health in 60 s")
        need(h.get("app") == "pdfactory", h)
        time.sleep(3)
        req = urllib.request.Request(base + "/api/shutdown", data=b"{}", method="POST",
                                     headers={"Content-Type": "application/json", "Origin": base})
        urllib.request.urlopen(req, timeout=5).read()
        code = p.wait(timeout=40)
    finally:
        if p.poll() is None:
            p.kill()
            raise AssertionError("launcher did not quit in 40 s after /api/shutdown")
    after = crash.stat().st_size if crash.exists() else 0
    new = crash.read_text(encoding="utf-8", errors="replace")[before:] if after > before else ""
    bad = [l for l in new.splitlines() if l.strip() and not l.startswith("=== ")]
    need(not bad, "crash.log got: " + " | ".join(bad[:6]))
    return f"health ok, quit with exit {code}, crash.log clean"


if __name__ == "__main__":
    if sys.platform != "win32":
        print("skipped: Windows only")
        sys.exit(0)
    check("printers listed", printers)
    check("driver DEVMODE through ctypes + CreateDCW", driver_devmode)
    check("native call does not hold the GIL", gil_free_while_native)
    check("Open-with helper process imports winsetup", open_with_helper_imports)
    check("register as PDF program", register_and_read_default)
    check("folder dialog (Split) builds", folder_dialog_builds)
    check("crash report for a dead run", crashreport_cycle)
    check("quit with .NET loaded (hardexit)", hardexit_with_dotnet)
    check("WebView2 window loads a page", webview2_window)
    check("launcher: start with a PDF, health, quit", launcher_end_to_end)
    print("FAILS:", FAILS or "none")
    sys.exit(1 if FAILS else 0)
