"""Chat-facing actions for optional keys. Only the last unanswered turn can resume."""
import os
import re
import expert_api as api
import documents117 as docs
import resources125 as resources
import services125 as svc

_TYPES={"zai":"free","cerebras":"starter","cohere":"trial","gemini":"regular","openrouter":"regular","groq":"regular","nvidia":"trial"}
_QUOTAS={
    "groq":"Free Plan. Лимиты зависят от выбранной модели.",
    "gemini":"Бесплатный уровень для поддерживаемых моделей и регионов. Проверь биллинг.",
    "openrouter":"Модели с пометкой :free. Лимит зависит от аккаунта.",
    "nvidia":"Проверь доступные кредиты и условия в кабинете.",
    "zai":"GLM-4.7-Flash. Проверь доступность бесплатной модели перед подключением.",
    "cerebras":"Пробный баланс после проверки способа оплаты. Проверь срок и автопополнение.",
    "cohere":"Тестовый ключ с лимитами для разработки. Условия рабочего ключа отличаются."}

def status(client,layer,registry,slots):
    gates=resources.ResourceCascadeManager(client.home)
    if layer!="llm":
        data=svc.manage(client.home,dict(action="status"),False)
        if "providers" not in data:return data
        group={s:m for s,m in data["providers"].items() if svc._layer(m)==layer}
        return dict(providers=group,order=data["order" if layer=="images" else "searchOrder"])
    connected=client.s.load()
    providers={}
    for slot,(name,model,url) in registry.items():
        enabled=bool(connected.get(slot))
        states=[gates.status("llm",n) for n in slots if api.credential(n)==slot]
        state="active" if "active" in states else states[0]
        if not enabled:state="disabled"
        elif state=="active" and slot not in client.valid:state="disabled"
        providers[slot]=dict(name=name,model=model,url=url,connected=enabled,kind="llm",status=state,
                             quota=_QUOTAS[slot],quotaType=_TYPES[slot],account=False)
    return dict(order=client.settings["order"],providers=providers)

def rpc(client,req,online,registry,slots):
    action=req.get("action")
    layer=req.get("layer")
    if layer not in resources.LAYERS or action not in ("open","check","status"):return dict(ok=False,message="Проверь выбранный ресурс.")
    if action=="status":return status(client,layer,registry,slots)
    slot=req.get("slot")
    if not online:return dict(ok=False,message="Включи доступ к интернету в настройках.")
    if not isinstance(slot,str) or slot not in status(client,layer,registry,slots).get("providers",{}):
        return dict(ok=False,message="Неизвестный сервис.")
    if client.active is not None:return dict(ok=False,message="Дождись завершения ответа.")
    if layer!="llm":return svc.manage(client.home,req,online)
    if action=="open":
        os.startfile(registry[slot][2])
        return dict(ok=True,message="Ссылка передана браузеру.")
    value=req.get("key")
    if not isinstance(value,str) or not value.strip() or len(value)>500:return dict(ok=False,message="Проверь ключ.")
    if client.pending or client.testing:return dict(ok=False,message="Заверши проверку в разделе «Модели».")
    # Do not disconnect an existing working key on a rejected replacement.
    was_valid=slot in client.valid
    was_unlocked=client.unlocked
    previous=client.results.get(slot)
    probe=client.test(slot,value.strip(),"",inline=True)
    if probe.get("status")!="OK":
        with client.lock:
            if was_valid:
                client.valid.add(slot)
                client.results[slot]=previous or "OK"
            client.unlocked=was_unlocked
        return dict(ok=False,message="Ключ не подключён. "+str(probe.get("status","Повтори проверку.")))
    order=[slot]+[s for s in client.settings["order"] if s!=slot]
    profile=client.enter(order)
    if "error" in profile:return dict(ok=False,message=profile["error"])
    profile.pop("sessions",None)
    return dict(ok=True,profile=profile,message="Ключ проверен и подключён.")

def resume(client,a,turns):
    rid=a.get("resourceResume")
    if rid is None:return None
    if not isinstance(rid,str) or not a.get("sid") or len(turns)<2 or turns[-2].get("role")!="user":raise ValueError()
    job=turns[-1].get("resourceRequest",{})
    action=a.get("resourceAction")
    if (job.get("id")!=rid or job.get("active") is not True or job.get("completed")
        or turns[-2]["text"]!=a["text"].strip() or action not in ("skip","retry","local")
        or action=="skip" and not job.get("allowSkip")):raise ValueError()
    order=a.get("resourceOrder",[])
    layer=job["layer"]
    if (not isinstance(order,list) or len(order)>12 or not all(isinstance(s,str) for s in order)
        or len(set(order))!=len(order)):raise ValueError()
    if order:
        if layer=="llm":
            if not set(order)<=client.valid:raise ValueError()
            client.settings["order"]=order+[s for s in client.settings["order"] if s not in order]
            client.save()
        else:svc.prioritize(client.home,layer,order)
    return job

def shape(text):
    # A caption is data. The image API must not receive the whole document brief.
    split=re.search(r"(?is)(?:[\n;.]|,?\s+(?:и|та|and))\s*((?:сгенерируй|нарисуй|згенеруй|намалюй|generate|draw)\s+[^\n]{2,2050})\s*$",text)
    if split and not re.search(r"(?i)\b(?:не|без|not|don't)\s*$",text[:split.start()]):
        instruction=text[:split.start()].strip()
        caption=svc.prompt(split[1])
        if caption and docs.parse_request(instruction):return instruction,caption
    return text,None

def configure(manager,client,slots):
    manager.configure("llm",(["local"] if client.mode in ("hybrid","local") else [])+
        [n for s in client.settings["order"] if s in client.valid for n in slots if api.credential(n)==s])
    try:
        manager.configure("search",svc.search_slots(client.home))
        with svc._lock:
            manager.configure("images",[s for s in svc._read(client.home) if s.endswith("_image")])
    except (OSError,ValueError,TypeError):
        # A broken optional store cannot lock out ordinary LLM chat.
        manager.skip_search=True

def model_needed(language="ru"):
    line={"ru":"Нет доступной языковой модели. Подключи резервную или выбери локальную.",
          "uk":"Немає доступної мовної моделі. Підключи резервну або вибери локальну.",
          "en":"No language model is available. Connect another model or choose a local model."}
    return ("core",line.get(language,line["ru"])),dict(noSpeech=True,_private=True,resourceRequest=resources.request("llm","unavailable"))

def finish(manager,result,extra,client):
    if result[0] is None:manager.record("llm","local")
    if result[0] not in ("core","memory",None) and not any(e["slot"]==result[0] and e["reason"]=="ok" for e in manager.events):
        manager.record("llm",result[0],0,"ok")
    manifest=manager.report()
    if manifest["events"] or extra.get("resourceRequest"):extra["resourceManifest"]=manifest
    search=extra.get("sourceManifest",{})
    if "resourceRequest" in extra:return
    if (client.mode in ("hybrid","cloud") and result[0]=="core" and not extra.get("generated125") and not extra.get("file")
            and (extra.get("failedDocument") or any(e["layer"]=="llm" and e["status"]!="active" for e in manager.events))
            and not client.order() and not client.local.name):
        extra.update(resourceRequest=resources.request("llm","exhausted"),noSpeech=True)
    elif manager.exhausted("search") and (search.get("search_attempted") or any(e["layer"]=="search" for e in manager.events)):
        extra["resourceRequest"]=resources.request("search","exhausted",completed=bool(extra.get("file") or search.get("search_used") or result[0]!="core"))
        extra["resourceManifest"]=manifest
