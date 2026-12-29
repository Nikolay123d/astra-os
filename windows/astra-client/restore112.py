"""Recover pinned binary dependencies for pack112.py without launching the installer."""
import argparse
import hashlib
import re
import struct
import tempfile
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
VERSION = "1.1.1-rc2"
BOOT_SIZE = 1997576
BOOT = "63E5BF691A7EF836950A28AB98DCA63A0572BDADABE15A69588E61CF7F1812A1"
CHESS = "6D333556F9FF5194B1BFF253016EF524818F33620902C27E6CE3D570C3433D38"
VOICE = "50081637B602126EE06CB3BC8A744D25651D2DA149EE8864B9A379BFDD934437"
CHESS_NAME = "AstraOS-1.1.0-Chess.zip"
END = struct.Struct("<4s4H2LH")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest().upper()


def layout(stream):
    # pack112.installer appends an ordinary, commentless ZIP and the fixed bootstrap.
    end = stream.seek(0, 2) - BOOT_SIZE
    require(end > END.size, "Truncated installer")
    stream.seek(end - END.size)
    tag, disk, first, here, total, length, offset, comment = END.unpack(stream.read(END.size))
    require(tag == b"PK\x05\x06" and not (disk or first or comment) and 0 < here == total < 65535,
            "Unsupported installer layout or ZIP64")
    start = end - END.size - length - offset
    require(start > 0 and length > 0 and offset > 0, "Invalid archive offsets")
    stream.seek(0)
    require(stream.read(2) == b"MZ", "Missing Windows stub")
    stream.seek(start)
    require(stream.read(4) == b"PK\x03\x04", "Invalid archive start")
    stream.seek(end)
    require(digest(stream) == BOOT, "WebView bootstrap SHA-256 mismatch")
    return start, end


def copy_part(src, dest, offset, size):
    src.seek(offset)
    with dest.open("xb") as out:
        while size:
            block = src.read(min(size, 1024 * 1024))
            require(block, "Unexpected end of input")
            out.write(block)
            size -= len(block)
    with dest.open("rb") as f:
        return digest(f)


def check_core(path):
    with zipfile.ZipFile(path) as z:
        require(z.read("version.txt").strip() == VERSION.encode("ascii"), "Wrong Astra version")
        for name in ("runtime/python.exe", "WebView2Loader.dll", "Microsoft.Web.WebView2.Core.dll",
                     "Microsoft.Web.WebView2.WinForms.dll", "speech-libs/vosk/libvosk.dll", "AstraOS.exe"):
            require(z.getinfo(name).file_size > 0, "Missing " + name)
        with z.open("speech/v5_5_ru.pt") as voice:
            require(digest(voice) == VOICE, "Silero SHA-256 mismatch")


def restore(installer, sha, chess, check_only=False):
    require(re.fullmatch("[a-fA-F0-9]{64}", sha), "Supply the trusted SHA-256 for the EXE")
    target = BASE / "dist" / f"AstraOS-{VERSION}-Windows-x64.exe"
    if not check_only:
        require(installer.resolve() != target.resolve(), "Keep the original installer outside dist")
        require(not target.exists(), "Use a fresh source directory. Build output exists")
        stage = BASE / "out/win112/release"
        require(not stage.exists() or not any(stage.iterdir()), "Use a clean release directory")
    with installer.open("rb") as exe, chess.open("rb") as addon:
        require(digest(exe) == sha.upper(), "Installer SHA-256 mismatch")
        start, end = layout(exe)
        with tempfile.TemporaryDirectory(prefix="restore111-", dir=BASE) as folder:
            temp = Path(folder)
            core = temp / "core.zip"
            bootstrap = temp / "bootstrap.exe"
            module = temp / CHESS_NAME
            require(copy_part(addon, module, 0, addon.seek(0, 2)) == CHESS, "Chess SHA-256 mismatch")
            require(copy_part(exe, bootstrap, end, BOOT_SIZE) == BOOT, "WebView SHA-256 mismatch")
            core_sha = copy_part(exe, core, start, end - start)
            check_core(core)
            print(f"{VERSION}: EXE, WebView, Silero, chess verified. core.zip SHA-256 {core_sha}")
            if check_only:
                return
            todo = []
            for source, dest, expected in ((bootstrap, BASE/"cache/bootstrap.exe", BOOT),
                                           (module, BASE/"dist"/CHESS_NAME, CHESS),
                                           (core, BASE/"out/win110/core.zip", core_sha)):
                if dest.exists():
                    with dest.open("rb") as f:
                        require(digest(f) == expected, f"Existing file differs: {dest.name}. Use fresh sources")
                else:
                    todo.append((source, dest))
            for source, dest in todo:
                dest.parent.mkdir(parents=True, exist_ok=True)
                source.rename(dest)
                print("Restored", dest.relative_to(BASE))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path, required=True)
    parser.add_argument("--sha256", required=True, help="Trusted EXE digest from independently verified SHA256SUMS.txt")
    parser.add_argument("--chess", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true", help="Verify in temporary storage without installing files")
    args = parser.parse_args()
    try:
        restore(args.installer, args.sha256, args.chess, args.check_only)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Restore failed: {exc}\n")
