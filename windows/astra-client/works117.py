"""Work on public sources and explicit, resumable document exports. No system commands."""
import json, math, re
import documents117 as docs
import images117 as images
import research113 as lookup

def report(text,**extra):return text,extra
def _file(meta):
    return {k:meta[k] for k in ("name","format","size","sha256","words","sources")}

def produce(client, request, turns, mode):
    text=request["text"].strip()
    spec=docs.parse_request(text)
    topic=None if spec else images.subject(text)
    if not spec and topic is None:return
    online=request.get("online") is True
    home=client.home
    def network():
        if client.stream:client.stream(request["i"],dict(searching=True))
    permission="Для поиска источников разреши интернет в настройках доступа. В сеть ничего не отправлено."
    if not spec:
        if not topic:return report("Какие фотографии найти? Напиши только общедоступную тему без личных данных.")
        if not online:return report(permission)
        network()
        pics=images.search(home,topic,client.cancel)
        if not pics:return report("Не удалось получить открытые изображения с указанием автора. Попробуй другую формулировку.")
        return report("Нашла фото по запросу «"+topic+"». Нажми на фото, чтобы открыть источник и условия использования.",pictures=pics)
    fmt=spec["format"]
    lang=spec["language"]
    action=spec["action"]
    title=spec["topic"]
    draft=None
    def attachment(meta,comment="",**kw):
        file=_file(meta)
        line=f"Файл {file['format'].upper()} готов. Слов — {file['words']}, источников — {file['sources']}."
        return report((comment+" "+line).strip(),file=file,**kw)
    if action=="export" and not re.search(r"черновик|чернет|глав|розділ|работу целиком|весь документ",text,re.I):
        last=next((m for m in reversed(turns) if m["role"]=="assistant" and not m.get("file") and not m.get("pictures")),None)
        if not last:return report("Сначала получи ответ, который нужно сохранить.")
        heading="Відповідь Астри" if lang=="uk" else "Ответ Астры"
        return attachment(docs.save_document(home,heading,last["text"],last.get("sources",()),fmt,lang))
    if action!="create":
        prev=next((r for r in reversed(turns) if r.get("draft")),None)
        if not prev:return report("Здесь ещё нет большой работы. Укажи тему и желаемый объём.")
        draft=docs.draft_status(home,prev["draft"])
        title=draft["title"];lang=draft["language"]
        if action=="status" or action=="export" or not draft["remaining"]:
            label="Завершено разделов — %d из %d. Слов — %d."%(draft["completed"],len(draft["chapters"]),draft["words"])
            saved=dict(draft=draft["id"],remaining=draft["remaining"])
            if action!="status" and draft["completed"]:
                return attachment(docs.export_draft(home,draft["id"],fmt),label,**saved)
            return report(label,**saved)
    if not title:return report("О чём должен быть документ? Например, «Подготовь доклад о солнечной энергии с источниками».")
    if not online:return report(permission)
    if not lookup.web.public_topic(title):return report("Для поиска укажи короткую публичную тему без личных данных.")
    network()
    goal=max(math.ceil(spec["words"]/550),math.ceil(spec["pages"]/2),spec["chapters"])
    if goal>200:return report("Раздели работу на тома до 200 разделов каждый.")
    # Each user turn starts at most one section. No unattended cloud calls.
    if not draft and (goal>1 or re.search(r'дис[с]?ертац|дипломн',text,re.I)):
        n=spec["chapters"] or goal or 6
        draft=docs.start_draft(home,title,n,fmt,lang)
    section=(spec["topic"] if action=="append" else "") or ""
    if draft and draft["completed"] and not section:
        return report("Укажи тему следующей главы, чтобы не повторять предыдущую. Например, «Добавь главу о методах исследования».",
                      draft=draft["id"],remaining=draft["remaining"],needsTopic=True)
    query=title+(" "+section if section else "")
    refs=lookup.materials(query,client.cancel,online=True,limit=5)
    if client.cancel.is_set():return report("Остановлено.")
    citations=lookup.citations(refs)
    if not refs or not citations or len(citations)!=len(refs):
        extra=dict(draft=draft["id"],remaining=draft["remaining"],needsTopic=True) if draft else {}
        return report("Не удалось подтвердить материалы по теме. Файл без источников не создан.",**extra)
    evidence="\n".join(r["excerpt"] for r in refs)
    prompt=lookup.prompt(("Напиши связный раздел на "+("украинском" if lang=="uk" else "русском")+
         " языке с заголовками, выводами и ограничениями. Не выдавай обзор за собственное исследование. Тема — "+query),evidence)
    answer=""
    if mode in ("local","hybrid"):
        try:
            local=client.local.reply(prompt,client.cancel)
            if lookup.supported(local,evidence):answer=local
        except Exception:pass
    if not answer and not client.cancel.is_set() and mode in ("cloud","hybrid") and client.order():
        try:
            result=client.s.answer(json.dumps(prompt,ensure_ascii=False),"client",lambda x:None,client.cancel.is_set,accept=lambda x:lookup.supported(x,evidence))
            if result and lookup.supported(result[1],evidence):answer=result[1]
        except Exception:pass
    if client.cancel.is_set():return report("Остановлено.")
    label="Черновик по источникам." if answer else "Подборка выдержек. Самостоятельный текст модели не подтверждён."
    if not answer:
        # Keep extracts short and individually attributable.
        answer="\n\n".join("[" +str(i)+"] "+r["title"]+"\n«"+" ".join(r["excerpt"].split()[:21])+"…»" for i,r in enumerate(refs,1))
    if not draft:
        return attachment(docs.save_document(home,title,answer,citations,fmt,lang),label,sources=citations)
    draft=docs.add_chapter(home,draft["id"],section or ("Вступ" if lang=="uk" else "Введение"),answer,citations)
    progress="Создано разделов — %d из %d. "%(draft["completed"],len(draft["chapters"]))
    if draft["remaining"]:progress+="Продолжи командой «Добавь главу о …». "
    if spec["pages"]:progress+="Объём в страницах — ориентир. "
    return attachment(docs.export_draft(home,draft["id"]),label+" "+progress, sources=citations,
                      draft=draft["id"],remaining=draft["remaining"],needsTopic=True)
