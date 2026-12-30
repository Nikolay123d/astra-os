"""Recover pinned binary dependencies for pack1221.py without launching the installer."""
import argparse
import hashlib
import re
import struct
import json
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
VERSION = "1.1.1-rc12.1"
PRIOR = "1.1.1-rc12"
PRIOR_SHA = "93CAABE36D3935FE0791C36E9249385E4125197A327E18BDB90BDE692A83A986"
OUT = BASE/"out/win1221"
REPORT = BASE/"out/win1221/stream-check.json"
VAD = {
    "silero_vad.onnx": ("F6F4407B41E05E277E7F5CFD9B9AE957B1DFE763C6076A934734C0B448E09B31", 2204103),
    "licenses/silero-vad-license.txt": ("2E63E9A38B6E8FC0C7BC37CE174CACA1862870856C6DAF5697CFB785E925520B", 1075),
}
MUSIC = "E6E8FEF0AAE99F167A2D36E0E0A552B9201AD1EE1051E9E338A918169A7830C3"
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
    # pack1221.installer appends an ordinary, commentless ZIP and the fixed bootstrap.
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


class Part:
    """Seekable slice for check-only verification without a duplicate ZIP on disk."""
    def __init__(self, stream, start, end):
        self.stream, self.start, self.size = stream, start, end-start
        self.seek(0)
    def tell(self):
        return self.stream.tell()-self.start
    def seekable(self):
        return True
    def seek(self, offset, whence=0):
        pos = (0, self.tell(), self.size)[whence]+offset
        if not 0 <= pos <= self.size:
            raise OSError("Seek outside installer component")
        return self.stream.seek(self.start+pos)-self.start
    def read(self, n=-1):
        left = self.size-self.tell()
        return self.stream.read(left if n<0 else min(n,left))
    def digest(self):
        self.seek(0)
        h = hashlib.sha256()
        while block := self.read(1024*1024):
            h.update(block)
        return h.hexdigest().upper()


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


def files(z):
    out={}
    for info in z.infolist():
        if info.is_dir():
            continue
        name=info.filename
        safe_name(name)
        require(name not in out and not info.flag_bits & 1, "Duplicate or encrypted entry: "+name)
        out[name]=info
    return out


def safe_name(name):
    require(name and not re.search(r'[\\:\x00-\x1f]',name) and
            all(p and not p.endswith((" ",".")) for p in name.split("/")), "Invalid archive path")


def pinned_header(exe, expected):
    require(re.fullmatch("[a-fA-F0-9]{64}",expected),"Trusted SHA-256 required")
    require(digest(exe)==expected.upper(),"Installer SHA-256 mismatch")
    start,end=layout(exe)
    require(start<=32*1024**2,"Oversize installer stub")
    exe.seek(0)
    head=exe.read(start)
    # C# /resource entries consist of a little-endian uint length plus raw bytes.
    def resource(marker):
        offset=head.find(marker)
        require(offset>=4,"Embedded resource missing")
        size=struct.unpack_from("<I",head,offset-4)[0]
        require(offset+size<=len(head) and size>0,"Invalid resource length")
        return head[offset:offset+size]
    manifest=resource(b"core\t")
    require(hashlib.sha256(resource(b"RIFF")).hexdigest().upper()==MUSIC,"Installer audio SHA mismatch")
    entries={"core":{},"chess":{}}
    seen=set()
    for row in manifest.decode("utf8").splitlines():
        kind,sha,length,name=row.split("\t")
        safe_name(name)
        require(kind in entries and name.casefold() not in seen and length.isdecimal()
                and re.fullmatch("[0-9A-F]{64}",sha),"Malformed manifest row")
        seen.add(name.casefold())
        entries[kind][name]=(sha,int(length))
    require(entries["core"].get("speech/v5_5_ru.pt",("",))[0]==VOICE,"Silero SHA mismatch")
    require("OperaBoard.exe" in entries["chess"],"Missing chess component")
    for filename in ("runtime/python.exe","Microsoft.Web.WebView2.Core.dll","WebView2Loader.dll",
                     "Microsoft.Web.WebView2.WinForms.dll","AstraOS.exe","speech-libs/vosk/libvosk.dll"):
        require(entries["core"].get(filename,("",0))[1]>0,"Missing "+filename)
    core=Part(exe,start,end)
    core_sha=core.digest()
    for pin in (core_sha,BOOT,CHESS):
        require(pin.encode("utf-16le") in head,"Mismatch between C# assembly and components")
    with zipfile.ZipFile(core) as z:
        version=z.read("version.txt").decode("ascii").strip()
        require(version in (VERSION,PRIOR) and version.encode("utf-16le") in head,"Unexpected package version")
        if version==PRIOR:
            require(expected.upper()==PRIOR_SHA,"Rebuild input must be the known RC12")
        else:
            require(set(("asr114.py","giga114.py","voice_setup116.py"))<=set(entries["core"]),"Missing ASR module")
            for member in ("images117.py","documents117.py","works117.py","editorial120.py","videos119.py","web/clarify117.js"):
                require(entries["core"].get(member,("",0))[1]>0,"Missing RC12.1 feature: "+member)
            require(all(entries["core"].get(n)==v for n,v in VAD.items()),"Silero VAD or license mismatch")
        require(set(files(z))==set(entries["core"]),"Core inventory mismatch")
    return core,entries,version,core_sha


def audit(z,expected):
    members=files(z)
    require(set(expected)==set(members),"ZIP inventory does not match manifest")
    total=0
    for name,(sha,length) in expected.items():
        info=members[name]
        require(info.file_size==length,"Invalid size: "+name)
        with z.open(info) as member:
            # ZipExtFile also checks CRC-32 at EOF.
            require(digest(member)==sha and member.tell()==length,"SHA-256 mismatch: "+name)
        total+=length
    return {"files":len(expected),"bytes":total}


def restore(installer,sha,chess,check_only,report=None):
    installer=installer.resolve(strict=True)
    chess=chess.resolve(strict=True)
    with installer.open("rb") as exe,chess.open("rb") as addon:
        core,entries,version,core_sha=pinned_header(exe,sha)
        require(digest(addon)==CHESS,"Chess archive SHA mismatch")
        with zipfile.ZipFile(core) as z,zipfile.ZipFile(addon) as modules:
            counts={"core":audit(z,entries["core"]),"chess":audit(modules,entries["chess"])}
        result={"test":"read-only embedded manifest and ZIP SHA-256 + CRC-32",
                "version":version,"file":installer.name,"sha":sha.lower(),
                "size":installer.stat().st_size,"core_sha256":core_sha.lower(),
                "bootstrap_sha256":BOOT.lower(),"music_sha256":MUSIC.lower(),
                "chess_sha256":CHESS.lower(),"checked":counts,
                "executed":False,"installed":False}
        if check_only:
            require(version==VERSION,"Expected RC12.1 for release audit")
            report = report or REPORT
        else:
            require(version==PRIOR,"Only the pinned RC12 donor is allowed")
            require(not (BASE/"out/win1221/release").exists(),"Start with a clean source tree")
            with (BASE/"out/win113/music.wav").open("rb") as wav:
                require(digest(wav)==MUSIC,"Music source differs")
            for src,dest,pos,count,expected in (
                (exe,BASE/"cache/bootstrap.exe",core.start+core.size,BOOT_SIZE,BOOT),
                (addon,BASE/"dist"/CHESS_NAME,0,chess.stat().st_size,CHESS)):
                dest.parent.mkdir(parents=True,exist_ok=True)
                if dest.exists():
                    with dest.open("rb") as f:actual=digest(f)
                else:
                    actual=copy_part(src,dest,pos,count)
                require(actual==expected,"Dependency differs: "+dest.name)
            OUT.mkdir(parents=True,exist_ok=True)
            with (OUT/"base.json").open("x",encoding="utf8") as f:
                json.dump({"installer":str(installer),"sha":sha.upper()},f)
            print("Base recorded. Keep the installer available for pack1221.py.")
        data=json.dumps(result,ensure_ascii=False,indent=2)
        print(data)
        if report:
            dest=report.absolute()
            require(dest==REPORT and
                    dest.resolve()==dest and (not dest.exists() or dest.stat().st_nlink==1),
                    "Use out/win1221/stream-check.json for the audit")
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("x", encoding="utf8") as log:
                log.write(data+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer",type=Path,required=True)
    parser.add_argument("--sha256",required=True)
    parser.add_argument("--chess",type=Path,required=True)
    parser.add_argument("--check-only",action="store_true",help="Only audit RC12.1 without extracting files")
    parser.add_argument("--report",type=Path,help="Audit report out/win1221/stream-check.json (no overwrite)")
    args=parser.parse_args()
    try:
        restore(args.installer,args.sha256,args.chess,args.check_only,args.report)
    except (ValueError,OSError,zipfile.BadZipFile,KeyError) as exc:
        parser.exit(1,f"Package rejected: {exc}\n")
