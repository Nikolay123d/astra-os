"""Per-profile, Windows-protected credentials and explicit image requests."""
import base64, hashlib, http.client, io, json, os, re, secrets, threading, time
import visual_generator as visual
from pathlib import Path
import documents117 as docs
import expert_api
import resources125 as resources
from astra_memory import atomic

_lock=threading.RLock()
_SEARCH=dict(name="Tavily",model="Search",url="https://app.tavily.com/",
             quota="Без ключа действуют общие ограничения. Бесплатный ключ — до 1 000 кредитов в месяц. Сверяйте лимит в кабинете.",
             kind="search",account=False)

def _all():
    import imageproviders125
    import searchproviders125
    return {"tavily":_SEARCH,**searchproviders125.PROVIDERS,**{name:dict(meta,kind="image") for name,meta in imageproviders125.PROVIDERS.items()}}

def _path(home):
    home=Path(home).absolute()
    p=home/"services125.dpapi"
    if home.resolve()!=home or p.resolve()!=p or p.is_symlink():raise ValueError()
    if p.exists():docs._regular(p,100000)
    return p

def _read(home):
    p=_path(home)
    if not p.exists():return {}
    data=json.loads(expert_api.protect(p.read_bytes(),True))
    if not isinstance(data,dict):raise ValueError()
    return data

def search_slots(home):
    if home is None:return []
    from searchproviders125 import PROVIDERS
    with _lock:return [s for s in _read(home) if s=="tavily" or s in PROVIDERS]

def search_key(home,slot="tavily"):
    from searchproviders125 import PROVIDERS
    if home is None or (slot!="tavily" and slot not in PROVIDERS):return ""
    with _lock:return _read(home).get(slot,{}).get("key","")

def prioritize(home,layer,chosen):
    with _lock:
        data=_read(home)
        providers=_all()
        allowed=[s for s in data if s in providers and _layer(providers[s])==layer]
        if not set(chosen)<=set(allowed):raise ValueError()
        new={k:data[k] for k in chosen}
        new.update(data)
        atomic(_path(home),expert_api.protect(json.dumps(new).encode()))
        if list(_read(home))!=list(new):raise ValueError()

def _layer(meta):return "search" if meta["kind"]=="search" else "images"

def _tavily_check(key):
    if not re.fullmatch(r"tvly-[a-zA-Z0-9._-]{12,240}",key):
        return False,"Проверь формат ключа Tavily."
    conn=http.client.HTTPSConnection("api.tavily.com",timeout=8)
    try:
        conn.request("GET","/usage",headers={"Authorization":"Bearer "+key})
        with conn.getresponse() as res:
            if res.status!=200:return False,"Tavily · HTTP "+str(res.status)
            data=json.loads(res.read(80000))
            ok=isinstance(data,dict) and isinstance(data.get("key"),dict)
            return ok,"Ключ проверен." if ok else "Не удалось подтвердить ключ."
    finally:conn.close()

def manage(home,req,online):
    import imageproviders125
    try:
        providers=_all()
        slot=req.get("slot","")
        action=req.get("action")
        gates=resources.ResourceCascadeManager(home)
        if action=="status":
            with _lock:data=_read(home)
            visible={k:dict(v,connected=k in data,quotaType={"hf_image":"other","pollinations_image":"other","horde_image":"free","horde_anon_image":"free","stability_image":"starter"}.get(k,"regular"),
                        status=gates.status(_layer(v),k) if k in data else "disabled") for k,v in providers.items()}
            for name,meta in visible.items():
                if meta["connected"] and meta["status"]=="disabled" and _layer(meta)=="images":
                    meta["reason"]=gates.image_reason(name)
            return dict(providers=visible,order=[s for s in data if s in providers and _layer(providers[s])=="images"],
                        searchOrder=[s for s in data if s in providers and _layer(providers[s])=="search"])
        if slot not in providers or action not in ("open","check","remove","prefer"):
            return dict(ok=False,message="Неизвестный сервис.")
        if not online and action in ("open","check"):
            return dict(ok=False,message="Включи доступ к интернету в настройках.")
        if action=="open":
            url=providers[slot]["url"]
            if not url.startswith("https://"):raise ValueError()
            os.startfile(url)
            return dict(ok=True,message="Ссылка передана браузеру.")
        diagnostics={}
        if action=="check":
            anonymous=slot=="horde_anon_image"
            if slot in ("horde_image","horde_anon_image") and req.get("volunteerConsent") is not True:
                return dict(ok=False,message="Подтверди передачу описаний добровольцам AI Horde.")
            raw=req.get("key")
            key=raw.strip() if isinstance(raw,str) else ""
            if anonymous and (raw or req.get("account")):
                return dict(ok=False,message="Для режима без регистрации ключ не нужен.",reason="format",http=0)
            if not key and not anonymous:return dict(ok=False,message="Вставь API-ключ в поле выбранного сервиса.",reason="missing",http=0)
            if slot!="pollinations_image" and key.startswith(("sk_","pk_")):
                return dict(ok=False,message="Выбери Pollinations и вставь секретный ключ.",reason="format",http=0)
            if (slot!="cf_image" and key.startswith(("cfut_","cfat_"))) or (slot!="brave" and key.startswith("BSA")) or slot!="tavily" and key.startswith(("tvly-","csk-","github_pat_","ghp_","sk-or-","gsk_","AIza","nvapi-")):
                return dict(ok=False,message="Этот ключ относится к другому сервису.",reason="format",http=0)
            account=req.get("account","") if providers[slot].get("account") else ""
            account=account.strip().lower() if isinstance(account,str) else ""
            if slot not in ("cf_image","horde_image","hf_image","horde_anon_image") and (not re.fullmatch(r"[!-~]{12,1024}",key) or account and not re.fullmatch(r"[a-zA-Z0-9_-]{1,96}",account)):
                return dict(ok=False,message="Проверь формат ключа и идентификатора.")
            if slot=="tavily":ok,message=_tavily_check(key)
            elif _layer(providers[slot])=="search":
                import searchproviders125
                ok,message=searchproviders125.check(slot,key)
            elif anonymous:ok,message=imageproviders125.check(slot,"",volunteer_consent=True)
            else:ok,message=imageproviders125.check(slot,key,account)
            if isinstance(message,imageproviders125.CheckMessage):
                diagnostics=dict(reason=message.reason,http=message.http)
                if slot=="cf_image" and hasattr(message,"cf"):diagnostics["cloudflare"]=message.cf
                retry_after=message.retry_after
                message=str(message)
                if retry_after and diagnostics["http"]==429:
                    message+=" Повтори проверку через %d с."%retry_after
            else:retry_after=None
            for value in (key,account):
                if value and len(value)>=8:message=message.replace(value,"•••")
            if not ok:
                with _lock:old=_read(home).get(slot,{})
                same=old.get("key")==key and (slot!="cf_image" or old.get("account","").lower()==account)
                if same:
                    if diagnostics:
                        reason=diagnostics["reason"]
                        if reason in ("invalid_key","quota_exhausted","rate_limited","scope_missing","cf_access"):
                            gates.record(_layer(providers[slot]),slot,diagnostics["http"],reason,retry_after)
                    else:
                        code=re.search(r"\b(401|402|403|429)\b",message)
                        if code:gates.record(_layer(providers[slot]),slot,int(code[1]))
                return dict(ok=False,message=message,**diagnostics)
        with _lock:
            data=_read(home)
            if action=="check":
                data[slot]=dict(volunteerConsent=True) if anonymous else dict(key=key,account=account)
                if slot=="horde_image":data[slot]["volunteerConsent"]=True
            elif action=="remove":
                data.pop(slot,None)
                message="Анонимный режим AI Horde отключён." if slot=="horde_anon_image" else "Ключ удалён с этого компьютера."
            else:
                if slot not in data:raise ValueError()
                data={slot:data[slot],**data}
                message="Порядок обновлён."
            atomic(_path(home),expert_api.protect(json.dumps(data).encode()))
            if data!=_read(home):raise ValueError()
            if action in ("check","remove"):gates.reset(_layer(providers[slot]),slot)
            return dict(ok=True,message=message,**diagnostics)
    except Exception:
        return dict(ok=False,message="Не удалось проверить сервис или сохранить настройку. Проверь подключение.")

def prompt(text):
    if not isinstance(text,str) or len(text)>12000:return None
    line=re.sub(r"(?i)^(?:(?:астра|astra|ну|пожалуйста|будь ласка|можешь)[, ]+)+","",text.strip())
    m=re.match(r"(?is)^(?:(?:сгенерируй|создай|згенеруй|створи|generate|create|сделай)\s+(?:мне |мені |an? )?"
               r"(?:изображение|картинку|фотографию|фото|иллюстрацию|арт|зображення|світлину|ілюстрацію|image|picture|photo|illustration)"
               r"|нарисуй|намалюй|draw)(?:\s+|[:,-]+\s*|$)(.*)$",line)
    if not m:
        local=re.match(r"(?is)^(?:создай|построй|сделай|створи|create|generate)\s+((?:схему|диаграмму|карточку|діаграму|картку|diagram|card)\b.{2,2000})$",line)
        return local[1] if local and not docs.requested_name(text) else None
    return re.sub(r"^(?:мне |мені |на тему |с описанием |с таким описанием |of )","",m[1],flags=re.I).strip(" \n:-")

def _save(home,raw,fmt="png"):
    if fmt not in ("png","webp"):raise ValueError("Invalid image format")
    from PIL import Image
    if not isinstance(raw,bytes) or not 30<len(raw)<=16000000:raise ValueError()
    with Image.open(io.BytesIO(raw),formats=["PNG","JPEG","WEBP"]) as img:
        if img.width*img.height>12000000 or max(img.size)>6000 or getattr(img,"is_animated",False):raise ValueError()
        img.load()
        clean=img.convert("RGBA" if "A" in img.getbands() else "RGB")
        clean.info.clear()
    out=io.BytesIO()
    clean.save(out,format=fmt.upper())
    content=out.getvalue()
    if len(content)>16000000:raise ValueError()
    sha=hashlib.sha256(content).hexdigest()
    filename="Astra-"+secrets.token_hex(8)+"."+fmt
    path=docs._dir(home)/filename
    with path.open("xb") as f:f.write(content)
    docs._regular(path,16000000)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError()
    return dict(name=filename,sha256=sha,width=clean.width,height=clean.height)

def preview(home,req):
    from PIL import Image
    try:
        name=req["name"]
        if not re.fullmatch("Astra-[0-9a-f]{16}[.]png",name):raise ValueError()
        path=docs._dir(home)/name
        docs._regular(path,16000000)
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=req["sha256"]:raise ValueError()
        with Image.open(io.BytesIO(data),formats=["PNG"]) as img:
            if img.width*img.height>12000000:raise ValueError()
            img.thumbnail((800,800))
            out=io.BytesIO()
            img.convert("RGB").save(out,format="JPEG",quality=88)
            return dict(jpg=base64.b64encode(out.getvalue()).decode("ascii"))
    except Exception:return dict(error="Изображение недоступно.")

def configured(home):
    import imageproviders125 as images
    with _lock:return any(s in images.PROVIDERS for s in _read(home))

def _rewrite(client,caption,cascade):
    """Use the selected language model only. No chat, memory, or account context."""
    def translate(instruction,line):
        def run(stop):
            mode=getattr(client,"mode",None)
            if stop.is_set() or not client.access_state118()["internet"]:return "",None
            if mode in ("local","hybrid") and getattr(getattr(client,"local",None),"name",""):
                try:
                    reply=client.local.reply([dict(role="system",content=instruction),dict(role="user",content=line)],stop,max_tokens=220)
                    if reply:return "local",reply
                except (ValueError,TypeError,RuntimeError,OSError):pass
            if mode in ("cloud","hybrid") and not stop.is_set() and client.access_state118()["internet"]:
                for slot in client.order():
                    if not cascade.available("llm",slot):continue
                    key=client.s.load().get(expert_api.credential(slot))
                    if not key:continue
                    result,error=client.s.invoke(slot,key,line,timeout=6,instruction=instruction,
                                    max_output_tokens=600,cancelled=stop.is_set)
                    if result:return expert_api.slot_label(slot),result
                    code=re.search(r"HTTP (\d{3})",error or "")
                    cascade.record("llm",slot,int(code[1]) if code else 0,"" if code else "rejected")
                    break
            return "",None
        try:return visual.bounded(run,client.cancel,7)
        except (ValueError,AttributeError,RuntimeError,KeyError,OSError,TypeError):return "",None
    return visual.rewrite_scene(caption,translate)

def create(client,req,description):
    start=time.monotonic()
    style=visual.kind(description or "")
    if style!="raster" and description:
        from PIL import Image
        task=re.sub(r"(?i)^(?:схему|диаграмму|карточку|діаграму|картку|diagram|card)\s*[:—-]?\s*","",description)
        head,sep,body=task.partition(":")
        lang=docs.language(req["text"])
        topic=head if sep else {"ru":"Схема" if style=="diagram" else "Карточка","uk":"Схема" if style=="diagram" else "Картка","en":style.title()}[lang]
        result=visual.generate(dict(topic=topic,prompt=body if sep else task,kind=style,formats=["png"],timeout_sec=4),client.home,cancel=client.cancel)
        meta=dict(visual127=result,documentLanguage=lang,_private=True)
        if result["artifact_path"]:
            path=docs._dir(client.home)/result["artifact_path"]
            with Image.open(path) as im:
                meta.update(generated125=dict(name=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),width=im.width,height=im.height),imageProvider="Pillow")
            return {"ru":"Изображение создано на этом ПК.","uk":"Зображення створено локально.","en":"Image created locally."}[lang],meta
        return {"ru":"Не удалось создать изображение.","uk":"Не вдалося створити зображення.","en":"Image creation failed."}[lang],meta
    line,meta=_remote(client,req,description,start)
    image=meta.get("generated125")
    status=meta.pop("_diagnostic","OK" if image else "NO_KEY" if meta.get("resourceRequest",{}).get("reason")=="unconfigured" else "UNAVAILABLE")
    meta["visual127"]=dict(status="ok" if image else "skipped" if status=="NO_KEY" else "error",
           artifact_path=image["name"] if image else None,provider=meta.get("imageProvider") or meta.pop("_provider","none"),
           diagnostic_code=status,elapsed_ms=round(1000*(time.monotonic()-start)),**meta.pop("_scene",{}))
    return line,meta

def _remote(client,req,description,start):
    import imageproviders125 as images
    from works117 import _phrase
    lang=docs.language(req["text"])
    tr=lambda *a:_phrase(lang,*a)
    diagnostic=""
    name="none"
    scene={}
    def failure(reason):
        extra=dict(noSpeech=True,_private=True,documentLanguage=lang,_provider=name,_scene=scene)
        if diagnostic:extra["_diagnostic"]=diagnostic
        return reason,extra
    if not description or len(description)>2048:
        return failure(tr("Опиши одну картинку до 2048 знаков.","Опиши одне зображення до 2048 знаків.","Describe one image in up to 2,048 characters."))
    if not req.get("online") or not client.access_state118()["internet"]:
        return failure(tr("Для генерации нужен интернет.","Для створення потрібен інтернет.","Image generation requires internet access."))
    with _lock:
        vault=_read(client.home)
        order=[s for s in vault if s in images.PROVIDERS]
    def private(text):
        return (not visual.safe_caption(text) or
                any(v.get(k) and v[k] in text for v in vault.values() if isinstance(v,dict) for k in ("account","key")))
    if private(description):return failure(tr("Убери конфиденциальные данные из описания.","Прибери приватні дані.","Remove private data."))
    cascade=resources.current() or resources.ResourceCascadeManager(client.home)
    cascade.configure("images",order)
    def recover():
        if not order:message=tr("Подключи генератор или продолжи без картинки.","Підключи генератор або продовж без зображення.","Connect an image provider or continue without one.")
        elif all(cascade.status("images",s)=="quota_exhausted" for s in order):
            message=tr("Квоты всех генераторов исчерпаны.","Квоти всіх генераторів вичерпано.","All image credits exhausted.")
        else:message=tr("Нет доступного генератора. Можно добавить другой ключ.","Немає доступного генератора. Можна додати інший ключ.","No generator available. You can connect another one.")
        if errors:message+=" "+" · ".join(errors[:5])
        _,extra=failure(message)
        extra["resourceRequest"]=resources.request("images","exhausted" if order else "unconfigured")
        return message,extra
    errors=[]
    if not order:return recover()
    prepared=False
    for slot in order:
        if not cascade.available("images",slot):continue
        name=images.PROVIDERS[slot]["name"]
        def status(paused=False,queue=None):
            if client.stream:client.stream(req["i"],dict(document119="image125",kind="photo",generator=name,
                                                      documentLanguage=lang,paused=paused,queue=queue))
        def ready():
            return (client.job124.checkpoint(req["i"],client.cancel,status) and not client.cancel.is_set()
                    and client.access_state118()["internet"])
        if not ready():break
        with _lock:creds=_read(client.home).get(slot)
        if not creds or slot in ("horde_image","horde_anon_image") and creds.get("volunteerConsent") is not True:continue
        status()
        if not prepared:
            description,rewriter=_rewrite(client,description,cascade)
            if private(description):return failure(tr("Описание не прошло проверку.","Опис не пройшов перевірку.","Invalid caption."))
            prepared=True
            if not ready():break
        scene=dict(rewriter=rewriter,imageModel=images.PROVIDERS[slot]["model"])
        if description.isascii():scene["promptEn"]=description
        try:
            queue={"on_queue":lambda data:status(queue=data)} if slot in ("horde_anon_image","horde_image") and client.stream else {}
            def request_image(token):
                if slot=="horde_anon_image":return images.generate(slot,"",description,token,volunteer_consent=True,**queue)
                return images.generate(slot,creds["key"],description,token,creds["account"],**queue)
            remaining=start+25-time.monotonic()
            if remaining<=0:raise TimeoutError("Image deadline")
            raw=visual.bounded(request_image,client.cancel,remaining)
        except images.QueueExpired:
            diagnostic="TIMEOUT"
            return failure(tr("AI Horde принял запрос. За отведённое время изображение не получено. Повторять не стала.",
                    "AI Horde прийняв запит. За відведений час зображення не отримано. Повтору не було.",
                    "AI Horde accepted the request. The wait expired without an image. No resubmission."))
        except (ValueError,OSError,TimeoutError,RuntimeError) as exc:
            diagnostic=visual.code(exc)
            if client.cancel.is_set():break
            # A provider policy refusal must not be retried on another provider.
            if re.search(r"(?i)moderat|safety|content.policy|заблокир|безопас|ограничение содерж|политик|фильтр",str(exc)):
                return failure(tr("Запрос отклонён фильтром сервиса.","Запит відхилено фільтром сервісу.","The provider declined this request."))
            if slot=="cf_image" and getattr(exc,"cf",None):
                diagnostic="HTTP_"+str(exc.http)
                errors.append(str(exc))
            if not isinstance(exc,images.TryNext):
                return failure(tr("Не удалось подтвердить результат. Повторно запрос не отправляла.",
                        "Не вдалося підтвердити результат. Повторно не надсилала.",
                        "Result uncertain. No automatic retry.")+" "+name)
            code=re.search(r"\b[45]\d\d\b",str(exc))
            http=getattr(exc,"http",int(code[0]) if code else 0)
            if http:diagnostic=f"HTTP_{http}"
            cascade.record("images",slot,http,getattr(exc,"reason",""),getattr(exc,"retry_after",None))
            errors.append(name+(" HTTP "+str(http) if http else ""))
            continue
        if not ready():break
        try:file=_save(client.home,raw)
        except (OSError,ValueError,TypeError):
            return failure(tr("Не удалось проверить и сохранить изображение.","Не вдалося перевірити й зберегти зображення.","Could not verify and save the image."))
        cascade.record("images",slot)
        return (tr("Изображение готово.","Зображення готове.","Image created."),
                dict(generated125=file,imageProvider=name,providerFallback=errors,_private=True,documentLanguage=lang,_scene=scene))
    if client.cancel.is_set():return failure("Остановлено.")
    return recover()
