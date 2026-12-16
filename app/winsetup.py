"""Windows integration: desktop shortcut, start with Windows, PDF file association, file dialogs.
Everything is per-user (HKCU), no admin rights needed."""
import os
import subprocess
import sys
import threading
from pathlib import Path

import applog

log = applog.get("windows")
APP_DIR = Path(__file__).resolve().parents[1]
LAUNCHER = APP_DIR / "PDFactory.pyw"
NAME = "PDFactory"            # shown everywhere in Windows
ICON = APP_DIR / "assets" / "pdfactory.ico"          # the program
FILE_ICON = APP_DIR / "assets" / "pdf_file.ico"     # .pdf files in Explorer
PROGID = "PDFactory.PDF"
NOWIN = 0x08000000
WIN = sys.platform == "win32"


def pythonw() -> str:
    exe = Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    return str(w if w.exists() else exe)


_exe_lock = threading.Lock()


INSTALLED = (APP_DIR / "python" / "PDFactory.exe").exists()   # installed by PDFactory-Setup.exe (own Python inside)


def app_exe() -> str:
    if INSTALLED:                  # built with our icon and name at packaging time
        return str(APP_DIR / "python" / "PDFactory.exe")
    with _exe_lock:        # launcher threads call this at the same time (measured: EndUpdateResource error 110)
        return _app_exe()


def _app_exe() -> str:
    """PDFactory.exe = copy of the venv's pythonw.exe with our icon. Windows shows the program's
    name and icon from the .exe, so with pythonw.exe it says 'Python' in Default apps and Task Manager.
    Falls back to pythonw.exe when the copy can't be made or doesn't start the venv."""
    if not WIN:
        return pythonw()
    src = Path(pythonw())
    dst = src.with_name("PDFactory.exe")
    ok_flag = dst.with_suffix(".ok")
    try:
        stamp = f"{src.stat().st_size}:{src.stat().st_mtime_ns}:{ICON.stat().st_mtime_ns}"
        if dst.exists() and ok_flag.exists() and ok_flag.read_text() == stamp:
            return str(dst)
        tmp = dst.with_suffix(".new.exe")
        import shutil
        shutil.copy2(src, tmp)
        _set_exe_icon(tmp, ICON)
        r = subprocess.run([str(tmp), "-c", "import sys,pymupdf;print('PREFIX=' + sys.prefix)"], capture_output=True,
                           text=True, timeout=60, creationflags=NOWIN)
        # libraries may print warnings on stdout (PyMuPDF: "fitz API is deprecated"): only the marked line counts
        prefix = next((l[7:] for l in (r.stdout or "").splitlines() if l.startswith("PREFIX=")), "").strip()
        if r.returncode or Path(prefix).resolve() != src.parents[1].resolve():
            log.warning("PDFactory.exe does not start the venv (rc=%s, %s %s)", r.returncode, prefix, r.stderr[-200:])
            tmp.unlink(missing_ok=True)
            return str(src)
        old = dst.with_name("PDFactory.old.exe")
        try:
            old.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            if dst.exists():
                os.replace(dst, old)     # a running .exe can't be overwritten, but it can be renamed
            os.replace(tmp, dst)
        except OSError:
            tmp.unlink(missing_ok=True)
            log.warning("PDFactory.exe in use, icon updated on next start")
            return str(dst) if dst.exists() else str(src)
        ok_flag.write_text(stamp)
        log.info("PDFactory.exe ready")
        return str(dst)
    except Exception:
        log.exception("PDFactory.exe not made")
        return str(dst) if dst.exists() else str(src)


def _set_exe_icon(exe: Path, ico: Path):
    """Replaces the icon group of an .exe with the icons from an .ico (pywin32 resource API)."""
    import struct
    import win32api
    import win32con
    data = ico.read_bytes()
    _, _, count = struct.unpack_from("<HHH", data, 0)
    entries = [struct.unpack_from("<BBBBHHII", data, 6 + 16 * i) for i in range(count)]
    mod = win32api.LoadLibraryEx(str(exe), 0, 0x2)  # LOAD_LIBRARY_AS_DATAFILE
    try:
        groups = win32api.EnumResourceNames(mod, win32con.RT_GROUP_ICON) or [1]
        langs = win32api.EnumResourceLanguages(mod, win32con.RT_GROUP_ICON, groups[0]) or [1033]
    finally:
        win32api.FreeLibrary(mod)
    h = win32api.BeginUpdateResource(str(exe), False)
    grp = struct.pack("<HHH", 0, 1, count)
    for i, (w, hh, colors, res, planes, bits, size, off) in enumerate(entries):
        rid = 200 + i
        win32api.UpdateResource(h, win32con.RT_ICON, rid, data[off:off + size], langs[0])
        grp += struct.pack("<BBBBHHIH", w, hh, colors, res, planes, bits, size, rid)
    win32api.UpdateResource(h, win32con.RT_GROUP_ICON, groups[0], grp, langs[0])
    win32api.EndUpdateResource(h, False)


def _ps(script: str) -> bool:
    """Runs a PowerShell script from a file in data/tmp (quotes in -Command get mangled by Windows)."""
    import tempdir
    f = tempdir.file(".ps1", "ps")
    f.write_text(script, encoding="utf-8-sig")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(f)],
                           capture_output=True, text=True, creationflags=NOWIN, timeout=60)
    finally:
        f.unlink(missing_ok=True)
    if r.returncode:
        log.error("powershell: %s", (r.stderr or r.stdout)[-400:])
    return r.returncode == 0


def _psq(v) -> str:
    """Text for a PowerShell single-quoted string. PowerShell also ends such a string at ‘ ’ ‚ ‛, not only
    at ' (a folder like "Mirko’s files" broke the shortcut script), so every one of them is doubled."""
    return "".join(c * 2 if c in "'\u2018\u2019\u201a\u201b" else c for c in str(v))


def _shortcut(lnk: Path, args: str = ""):
    q = _psq
    s = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{q(lnk)}')\n"
         f"$s.TargetPath = '{q(app_exe())}'\n"
         f"$s.Arguments = '\"{q(LAUNCHER)}\" {q(args)}'\n"
         f"$s.WorkingDirectory = '{q(APP_DIR)}'\n"
         f"$s.IconLocation = '{q(ICON)},0'\n"
         f"$s.Description = 'PDFactory'\n"
         "$s.Save()\n")
    return _ps(s)


def _desktop() -> Path:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
    except OSError:
        return Path.home() / "Desktop"


def _startup_dir() -> Path:
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def desktop_shortcut():
    """P1: one shortcut on the Desktop."""
    d = _desktop()
    ok = _shortcut(d / "PDFactory.lnk")
    log.info("desktop shortcut: %s", ok)
    return ok


def autostart_enabled() -> bool:
    return WIN and (_startup_dir() / "PDFactory.lnk").exists()


def set_autostart(on: bool):
    if not WIN:
        return False
    lnk = _startup_dir() / "PDFactory.lnk"
    if on:
        return _shortcut(lnk, "--tiho")
    lnk.unlink(missing_ok=True)
    return True


def _user_choice() -> str:
    """The user's choice as Windows stored it (registry). AssocQueryString falls back to OpenWithProgids when that
    ProgID is gone, so after removing the first name it reported PDFactory while Windows reset the choice to Acrobat
    (measured 24.11.2026)."""
    import winreg
    for sub in ("UserChoiceLatest\\ProgId", "UserChoiceLatest", "UserChoice"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _FILEEXTS + "\\" + sub) as k:
                v = winreg.QueryValueEx(k, "ProgId")[0]
                if v:
                    return v
        except OSError:
            pass
    return ""


def remove_first_name():
    """Everything the app wrote in Windows under its first name (PDFabrika, until 0.3.9) is removed. If that name was
    the default PDF app, the app asks once to choose PDFactory (Windows ties the choice to the ProgID)."""
    if not WIN:
        return
    import winreg
    C = winreg.HKEY_CURRENT_USER
    old = "PDFabrika"
    try:
        winreg.OpenKey(C, rf"Software\Classes\{old}.PDF").Close()
    except OSError:
        return                                 # nothing left
    if _user_choice() == f"{old}.PDF" or current_default() == f"{old}.PDF":
        (APP_DIR / "data").mkdir(exist_ok=True)
        (APP_DIR / "data" / "ask_default").write_text("1", encoding="utf-8")

    def rmtree(path):
        try:
            with winreg.OpenKey(C, path) as k:
                subs, i = [], 0
                while True:
                    try:
                        subs.append(winreg.EnumKey(k, i))
                        i += 1
                    except OSError:
                        break
            for sub in subs:
                rmtree(path + "\\" + sub)
            winreg.DeleteKey(C, path)
        except OSError:
            pass
    for path in (rf"Software\Classes\{old}.PDF", rf"Software\{old}", rf"Software\Classes\Applications\{old}.exe",
                 rf"Software\Classes\Applications\{old}.pyw"):
        rmtree(path)
    for path, name in ((r"Software\Classes\.pdf\OpenWithProgids", f"{old}.PDF"), (r"Software\RegisteredApplications", old)):
        try:
            with winreg.OpenKey(C, path, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, name)
        except OSError:
            pass
    for lnk in (_desktop() / f"{old}.lnk", _startup_dir() / f"{old}.lnk"):
        lnk.unlink(missing_ok=True)
    for f in ("PDFabrika.exe", "PDFabrika.ok", "PDFabrika.old.exe"):
        try:
            (Path(pythonw()).parent / f).unlink(missing_ok=True)
        except OSError:
            pass
    log.info("first name removed from Windows")


def register():
    """Registers PDFactory as a PDF program so it is offered in Windows 'Default apps'."""
    if not WIN:
        return False
    import winreg
    exe = app_exe()
    cmd = f'"{exe}" "{LAUNCHER}" "%1"'
    C = winreg.HKEY_CURRENT_USER

    def put(path, name, value):
        with winreg.CreateKey(C, path) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
    base = rf"Software\Classes\{PROGID}"
    put(base, "", "PDF document")
    put(base + r"\DefaultIcon", "", f"{FILE_ICON},0")
    put(base + r"\shell\open\command", "", cmd)
    put(base + r"\shell\open", "FriendlyAppName", NAME)
    put(base + r"\Application", "ApplicationName", NAME)
    put(base + r"\Application", "ApplicationIcon", f"{ICON},0")
    put(base + r"\Application", "ApplicationCompany", "VAJB")
    # name Windows shows for the program file (otherwise 'Python' from pythonw.exe)
    mui = r"Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache"
    for e in {exe, pythonw()}:
        put(mui, e + ".FriendlyAppName", NAME)
        put(mui, e + ".ApplicationCompany", "VAJB")
    put(r"Software\Classes\.pdf\OpenWithProgids", PROGID, "")
    if Path(exe).name == "PDFactory.exe":     # never on pythonw.exe: that key is shared by every Python app
        app = r"Software\Classes\Applications\PDFactory.exe"
        put(app, "FriendlyAppName", NAME)
        put(app + r"\shell\open\command", "", cmd)
        put(app + r"\SupportedTypes", ".pdf", "")
    cap = r"Software\PDFactory\Capabilities"
    put(cap, "ApplicationName", NAME)
    put(cap, "ApplicationDescription", "Read and edit PDF files")
    put(cap, "ApplicationIcon", f"{ICON},0")
    put(cap + r"\FileAssociations", ".pdf", PROGID)
    put(r"Software\RegisteredApplications", "PDFactory", cap)
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED
    except Exception:
        pass
    log.info("registered as PDF program")
    return True


_FILEEXTS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.pdf"


def current_default() -> str:
    """ProgId Windows really uses for .pdf. Asked from the shell (AssocQueryString), which knows every
    Windows 11 variant; the registry (UserChoiceLatest\\ProgId, UserChoiceLatest, UserChoice) is the fallback."""
    if not WIN:
        return ""
    try:
        import ctypes
        from ctypes import wintypes
        f = ctypes.windll.shlwapi.AssocQueryStringW
        f.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        n = wintypes.DWORD(512)
        buf = ctypes.create_unicode_buffer(512)
        if f(0, 20, ".pdf", None, buf, ctypes.byref(n)) == 0 and buf.value:   # ASSOCSTR_PROGID
            return buf.value
    except Exception:
        log.exception("AssocQueryString")
    import winreg
    for sub, name in (("UserChoiceLatest\\ProgId", "ProgId"), ("UserChoiceLatest", "ProgId"), ("UserChoice", "ProgId")):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _FILEEXTS + "\\" + sub) as k:
                v = winreg.QueryValueEx(k, name)[0]
                if v:
                    return v
        except OSError:
            pass
    return ""


def keep_adobe_off():
    """PDFactory is the default: Adobe Acrobat / Reader must not take .pdf back when it starts or updates.
    Adobe's own switch (helpx.adobe.com/acrobat/kb/disable-prompt-to-make-acrobat-my-default.html):
    HKCU\\Software\\Adobe\\<product>\\<version>\\AVAlert\\cCheckbox, DWORD iAppDoNotTakePDFOwnershipAtLaunch = 1
    (on Windows 10 also ...Win10). Measured 3.12.2026: the workshop computer had .pdf back in Acrobat."""
    if not WIN:
        return []
    import winreg
    done = []
    for product in ("Acrobat Reader", "Adobe Acrobat"):
        try:
            pk = winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Adobe\{product}")
        except OSError:
            continue
        with pk:
            versions, i = [], 0
            while True:
                try:
                    versions.append(winreg.EnumKey(pk, i))
                except OSError:
                    break
                i += 1
        for v in versions:
            path = rf"Software\Adobe\{product}\{v}\AVAlert\cCheckbox"
            try:
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
                    for name in ("iAppDoNotTakePDFOwnershipAtLaunch", "iAppDoNotTakePDFOwnershipAtLaunchWin10"):
                        try:
                            cur = winreg.QueryValueEx(k, name)[0]
                        except OSError:
                            cur = None
                        if cur != 1:
                            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, 1)
                            done.append(f"{product} {v} {name}")
            except OSError as e:
                log.warning("Adobe %s %s: %s", product, v, e)
    if done:
        log.info("Adobe will not take .pdf back: %s", ", ".join(done))
    return done


def is_default() -> bool:
    cur = current_default()
    ok = cur == PROGID or "pdfactory" in cur.lower()   # also "Applications\\PDFactory.exe" ("Open with")
    global _last_default
    if cur != _last_default:          # logged once per change, the settings window asks every 1.5 s
        log.info("PDF default is %r", cur)
        _last_default = cur
    return ok


_last_default = None


def _front_settings_window(timeout=8.0):
    """Settings opened by the background server starts behind the app (Windows foreground lock).
    Finds its window and brings it to the front (Alt-key trick unlocks SetForegroundWindow)."""
    import ctypes
    import time
    from ctypes import wintypes
    u = ctypes.windll.user32
    titles = ("Settings", "Postavke", "Settings", "Postavke sustava", "Einstellungen")
    end = time.time() + timeout
    while time.time() < end:
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def each(h, _):
            if u.IsWindowVisible(h):
                b = ctypes.create_unicode_buffer(128)
                u.GetWindowTextW(h, b, 128)
                c = ctypes.create_unicode_buffer(64)
                u.GetClassNameW(h, c, 64)
                if b.value in titles and c.value == "ApplicationFrameWindow":
                    found.append(h)
            return True
        u.EnumWindows(each, 0)
        if found:
            h = found[0]
            u.keybd_event(0x12, 0, 0, 0)        # Alt down
            u.keybd_event(0x12, 0, 2, 0)        # Alt up
            if u.IsIconic(h):
                u.ShowWindow(h, 9)
            u.SetForegroundWindow(h)
            u.BringWindowToTop(h)
            log.info("settings window in front")
            return True
        time.sleep(0.25)
    log.warning("settings window not found")
    return False


# a tiny file of the type, only so Windows shows its "Open with" list; when it comes back to this app
# (the user picked it), the launcher just brings the window forward (is_marker)
MARKER = "choose-default"


def is_marker(path) -> bool:
    return bool(path) and Path(path).stem == MARKER


def _marker(ext: str) -> Path:
    d = Path(__file__).resolve().parents[1] / "data" / "tmp"
    d.mkdir(parents=True, exist_ok=True)
    f = d / (MARKER + ext)
    body = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")
    f.write_bytes(body if ext == ".pdf" else b"")
    return f


def _open_with_dialog(ext: str) -> bool:
    """Windows' own "How do you want to open this file?" with "Always use this app" (SHOpenWithDialog, P10).
    Measured 26.11.2026, Windows 10: OAIF_REGISTER_EXT / FORCE_REGISTRATION only show "To change your default
    apps, go to Settings" and return S_OK; Settings → Default apps there has no search. So a real file + EXEC."""
    import ctypes
    from ctypes import wintypes

    class OPENASINFO(ctypes.Structure):
        _fields_ = [("pcszFile", wintypes.LPCWSTR), ("pcszClass", wintypes.LPCWSTR), ("oaifInFlags", ctypes.c_int)]

    f = ctypes.windll.shell32.SHOpenWithDialog
    f.argtypes = [wintypes.HWND, ctypes.POINTER(OPENASINFO)]
    f.restype = ctypes.c_long
    info = OPENASINFO(str(_marker(ext)), None, 0x01 | 0x04)     # OAIF_ALLOW_REGISTRATION | OAIF_EXEC
    ctypes.windll.ole32.CoInitialize(None)
    hr = f(None, ctypes.byref(info)) & 0xFFFFFFFF
    log.info("open-with dialog %s: 0x%08X", ext, hr)
    return hr in (0, 0x800704C7)                    # S_OK or cancelled by the user


def _open_with_isolated(ext: str):
    """SHOpenWithDialog in its own short process. In a thread of the app it took the whole app down: Windows fatal
    exception 0x80010108 (RPC_E_DISCONNECTED) inside SHOpenWithDialog, 5 times in crash.log on the workshop computer
    (PDFactory, 08.12.2026). Returns True (picked or cancelled), False (dialog not available: use Settings),
    None (the helper itself crashed: the user may already have picked, so nothing more is opened)."""
    code = ("import sys; sys.path.insert(0, %r); import winsetup; "
            "sys.exit(0 if winsetup._open_with_dialog(%r) else 1)") % (str(Path(__file__).resolve().parent), ext)
    try:
        r = subprocess.run([pythonw(), "-c", code], timeout=900, creationflags=0x08000000)
    except Exception as e:
        log.warning("open-with helper: %s", e)
        return False
    log.info("open-with dialog %s: helper exit %s", ext, r.returncode)
    return True if r.returncode == 0 else False if r.returncode == 1 else None


def _choose_default():
    try:
        ok = _open_with_isolated(".pdf")
        if ok is not False:
            return
    except Exception:
        log.exception("open-with dialog failed")
    os.startfile("ms-settings:defaultapps?registeredAppUser=PDFactory")
    _front_settings_window()


def open_default_apps() -> threading.Thread:
    """Windows lets only the user pick the default program: its "Open with" list, else Settings (P10)."""
    register()
    t = threading.Thread(target=_choose_default, name="choose-default", daemon=True)
    t.start()
    return t


def unregister():
    """Uninstall: removes what register() and set_autostart() wrote (HKCU only)."""
    if not WIN:
        return
    import winreg
    C = winreg.HKEY_CURRENT_USER

    def rmtree(path):
        try:
            with winreg.OpenKey(C, path) as k:
                subs = []
                i = 0
                while True:
                    try:
                        subs.append(winreg.EnumKey(k, i))
                        i += 1
                    except OSError:
                        break
            for sub in subs:
                rmtree(path + "\\" + sub)
            winreg.DeleteKey(C, path)
        except OSError:
            pass

    def rmval(path, name):
        try:
            with winreg.OpenKey(C, path, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, name)
        except OSError:
            pass
    rmtree(rf"Software\Classes\{PROGID}")
    rmtree(r"Software\Classes\Applications\PDFactory.exe")
    rmtree(r"Software\PDFactory")
    rmval(r"Software\Classes\.pdf\OpenWithProgids", PROGID)
    rmval(r"Software\RegisteredApplications", "PDFactory")
    (_startup_dir() / "PDFactory.lnk").unlink(missing_ok=True)
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    except Exception:
        pass
    log.info("unregistered")


def uninstall() -> str:
    """Settings → Uninstall. Installed: unins000.exe /SILENT starts ~2 s later (after the app has exited, so its files can go).
    Dev copy (git folder): only what install() wrote in Windows is removed; the folder stays."""
    if not WIN:
        return "none"
    if INSTALLED:
        exe = sorted(APP_DIR.glob("unins*.exe"))
        if not exe:
            log.error("uninstall: unins*.exe missing in %s", APP_DIR)
            return "missing"
        import subprocess
        subprocess.Popen(f'cmd /c ping -n 3 127.0.0.1 >nul & "{exe[-1]}" /SILENT /SUPPRESSMSGBOXES /NORESTART',
                         creationflags=0x08000000 | 0x00000008, close_fds=True)   # CREATE_NO_WINDOW | DETACHED_PROCESS
        return "installed"
    unregister()
    for old in _desktop().glob("*.lnk"):
        if "pdfactory" in old.name.lower():
            old.unlink(missing_ok=True)
    return "dev"


def install():
    """Called by Instaliraj.vbs (--instaliraj): shortcut, autostart, file association."""
    desktop_shortcut()
    set_autostart(True)
    register()


# ---------- file dialogs (standard Windows Open / Save / folder, owned by the app window) ----------
# Plain Win32 (comdlg32 / shell32) through ctypes: no tkinter, which the installed build's embedded Python lacks.

_dlg_lock = threading.Lock()


def _owner():
    """The PDFactory window, so the dialog opens in front of it and is modal to it."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        if u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(h, b, 256)
            if b.value.startswith(NAME):
                found.append(h)
        return True
    u.EnumWindows(each, 0)
    if found:
        u.keybd_event(0x12, 0, 0, 0)
        u.keybd_event(0x12, 0, 2, 0)
        u.SetForegroundWindow(found[0])
    return found[0] if found else None


def _ofn(title, initial_dir, initial_file, filters, flags, save=False, def_ext=None):
    import ctypes
    from ctypes import wintypes

    class OPENFILENAMEW(ctypes.Structure):
        _fields_ = [("lStructSize", wintypes.DWORD), ("hwndOwner", wintypes.HWND), ("hInstance", wintypes.HINSTANCE),
                    ("lpstrFilter", wintypes.LPCWSTR), ("lpstrCustomFilter", wintypes.LPWSTR), ("nMaxCustFilter", wintypes.DWORD),
                    ("nFilterIndex", wintypes.DWORD), ("lpstrFile", ctypes.c_void_p), ("nMaxFile", wintypes.DWORD),
                    ("lpstrFileTitle", wintypes.LPWSTR), ("nMaxFileTitle", wintypes.DWORD), ("lpstrInitialDir", wintypes.LPCWSTR),
                    ("lpstrTitle", wintypes.LPCWSTR), ("Flags", wintypes.DWORD), ("nFileOffset", wintypes.WORD),
                    ("nFileExtension", wintypes.WORD), ("lpstrDefExt", wintypes.LPCWSTR), ("lCustData", wintypes.LPARAM),
                    ("lpfnHook", ctypes.c_void_p), ("lpTemplateName", wintypes.LPCWSTR), ("pvReserved", ctypes.c_void_p),
                    ("dwReserved", wintypes.DWORD), ("FlagsEx", wintypes.DWORD)]
    n = 65536
    buf = ctypes.create_unicode_buffer(n)
    if initial_file:
        buf.value = initial_file
    o = OPENFILENAMEW()
    o.lStructSize = ctypes.sizeof(OPENFILENAMEW)
    o.hwndOwner = _owner()
    o.lpstrFilter = "".join(f"{a}\0{b}\0" for a, b in filters) + "\0"
    o.lpstrFile = ctypes.cast(buf, ctypes.c_void_p)
    o.nMaxFile = n
    o.lpstrInitialDir = initial_dir
    o.lpstrTitle = title
    o.Flags = flags
    o.lpstrDefExt = def_ext
    fn = ctypes.windll.comdlg32.GetSaveFileNameW if save else ctypes.windll.comdlg32.GetOpenFileNameW
    if not fn(ctypes.byref(o)):
        return None
    raw = ctypes.wstring_at(ctypes.addressof(buf), n)
    return raw.split("\0\0", 1)[0].split("\0")


def ask_open(initial_dir: str | None = None, multiple=True) -> list[str]:
    with _dlg_lock:
        OFN_EXPLORER, OFN_FILEMUSTEXIST, OFN_ALLOWMULTISELECT, OFN_HIDEREADONLY = 0x80000, 0x1000, 0x200, 0x4
        parts = _ofn("Open", initial_dir or str(Path.home() / "Documents"), None,
                     [("PDF and images", "*.pdf;*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.tif;*.tiff"), ("All files", "*.*")],
                     OFN_EXPLORER | OFN_FILEMUSTEXIST | OFN_HIDEREADONLY | (OFN_ALLOWMULTISELECT if multiple else 0))
        if not parts:
            return []
        if len(parts) == 1:
            return parts
        return [str(Path(parts[0]) / f) for f in parts[1:]]       # folder, then the file names


def ask_save(initial: str | None) -> str | None:
    with _dlg_lock:
        OFN_EXPLORER, OFN_OVERWRITEPROMPT, OFN_HIDEREADONLY = 0x80000, 0x2, 0x4
        p = Path(initial) if initial else Path.home() / "Documents" / "document.pdf"
        parts = _ofn("Save as", str(p.parent), p.name, [("PDF", "*.pdf")],
                     OFN_EXPLORER | OFN_OVERWRITEPROMPT | OFN_HIDEREADONLY, save=True, def_ext="pdf")
        return parts[0] if parts else None


def ask_folder(initial: str | None) -> str | None:
    with _dlg_lock:
        import ctypes
        from ctypes import wintypes

        class BROWSEINFOW(ctypes.Structure):
            _fields_ = [("hwndOwner", wintypes.HWND), ("pidlRoot", ctypes.c_void_p), ("pszDisplayName", wintypes.LPWSTR),
                        ("lpszTitle", wintypes.LPCWSTR), ("ulFlags", wintypes.UINT), ("lpfn", ctypes.c_void_p),
                        ("lParam", wintypes.LPARAM), ("iImage", ctypes.c_int)]
        ctypes.windll.ole32.CoInitialize(None)
        name = ctypes.create_unicode_buffer(260)
        # the buffer has to be cast: a c_wchar array is refused for an LPWSTR field (TypeError, Split in 0.6.30)
        bi = BROWSEINFOW(hwndOwner=_owner(), pszDisplayName=ctypes.cast(name, wintypes.LPWSTR),
                         lpszTitle="Choose folder", ulFlags=0x0041)  # NEWDIALOGSTYLE | RETURNONLYFSDIRS
        if os.environ.get("VAJB_TEST_NO_DIALOG"):     # tests: the structure is built, no window is shown
            return None
        sh = ctypes.windll.shell32
        sh.SHBrowseForFolderW.restype = ctypes.c_void_p
        pidl = sh.SHBrowseForFolderW(ctypes.byref(bi))
        if not pidl:
            return None
        path = ctypes.create_unicode_buffer(1024)
        sh.SHGetPathFromIDListW.argtypes = [ctypes.c_void_p, wintypes.LPWSTR]
        ok = sh.SHGetPathFromIDListW(pidl, path)
        ctypes.windll.ole32.CoTaskMemFree(ctypes.c_void_p(pidl))
        return path.value if ok else None


def show_in_folder(path: str):
    if WIN:
        subprocess.Popen(["explorer", "/select,", str(Path(path))], creationflags=NOWIN)
