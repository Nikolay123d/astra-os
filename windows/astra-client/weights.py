"""Resumable download of the single pinned official Qwen artifact."""
import hashlib,os,shutil,time
from pathlib import Path
from urllib.request import build_opener,Request,ProxyHandler,HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError

FILE="Qwen3-1.7B-Q8_0.gguf"
SIZE=1834426016
SHA="061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a"
URL="https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/90862c4b9d2787eaed51d12237eafdfe7c5f6077/"+FILE

class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!="https" or not any(u.hostname==n or (u.hostname or "").endswith("."+n) for n in ("huggingface.co","hf.co","xethub.com")):
            raise ValueError("Неподтверждённое перенаправление.")
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def download(folder,pause,report):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/FILE
    part=file.with_suffix(".gguf.part")
    if part.is_symlink() or file.is_symlink():raise ValueError("Проверь каталог модели.")
    if file.exists():
        report(state="checking",done=file.stat().st_size)
        if file.stat().st_size==SIZE and digest(file)==SHA:return file
        raise ValueError("Файл модели повреждён. Перемести его из папки моделей перед новой загрузкой.")
    start=part.stat().st_size if part.exists() else 0
    if start>SIZE:raise ValueError("Неверный размер частичной загрузки.")
    if shutil.disk_usage(folder).free<SIZE-start+350_000_000:raise ValueError("Недостаточно места. Оставь 350 МБ сверх размера загрузки.")
    opener=build_opener(ProxyHandler({}),Redirect())
    t=time.monotonic()
    previous=t
    done=start
    report(state="downloading",done=done,total=SIZE,speed=0,eta=None,message="Загружаю Qwen с Hugging Face…")
    while done<SIZE:
        if pause.is_set():break
        req=Request(URL+"?download=true",headers={"Range":f"bytes={done}-","Accept-Encoding":"identity","User-Agent":"AstraOS/1.1"})
        with opener.open(req,timeout=35) as r:
            if r.status==206:
                h=r.headers.get("Content-Range","")
                if not h.startswith(f"bytes {done}-") or not h.endswith("/"+str(SIZE)):raise ValueError("Сервер вернул другой диапазон файла.")
            elif done or r.status!=200:raise ValueError("Сервер не подтвердил докачку. Повтори позже.")
            checkpoint=done
            with part.open("ab") as out:
                while not pause.is_set() and done<SIZE:
                    block=r.read(min(262144,SIZE-done))
                    if not block:break
                    out.write(block)
                    done+=len(block)
                    now=time.monotonic()
                    if now-previous>.35:
                        rate=(done-start)/max(.001,now-t)
                        report(done=done,speed=int(rate),eta=round((SIZE-done)/rate))
                        previous=now
            if done==checkpoint and not pause.is_set():raise OSError("empty")
    if pause.is_set():
        report(state="paused",done=done,speed=0,eta=None,message="Загрузка на паузе.")
        return None
    report(state="checking",done=done,speed=0,eta=0,message="Сверяю SHA-256…")
    if part.stat().st_size!=SIZE or digest(part)!=SHA:
        part.rename(folder/(FILE+"."+str(time.time_ns())+".bad"))
        raise ValueError("SHA-256 не совпадает. Запуск отменён.")
    os.replace(part,file)
    return file
