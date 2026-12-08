"""VAJB crashreport 1.1 - when the app ended without a clean shutdown, the next start sends a short report
to Telegram (proposed rule L7). From PDFactory 0.6.13 (08.12.2026: PDFactory closed in the workshop on Ctrl+Shift+P,
the log was only on that computer).

    import crashreport
    crashreport.init(APP_NAME, VERSION, DATA, log_prefix="myapp", config=lambda: settings.load().get("crash_tg"))
    crashreport.start()          # only in the process that runs the app (not in a second start that hands over a file)
    crashreport.forget(pid)      # after the app itself ended an old process (restart after an update)
    crashreport.target(APP_DIR / "app")  # {"token", "chat"} from crash_target.json, written by the build (CI secret)
    crashreport.find_group(token) / crashreport.send_test(cfg)        # developer tools

How a crash is recognised: start() writes data/running.json {pid, started} and refreshes it every minute; a clean exit
(atexit, also hardexit.exit) deletes it. At the next start a leftover file whose pid is no longer alive means the
process died (native crash, killed, power loss). Windows shutdown / restart is not a crash: skipped when the System
event log has a shutdown event (1074, 6006, Kernel-General 13) after the last sign of life, or Windows booted since.
New content in data/logs/crash.log (faulthandler, applog L5) is always reported.

The report: app, version, computer, last sign of life, crash.log part, problem lines and the last log lines of
that run. config() returns {"token", "chat"}, False (the user turned reports off: nothing is kept) or None (no
target in this copy, e.g. a developer checkout); with None the report waits in
data/crashreport/ (at most 10). The user never sees a token: the build writes crash_target.json from CI secrets
(CRASH_TG_TOKEN, CRASH_TG_CHAT), the repo never holds it (public repos). The user can only turn reports off.
1.1 (08.12.2026): reports carry no personal data: paths and file names become <file> (the app's own paths stay,
with the user name cut), the computer is an anonymous install id + Windows version, not its name.
Standard library only; never raises into the app.
"""
import atexit
import html
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import applog
except ImportError:                 # the app keeps its modules in a package
    from . import applog

log = applog.get("crashreport")
_app = _ver = _prefix = ""
_data: Path | None = None
_config = None
_stop = threading.Event()
API = "https://api.telegram.org/bot{token}/{method}"
MAX_PENDING = 10


def init(app: str, version: str, data_dir, log_prefix: str, config):
    global _app, _ver, _data, _prefix, _config
    _app, _ver, _data, _prefix, _config = app, version, Path(data_dir), log_prefix, config


def _marker() -> Path:
    return _data / "running.json"


def _state_file() -> Path:
    return _data / "crashreport" / "state.json"


def start():
    """Main process only: look at the previous run, then mark this one as running."""
    try:
        prev = _read_marker()
        (_data / "crashreport").mkdir(parents=True, exist_ok=True)
        _write_marker(time.time())
        atexit.register(_clean_exit)
        threading.Thread(target=_heartbeat, name="crashreport-heartbeat", daemon=True).start()
        threading.Thread(target=_check_then_mark, args=(prev,), name="crashreport", daemon=True).start()
    except Exception as e:
        log.warning("start: %s", e)


def forget(pid=None):
    """The app ended an old process on purpose (restart): its marker is not a crash."""
    try:
        m = _read_marker()
        if m and (pid is None or m.get("pid") == pid):
            _marker().unlink(missing_ok=True)
    except Exception as e:
        log.warning("forget: %s", e)


def _read_marker():
    try:
        return json.loads(_marker().read_text(encoding="utf-8"))
    except Exception:
        return None


def _write_marker(started):
    tmp = _marker().with_suffix(".tmp")
    tmp.write_text(json.dumps({"pid": os.getpid(), "started": started, "alive": time.time(), "version": _ver}),
                   encoding="utf-8")
    os.replace(tmp, _marker())


def _heartbeat():
    started = (_read_marker() or {}).get("started", time.time())
    while not _stop.wait(60):
        try:
            m = _read_marker()
            if m and m.get("pid") != os.getpid():
                return                              # a newer run took over
            _write_marker(started)
        except Exception:
            pass  # best effort: a missed beat only makes the reported time less exact


def _clean_exit():
    _stop.set()
    try:
        m = _read_marker()
        if m and m.get("pid") == os.getpid():
            _marker().unlink(missing_ok=True)
    except Exception:
        pass  # best effort on the way out


def _pid_alive(pid) -> bool:
    if not pid or pid == os.getpid():
        return False
    if sys.platform == "win32":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


def _windows_went_down_after(t: float) -> bool:
    """Shutdown, restart or log-off after time t (not a crash)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
        boot = time.time() - ctypes.windll.kernel32.GetTickCount64() / 1000
        if boot > t + 30:
            return True
    except Exception:
        pass  # fall through to the event log
    try:
        q = "*[System[(EventID=1074 or EventID=6006 or EventID=13)]]"
        out = subprocess.run(["wevtutil", "qe", "System", f"/q:{q}", "/rd:true", "/c:5", "/f:xml"],
                             capture_output=True, text=True, timeout=15, creationflags=0x08000000).stdout
        for s in re.findall(r"SystemTime='([^']+)'", out):
            when = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()   # UTC
            if when >= t - 120:
                return True
    except Exception as e:
        log.info("event log not read: %s", e)
    return False


def _log_lines(since: float, until: float) -> list[str]:
    out = []
    d = datetime.fromtimestamp(since).date()
    while d <= datetime.fromtimestamp(until).date():
        p = _data / "logs" / f"{_prefix}_{d:%Y-%m-%d}.log"
        if p.exists():
            keep = False
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", line)
                if m:
                    t = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").timestamp()
                    keep = since - 1 <= t <= until + 90
                if keep:
                    out.append(line)
        d += timedelta(days=1)
    return out


def _crash_log_new() -> str:
    f = _data / "logs" / "crash.log"
    st = _load_state()
    try:
        size = f.stat().st_size
    except OSError:
        return ""
    done = st.get("crash_size", 0)
    if size < done:
        done = 0                                    # file was emptied or replaced
    if size == done:
        return ""
    with open(f, "rb") as fh:
        fh.seek(done)
        text = fh.read().decode("utf-8", errors="replace")
    st["crash_size"] = size
    _save_state(st)
    if not any(l.strip() and not l.startswith("=== ") for l in text.splitlines()):
        return ""                                   # only our own start lines: nothing crashed
    return text.strip()


def _mark_crash_log():
    """faulthandler writes no time: a start line per run tells which run a crash belongs to."""
    try:
        with open(_data / "logs" / "crash.log", "a", encoding="utf-8") as fh:
            fh.write(f"=== {_app} {_ver} pid {os.getpid()} start {datetime.now():%Y-%m-%d %H:%M:%S}\n")
    except Exception:
        pass  # best effort


def _load_state() -> dict:
    try:
        return json.loads(_state_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_state(st):
    try:
        _state_file().parent.mkdir(parents=True, exist_ok=True)
        _state_file().write_text(json.dumps(st), encoding="utf-8")
    except Exception as e:
        log.warning("state: %s", e)


def _check_then_mark(prev):
    _check(prev)
    _mark_crash_log()
    st = _load_state()
    try:
        st["crash_size"] = (_data / "logs" / "crash.log").stat().st_size     # our own line is not news
        _save_state(st)
    except OSError:
        pass


def _check(prev):
    try:
        first = not _state_file().exists()          # first start with crash reports: older problems are sent once
        crash = _crash_log_new()
        if first:
            _save_state({**_load_state(), "since": time.time()})
        died = None
        if prev and not _pid_alive(prev.get("pid")):
            alive = prev.get("alive") or prev.get("started") or 0
            if _windows_went_down_after(alive):
                log.info("previous run (pid %s) ended with Windows, not a crash", prev.get("pid"))
            else:
                died = prev
        if _config and _config() is False:        # the user turned reports off: nothing is kept or sent
            drop_pending()
            return
        if died or crash:
            _queue(_report(died, crash))
        elif first:
            now = time.time()
            problems = _problems(_log_lines(now - 86400, now))
            if problems:
                _queue(_report(None, "", problems))
        _flush()
    except Exception:
        log.exception("check")


def _problems(lines):
    return [l for l in lines if re.search(r"\s(WARNING|ERROR|CRITICAL)\s", l[:40]) or l.startswith((" ", "\t", "Traceback"))]


def target(app_dir) -> dict | None:
    """Where reports go: crash_target.json next to the app code (written at build time, never committed)."""
    try:
        d = json.loads((Path(app_dir) / "crash_target.json").read_text(encoding="utf-8-sig"))
        return d if d.get("token") and d.get("chat") else None
    except Exception:
        return None


def _install_id() -> str:
    f = _data / "crashreport" / "install_id"
    try:
        return f.read_text(encoding="utf-8").strip()
    except OSError:
        import uuid
        i = uuid.uuid4().hex[:6]
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(i, encoding="utf-8")
        except OSError:
            pass  # a new id next time is no harm
        return i


def _windows() -> str:
    try:
        import platform
        v = platform.version()                      # 10.0.22631
        b = int(v.split(".")[-1])
        return ("Windows 11" if b >= 22000 else "Windows 10") + f" ({v})" if sys.platform == "win32" else platform.platform()
    except Exception:
        return "?"


_PATH = re.compile(r"(?:[A-Za-z]:\\|\\\\)[^\n\"'<>|]*?(?=\s\(\d|\s+id=|\s+->|[\"']|,\s|$)", re.M)


_NAME = re.compile(r"(?i)(?<![\\/\w.])[^\s\"'<>|:\\/]+\.(?:pdf|png|jpe?g|tiff?|bmp|gif|webp|heic|svg|docx?|xlsx?|pptx?|txt|csv|zip|mp4|mov|stl|3mf)\b")


def redact(text: str) -> str:
    """No file names, folders or user names leave the computer. Code paths (…\\app\\x.py, site-packages) stay,
    with the user name cut, so tracebacks still say where."""
    def one(m):
        p = m.group(0)
        low = p.lower()
        if low.endswith((".py", ".pyw", ".pyd", ".dll", ".exe")) or "\\site-packages\\" in low:
            return re.sub(r"(?i)\\users\\[^\\]+", r"\\Users\\…", p)
        return "<file>"
    text = _PATH.sub(one, text)
    text = _NAME.sub("<file>", text)                # a bare file name of the user's (not code)
    return re.sub(r"(?i)(/home/|/Users/)[^/\s]+", r"\1…", text)


def _report(died, crash, earlier=None) -> str:
    e = lambda t: html.escape(redact(str(t)))      # noqa: E731
    head = f"⚠️ <b>{e(_app)}</b> se neočekivano ugasio" if died or crash else f"ℹ️ <b>{e(_app)}</b>: izveštaji o padu su uključeni"
    parts = [head, f"Verzija {e(str((died or {}).get('version') or _ver))} · {e(_windows())} · instalacija {_install_id()}"]
    if died:
        alive = died.get("alive") or died.get("started")
        parts.append(f"Poslednji znak života: {datetime.fromtimestamp(alive):%d.%m %H:%M} (proverava se na svaki minut)")
        lines = _log_lines(died.get("started", alive), alive)
        problems = _problems(lines)
        if problems:
            parts.append("<b>Greške u tom radu:</b>\n<pre>" + e("\n".join(problems[-25:])[-1500:]) + "</pre>")
        parts.append("<b>Poslednje linije dnevnika:</b>\n<pre>" + e("\n".join(lines[-20:])[-1500:]) + "</pre>")
    if earlier:
        parts.append("<b>Greške iz poslednja 24 h (pre uključivanja izveštaja):</b>\n<pre>" + e("\n".join(earlier[-30:])[-2500:]) + "</pre>")
    if crash:
        parts.append("<b>crash.log:</b>\n<pre>" + e(crash[-1500:]) + "</pre>")
    text = "\n\n".join(parts)
    return text[:4000]


def _queue(text):
    d = _data / "crashreport"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.txt").write_text(text, encoding="utf-8")
    old = sorted(d.glob("*.txt"))
    for f in old[:-MAX_PENDING]:
        f.unlink(missing_ok=True)
    log.warning("previous run ended without a clean shutdown: report queued")


def _flush():
    """Sends waiting reports; whatever fails stays for the next start."""
    cfg = (_config() if _config else None) or {}
    if not (cfg.get("token") and cfg.get("chat")):
        return
    for f in sorted((_data / "crashreport").glob("*.txt")):
        try:
            _send(cfg, f.read_text(encoding="utf-8"))
            f.unlink(missing_ok=True)
            log.info("crash report sent (%s)", f.name)
        except Exception as e:
            log.warning("crash report not sent: %s", e)
            return


def drop_pending():
    for f in (_data / "crashreport").glob("*.txt"):
        f.unlink(missing_ok=True)


def pending() -> int:
    try:
        return len(list((_data / "crashreport").glob("*.txt")))
    except Exception:
        return 0


def _call(token, method, **params):
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(API.format(token=token.strip(), method=method), data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.loads(r.read().decode())
    if not res.get("ok"):
        raise RuntimeError(res.get("description") or method)
    return res["result"]


def _send(cfg, text):
    _call(cfg["token"], "sendMessage", chat_id=cfg["chat"], text=text, parse_mode="HTML",
          disable_web_page_preview="true")


def find_group(token: str):
    """Group (or private chat) the bot was added to / written in lately: (chat_id, title) or (None, None)."""
    upd = _call(token, "getUpdates", allowed_updates=json.dumps(["message", "my_chat_member"]))
    found = None
    for u in upd:
        for k in ("my_chat_member", "message", "channel_post"):
            ch = (u.get(k) or {}).get("chat")
            if not ch:
                continue
            if ch.get("type") in ("group", "supergroup"):
                found = (ch["id"], ch.get("title", ""))
            elif found is None and ch.get("type") == "private":
                found = (ch["id"], "private chat")
    return found or (None, None)


def send_test(cfg) -> None:
    pc = os.environ.get("COMPUTERNAME") or "?"
    _send(cfg, f"✅ <b>{html.escape(_app)}</b> {html.escape(_ver)} na računaru {html.escape(pc)}: izveštaji o padu stižu ovde.")
    threading.Thread(target=_flush, name="crashreport-flush", daemon=True).start()
