"""VAJB crashreport 1.5 - when the app ended without a clean shutdown, the next start sends a short report
to Telegram (RULES.md L9). From PDFactory 0.6.13 (08.12.2026: PDFactory closed in the workshop on Ctrl+Shift+P,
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
event log has a shutdown event (1074, 6006, Kernel-General 13) after the last sign of life, or Windows booted since -
unless the last sign of life was more than HANG_S before that event (frozen app, see 1.5).
New content in data/logs/crash.log (faulthandler, applog L5) is always reported.

The report: app, version, computer, last sign of life, crash.log part, problem lines and the last log lines of
that run. config() returns {"token", "chat"}, False (the user turned reports off: nothing is kept) or None (no
target in this copy, e.g. a developer checkout); with None the report waits in
data/crashreport/ (at most 10). The user never sees a token: the build writes crash_target.json from CI secrets
(CRASH_TG_TOKEN, CRASH_TG_CHAT), the repo never holds it (public repos). The user can only turn reports off.
1.1 (08.12.2026): reports carry no personal data: paths and file names become <file> (the app's own paths stay,
with the user name cut), the computer is an anonymous install id + Windows version, not its name.
1.2 (08.12.2026): message format of L9 (icon, app, version, kind / Windows · install / cause / #App / expandable
details); the same cause from the same install edits the earlier message (×N) instead of posting again.
1.3 (08.12.2026): state.json was taken for a waiting report; the queue log line names the cause.
1.4 (09.12.2026): a crash while quitting says "pri gašenju" in the cause line.
1.5 (09.12.2026): a run that stopped beating more than 3 min before Windows went down was frozen: reported as
"zamrzavanje" (before, a restart to get out of a frozen app hid it as a normal Windows shutdown).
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


def _windows_down_after(t: float):
    """Windows shut down / restarted / logged off after time t: (True, when) - when is the event time if the
    System log has it, else None. (False, None) if not (a crash)."""
    if sys.platform != "win32":
        return False, None
    try:
        q = "*[System[(EventID=1074 or EventID=6006 or EventID=13)]]"
        out = subprocess.run(["wevtutil", "qe", "System", f"/q:{q}", "/rd:true", "/c:5", "/f:xml"],
                             capture_output=True, text=True, timeout=15, creationflags=0x08000000).stdout
        times = [datetime.strptime(x[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()   # UTC
                 for x in re.findall(r"SystemTime='([^']+)'", out)]
        later = [w for w in times if w >= t - 120]
        if later:
            return True, min(later)
    except Exception as e:
        log.info("event log not read: %s", e)
    try:
        import ctypes
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
        boot = time.time() - ctypes.windll.kernel32.GetTickCount64() / 1000
        if boot > t + 30:
            return True, None
    except Exception:
        pass  # no way to tell: treat as a crash
    return False, None


HANG_S = 180          # no sign of life this long before Windows went down = the app was frozen, not just closed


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
        pass  # no crash.log yet: nothing to mark as seen


def _check(prev):
    try:
        first = not _state_file().exists()          # first start with crash reports: older problems are sent once
        crash = _crash_log_new()
        if first:
            _save_state({**_load_state(), "since": time.time()})
        died = None
        if prev and not _pid_alive(prev.get("pid")):
            alive = prev.get("alive") or prev.get("started") or 0
            down, when = _windows_down_after(alive)
            if down and when and when - alive > HANG_S:
                died = {**prev, "hang": when}      # frozen, then Windows was restarted (L18050 driver, 08.12.2026)
                log.info("previous run (pid %s) was frozen from %s until Windows went down", prev.get("pid"),
                         datetime.fromtimestamp(alive).strftime("%H:%M"))
            elif down:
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


def _cause(died_lines, crash) -> str:
    """One line: the fatal error and the first frame in the app's own code, e.g.
    'Windows fatal exception 0x80010108 · winsetup.py:408 _open_with_dialog'."""
    if crash:
        blocks = re.split(r"(?m)^(?=Windows fatal exception|Fatal Python error)", crash)
        last = blocks[-1] if blocks else crash
        m = re.match(r"(Windows fatal exception|Fatal Python error):?\s*(?:code\s*)?(.*)", last)
        what = f"{m.group(1)} {m.group(2).strip()}".strip() if m else last.splitlines()[0][:120]
        if re.search(r"hardexit\.py|_release|in unload", last):
            what += " pri gašenju"                  # .NET runtime pulled away under the window (hardexit < 1.2)
        cur = last.split("Current thread", 1)[-1]
        for fm in re.finditer(r'File "([^"]+)", line (\d+) in (\S+)', cur):
            path = fm.group(1).replace("/", "\\")
            if "site-packages" not in path.lower() and path.lower().endswith((".py", ".pyw")) and ("\\app\\" in path.lower() or path.lower().endswith(".pyw")):
                return f"{what} · {path.rsplit(chr(92), 1)[-1]}:{fm.group(2)} {fm.group(3)}"
        fm = re.search(r'File "([^"]+)", line (\d+) in (\S+)', cur)
        return f"{what} · {fm.group(1).replace('/', chr(92)).rsplit(chr(92), 1)[-1]}:{fm.group(2)} {fm.group(3)}" if fm else what
    errs = [l for l in died_lines if re.search(r"\s(ERROR|CRITICAL)\s", l[:40])]
    if errs:
        return re.sub(r"^\S+ \S+\s+\S+\s+\S+\s+", "", errs[-1])[:160]
    return "ugašen bez traga (proces prekinut ili nestanak struje)"


def _last_crash(crash: str) -> str:
    """The last fatal error with the stack of the thread that died (other threads left out)."""
    blocks = [b for b in re.split(r"(?m)^(?=Windows fatal exception|Fatal Python error)", crash) if b.strip()]
    last = blocks[-1] if blocks else crash
    out = []
    for i, line in enumerate(last.splitlines()):
        if i > 1 and not line.strip() and any("File " in l for l in out):
            break                                   # end of the first stack (the thread that died)
        out.append(line)
    n = len(blocks)
    return ("\n".join(out[:30]) + (f"\n(u crash.log još {n - 1} ranijih padova)" if n > 1 else ""))[:1500]


def _report(died, crash, earlier=None) -> dict:
    """L9 format (Mirko, 08.12.2026):
        🔴 PDFactory 0.6.18 - pad
        Windows 10 (19045) · instalacija a3f9c1
        Windows fatal exception 0x80010108 · winsetup.py:408 _open_with_dialog
        #PDFactory
        ▸ details (expandable): errors of that run, last 20 log lines, crash.log"""
    def e(t):
        return html.escape(redact(str(t)))
    ver = str((died or {}).get("version") or "")
    if not ver and crash:                           # the run that crashed: its "=== App x.y.z pid … start" line
        before = crash[:crash.rfind("Windows fatal exception") if "Windows fatal exception" in crash else len(crash)]
        m = re.findall(r"(?m)^=== .*? (\S+) pid \d+ start", before)
        ver = m[-1] if m else "stara verzija"       # crashes from before crash.log got start lines (< 1.1)
    ver = ver or _ver
    lines = []
    if died:
        alive = died.get("alive") or died.get("started")
        lines = _log_lines(died.get("started", alive), alive)
    if died and died.get("hang"):
        kind, icon = "zamrzavanje", "🔴"
        a, w = died.get("alive") or died.get("started"), died["hang"]
        cause = f"bez odziva od {datetime.fromtimestamp(a):%d.%m %H:%M}, ugašen restartom Windows-a u {datetime.fromtimestamp(w):%H:%M}"
    elif died or crash:
        kind, icon = "pad", "🔴"
        cause = _cause(lines, crash)
    else:
        kind, icon = "greške pre uključivanja izveštaja", "ℹ️"
        cause = re.sub(r"^\S+ \S+\s+\S+\s+\S+\s+", "", (earlier or ["?"])[-1])[:160]
    tag = "#" + re.sub(r"\W", "", _app)
    head = [f"{icon} <b>{e(_app)} {e(ver)} - {kind}</b>", f"{e(_windows())} · instalacija {_install_id()}", e(cause), tag]
    det = []
    if died:
        det.append(f"Poslednji znak života: {datetime.fromtimestamp(died.get('alive') or died.get('started')):%d.%m %H:%M}")
        problems = _problems(lines)
        if problems:
            det.append("— Greške u tom radu —\n" + "\n".join(problems[-25:])[-1200:])
        det.append("— Poslednje linije dnevnika —\n" + "\n".join(lines[-20:])[-1200:])
    if earlier:
        det.append("— Greške iz poslednja 24 h —\n" + "\n".join(earlier[-30:])[-2000:])
    if crash:
        det.append("— crash.log (poslednji pad, nit koja je pala) —\n" + _last_crash(crash))
    body = "\n".join(head)
    if det:
        room = 3900 - len(body)
        body += "\n\n<blockquote expandable>" + e("\n\n".join(det))[:max(0, room)] + "</blockquote>"
    sig = re.sub(r"\d{2,}", "#", f"{_install_id()}|{ver}|{cause}")      # same install, version and cause = same report
    return {"text": body, "sig": sig, "head": "\n".join(head)}


def _reports(d: Path) -> list:
    """Waiting reports only (named by time, 20261208-…): state.json in the same folder is not one (1.2 bug:
    'crash report not sent: 'sig'' right after a report went out)."""
    return sorted(f for f in list(d.glob("[0-9]*.json")) + list(d.glob("[0-9]*.txt")) if f.is_file())


def _queue(rep):
    d = _data / "crashreport"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.json").write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
    old = _reports(d)
    for f in old[:-MAX_PENDING]:
        f.unlink(missing_ok=True)
    log.warning("crash report queued: %s", rep.get("head", "").split("\n")[2:3])


def _flush():
    """Sends waiting reports; whatever fails stays for the next start. The same cause from the same install does
    not post a new message: the earlier one gets '×N · poslednji put HH:MM' (edited), so the group stays readable."""
    cfg = (_config() if _config else None) or {}
    if not (cfg.get("token") and cfg.get("chat")):
        return
    d = _data / "crashreport"
    for f in _reports(d):
        try:
            if f.suffix == ".txt":
                _send(cfg, f.read_text(encoding="utf-8"))
            else:
                rep = json.loads(f.read_text(encoding="utf-8"))
                st = _load_state()
                seen = st.setdefault("sent", {})
                old = seen.get(rep["sig"])
                if old and old.get("id"):
                    old["n"] = old.get("n", 1) + 1
                    text = old["text"].replace("\n#", f"\n×{old['n']} · poslednji put {datetime.now():%d.%m %H:%M}\n#", 1) \
                        if "\n×" not in old["text"] else re.sub(r"\n×\d+ · poslednji put [^\n]+\n",
                                                                f"\n×{old['n']} · poslednji put {datetime.now():%d.%m %H:%M}\n", old["text"], 1)
                    try:
                        _call(cfg["token"], "editMessageText", chat_id=cfg["chat"], message_id=old["id"], text=text,
                              parse_mode="HTML", disable_web_page_preview="true")
                        old["text"] = text
                    except Exception as ex:                  # too old to edit, deleted...: a new message
                        log.info("edit failed (%s): new message", ex)
                        old.update(id=_send(cfg, rep["text"]).get("message_id"), text=rep["text"], n=1)
                else:
                    msg = _send(cfg, rep["text"])
                    seen[rep["sig"]] = {"id": msg.get("message_id"), "text": rep["text"], "n": 1}
                    for k in list(seen)[:-50]:              # keep the last 50 causes
                        seen.pop(k)
                _save_state(st)
            f.unlink(missing_ok=True)
            log.info("crash report sent (%s)", f.name)
        except Exception as e:
            log.warning("crash report not sent: %s", e)
            return


def drop_pending():
    for f in _reports(_data / "crashreport"):
        f.unlink(missing_ok=True)


def pending() -> int:
    try:
        return len(_reports(_data / "crashreport"))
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
    return _call(cfg["token"], "sendMessage", chat_id=cfg["chat"], text=text, parse_mode="HTML",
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
