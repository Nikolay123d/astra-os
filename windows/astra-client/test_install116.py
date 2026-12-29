"""RC6 installer selection and reuse check. No downloads, models, audio, or live profile.

Run out/win116/release/runtime/python.exe -B -I -X utf8 test_install116.py
with the approved package already present under out/win116/retest.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out/win116"
APP = OUT / "release"
PACKAGE = OUT / "retest/Speech114/giga-2.0.4"


def must(ok, message):
    if not ok:
        raise RuntimeError(message)


def available_mb():
    buf = ctypes.create_string_buffer(64)
    struct.pack_into("<I", buf, 0, len(buf))
    must(ctypes.windll.kernel32.GlobalMemoryStatusEx(buf), "Memory status unavailable")
    return struct.unpack_from("<Q", buf, 16)[0] // (1024*1024)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class SharedPackage(type(PACKAGE)):
    """Keep package reads real while suppressing the manager's redundant mkdir."""
    def mkdir(self, mode=0o777, parents=False, exist_ok=False):
        must(exist_ok and self == PACKAGE and self.is_dir(), "Test may not create package files")


def run(sandbox):
    for key in ("LOCALAPPDATA", "APPDATA", "USERPROFILE", "TEMP", "TMP"):
        os.environ[key] = str(sandbox)
    profile = sandbox / "AstraOS/Profile"
    private_app = sandbox / "AstraOS/App"
    private_app.mkdir(parents=True)
    (private_app/"installed.version").write_text("1.1.1-rc6","ascii")
    config = profile / "Speech114/recognizer.json"
    must(sys.flags.isolated and sys.dont_write_bytecode, "Use -I -B")
    must((APP/"version.txt").read_text("ascii").strip()=="1.1.1-rc6", "Stage RC6 first")
    must(PACKAGE.resolve()==PACKAGE and PACKAGE.is_dir(), "Missing isolated GigaAM package")
    ram = available_mb()
    must(ram>=95, "Low physical memory. Retry when at least 95 MiB is available.")
    gates = []
    active = True

    def guard(event,args):
        if not active:
            return
        denied = event in ("socket.connect","socket.getaddrinfo","subprocess.Popen","os.system",
                           "urllib.Request","os.link","os.symlink","os.remove","os.rmdir")
        paths = ()
        if event=="open" and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            paths = args[:1]
        if event=="os.mkdir":
            paths = args[:1]
        if event=="os.rename":
            paths = args[:2]
        if denied or any(not Path(p).resolve().is_relative_to(sandbox) for p in paths):
            gates.append(event)
            raise RuntimeError("Unexpected external action: "+event)

    sys.addaudithook(guard)
    try:
        sys.path.insert(0,str(APP))
        import asr114, giga114, voice_setup116 as helper
        modules = (asr114, giga114, helper)
        sources = {}
        for module in modules:
            path = Path(module.__file__).resolve()
            must(path.parent==APP and sha(path)==sha(ROOT/path.name), "Stale staged "+path.name)
            sources[path.name] = sha(path)
        must(sha(APP/"silero_vad.onnx")==giga114.VAD_SHA256, "VAD hash mismatch")
        warmed = []

        class Existing(asr114.Manager):
            @property
            def giga(self):
                return SharedPackage(PACKAGE)

            def giga_line(self, pcm):
                # This is the single model-start boundary. Never call the real worker here.
                must(pcm==b"", "Unexpected non-empty audio")
                warmed.append("empty")
                return ""

        start = time.perf_counter()
        manager = Existing(profile)
        verified = time.perf_counter()
        must(manager.engine=="giga" and manager.giga_ready(), "Pinned package validation failed")
        must(not config.exists(), "Implicit detection changed settings")
        must(manager.install_default()=="ready", "Default installation failed")
        first = time.perf_counter()
        must(json.loads(config.read_text("utf8"))=={"engine":"giga","language":"ru"}, "GigaAM not selected")
        stored = config.read_bytes()
        must(manager.install_default()=="ready" and config.read_bytes()==stored, "Repeat selection differs")
        second = time.perf_counter()
        must(manager.total==manager.done==0 and len(warmed)==2, "Unexpected transfer or warmup count")
        verified_files = len(manager.verified)
        manager.close()

        # Use the actual setting writer, then reopen without the optional library.
        prior = asr114.Manager(profile)
        prior.select("vosk","ru")
        prior.close()
        original = config.read_bytes()
        with_vosk = Existing(profile)
        must(with_vosk.install_default()=="vosk" and config.read_bytes()==original, "Vosk overridden")
        with_vosk.close()
        cancel = threading.Event()
        cancel.set()
        stopped = asr114.Manager(profile)
        must(helper.install(stopped,cancel,print)=="cancelled" and config.read_bytes()==original,
             "Skipping the package modified the selection")
        stopped.close()

        # Exercise only the pre-network installer branch with simulated App identity.
        # In particular, even a missing or damaged Whisper install must not be overwritten.
        original_exe, original_file = sys.executable, helper.__file__
        try:
            sys.executable = str(private_app/"runtime/python.exe")
            helper.__file__ = str(private_app/"voice_setup116.py")
            for name, lang in (("base","en"),("small","uk"),("vosk","ru")):
                choice = json.dumps({"engine":name,"language":lang}).encode()
                config.write_bytes(choice)
                expected = "vosk" if name=="vosk" else "whisper"
                must(helper.setup()==expected and config.read_bytes()==choice, "Installer changed "+name)
        finally:
            sys.executable, helper.__file__ = original_exe, original_file
        must(not gates and len(warmed)==2, "Unexpected network, disk, model or process activity")
        return dict(version="1.1.1-rc6", sources=sources, package="pinned read-only",
                    available_mib_before=ram, available_mib_after=available_mb(),
                    verified_files=verified_files, asset_bytes=sum(x[2] for x in giga114.ASSETS.values()),
                    verify_ms=round((verified-start)*1000), setup_ms=round((first-verified)*1000),
                    repeat_ms=round((second-first)*1000), transferred_bytes=0, network=False,
                    microphone=False, inference=False, worker_start="two intercepted warmups",
                    reused=True, selected="giga", preserved=["vosk","base-en","small-uk"],
                    skip_preserved=True, installer_identity="simulated for preference checks only")
    finally:
        active = False


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="voice-install-test-",dir=OUT) as folder:
        result = run(Path(folder))
    print(json.dumps(result, indent=2))
