"""Astra speech. The CPU engine runs out of process and never receives chat history."""
from pathlib import Path
import base64, hashlib, io, json, os, re, subprocess, sys, threading, time, wave, zipfile
from collections import OrderedDict

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/"speech"/"v5_5_ru.pt"
SHA="50081637b602126ee06cb3bc8a744d25651d2da149ee8864b9a379bfdd934437"
SPEAKERS=("kseniya","xenia","baya","aidar","eugene")
RATES=(1,1.08,1.16,1.25,1.4)
# Only the explicitly listed UI phrases may be cached on disk. No chat data.
PROMPTS=("Привет!","Я Астра.","Я Астра. Рада тебя слышать.","Слушаю.","Я на связи.","Поняла.","Запомнила.")
GUIDE=(
 "Привет! Я Астра. Со мной можно разговаривать, планировать дела и управлять компьютером. Напиши мне в поле внизу и нажми стрелку.",
 "Разреши доступ к микрофону и скажи: Привет, Астра, открой браузер. Во время проверки я только покажу, что услышала.",
 "Я могу переключать вкладки в Опере и Хроме, искать видео и ставить его на паузу. Входи в аккаунты самостоятельно, а потом верни мне управление.",
 "В моделях выбери файл на компьютере или подключи облачный сервис. Проверь квоты. В памяти сохрани свои предпочтения, а в настройках измени мой характер.",
 "В режиме охоты я патрулирую рабочий стол. В планировщике можно добавить или отменить напоминание. Теперь я готова помогать тебе. С чего начнём?",
)
PROMPT_FILE=MODEL.parent/"kseniya-prompts.zip"
QUICK_FILE=MODEL.parent/"prompts121.zip"
QUICK_SHA="703641cd0497a9c5ecfa9df07db39bf757a7c28812071ee496232781af359770"
QUICK=("Привет, открываю браузер.","Привет, открываю вкладку.","Привет, ищу.",
       "Привет, переключаю вкладку.","Привет! Я слушаю.","Привет, выполняю.")

def prompt(line,speaker):
    if speaker not in SPEAKERS or not MODEL.is_file():return None
    if line in QUICK:
        # Fixed public phrases only. Verify the archive and select exactly the
        # configured voice/model, even if a different speaker is already warm.
        try:
            with QUICK_FILE.open("rb") as f:
                if os.fstat(f.fileno()).st_size!=1823344 or hashlib.file_digest(f,"sha256").hexdigest()!=QUICK_SHA:return None
                f.seek(0)
                with zipfile.ZipFile(f) as z:
                    name=f"{SHA}/{speaker}/{hashlib.sha256(line.encode()).hexdigest()}.wav"
                    if z.getinfo(name).file_size>250000:return None
                    data=z.read(name)
                    if data[:4]==b"RIFF" and data[8:12]==b"WAVE":
                        return dict(wav=base64.b64encode(data).decode("ascii"),speaker=speaker,cached=True)
        except (OSError,KeyError,zipfile.BadZipFile):pass
        return None
    if speaker!="kseniya" or line not in PROMPTS+GUIDE:return None
    try:
        with zipfile.ZipFile(PROMPT_FILE.with_name('guide112.zip') if line in GUIDE else PROMPT_FILE) as z:
            name=hashlib.sha256(line.encode()).hexdigest()+".wav"
            if z.getinfo(name).file_size>1400000:return None
            data=z.read(name)
            if data[:4]==b"RIFF" and data[8:12]==b"WAVE":
                return {"wav":base64.b64encode(data).decode(),"speaker":speaker,"cached":True}
    except (OSError,KeyError,zipfile.BadZipFile):pass
def settings(data):
    v=data.get("speech",{})
    if not isinstance(v,dict):v={}
    name=v.get("speaker","kseniya")
    return dict(speaker=name if name in (*SPEAKERS,"windows") else "unavailable",
                rate=v.get("rate") if v.get("rate") in RATES else 1.16,enabled=v.get("enabled",True) is True,
                installed=MODEL.is_file() and (MODEL.parent/"torch/_C.cp314-win_amd64.pyd").is_file())
def save(client,a):
    speaker=a.get("speaker")
    if speaker not in (*SPEAKERS,"windows") or a.get("rate") not in RATES or type(a.get("enabled")) is not bool:
        return {"error":"Проверь выбор голоса и темпа."}
    with client.lock:
        old=client.settings
        client.settings=dict(old,speech={k:a[k] for k in ("enabled","speaker","rate")})
        try:client.save()
        except Exception:
            client.settings=old
            raise
        return {"speech":settings(client.settings)}
def serve():
    import contextlib
    with MODEL.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SHA:raise ValueError("model integrity")
    sys.path.insert(0,str(MODEL.parent))
    with contextlib.redirect_stdout(sys.stderr):
        import torch
        torch.set_num_threads(min(3,max(1,(os.cpu_count() or 2)-1)))
        model=torch.package.PackageImporter(str(MODEL)).load_pickle("tts_models","model")
        model.to(torch.device("cpu"))
    for line in sys.stdin.buffer:
        result=b""
        try:
            speaker,text=json.loads(line)
            if speaker not in SPEAKERS or not 1<=len(text)<=420:raise ValueError()
            with contextlib.redirect_stdout(sys.stderr),torch.inference_mode():
                samples=model.apply_tts(text=text.strip(),speaker=speaker,sample_rate=24000)
                pcm=(samples.clamp(-1,1)*32767).short().contiguous().view(-1)
                if not pcm.numel():raise ValueError()
                buf=io.BytesIO()
                with wave.open(buf,"wb") as w:
                    w.setparams((1,2,24000,0,"NONE","NONE"))
                    w.writeframes(pcm.numpy().tobytes())
                result=buf.getvalue()
        except Exception:pass
        sys.stdout.buffer.write(len(result).to_bytes(4,"little")+result)
        sys.stdout.buffer.flush()

guard=threading.Lock()
proc=alarm=None
# Only synthesized WAVs and digest keys live here, never a transcript or a
# persistent file. Bound both byte size and count even for very short replies.
_cache=OrderedDict()
_cache_size=0
_cache_limit=6*1024**2
_control=threading.Lock()
_active=None
_priming=False
_epoch=0
def cancel(*,closing=False):
    """Interrupt a blocked read without waiting on the audio worker's lock."""
    global _epoch
    with _control:
        _epoch+=1
        if _active is None or (_priming and not closing):return False
        try:_active.kill()
        except OSError:return False
        return True
def _key(text,speaker,rate):
    payload=("silero-ru",SHA,24000,16,1,speaker,float(rate),text)
    return hashlib.sha256(json.dumps(payload,ensure_ascii=False).encode("utf-8")).digest()
def _remember(key,wav):
    global _cache_size
    if len(wav)>_cache_limit:return
    now=time.monotonic()
    # Access order differs from insertion order. Purge expired entries even
    # during continuous speech, and account for replacement only once.
    for k,(stamp,stored) in list(_cache.items()):
        if k==key or now-stamp>180:
            _cache_size-=len(stored)
            del _cache[k]
    while _cache and (_cache_size+len(wav)>_cache_limit or len(_cache)>=32):
        _cache_size-=len(_cache.popitem(last=False)[1][1])
    _cache[key]=(now,wav)
    _cache_size+=len(wav)
def _lookup(key):
    global _cache_size
    entry=_cache.pop(key,None)
    if not entry:return None
    if time.monotonic()-entry[0]>180:
        _cache_size-=len(entry[1])
        return None
    _cache[key]=entry
    return entry[1]
def close(timer=False):
    global proc,alarm,_cache_size
    if not timer:cancel(closing=True)
    with guard:
        if timer and threading.current_thread()!=alarm:return
        _cache.clear()
        _cache_size=0
        if alarm:alarm.cancel()
        alarm=None
        if proc:
            try:proc.stdin.close()
            except OSError:pass
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            proc.stdout.close()
            proc=None
def prime(speech):
    """Keep the one local synthesizer ready. No playback and no user text."""
    if not speech.get("enabled") or not speech.get("installed") or speech.get("speaker") not in SPEAKERS:
        return False
    try:
        import ctypes
        mem=(ctypes.c_ulonglong*8)()
        mem[0]=ctypes.sizeof(mem)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) or mem[2]<640*1024**2:
            return False
    except (AttributeError,OSError):return False
    # Never block the interactive IPC pool waiting on a busy speaker.
    if not guard.acquire(False):return False
    try:
        if proc and proc.poll() is None:return True
    finally:guard.release()
    return bool(audio("Привет, я слушаю.",speech["speaker"],_prime=True).get("wav"))

def _spoken122(text):
    """Keep normal text and captions. Do not send destinations or tables to TTS."""
    lines=[]
    fence=""
    for line in text.splitlines():
        s=line.lstrip()
        if fence:
            if re.fullmatch(re.escape(fence)+re.escape(fence[0])+r"*\s*",s):fence=""
            continue
        marker=re.match(r"(\x60{3,}|~{3,})",s)
        if marker:
            fence=marker[0]
            continue
        if "|" in line or re.match(r"\[[^]]+\]:",s):continue
        line=re.sub(r"!?\[([^]\n]*)\]\((?:[^()\n]|\([^()\n]*\))*\)",r"\1",line)
        line=re.sub(r"!?\[([^]\n]+)\]\[[^]\n]*\]",r"\1",line)
        line=re.sub(r"(?i)\[(?:s?\d+(?:\s*[,–-]\s*s?\d+)*|\^[^]]+)\]|</?[a-z][^>]*>"," ",line)
        line=re.sub(r"(?i)(?:[a-z][a-z0-9+.-]{1,20}://|www\.|mailto:|data:|[\w.+-]+@)\S+"," ",line)
        line=re.sub(r"(?i)(?<![\w.-])(?:[\w-]+\.)+(?:com|org|net|io|dev|gov|edu|info|ai|ru|рф|ua|uk|cz|de|eu|me|app|test|example|[a-z]{2,20}(?=[/?#]))(?![\w-])(?:[/?#:\x25]\S*)?"," ",line)
        line=re.sub(r"^\s*(?:#{1,6}\s*|[-+*>]\s+|[-=_]{3,}\s*$)"," ",line)
        lines.append(re.sub(r"[*#_\x60~<>\[\]]+"," ",line))
    line=" ".join(" ".join(lines).split())
    return re.sub(r"\s+([.,!?])",r"\1",line) if re.search(r"\w",line) else ""

def audio(line,speaker="kseniya",*,rate=1.16,_prime=False):
    global proc,alarm,_active,_priming
    if speaker not in SPEAKERS or not isinstance(line,str) or len(line)>420 or rate not in RATES:
        return dict(error="Выбери доступный голос в настройках озвучки.")
    epoch=_epoch
    line=_spoken122(line)
    line=re.sub("codex","Кодекс",line,flags=re.I)
    if not line:return dict(error="Нет текста для озвучивания.")
    clip=prompt(line,speaker)
    if clip:return clip
    key=_key(line,speaker,rate)
    cancelled=dict(error="Озвучка остановлена.",cancelled=True)
    with guard:
        if epoch!=_epoch:return cancelled
        if _prime and proc and proc.poll() is None:return {}
        if alarm:alarm.cancel()
        try:
            if not MODEL.is_file():raise OSError()
            cached=None if _prime else _lookup(key)
            if cached:return dict(wav=cached,speaker=speaker,cached=True)
            if not proc or proc.poll() is not None:
                if proc:
                    proc.stdin.close()
                    proc.stdout.close()
                proc=subprocess.Popen([sys.executable,"-B","-u",str(Path(__file__).resolve()),"synthesize"],
                    cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    env=dict(os.environ,OPENBLAS_NUM_THREADS="1"),creationflags=subprocess.CREATE_NO_WINDOW)
            p=proc
            with _control:
                if epoch!=_epoch:return cancelled
                _active=p
                _priming=_prime
            limit=threading.Timer(110,p.kill);limit.daemon=True;limit.start()
            try:
                p.stdin.write(json.dumps([speaker,line]).encode("ascii")+b"\n")
                p.stdin.flush()
                n=int.from_bytes(p.stdout.read(4),"little")
                if not 44<n<=12000000:raise OSError()
                data=p.stdout.read(n)
                if len(data)!=n or data[:4]!=b"RIFF":raise OSError()
                if epoch!=_epoch:return cancelled
                wav=base64.b64encode(data).decode("ascii")
                if not _prime:_remember(key,wav)
                return {"wav":wav,"speaker":speaker}
            finally:
                limit.cancel()
                with _control:
                    _active=None
                    _priming=False
        except (OSError,ValueError):
            if epoch!=_epoch:return cancelled
            return dict(error="Не удалось озвучить ответ. Восстанови Silero установщиком или выбери голос Windows.")
        finally:
            alarm=threading.Timer(180,close,args=(True,));alarm.daemon=True;alarm.start()
if __name__=="__main__" and sys.argv[1:]==["synthesize"]:serve()
