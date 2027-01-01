"""Astra OS RC12.6. Build a verified Windows installer without staging a second ZIP."""
from pathlib import Path
from contextlib import contextmanager
from dataclasses import dataclass
import argparse
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib

import public_scene
from restore1226 import (BASE as C, OUT as O, VERSION, PRIOR, PRIOR_SHA, MUSIC, BOOT,
                        BOOT_SIZE, CHESS, CHESS_NAME, VAD, require, digest, pinned_header,
                        safe_name, audit)
stage=O/"release"
D=Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")
dist=C/"dist"
chess=dist/CHESS_NAME
setup=dist/f"AstraOS-{VERSION}-Windows-x64.exe"
bootstrap=C/"cache/bootstrap.exe"
sources=C/"out/win110/src"
music=C/"out/win113/music.wav"
prior=C/"out/win1223/release"
cs="AstraDesk.cs ChatWindow.cs DesktopShot.cs Programs.cs VisualActions.cs WindowControl.cs".split()
py=("client.py resourceflow125.py resources125.py searchproviders125.py services125.py imageproviders125.py document_spec127.py export_gate127.py visual_generator.py research113.py planner112.py local_engine.py skills_core.py voice.py browser111.py "
    "weights.py preferences.py memory_store.py listener.py asr114.py giga114.py voice_setup116.py images117.py documents117.py works117.py videos119.py editorial120.py review1222.py chatsearch1223.py").split()
common="astra_memory capabilities expert_api knowledge local_qwen provider_health quota_ledger research state_map".split()
# No source, configuration, executable output, model prompts or web file is ever written through a link.
# Only immutable vendor directories are eligible for read-only reuse.
vendor={"speech","speech-libs","engine","vosk-model-small-ru-0.22","PIL"}
PROMPTS="speech/prompts121.zip"
PROMPT_SHA="703641CD0497A9C5ECFA9DF07DB39BF757A7C28812071EE496232781AF359770"
block=1024**2
u32=2**32-1


def sha(path):
    with path.open("rb") as f:return digest(f)


def safe(path):
    require(path.is_relative_to(C) and path.resolve()==path,"Unsafe build path: "+path.name)
    return path


def private(path):
    safe(path)
    require(not path.exists() or path.is_file() and path.stat().st_nlink==1,
            "Refusing to overwrite shared resource: "+path.name)
    return path


@contextmanager
def baseline():
    source=dist/f"AstraOS-{PRIOR}-Windows-x64.exe"
    pin=PRIOR_SHA
    if (O/"base.json").is_file():
        cfg=json.loads((O/"base.json").read_text("utf8"))
        source, pin=Path(cfg["installer"]),cfg["sha"]
    require(pin.upper()==PRIOR_SHA,"Only the pinned RC12.3 donor is allowed")
    require(source.resolve()!=setup.resolve(),"Keep donor installer outside the release output")
    with source.open("rb") as f:
        core,rows,version,_=pinned_header(f,pin)
        with zipfile.ZipFile(core) as z:
            yield f,core,z,rows,version


def dependency(z,name,expected,can_link):
    dst=safe(stage/name)
    if dst.exists():
        require(dst.is_file() and sha(dst)==expected,"Unexpected staged dependency: "+name)
        return
    dst.parent.mkdir(parents=True,exist_ok=True)
    old=prior/name
    if can_link and name.split("/",1)[0] in vendor and old.is_file():
        safe(old)
        if old.stat().st_size==z.getinfo(name).file_size and sha(old)==expected:
            os.link(old,dst)
            return
    # Fresh sources have no RC12.3 stage. Extract directly from the trusted installer.
    with z.open(name) as src,dst.open("xb") as out:
        shutil.copyfileobj(src,out,block)
    require(sha(dst)==expected,"Dependency digest failed: "+name)


def copy(src,dst):
    private(dst)
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)


def stage_files():
    from scene111 import fix
    from scene113 import enhance
    require((C/"web/clarify117.js").is_file(),"Source missing: web/clarify117.js")
    for name in py:
        require((C/name).is_file(),"Source missing: "+name)
    require(not safe(stage).exists(),"Existing stage preserved. Use a fresh release directory.")
    require(not setup.exists() and not setup.with_suffix(".exe.sha256").exists(),"Existing release preserved.")
    safe(stage).mkdir(parents=True,exist_ok=False)
    web=safe(stage/"web")
    web.mkdir(exist_ok=True)
    for path in web.rglob("*"):
        if path.is_file():private(path)
    # No post-processor touches any path outside the private web directory.
    owned={*VAD,PROMPTS,"AstraOS.exe","version.txt","runtime/python314._pth","tools/tools.py",*py}
    if (C/"shared").is_dir():
        owned.update(n+".py" for n in common)
    with baseline() as (_,core,z,rows,version):
        # Do not let a stray backup in web/ become a public asset.
        for src in (C/"web").iterdir():
            if src.is_file() and src.suffix in (".html",".js",".css",".png"):
                require(safe(src).is_file() and ("web/"+src.name in rows["core"] or src.name=="resources125.js"),"Review new public resource: "+src.name)
        for name,(expected,_) in rows["core"].items():
            if name in owned or name.startswith("web/"):continue
            dependency(z,name,expected,version==PRIOR)
    for name in py:copy(C/name,stage/name)
    copy(C/PROMPTS,stage/PROMPTS)
    for name,(expected,size) in VAD.items():
        local=C/"vendor"/Path(name).name
        src=local if local.exists() else C.parent/Path(name).name
        require(src.stat().st_size==size and sha(src)==expected,"Unpinned VAD dependency: "+name)
        copy(src,stage/name)
    if (C/"shared").is_dir():
        for name in common:copy(C/"shared"/(name+".py"),stage/(name+".py"))
    copy(C/"tools.py",stage/"tools/tools.py")
    for f in (C/"out/win110/core/web").glob("*"):
        if f.is_file() and f.name not in ("astra.glb","app.js","index.html","app.css"):copy(f,web/f.name)
    for f in (C/"web").glob("*"):
        if f.suffix in [".html",".js",".css",".png"]:copy(f,web/f.name)
    public_scene.prepare(web)
    fix(web)
    enhance(web)
    from scene119 import headset
    headset(web)
    for f in web.glob("*.js"):
        if (C/"web"/f.name).exists():subprocess.run(["node","--check",str(f)],check=True)
    private(stage/"runtime/python314._pth").write_text("python314.zip\n.\n..\n../vision\n","ascii")
    private(stage/"client.py").write_text((C/"client.py").read_text("utf8").replace("import numpy, _winapi","import _winapi"),"utf8")
    private(stage/"version.txt").write_text(VERSION+"\n","ascii",newline="\n")
    refs=["System.Drawing","System.Windows.Forms","System.Web.Extensions","System.Core","Microsoft.CSharp"]
    refs+=[str(D/"WPF"/s) for s in ("UIAutomationClient","UIAutomationTypes","WindowsBase","System.Speech")]
    refs+=[str(stage/("Microsoft.Web.WebView2."+x)) for x in ("Core","WinForms")]
    subprocess.run([D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64","/target:winexe",
                    "/win32icon:Astra.ico","/out:"+str(private(stage/"AstraOS.exe")),
                    *["/r:"+n+".dll" for n in refs],"Client.cs","BrowserCommands.cs","Remote113.cs","NativeButton125.cs",
                    *[sources/n for n in cs]],check=True)
    subprocess.run([stage/"runtime/python.exe","-B","-I","-X","utf8","-c",
                    "import client, voice, listener, browser111, asr114, giga114, planner112, voice_setup116, images117, documents117, works117, editorial120, review1222, chatsearch1223; assert callable(editorial120.evidence_issue); assert callable(asr114.Manager.install_default); "
                    "assert voice.settings({})['installed']; "
                    "assert all(voice.prompt(t,'kseniya') for t in voice.GUIDE); print('runtime OK')"],
                   cwd=stage,check=True)
    print("Private RC12.6 client and UI staged. Shared runtime data must be treated as read-only.")


@dataclass
class Entry:
    name:str
    digest:str
    size:int
    length:int
    method:int
    crc:int
    offset:int
    data:bytes|None


def compressed_start(core,info):
    core.seek(info.header_offset)
    prefix=core.read(30)
    require(len(prefix)==30 and prefix[:4]==b"PK\x03\x04","Missing local ZIP header")
    a,b=struct.unpack_from("<HH",prefix,26)
    pos=info.header_offset+30+a+b
    require(pos+info.compress_size<=core.size and info.compress_type in (0,8),"Unsupported ZIP entry")
    return pos


def indexed_rows(core,z,rows):
    # The donor EXE is pinned as a whole, including its manifest and compressed bytes.
    allowed=set(rows["core"])|set(py)|set(VAD)|{PROMPTS}
    allowed.update("web/"+p.name for p in (C/"web").glob("*") if p.suffix in (".html",".js",".css",".png"))
    records=[]
    seen=set()
    changed=0
    for f in sorted(stage.rglob("*")):
        if not f.is_file() or "__pycache__" in f.parts:continue
        n=f.relative_to(stage).as_posix()
        safe_name(n)
        require(n in allowed and n.casefold() not in seen and safe(f).is_file(),"Unexpected stage entry: "+n)
        require(f.suffix.lower() not in (".dpapi",".jsonl",".sqlite3",".log",".env",".bak",".lnk",".pgn",".pyc",".gguf",".wav")
                and not (f.suffix.lower()==".glb" and n!="web/astra.glb"),"Private file: "+n)
        seen.add(n.casefold())
        size=f.stat().st_size
        val=sha(f)
        if n in VAD:require(VAD[n]==(val,size),"VAD dependency changed: "+n)
        if rows["core"].get(n)==(val,size):
            src=z.getinfo(n)
            require(src.file_size==size,"Invalid pinned ZIP member")
            records.append(Entry(n,val,size,src.compress_size,src.compress_type,src.CRC,compressed_start(core,src),None))
        else:
            require(n.split("/",1)[0] not in vendor or n==PROMPTS,"Changed immutable dependency: "+n)
            changed+=size
            require(changed<=64*1024**2,"Large unexpected changes, review before packaging")
            raw=f.read_bytes()
            require(hashlib.sha256(raw).hexdigest().upper()==val,"File changed while packaging: "+n)
            data=zlib.compress(raw,3,wbits=-15)
            records.append(Entry(n,val,size,len(data),8,zlib.crc32(raw),0,data))
    must_have=set(rows["core"])|set(py)|set(VAD)|{"web/clarify117.js","web/resources125.js",PROMPTS}
    require(sha(stage/PROMPTS)==PROMPT_SHA,"Wrong voice reply resource")
    require(must_have<={r.name for r in records},"Missing runtime or client component")
    for n in ("images117.py","documents117.py","works117.py","editorial120.py","review1222.py","chatsearch1223.py","web/clarify117.js","voice_setup116.py"):
        require(sha(stage/n)==sha(C/n),"Stale RC12.6 stage: "+n)
    for n in py:
        if n=="client.py":
            require((stage/n).read_text("utf8")== (C/n).read_text("utf8").replace("import numpy, _winapi","import _winapi"),"Stale staged client")
        else:require(sha(stage/n)==sha(C/n),"Stale RC12.6 Python source: "+n)
    if (C/"shared").is_dir():
        for n in common:
            require(sha(stage/(n+".py"))==sha(C/"shared"/(n+".py")),"Stale shared module: "+n)
    require(VERSION in (stage/"voice_setup116.py").read_text("utf8"),"Update installed.version check in voice_setup116.py")
    require((stage/"version.txt").read_text("ascii").strip()==VERSION,"Stage RC12.6 before packing")
    with chess.open("rb") as addon:
        require(digest(addon)==CHESS,"Chess archive SHA mismatch")
        with zipfile.ZipFile(addon) as modules:audit(modules,rows["chess"])
    require(sha(bootstrap)==BOOT and sha(music)==MUSIC,"Bootstrap or music mismatch")
    manifest="".join(f"core\t{m.digest}\t{m.size}\t{m.name}\n" for m in records)
    manifest+="".join(f"chess\t{h}\t{length}\t{name}\n" for name,(h,length) in rows["chess"].items())
    return records,manifest.encode("utf8")


def stream_zip(core,records,output=None):
    """Emit a standard seekable ZIP32 with offsets relative to the embedded ZIP."""
    h=hashlib.sha256()
    pos=0
    def emit(blob):
        nonlocal pos
        pos+=len(blob)
        require(pos<u32,"ZIP64 unsupported")
        h.update(blob)
        if output is not None:output.write(blob)
    directory=io.BytesIO()
    for entry in records:
        name=entry.name.encode("utf8")
        # No encryption, extra fields or descriptors. Bit 11 selects UTF-8 filenames.
        fields=(20,0x800,entry.method,0,33,entry.crc,entry.length,entry.size,len(name),0)
        directory.write(struct.pack("<IHHHHHHIIIHHHHHII",0x02014b50,20,*fields,0,0,0,0,pos))
        directory.write(name)
        emit(struct.pack("<IHHHHHIIIHH",0x04034b50,*fields))
        emit(name)
        if entry.data is not None:
            emit(entry.data)
        else:
            core.seek(entry.offset)
            remaining=entry.length
            while remaining:
                chunk=core.read(min(block,remaining))
                require(chunk,"Truncated compressed component")
                emit(chunk)
                remaining-=len(chunk)
    at=pos
    emit(directory.getvalue())
    require(len(records)<65535,"Too many ZIP members")
    emit(struct.pack("<IHHHHIIH",0x06054b50,0,0,len(records),len(records),pos-at,at,0))
    return pos,h.hexdigest().upper()

def build_stub(size,core_hash):
    specs=(("core",size,core_hash),("chess",0,CHESS),("webview",BOOT_SIZE,BOOT))
    code=','.join(f'new Blob("{name}",{length}L,"{sha256}")' for name,length,sha256 in specs)
    src=(C/"Setup.cs").read_text("utf8")
    require(VERSION in src and ('"'+PRIOR+'"') not in src and "1.1.1-rc4" not in src,"Update setup version")
    generated=private(O/"setup.cs")
    generated.write_text(src+"\npartial class Setup{static Blob[] parts={"+code+"};}","utf8")
    stub=private(O/"setup.exe")
    resources=["/resource:web/aurora.png,hero.png","/resource:web/orbit.png,orbit.png",
               "/resource:logo.png,portrait.png","/resource:"+str(O/"manifest.tsv")+",manifest.tsv",
               "/resource:"+str(music)+",music.wav"]
    refs=("System.Drawing","System.Windows.Forms","System.IO.Compression",
          "System.IO.Compression.FileSystem","System.Core","Microsoft.CSharp")
    subprocess.run([D/"csc.exe","/nologo","/optimize+","/codepage:65001","/platform:x64",
                    "/target:winexe","/win32icon:Astra.ico","/out:"+str(stub),*resources,
                    *["/r:"+n+".dll" for n in refs],str(generated)],check=True)
    return stub


def assemble(core,records,manifest,packed,install):
    safe(O).mkdir(parents=True,exist_ok=True)
    m=private(O/"manifest.tsv")
    info=private(O/"package.json")
    # Do not overwrite any pre-existing private build output.
    if install:
        require(not setup.exists() and not setup.with_suffix(".exe.sha256").exists(),"Existing release preserved.")
        for n in ("setup.cs","setup.exe"):
            require(not safe(O/n).exists(),"Setup output already present: "+n)
    size,core_hash=stream_zip(core,records)
    summary=dict(version=VERSION,core_bytes=size,core_sha256=core_hash,
                 manifest_sha256=hashlib.sha256(manifest).hexdigest(),
                 files=len(records),reused=sum(x.data is None for x in records),
                 reused_compressed_bytes=sum(x.length for x in records if x.data is None))
    if packed:
        require(not m.exists() and not info.exists(),"Previous pack output preserved. Use --setup if unchanged.")
        m.write_bytes(manifest)
        info.write_text(json.dumps(summary,indent=2)+"\n","utf8")
    else:
        require(m.read_bytes()==manifest and json.loads(info.read_text("utf8"))==summary,
                "The stage changed since --pack, repeat --pack")
    print(summary,flush=True)
    if not install:return
    safe(dist).mkdir(parents=True,exist_ok=True)
    sums=setup.with_suffix(".exe.sha256")
    require(not setup.exists() and not sums.exists(),"Existing release preserved. Use a fresh release directory.")
    stub=build_stub(size,core_hash)
    needed=size+stub.stat().st_size+BOOT_SIZE
    require(shutil.disk_usage(dist).free>=needed+32*1024**2,"Insufficient space for RC12.6 installer")
    # Only one full-sized output. Compile the small stub after measuring the deterministic ZIP.
    with tempfile.TemporaryDirectory(prefix="rc1226-build-",dir=dist) as folder:
        final=Path(folder)/setup.name
        with final.open("xb") as out:
            with stub.open("rb") as f:shutil.copyfileobj(f,out,block)
            require(stream_zip(core,records,out)==(size,core_hash),"Core changed while writing installer")
            with bootstrap.open("rb") as f:shutil.copyfileobj(f,out,block)
        require(final.stat().st_size==needed,"Incomplete installer")
        fingerprint=sha(final).lower()
        final.rename(setup)
        with sums.open("x",encoding="ascii",newline="\n") as out:
            out.write(f"{fingerprint}  {setup.name}\n")
        print(setup.name,needed,fingerprint)


if __name__=="__main__":
    os.chdir(C)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",action="store_true")
    parser.add_argument("--pack",action="store_true")
    parser.add_argument("--setup",action="store_true")
    args=parser.parse_args()
    require(args.stage or args.pack or args.setup,"Select --stage, --pack or --setup")
    if args.stage:stage_files()
    if args.pack or args.setup:
        with baseline() as (_,core,z,rows,version):
            records,manifest=indexed_rows(core,z,rows)
            assemble(core,records,manifest,args.pack,args.setup)
