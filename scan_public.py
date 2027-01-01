"""Fail closed on probable secret data. No extraction, credentials or matched values in output.
Scans filenames, source, reports and nested archive text. Not OCR or a PE decompiler.
"""
import hashlib
import io
import re
import struct
import sys
import zipfile
from pathlib import Path

BOOT_SIZE = 1997576
BOOT = "63E5BF691A7EF836950A28AB98DCA63A0572BDADABE15A69588E61CF7F1812A1"
END = struct.Struct("<4s4H2LH")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest().upper()


def layout(stream):
    # pack1223.installer appends an ordinary, commentless ZIP and the fixed bootstrap.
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



TEXT=set(("py pyw cs txt md json jsonl ndjson tsv csv xml log ini yml yaml template js cjs mjs ts css html svg rst h cpp "
          "conf toml config map sh bat ps1 cmd url cfg manifest pth sql pem pub env cert sha256").split())
NEST={".zip",".whl",".docx",".jar",".nupkg"}
FORBIDDEN=re.compile(r"(?i)(?:^|/)(?:\.env(?:\.\w+)?|\.git|\.aws|secrets?\.(?:json|txt)|cookies(?:\.sqlite|\.txt)?|id_(?:rsa|ed25519)|login data|(?:history|profile|settings)\.(?:sqlite|db|dpapi)|[^/]*\.(?:pfx|p12|key|dpapi|private))(?:/|$)")
KEY=re.compile(r"(?<![\w-])(?:gsk_[\w-]{16,}|(?:hf_|csk-|tvly-|BSA)[\w-]{16,}|sk-(?:or-v1-|proj-)?[\w-]{21,}|AIza[\w-]{26,}|gh[pousr]_[\w-]{24,}|github_pat_[\w-]{22,}|nvapi-[\w-]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16}|eyJ[\w-]{14,}\.[\w-]{12,}\.[\w-]{10,}|xox[baprs]-[\w-]{18,}|\d{8,11}:[\w-]{32,40})")
AUTH=re.compile(r"""(?i:-----BEGIN (?:[\w ]+ )?PRIVATE KEY-----|\b(?:bearer|basic)\s+[\w.+/=-]{20,}|https?://[^\s/:@]{2,40}:[^\s/@]{3,80}@|\b(?:password|passwd|passphrase|api[ _-]?key|x-subscription-token|access_?token|secret_?key|auth_?token|client_?secret|admin_?token|private_?key)\b["']?\s*[:=]\s*["'][^\r\n"'\s{}$]{8,150}["']|[?&](?:access_token|key|token|password|signature)=[\w/+-]{12,})""")
PROFILE=re.compile(r"(?i:\b[A-Z]:[/\\]+(?:Users|Documents and Settings)[/\\]+[\w.-]+|/(?:home|Users)/[\w.-]+/|\\\\[\w.-]+\\Users\\[\w.-]+|@(?:gmail|outlook|hotmail|yahoo|icloud|protonmail)\.com\b)")
RULES={"token":KEY,"auth":AUTH,"profile":PROFILE}
# Original public license attribution and Guest path test, as independently pinned in RC12.3.
REVIEWED={
    "meshopt_decoder.module.js":"01f48524f4bac6141eaba07e94cc36e7ee56f311796fa6117c159842941b0468",
    "test_preferences110.py":"92e72c26a04ff529a743f69113159531f83963bf87ef661976b9ded072a96a61",
}


# Existing public RC12.3 signals. Suppress only the same rule on the same
# dependency/test path if the entire file is byte-identical to the pinned one.
BASELINE={
    ("profile","core!/PIL/IcoImagePlugin.py"): "0d9a018f6ccabfbe9293de8f2aaf1e97d69900cd89df050b56a3dea27a3fd33d",
    ("profile","core!/PIL/ImageMorph.py"): "56bd50401e6f198a4655f7d11894287781fbfc095098ede5f81961a5a61e0f22",
    ("profile","core!/speech/filelock-4.6.1.dist-info/METADATA"): "a09681aeaf6c5cbff7a80bb28bbfe791373acd02f2c8bb3e8ed7d23f2c6841ad",
    ("profile","core!/speech/filelock-4.6.1.dist-info/sboms/filelock.cdx.json"): "a694b40b12cfa4ad0d6e0ef5a31615c06d81db77feaaa9a910e2950ad5ad2913",
    ("auth","core!/speech/fsspec/spec.py"): "add54e74430d1167f8f9f5ac5349bebe811234f5055899dda3b4ac1c5b98603b",
    ("profile","core!/speech/mpmath-1.3.0.dist-info/METADATA"): "44b66ea444b9c0d19ae94815d356bf047ae6b680c19268b5c265687cd6a81406",
    ("profile","core!/speech/networkx/algorithms/link_analysis/hits_alg.py"): "188bcad9dd12652da63759183ff47bbc58edf11be4c6f82cc0fd0299f8f1add3",
    ("profile","core!/speech/networkx/algorithms/link_prediction.py"): "518a3f2c982855770cd622cc5ecc0cda0e23bd4266bf1967ddee5b55f5f1435d",
    ("profile","core!/speech/numpy/__config__.py"): "d24527e27e042efddee431defcd0a1316b3c0984eb48a93c68d4cc48fc37b6d0",
    ("profile","core!/speech/numpy/lib/_datasource.py"): "dbbf26c57ccd4d2dc435304f4418f967411261230fa2f9850e1788f57db7ea1f",
    ("profile","core!/speech/numpy/random/LICENSE.md"): "b4bc2f4fa1c95778f1ed3dd8f14706bece399475b978f9f34b5d3cd72521b48a",
    ("profile","core!/speech/numpy-2.5.0.dist-info/DELVEWHEEL"): "cecc645ca613a47bc7de8407d4943299412b0559bf61e72fd67ba6f704830d5f",
    ("profile","core!/speech/numpy-2.5.0.dist-info/licenses/numpy/random/LICENSE.md"): "b4bc2f4fa1c95778f1ed3dd8f14706bece399475b978f9f34b5d3cd72521b48a",
    ("profile","core!/speech/sympy/crypto/crypto.py"): "88011153941ff468b3114314cb14e04d4048d14f50a5291b462af69ef2882940",
    ("profile","core!/speech/sympy/physics/wigner.py"): "2f9432cc3e321f84b24e4efe58209dd3b5cad3f3ddf67cfbb07c28db339657b2",
    ("profile","core!/speech/sympy-1.14.0.dist-info/licenses/AUTHORS"): "82b1038521b0696c63c90b31ed4a0a2c9c4c16871c648b157b07ca44b6f18f8d",
    ("profile","core!/speech/torch/_appdirs.py"): "acb6bd2286e7adaf9cda85f29d5f71b3b76b3e2a24e50652a18a7e6204e104eb",
    ("profile","core!/speech/torch/fx/passes/graph_drawer.py"): "004419b345342cb9ae1591f1162386d153b09954a99e4106b30f128db50a0530",
    ("profile","core!/speech/torch/utils/benchmark/utils/valgrind_wrapper/timer_interface.py"): "85f6ec49d5407e604fe83530c051033568f39889704e87329f1d46ecac7dce03",
    ("profile","core!/speech/typing_extensions-4.16.0.dist-info/METADATA"): "b05084ca1d50879865178d9fff9fabeab61bdfb1f361bfbde95421ffc8f9be46",
    ("auth","windows/astra-client/test_121_browser.cjs"): "d0fe3545c892251bb72f78be72f114bcca735d0c15b91e591f05f7d132219961",
    ("auth","windows/astra-client/test_122_browser.cjs"): "fcdc98af32c989b1c795d04399ab59049b3c08d517478dc6dec80036426cb318",
    ("auth","windows/astra-client/test_documents117.py"): "408e718cfd22f5e26f6655dd3284801610f705bc73b9d9b94c1934fc97f6b66d",
    ("profile","windows/astra-client/test_retrieve122.py"): "f2d87dfb6774378bcfffc877c0e43bbe46dc1045e5e89490165260d5466372cf",
}


class Review:
    def __init__(self):
        self.texts=self.entries=self.failures=self.total=self.unchanged=0

    def warn(self,name,kind,line=0):
        self.failures+=1
        if self.failures<=24:
            label=name if (re.fullmatch(r"[a-zA-Z0-9./_!-]{1,205}",name) and
                           not any(r.search(name) for r in RULES.values()) and not FORBIDDEN.search(name)) else "redacted"
            print("REVIEW",label,"line",line,kind,flush=True)

    def visit(self,name,size,read,level=0):
        self.entries+=1
        filename=name.rsplit("/",1)[-1]
        if (FORBIDDEN.search(name) or any(r.search(name) for r in RULES.values())
                or ".." in name.split("/") or "\\" in name or ":" in name or name.startswith("/")):
            self.warn(name,"unsafe_path")
            return
        ext=Path(filename).suffix.lower()
        if ext in NEST:
            require(level<=2 and size<=64*2**20,"Archive exceeds scan policy")
            with zipfile.ZipFile(io.BytesIO(read())) as nested:self.archive(name,nested,level+1)
            return
        if ext.lstrip(".") not in TEXT and (ext or size>1024*1024):return
        self.total+=size
        require(size<=24*2**20 and self.total<384*2**20,"Text exceeds scan policy")
        buf=read()
        if not ext and b"\0" in buf[:80]:return
        self.texts+=1
        if filename in REVIEWED and hashlib.sha256(buf).hexdigest()==REVIEWED[filename]:return
        code="utf-16" if buf.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"
        body=buf.decode(code,"replace")
        path=re.sub(r"^AstraOS-1\.1\.1-rc12\.[3567]-Windows-Source\.zip!/", "",name)
        lower=buf.lower()
        for rule,rx in RULES.items():
            if code!="utf-16":
                if rule=="profile" and not any(k in lower for k in (b"@",b"users",b"/home",b"documents and settings")):continue
                if rule=="auth" and not any(k in lower for k in (b"key",b"bearer",b"basic",b"pass",b"secret",b"token",b"signature",b"://")):continue
                if rule=="token" and not (b":" in buf or any(k in lower for k in (b"gsk_",b"hf_",b"csk-",b"tvly-",b"bsa",b"sk-",b"aiza",b"gh",b"nvapi-",b"akia",b"asia",b"eyj",b"xox"))):continue
            found=rx.search(body)
            if not found:continue
            if BASELINE.get((rule,path))==hashlib.sha256(buf).hexdigest():
                self.unchanged+=1
                continue
            self.warn(name,rule,body.count("\n",0,found.start())+1)

    def archive(self,label,z,level=0):
        paths=set()
        for info in z.infolist():
            require(info.filename.casefold() not in paths,"Duplicate archive path")
            paths.add(info.filename.casefold())
            if not info.is_dir():self.visit(label+"!/"+info.filename,info.file_size,lambda:z.read(info),level)


def scan(files):
    review=Review()
    for path in files:
        require(path.is_file() and not path.is_symlink() and path.absolute()==path.resolve(),"Unsafe scan path")
        if path.suffix==".exe":
            with path.open("rb") as stream:
                start,end=layout(stream)
                with zipfile.ZipFile(Part(stream,start,end)) as core:review.archive("core",core)
        else:
            review.visit(path.name,path.stat().st_size,path.read_bytes)
    print("Public inventory:",review.entries,"entries,",review.texts,"text files,",review.total,"text bytes,",review.unchanged,"unchanged baseline signals,",review.failures,"alerts",flush=True)
    require(not review.failures,"Public scan requires review. No matched content printed.")


if __name__=="__main__":
    require(len(sys.argv)>1,"Specify one or more files")
    scan(Path(arg) for arg in sys.argv[1:])
