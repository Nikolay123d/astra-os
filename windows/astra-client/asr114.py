"""Opt-in local speech recognition for the Windows x64 client.

Inference is isolated from llama.cpp in a disposable process. PCM and the
hypothesis use inherited pipes only. No shell, recording, HTTP audio or logs.
"""
import ctypes as c
from array import array
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time, zipfile, struct
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent
REV="5359861c739e955e79d9a303bcbc70fb988958b1"
MODELS={
    "base":(59707625,"422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898"),
    "small":(190085487,"ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb")}
RUNTIME=(9168428,"ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b")
URL="https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-bin-x64.zip"
LANG=("ru","uk","en")
def modelurl(name):
    return f"https://huggingface.co/ggerganov/whisper.cpp/resolve/{REV}/ggml-{name}-q5_1.bin"
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def valid(p,meta):
    return p.is_file() and not p.is_symlink() and p.stat().st_size==meta[0] and digest(p)==meta[1]

class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlparse(newurl)
        if u.scheme!="https" or u.username or u.password:raise ValueError()
        return super().redirect_request(req,fp,code,msg,headers,newurl)

# whisper.h b5907. On Windows AMD64 MSVC passes structs larger than 8
# bytes by address. The DLL allocates the complete structs, including all
# trailing callbacks and reserved fields. Only this pinned ABI is accepted.
class Options(c.Structure):
    _fields_=[(name,kind) for kind,fields in [
        (c.c_int,"strategy threads n_text offset duration"),
        (c.c_bool,"translate no_context no_timestamps single special progress realtime timestamps token_ts"),
        (c.c_float,"thold tholdsum"),(c.c_int,"max_len"),(c.c_bool,"split"),(c.c_int,"max_tokens"),
        (c.c_bool,"debug"),(c.c_int,"audio_ctx"),(c.c_bool,"tdrz"),
        (c.c_char_p,"suppress_regex prompt"),(c.c_bool,"carry"),(c.c_void_p,"tokens"),
        (c.c_int,"n_tokens"),(c.c_char_p,"language"),(c.c_bool,"detect blank suppress_nst"),
        (c.c_float,"temperature max_initial length increment entropy logprob no_speech"),(c.c_int,"best_of")
    ] for name in fields.split()]

def decode(folder,model,language,pcm):
    if sys.platform!="win32" or c.sizeof(c.c_void_p)!=8 or language not in LANG:raise ValueError()
    if not 6400<=len(pcm)<=560000 or len(pcm)%2:return ""
    samples=array("h",pcm)
    if max(abs(min(samples)),max(samples))<40:return ""
    with os.add_dll_directory(str(folder)):
        backend=c.CDLL(str(folder/"ggml.dll"))
        load=backend.ggml_backend_load_all_from_path
        load.argtypes=[c.c_char_p];load.restype=None;load(str(folder).encode())
        dll=c.CDLL(str(folder/"whisper.dll"))
        ptr=c.c_void_p
        def fn(name,result,*args):
            f=getattr(dll,"whisper_"+name)
            f.restype=result;f.argtypes=args
            return f
        cp=fn("context_default_params_by_ref",ptr)()
        if not cp:raise MemoryError()
        try:
            c.c_bool.from_address(cp).value=False   # CPU
            ctx=fn("init_from_file_with_params",ptr,c.c_char_p,ptr)(str(model).encode(),cp)
        finally:fn("free_context_params",None,ptr)(cp)
        if not ctx:raise RuntimeError()
        params=None
        try:
            params=fn("full_default_params_by_ref",ptr,c.c_int)(0)
            if not params:raise MemoryError()
            opt=Options.from_address(params)
            if opt.strategy or not 1<=opt.threads<=256 or opt.audio_ctx!=0:raise ValueError()
            opt.threads=min(3,max(1,(os.cpu_count() or 2)//2))
            opt.no_context=opt.no_timestamps=True
            opt.progress=opt.realtime=opt.timestamps=opt.special=False
            opt.detect=False;opt.language=language.encode("ascii")
            opt.best_of=1;opt.increment=0
            opt.audio_ctx=min(1500,max(352 if model.name.startswith("small") else 256,((len(pcm)+20479)//20480+4)*32))
            data=array("f",(v/32768 for v in samples))
            if fn("full",c.c_int,ptr,ptr,ptr,c.c_int)(ctx,params,data.buffer_info()[0],len(data)):raise RuntimeError()
            get=fn("full_get_segment_text",c.c_char_p,ptr,c.c_int)
            text=" ".join(get(ctx,i).decode("utf8").strip() for i in range(fn("full_n_segments",c.c_int,ptr)(ctx)))
            if re.fullmatch(r"(?i)(?:\[.*?\]|\(.*?\)|\*[^*]+\*|[. …]+|спасибо за просмотр[.!]?|продолжение следует[.…]*)",text):return ""
            return " ".join(text.split())[:1400]
        finally:
            if params:fn("free_params",None,ptr)(params)
            fn("free",None,ptr)(ctx)

if __name__=="__main__":
    if len(sys.argv)!=5 or sys.argv[1]!="--audio":sys.exit(2)
    try:
        phrase=decode(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.stdin.buffer.read(560001))
        sys.stdout.buffer.write(phrase.encode("utf8"))
    except Exception:sys.exit(1)


class Manager:
    def __init__(self,home):
        self.home=Path(home)/"Speech114"
        self.lock=threading.RLock()
        self.engine="vosk";self.language="ru";self.error=self.downloading=""
        self.done=self.total=0;self.epoch=0
        self.download_stop=threading.Event()
        self.verified={}
        self.worker=None;self.io=threading.Lock();self.transfer=None;self.giga_cache=None
        self.explicit=False
        self.last_decode_failed=False
        self.warming=None
        try:
            choice=json.loads((self.home/"recognizer.json").read_text("utf8"))
            engine,lang=choice["engine"],choice["language"]
            if engine in (*MODELS,"giga","vosk") and lang in LANG:
                self.explicit=True
                self.engine,self.language=engine,lang if engine in MODELS else "ru"
                if not self.ready(engine):
                    self.engine,self.language="vosk","ru"
                    self.error="Проверка модели не пройдена. Пока используется Vosk."
        except (ValueError,OSError,TypeError,KeyError):pass
        self.detect_default()

    def detect_default(self):
        # Setup can complete after the UI starts. Never override a user choice.
        with self.lock:
            if self.explicit or self.engine!="vosk" or self.downloading:return
            if self.giga_ready():
                self.engine,self.language="giga","ru"
                self.epoch+=1

    def install_default(self):
        """Synchronous setup entry point. No audio devices or WebView required."""
        with self.lock:
            if self.engine in MODELS:return "whisper"
            if self.explicit and self.engine=="vosk" and not self.error:return "vosk"
            if self.downloading or self.download_stop.is_set():return "error"
            self.downloading="giga"
            self.done=self.total=0
            self.error=""
        self.install("giga","ru")
        return "ready" if self.engine=="giga" and not self.error else "error"

    def warmup(self):
        """Load the selected CPU recognizer at consent, not at every launch."""
        self.detect_default()
        with self.lock:
            if self.engine!="giga" or self.downloading or self.worker is not None:return
            if self.warming and self.warming.is_alive():return
            epoch=self.epoch
            def start():
                try:
                    with self.io:
                        if self.epoch==epoch and self.engine=="giga":self.giga_line(b"")
                except Exception:
                    if self.epoch==epoch:self.error="Не удалось загрузить GigaAM. Пока используется Vosk."
            self.warming=threading.Thread(target=start,daemon=True)
            self.warming.start()

    def model(self,name):return self.home/(name+".bin")
    @property
    def runtime(self):return self.home/"b5907"
    @property
    def archive(self):return self.home/"whisper-b5907.zip"

    def check(self,path,meta):
        try:
            st=path.stat()
            key=(st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,meta[1])
            if st.st_size!=meta[0] or path.is_symlink() or path.is_junction():return False
            if self.verified.get(path)==key:return True
            if digest(path)!=meta[1]:return False
            self.verified[path]=key
            return True
        except OSError:return False

    def runtime_ok(self):
        if not self.check(self.archive,RUNTIME):return False
        try:
            if self.runtime.is_symlink() or self.runtime.is_junction():return False
            if not hasattr(self,"dll_cache"):
                with zipfile.ZipFile(self.archive) as z:
                    self.dll_cache={Path(f).name:(z.getinfo(f).file_size,hashlib.sha256(z.read(f)).hexdigest())
                                    for f in z.namelist() if f.endswith(".dll")}
            if {p.name for p in self.runtime.iterdir()}!=set(self.dll_cache):return False
            return all(self.check(self.runtime/f,meta) for f,meta in self.dll_cache.items())
        except (OSError,ValueError,zipfile.BadZipFile):return False

    def ready(self,name):
        if name=="giga":return self.giga_ready()
        return name=="vosk" or (name in MODELS and self.check(self.model(name),MODELS[name]) and self.runtime_ok())

    def folder(self):
        self.home.mkdir(parents=True,exist_ok=True)
        if self.home.is_symlink() or self.home.is_junction():raise ValueError()

    def select(self,name,language):
        if not self.ready(name):raise ValueError()
        self.folder()
        if name in ("vosk","giga"):language="ru"
        config=self.home/"recognizer.json"
        with tempfile.NamedTemporaryFile(dir=self.home,delete=False) as f:
            f.write(json.dumps(dict(engine=name,language=language)).encode())
        os.replace(f.name,config)
        self.engine,self.language=name,language
        self.explicit=True
        if name!="giga":self.stop_worker()
        self.epoch+=1;self.error=""

    def request(self,a):
        with self.lock:
            action=a.get("action","status")
            if action=="status":self.detect_default()
            name=a.get("engine","vosk");lang=a.get("language","ru")
            if action=="cancel":
                self.download_stop.set()
                if self.transfer and self.transfer.poll() is None:self.transfer.kill()
            elif action!="status":
                if self.downloading:return {"error":"Сначала заверши загрузку."}
                if not isinstance(name,str) or name not in ("vosk","giga",*MODELS) or lang not in LANG:
                    return {"error":"Неизвестный движок или язык."}
                if action=="select":
                    try:self.select(name,lang)
                    except (ValueError,OSError):self.error="Сначала скачай модель и проверь доступное место."
                elif action=="download" and name in (*MODELS,"giga"):
                    self.download_stop.clear()
                    self.downloading=name;self.error="";self.done=0
                    if name=="giga":import giga114
                    self.total=sum(v[2] for v in giga114.ASSETS.values()) if name=="giga" else MODELS[name][0]+RUNTIME[0]
                    threading.Thread(target=self.install,args=(name,lang),daemon=True).start()
                else:return {"error":"Неизвестное действие."}
            return dict(engine=self.engine,language=self.language,vad="Silero" if self.engine=="giga" else "adaptive",installed=["vosk"]+[x for x in ("giga",*MODELS) if self.ready(x)],
                        busy=bool(self.downloading),downloading=self.downloading,done=self.done,total=self.total,error=self.error)

    def fetch(self,url,target,meta):
        if self.check(target,meta):return
        if self.download_stop.is_set():raise InterruptedError()
        partial=target.with_name(target.name+".part")
        if partial.is_symlink() or partial.is_junction():raise ValueError()
        offset=partial.stat().st_size if partial.exists() else 0
        if offset==meta[0] and valid(partial,meta):
            os.replace(partial,target);self.done+=offset;return
        if offset>=meta[0]:offset=0
        curl=Path(os.environ["SystemRoot"])/"System32"/"curl.exe"
        if curl.is_file():
            if offset==0 and partial.exists():partial.unlink()
            self.done+=offset
            cmd=[str(curl),"--disable","--silent","--fail","--location","--proto","=https","--proto-redir","=https",
                 "--connect-timeout","12","--max-time","900","--max-filesize",str(meta[0]),"--continue-at","-","--output",str(partial),url]
            with subprocess.Popen(cmd,creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
                self.transfer=proc
                try:
                    while proc.poll() is None:
                        if self.download_stop.wait(.2):proc.kill();raise InterruptedError()
                        if partial.exists():
                            size=partial.stat().st_size
                            if size>meta[0]:proc.kill();raise ValueError()
                            self.done+=size-offset;offset=size
                finally:self.transfer=None
                if self.download_stop.is_set():raise InterruptedError()
                if proc.returncode:
                    if proc.returncode==33 and partial.exists():partial.unlink()
                    raise OSError()
            if not valid(partial,meta):
                if partial.exists() and partial.stat().st_size>=meta[0]:partial.unlink()
                raise ValueError()
            self.done+=meta[0]-offset
            os.replace(partial,target)
            return
        req=Request(url,headers={"Range":f"bytes={offset}-"} if offset else {})
        with build_opener(Redirect).open(req,timeout=22) as r:
            if r.status==200:offset=0
            elif r.status!=206 or r.headers.get("Content-Range")!=f"bytes {offset}-{meta[0]-1}/{meta[0]}":raise ValueError()
            self.done+=offset
            with partial.open("ab" if offset else "wb") as f:
                while data:=r.read(128*1024):
                    if self.download_stop.is_set():raise InterruptedError()
                    if f.tell()+len(data)>meta[0]:raise ValueError()
                    f.write(data);self.done+=len(data)
        if not valid(partial,meta):
            if partial.stat().st_size==meta[0]:partial.unlink()
            raise ValueError()
        os.replace(partial,target)

    def install(self,name,lang):
        try:
            self.folder()
            if name=="giga":
                self.install_giga()
                with self.lock:
                    if self.download_stop.is_set():raise InterruptedError()
                    self.select("giga","ru")
                return
            self.total=(0 if self.check(self.archive,RUNTIME) else RUNTIME[0])+(0 if self.check(self.model(name),MODELS[name]) else MODELS[name][0])
            if shutil.disk_usage(self.home).free<self.total+64000000:raise MemoryError()
            self.fetch(URL,self.archive,RUNTIME)
            if not self.runtime_ok():
                with tempfile.TemporaryDirectory(dir=self.home) as temp,zipfile.ZipFile(self.archive) as z:
                    lib=Path(temp)/"libs";lib.mkdir()
                    for path in z.namelist():
                        if path.endswith(".dll"):(lib/Path(path).name).write_bytes(z.read(path))
                    if self.runtime.exists():
                        if self.runtime.is_symlink() or self.runtime.is_junction():raise ValueError()
                        # Quarantine a damaged installation. Never mix DLL revisions.
                        old=self.home/("b5907-invalid-"+str(time.time_ns()))
                        self.runtime.rename(old)
                        try:lib.rename(self.runtime)
                        except OSError:
                            old.rename(self.runtime)
                            raise
                    else:lib.rename(self.runtime)
            self.fetch(modelurl(name),self.model(name),MODELS[name])
            with self.lock:
                if self.download_stop.is_set():raise InterruptedError()
                self.select(name,lang)
        except InterruptedError:self.error="Загрузка остановлена. Можно продолжить позже."
        except MemoryError:self.error="Недостаточно места для распознавания речи."
        except ValueError:self.error="Проверка файлов не пройдена. Повтори загрузку."
        except Exception:self.error="Загрузка не завершена. Проверь подключение и повтори."
        finally:
            with self.lock:self.downloading=""

    def transcribe(self,pcm,lang=None):
        with self.lock:
            name,lang,epoch=self.engine,lang or self.language,self.epoch
        if not pcm or name not in (*MODELS,"giga") or lang not in LANG:return ""
        self.last_decode_failed=False
        try:
            if name=="giga":
                with self.io:
                    if epoch!=self.epoch:return ""
                    result=self.giga_line(pcm)
                    if epoch==self.epoch and not self.downloading:self.error=""
                    return result if epoch==self.epoch else ""
            if not self.ready(name):raise ValueError()
            cmd=[sys.executable,"-B","-I",str(Path(__file__).resolve()),"--audio",str(self.runtime),str(self.model(name)),lang]
            proc=subprocess.run(cmd,cwd=self.runtime,input=pcm,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                timeout=18,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            if epoch!=self.epoch:return ""
            return proc.stdout.decode("utf8").strip()
        except Exception:
            if epoch==self.epoch:
                self.last_decode_failed=True
                self.error="Дополнительный движок недоступен. Фразу проверит Vosk."
            return ""


    @property
    def giga(self):return self.home/"giga-2.0.4"
    def wheels(self):
        import giga114
        for name in giga114.ASSETS:
            if name.endswith(".whl"):yield self.giga/name

    def giga_ready(self):
        if not self.giga.exists():return False
        import giga114
        try:
            if self.giga.is_symlink() or self.giga.is_junction():return False
            if not all(self.check(self.giga/k,(n,h)) for k,(_,h,n) in giga114.ASSETS.items()):return False
            lib=self.giga/"lib"
            if not lib.is_dir() or lib.is_junction() or lib.is_symlink():return False
            if self.giga_cache is None:
                rows={}
                for file in self.wheels():
                    with zipfile.ZipFile(file) as z:
                        for f in z.infolist():
                            if not f.is_dir():rows[f.filename]=(f.file_size,hashlib.sha256(z.read(f)).hexdigest())
                self.giga_cache=rows
            return all(self.check(lib/name,meta) for name,meta in self.giga_cache.items())
        except (OSError,ValueError,zipfile.BadZipFile):return False

    def install_giga(self):
        import giga114
        if self.giga.is_symlink() or self.giga.is_junction():raise ValueError()
        self.giga.mkdir(exist_ok=True)
        self.total=sum(n for k,(_,h,n) in giga114.ASSETS.items() if not self.check(self.giga/k,(n,h)))
        if shutil.disk_usage(self.home).free<self.total+90000000:raise MemoryError()
        for k,(url,h,n) in giga114.ASSETS.items():
            self.fetch(url,self.giga/k,(n,h))
        if not self.giga_ready():
            with tempfile.TemporaryDirectory(dir=self.giga) as tmp:
                lib=Path(tmp)/"lib";lib.mkdir()
                for file in self.wheels():
                    with zipfile.ZipFile(file) as z:
                        for member in z.infolist():
                            if not (lib/member.filename).resolve().is_relative_to(lib.resolve()):raise ValueError()
                            z.extract(member,lib)
                if self.download_stop.is_set():raise InterruptedError()
                target=self.giga/"lib"
                if target.exists():
                    old=self.giga/("invalid-"+str(time.time_ns()))
                    target.rename(old)
                    try:lib.rename(target)
                    except OSError:
                        old.rename(target)
                        raise
                else:lib.rename(target)
        if not self.giga_ready():raise ValueError()
        with self.io:
            self.giga_line(b"")
            self.stop_worker()

    def stop_worker(self):
        proc,self.worker=self.worker,None
        if proc is not None:
            try:proc.kill();proc.wait(timeout=2)
            except OSError:pass
            for pipe in (proc.stdin,proc.stdout):
                try:pipe.close()
                except OSError:pass

    def giga_line(self,pcm):
        if self.worker is None or self.worker.poll() is not None:
            self.stop_worker()
            if not self.giga_ready():raise ValueError()
            cmd=[sys.executable,"-B","-u","-X","utf8",str(ROOT/"giga114.py"),"--serve",str(self.giga)]
            self.worker=subprocess.Popen(cmd,cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        proc=self.worker
        alarm=threading.Timer(18,proc.kill)
        alarm.daemon=True;alarm.start()
        try:
            proc.stdin.write(struct.pack("<I",len(pcm))+pcm);proc.stdin.flush()
            line=json.loads(proc.stdout.readline(8192))
            if not isinstance(line,str):raise ValueError()
            return line.strip()[:1400]
        except Exception:
            self.stop_worker()
            raise
        finally:alarm.cancel()

    def close(self):
        self.epoch+=1
        self.download_stop.set()
        if self.transfer and self.transfer.poll() is None:self.transfer.kill()
        self.stop_worker()

