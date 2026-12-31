"""Optional, no-microphone GigaAM setup. Only numeric progress and status codes cross the pipe."""
import json
import os
from pathlib import Path
import sys
import threading


class CancelPipe:
    """The installer closes its input pipe to stop the transfer. Never block Python exit."""
    def __init__(self):
        import ctypes
        import msvcrt
        from ctypes import wintypes
        self.handle = msvcrt.get_osfhandle(0)
        self.peek = ctypes.WinDLL("kernel32").PeekNamedPipe
        self.peek.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                              ctypes.c_void_p, ctypes.c_void_p]
        self.peek.restype = wintypes.BOOL

    def is_set(self):
        return not self.peek(self.handle, None, 0, None, None, None)


def install(manager, cancel, emit):
    """Keep the caller responsive while the shared recognizer verifies and loads its model."""
    completed = threading.Event()
    outcome = ["error"]

    def worker():
        try:
            if not cancel.is_set():
                outcome[0] = manager.install_default()
        except Exception:
            outcome[0] = "error"
        finally:
            completed.set()

    task = threading.Thread(target=worker)
    task.start()
    last = None
    try:
        while not completed.wait(.2):
            if cancel.is_set():
                manager.download_stop.set()
                continue
            now = (int(manager.done), int(manager.total))
            if last != now:
                emit("progress", *now)
                last = now
    finally:
        if not completed.is_set():
            manager.download_stop.set()
        task.join()
    result = outcome[0]
    if result is True:
        result = {"base": "whisper", "small": "whisper", "giga": "ready", "vosk": "vosk"}.get(manager.engine)
    if result in ("ready", "whisper", "vosk"):
        return result
    if cancel.is_set():
        return "cancelled"
    if "места" in (manager.error or "").lower():
        return "space"
    return "error"


def setup():
    # No path argument. The running installer starts us from the committed App directory.
    # Reject test stages, links, unexpected executables and attempts to redirect the profile.
    app = Path(__file__).absolute().parent
    root = Path(os.environ["LOCALAPPDATA"]) / "AstraOS"
    home = root / "Profile"
    if (app != root / "App" or Path(sys.executable).absolute() != app / "runtime/python.exe"
            or app.resolve() != app or home.resolve() != home or not sys.flags.isolated
            or (app / "installed.version").read_text("utf8").strip() != "1.1.1-rc12.6"):
        return "error"
    settings = home / "Speech114" / "recognizer.json"
    if settings.resolve() != settings:
        return "error"
    if settings.is_file():
        if settings.stat().st_size > 8192:
            return "error"
        # A missing Whisper download must not be mistaken for permission to replace it.
        choice = json.loads(settings.read_text("utf8"))
        if choice.get("engine") in ("base", "small"):
            return "whisper"
        if choice.get("engine") == "vosk":
            return "vosk"
    import asr114
    cancel = CancelPipe()
    if cancel.is_set():
        return "cancelled"
    manager = asr114.Manager(home)
    try:
        return install(manager, cancel, lambda *args: print(*args, flush=True))
    finally:
        manager.close()


if __name__ == "__main__":
    if sys.argv[1:] != ["--install-giga"]:
        raise SystemExit(2)
    try:
        status = setup()
    except Exception:
        status = "error"
    print("result", status, flush=True)
    raise SystemExit(0 if status in ("ready", "vosk", "whisper") else 1)
