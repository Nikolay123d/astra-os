"""Astra speech. The CPU engine runs out of process and never receives chat history."""
from pathlib import Path
import base64, hashlib, io, json, os, re, subprocess, sys, threading, wave, zipfile

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/"speech"/"v5_5_ru.pt"
SHA="50081637b602126ee06cb3bc8a744d25651d2da149ee8864b9a379bfdd934437"
SPEAKERS=("kseniya","xenia","baya","aidar","eugene")
RATES=(1,1.08,1.16,1.25,1.4)
# Only the explicitly listed UI phrases may be cached on disk. No chat data.
PROMPTS=("Привет!","Я Астра.","Я Астра. Рада тебя слышать.","Слушаю.","Я на связи.","Поняла.","Запомнила.")
GUIDE=('Привет, я Астра! Здесь можно написать мне или нажать на микрофон и начать разговор.', 'Выбери микрофон и проверь звук. Включи отклик и скажи одним предложением: Привет, Астра, открой браузер.', 'В режиме охоты я патрулирую рабочий стол. Скажи: Привет, Астра, чтобы поговорить. Для возврата скажи: Переходи в режим патрулирования.', 'Включи полный доступ для команд с окнами и программами. Скажи: открой Оперу. Доступ можно отозвать здесь же.', 'Я работаю в отдельном браузере на этом компьютере. Возьми управление для входа в аккаунт. После входа нажми кнопку возврата управления.', 'Здесь календарь и задачи. Попробуй сказать: Напомни завтра в десять утра позвонить другу.', 'Выбери локальную модель. Её можно скачать или найти на компьютере. После установки для чата интернет не нужен.', 'Выбери сервис, зарегистрируйся на его сайте и создай ключ. Проверь бесплатную квоту и введи ключ только в настройках.', 'Здесь хранятся мои воспоминания. Добавь свои предпочтения, исправь запись или отключи память.', 'Здесь шахматы, заметки и другие инструменты. Все команды и повторное обучение доступны в настройках. С чего начнём?')
PROMPT_FILE=MODEL.parent/"kseniya-prompts.zip"

def prompt(line,speaker):
    if speaker!="kseniya" or line not in PROMPTS+GUIDE or not MODEL.is_file():return None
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
def close(timer=False):
    global proc,alarm
    with guard:
        if timer and threading.current_thread()!=alarm:return
        if alarm:alarm.cancel()
        alarm=None
        if proc:
            try:proc.stdin.close()
            except OSError:pass
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
            proc.stdout.close()
            proc=None
def audio(line,speaker="kseniya"):
    global proc,alarm
    if speaker not in SPEAKERS or not isinstance(line,str) or len(line)>420:
        return dict(error="Выбери доступный голос в настройках озвучки.")
    line=re.sub("codex","Кодекс",re.sub(r"https?://\S+","ссылка в чате",line),flags=re.I)
    line=re.sub(r"[*#_]+"," ",line).replace(chr(96)," ").strip()
    if not line:return dict(error="Нет текста для озвучивания.")
    clip=prompt(line,speaker)
    if clip:return clip
    with guard:
        if alarm:alarm.cancel()
        try:
            if not MODEL.is_file():raise OSError()
            if not proc or proc.poll() is not None:
                proc=subprocess.Popen([sys.executable,"-B","-u",str(Path(__file__).resolve()),"synthesize"],
                    cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                    env=dict(os.environ,OPENBLAS_NUM_THREADS="1"),creationflags=subprocess.CREATE_NO_WINDOW)
            p=proc
            limit=threading.Timer(110,p.kill);limit.daemon=True;limit.start()
            try:
                p.stdin.write(json.dumps([speaker,line]).encode("ascii")+b"\n")
                p.stdin.flush()
                n=int.from_bytes(p.stdout.read(4),"little")
                if not 44<n<=12000000:raise OSError()
                data=p.stdout.read(n)
                if len(data)!=n or data[:4]!=b"RIFF":raise OSError()
                return {"wav":base64.b64encode(data).decode(),"speaker":speaker}
            finally:limit.cancel()
        except (OSError,ValueError):
            return dict(error="Не удалось озвучить ответ. Восстанови Silero установщиком или выбери голос Windows.")
        finally:
            alarm=threading.Timer(180,close,args=(True,));alarm.daemon=True;alarm.start()
if __name__=="__main__" and sys.argv[1:]==["synthesize"]:serve()
