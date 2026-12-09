"""VAJB hardexit 1.2 - leave the process at once without skipping cleanup (RULES.md P11). From PDFactory 0.5.1.

    import hardexit
    hardexit.exit()          # instead of os._exit(0): tray "Quit", /api/shutdown, restart after an update

os._exit ends the process immediately and skips everything registered with atexit: tempdir.clean() (data/tmp stays
full), the last "shutdown" line of applog, and whatever the app registered itself (e.g. saving session copies).
exit() runs those handlers first, then os._exit. Anything the app must do on the way out goes to atexit.register.
"""
import atexit
import os
import sys

# 1.1 (08.12.2026, PDFactory crash.log): pythonnet (pywebview window) registers unload() with atexit; run from
# another thread while the window loop is still up it ends in "Windows fatal exception: access violation".
# The process ends right after, so the .NET runtime is not unloaded.
# 1.2 (09.12.2026, PDFactory on the laptop): clr_loader registers its own _release() (pyclr_finalize) too: the same
# access violation, in the window thread. Every .NET shutdown handler is taken off, whichever package registered it.


def exit(code: int = 0):
    try:
        for mod, fn in (("pythonnet", "unload"), ("clr_loader.netfx", "_release"), ("clr_loader.mono", "_release"),
                        ("clr_loader.hostfxr", "_release"), ("clr_loader.ffi", "_release")):
            m = sys.modules.get(mod)
            if m is not None and callable(getattr(m, fn, None)):
                atexit.unregister(getattr(m, fn))
        atexit._run_exitfuncs()   # each handler once; an error in one is printed and the rest still run
    finally:
        os._exit(code)
