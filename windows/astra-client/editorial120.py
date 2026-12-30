"""Request-local evidence and editorial checks. Never cache or log user input."""
import re
import secrets
from datetime import datetime, timezone
from urllib.parse import urldefrag

RULES=("Работай как редактор. Сохрани тему, жанр и порядок заданных пунктов. "
       "Для анализа дай краткое резюме или введение, разделы, вывод. Для нескольких заданий озаглавь каждый пункт отдельно. "
       "Не переноси предмет и выводы предыдущих работ. Пиши естественно, согласуй род и число, избегай смешения алфавитов в словах. Если нужна таблица, сделай краткие ячейки и отдельный комментарий. "
       "Указывай [номер] у конкретного тезиса, не добавляй собственную библиографию, статусы проверки, ссылки или статусы экспорта. "
       "Никогда не сообщай о действиях программы от своего имени. Степень достоверности определяется материалами. "
       "Не утверждай, что протокол навязывает действия клиенту при каждом запросе. Числа и измерения только из материалов. "
       "Ограничения опиши словами в отдельном абзаце. Не вставляй заглушки, служебные фразы или непроверенные числовые оценки. Проверки и сохранение выполняет приложение.")
MCP_RULE=("В этом задании MCP означает только Model Context Protocol. Не путай его с другими аббревиатурами. "
          "Разделяй протокол обнаружения и вызова инструментов и одиночный вызов функции. "
          "Сервер публикует инструменты, клиент запрашивает их список (tools/list) и вызывает выбранный инструмент (tools/call). "
          "Локальный вызов функции не требует обмена по сети. Не путай модель с клиентским приложением. "
          "Проверка разрешений, секретов и изоляция — задачи приложения. Не приписывай MCP гарантий. Не обсуждай детали сессий или заголовков, если их не запрашивали.")
def is_mcp(text):
    return bool(re.search(r"(?i)\b(?:mcp|model context protocol)\b",text) and
                re.search(r"(?i)\b(?:model context protocol|агент\w*|ии|llm|протокол\w*|protocol|ai|byok|gguf|вызов\w*|функци\w*|функці\w*|инструмент\w*|технологи\w*|tools?)\b",text))

def ambiguous(text):
    return (re.search(r"(?i)\bmcp\b",text) and not is_mcp(text) and
            not re.search(r"(?i)(?:\w+[ -]){2,5}\w+\s*\(MCP\)|Microsoft Certified Professional|майнкрафт|minecraft",text))

def in_chat(text):
    return bool(re.search(r"(?i)(?:для (?:ручного )?сохранения в|готовый текст для сохранения|без заявлений,? что файл|ответь (?:кратко|в чате)|прямо в этом сообщении)",text))

def asks_fallback(text):
    return bool(re.search(r"(?is)(?:если|якщо).{0,180}(?:не(?:т|доступ\w*| удалось)|без).{0,200}(?:верни|ответь|дай (?:текст|черновик)|продолжи|напиши отдельный блок|поверни)",text))

def audit(client,**fields):
    metric=getattr(getattr(client,"s",None),"metric",None)
    if metric:
        try:metric(**fields)
        except (ValueError,OSError,TypeError):pass

class Manifest:
    """The cache deduplicates reads within one turn only. No process-wide URL set."""
    def __init__(self,client):
        self.client=client
        self.id=secrets.token_hex(8)
        self.rows={}
        self.hits=0
        self.misses=0
        self.search="unused"
        self.export="unused"
        self.checked=None
        self.records=[]
        self.links=[]
        self.hit_keys=set()
        self.language="ru"
        self.progress=None

    def record(self,rows,*,fresh=True):
        keys=[]
        for r in rows:
            key=urldefrag(r["url"])[0]
            import research113
            current=r if fresh and isinstance(r,getattr(research113,"_CurrentRead",())) else dict(r)
            verified=fresh and r.get("verified") is True and r.get("source_kind")!="snippet" and r.get("status") not in {"unverified","unavailable"}
            current.update(verified=verified,status="verified" if verified else "unverified")
            if not fresh or key in self.rows:
                self.hit_keys.add(key)
            if key in self.rows:
                self.hits+=1
                if verified and not self.rows[key]["verified"]:self.rows[key]=current
            else:
                if fresh:self.misses+=1
                else:self.hits+=1
                self.rows[key]=current
            if key not in keys:keys.append(key)
        if keys:
            self.search="verified" if all(self.rows[k]["verified"] for k in keys) else "unverified"
            if self.search=="verified":self.checked=datetime.now(timezone.utc).isoformat(timespec="seconds")
        return [self.rows[k] for k in keys]

    def attach(self,materials):
        """Freeze only excerpts retrieved for this turn. Never rehydrate old receipts."""
        import research113
        allowed={urldefrag(s["url"])[0] for s in self.rows.values() if s.get("verified")}
        rows=research113.source_records(materials,verified_only=True,limit=12)
        self.records=[{k:v for k,v in row.items() if k in
                     ("id","url","title","tier","fetched_at","excerpt","status","verified","source_kind","section")}
                     for row in rows if urldefrag(row["url"])[0] in allowed]
        for i,row in enumerate(self.records,1):
            row.update(id="S"+str(i),excerpt=row["excerpt"][:600],cache_hit=urldefrag(row["url"])[0] in self.hit_keys)
        if self.search=="verified" and self.rows and not self.records:
            self.checked=None
            self.search="unverified"
        return self.records

    def tools(self):
        return {"search":self.search,"export":self.export}

    def finish(self,meta):
        # This is the boundary between internal lookup flags and the versioned UI receipt.
        by_url={urldefrag(r["url"])[0]:dict(r,status="fetched") for r in self.records}
        for ref in meta.get("sources",()):
            key=urldefrag(ref["url"])[0]
            if key not in by_url:
                # A previous response may be re-exported, never labelled as a fresh read.
                import research113
                old=self.rows.get(key,{})
                by_url[key]=dict(id="S"+str(len(by_url)+1),url=ref["url"],title=ref["title"],
                    tier=old.get("tier") or research113._tier(ref["url"],"page",ref["title"]) or "tier_2_web",
                    status="unverified",verified=False,fetched_at=None,cache_hit=key in self.hit_keys)
            row=by_url[key]
            ref.update({k:row[k] for k in ("id","tier","status","verified","cache_hit","fetched_at")})
            linked=[x["section"] for x in self.links if x["source"]==row["id"]]
            ref["sections"]=linked or [{"ru":"В карте источников","uk":"У мапі джерел","en":"In the source map"}[self.language]]
            ref["cited"]=bool(linked)
        entries=list(by_url.values())
        if self.progress:meta["document"]=self.progress
        meta["documentLanguage"]=self.language
        audit(self.client,event="source_manifest",manifest=self.id,version=3,cache_hit=self.hits,
              cache_miss=self.misses,search=self.search,export=self.export)
        meta.update(toolStatus=self.tools(),sourceManifest=dict(version=3,id=self.id,checkedAt=self.checked,
                   cache_hit=self.hits,cache_miss=self.misses,count=len(entries),no_sources=not self.records,
                   entries=entries,sections=self.links))

def clean_body(text):
    # All bibliography labels and status markers come from the tool layer.
    text=re.sub(r"(?im)^[ \t]*(?:#{1,6}[ \t]*|\*\*)?(?:\d+[.)]\s*)?(?:источники|джерела|ссылки|sources|references)"
                  r"(?:\s+(?:и|та|&|and)\s+(?:проверка|верификация|статус|проверки|перевірка|verification|ссылки))?"
                  r"[ \t]*(?:\([^\n)]{1,55}\))?[:* \t]*$(?s:.*?)(?=^#{1,6}[ \t]+|\Z)","",text).strip()
    text=re.sub(r"(?i)\bстатeless\b","stateless",text)
    text=re.sub(r"(?i)\\?\[S?(\d{1,4})\\?\]",r"[\1]",text)
    text=re.sub(r"\[(\d+(?:\s*,\s*\d+)+)\]",lambda m:"".join("["+n.strip()+"]" for n in m[1].split(",")),text)
    # Remove model-generated lists of evidence IDs before computing bindings.
    # Otherwise "Sources: [1], [2]" assigns every source to the last section
    # and turns into an orphaned comma when producing a clean file.
    text=re.sub(r"(?im)(?:^|(?<=[.!?]))[ \t]*(?:#{1,6}[ \t]*|\*\*)?(?:использованные материалы|"
                r"использованные источники|источники|використані матеріали|використані джерела|джерела|"
                r"sources(?: used)?|references|materials used)[* \t]*:[* \t]*(?:\[\d{1,4}\][ \t,;]*)+[.* \t]*$","",text)
    text=re.sub(r"(?<=\])(?:[ \t]*[,;][ \t]*)(?=\[\d{1,4}\])","",text)
    return re.sub(r"(?i)\[(?:unverified|verified|требует проверки|не проверено|проверено)\]", "",text).strip()

def invalid(text,topic):
    if re.search(r"(?i)(?:\b(?:файл|документ)\s+(?:успешно\s+)?(?:готов|сохран[её]н|создан|скачан|загружен|прикрепл[её]н)|"
                 r"\b(?:я\s+)?(?:открыл[аи]?|проверил[аи]?|сохранил[аи]?|создал[аи]?|скачал[аи]?|экспортировал[аи]?|прикрепил[аи]?)\s+(?:все\s+)?(?:файл|документ|ссылк|источник|url)|"
                 r"\b(?:ссылки|источники|URL)\s+(?:успешно )?проверены|(?:https?://|www\.|\bdoi\s*:|\b10\.\d{4,9}/))",text):return "tool_claim"
    if is_mcp(topic):
        if not re.search(r"(?i)\b(?:mcp|model context protocol)\b",text):return "off_topic"
        for m in re.finditer(r"(?i)\bMCP\s*(?:[(:—–-]\s*\*{0,2})([A-Z][a-z]+[\s‑–-]+[A-Z][a-z]+[\s‑–-]+[A-Z][a-z]+)",text):
            if re.sub(r"[\s‑–-]+"," ",m[1]).lower()!="model context protocol" and re.match(r"(?i)(?:M\w+[\s‑–-]+C\w+[\s‑–-]+P|message|microsoft)",m[1]):return "wrong_mcp"
        if re.search(r"(?i)\b(?:message[‑– -]+(?:calling|context)|model[‑– -]+control|multi[‑– -]+channel)[‑– -]+protocol|Microsoft Certified Professional",text):return "wrong_mcp"
    elif re.search(r"(?i)\b(?:model context protocol|MCP)\b",text) and not re.search(r"(?i)\b(?:ИИ|AI|MCP|агент\w*|инструмент\w*)\b",topic):return "off_topic"
    return ""

def missing(text,plan):
    task=plan.get("task","")
    criteria=plan.get("criteria",[])
    for subtask in plan.get("tasks",[]):
        if not re.search(r"(?i)рассказ|истори[юя]|оповідан",subtask):continue
        number=re.search(r"(?i)\b(\d+)\s+абзац",subtask)
        if not number:continue
        parts=re.split(r"(?m)^\s*#{1,6}\s+",text)
        story=next((p for p in parts if re.search("рассказ|истори|оповідан",p.partition("\n")[0],re.I)),None)
        if story:
            actual=sum(1 for line in story.partition("\n")[2].splitlines() if line.strip() and not line.startswith("|"))
            if actual!=int(number[1]):return "в рассказе требуется абзацев — "+number[1]
    for label,pat in criteria:
        if not re.search(pat,text,re.I):return "пропущен пункт «"+label+"»"
    # Explicit section headings requested by the user, excluding the managed bibliography.
    for title in re.findall(r'(?i)\b(?:раздел|глава|разделы|розділ)\s*[«"“]([^"»”]{2,55})["»”]',task):
        if re.search(r"(?i)источник|джерела|sources",title):continue
        terms=[w[:5] for w in re.findall(r"\w{4,}",title.lower())]
        if terms and not any(w in text.lower() for w in terms):return "пропущен раздел «"+title+"»"
    if is_mcp(task) and re.search(r"(?i)BYOK",task):
        if re.search(r"(?i)\bBYOK\b[^\n.]{0,40}\b(?:на собственном сервере пользователя|данные никогда не покидают|всегда локальн)",text):
            return "не определяй место обработки по владению ключом"

        for row in text.splitlines():
            if not row.strip().startswith("|"):continue
            if re.search(r"(?i)\b(?:наиболее стабильн|минимальн\w* задерж|всегда дешевл|гарантированн\w* стабиль|самая быстрая|надійніш\w* за всі|most stable|always faster)",row):
                return "таблица ранжирует варианты без замеров. Укажи только факторы, влияющие на результат"
            if re.search(r"(?i)^\|\s*\**(?:Локальн|Облак|Гибрид|Хмар|Місцев|Гібрид|Local|Cloud|Hybrid)[^|]*\|\s*\**(?:высокая|низкая|средняя|висока|низька|середня|low|medium|high)\b",row):
                return "без замеров не задавай абсолютный уровень задержки. Назови влияющие факторы в каждой строке"
        if re.search(r"(?i)\bMCP\s+(?:поддерживает|обеспечивает|предоставляет|требует|реализует)\s+(?:режим\s+)?BYOK\b",text):
            return "не приписывай MCP управление облачными ключами"
    return coverage(text,plan)

def criteria(text):
    checks=[]
    if is_mcp(text) and re.search(r"(?i)(?:вызов\w*|виклик\w*)\s+функ",text):
        checks.append(("вызов функции",r"функц|function"))
    if re.search(r"(?i)таблиц",text) and re.search(r"(?i)\bbyok\b",text):
        checks.append(("BYOK",r"\bBYOK\b"))
    if re.search(r"(?i)(?:выполни|собери|виконай).{0,60}задани",text):
        for pat,name,search in [(r"рассказ","рассказ",r"рассказ|история|повест|сказк"),(r"иде\w+ для видео","идеи для видео",r"иде[ияй]|видео|ролик"),
                                (r"локальн\w* модел","локальная модель",r"локальн\w*|на компьютере")]:
            if re.search(pat,text,re.I):checks.append((name,search))
    return checks

def bindings(text,records,lang="ru"):
    """Map only explicit inline references. No assignments by keyword or position."""
    seen=set()
    result=[]
    heading="Main text" if lang=="en" else "Основний текст" if lang=="uk" else "Основной текст"
    for line in text.splitlines():
        m=re.match(r"^\s*#{1,6}\s+(.+)$",line)
        if m:heading=re.sub(r"\[\d+\]","",m[1]).strip("* ")[:100]
        for n in re.findall(r"\[(\d{1,4})\]",line):
            number=int(n)
            if not 1<=number<=len(records) or (heading,number) in seen:continue
            seen.add((heading,number))
            result.append(dict(section=heading,source=records[number-1]["id"],tier=records[number-1]["tier"]))
    return result[:80]

def _leak(body,refs):
    """Keep provenance, copied passages and source metadata out of the reader view."""
    if re.search(r'(?im)^\s*(?:[-*#>]+\s*)?(?:\[?S\d+\]?\s*[:·-]\s*)?["\x27]?(?:source_kind|fetched_at|cache_hit|excerpt|source_id|заголовок источника|витяг із джерела)["\x27]?\s*[:=]|\btier_[12]_(?:wiki|official|web)\b',body):
        return "в текст попали служебные поля источника"
    if not refs:return ""
    def words(s):
        return re.findall(r"\w+",re.sub(r"\[\d+\]","",s.casefold()))
    tokens=words(body)
    lines={" ".join(words(x)) for x in body.splitlines() if x.strip()}
    normalized=" "+" ".join(tokens)+" "
    windows=set()
    for ref in refs:
        title=ref.get("title","")
        key=" ".join(words(title))
        # A topic or a protocol name is often also a legitimate term in the body.
        if key and (len(key.split())>=5 or re.search(r"·|\s[|–—-]\s|Wikipedia|Википеди|Вікіпеді",title,re.I)):
            if key in lines or (" "+key+" " in normalized and ("·" in title or len(key.split())>=8)):
                return "сырой заголовок источника в тексте"
        excerpt=words(ref.get("excerpt",""))
        if 6<=len(excerpt)<12 and " "+" ".join(excerpt)+" " in normalized:
            return "дословная выдержка вместо пересказа"
        windows.update(tuple(excerpt[i:i+12]) for i in range(len(excerpt)-11))
    if windows and any(tuple(tokens[i:i+12]) in windows for i in range(len(tokens)-11)):
        return "дословная выдержка вместо пересказа"
    return ""


def _language_issue(prose,language):
    words=re.findall(r"[^\W\d_]+",prose.casefold())
    latin=sum(bool(re.fullmatch("[a-z]{2,}",w)) for w in words)
    cyr=sum(bool(re.fullmatch("[а-яёіїєґ]{2,}",w)) for w in words)
    if (language=="en" and cyr>=5 and cyr>latin) or (language in ("ru","uk") and latin>=8 and latin>3*cyr):
        return "язык текста не соответствует заданию"
    if language=="ru" and sum(bool(re.search("[іїєґ]",w)) for w in words)>=3:return "текст на украинском вместо русского"
    if language=="uk" and sum(bool(re.search("[ёыэъ]",w)) for w in words)>=3:return "текст на русском вместо украинского"
    return ""


def integrity(body,refs,language,plan=None):
    """Detect broken tables, truncated prose, foreign sentences and ungrounded references."""
    if not body:return "пустой текст"
    if issue:=_leak(body,refs):return issue
    cites=re.findall(r"\[(\d{1,4})\]",body)
    if any(not 1<=int(n)<=len(refs) for n in cites):return "ссылка на отсутствующую выдержку"
    if refs and not cites:return "нет привязки тезисов к выдержкам"
    if re.search(r"\[(?:S\d+|источник\s*\d+|source\s*\d+)\]",body,re.I):return "неверный номер ссылки"
    if re.search(r"[а-яіїєґ]{3,}[a-z]{3,}|[a-z]{3,}[а-яіїєґ]{3,}",body,re.I):return "смешаны алфавиты в слове"
    # Allow proper nouns, code, terms and quoted publication titles.
    prose=re.sub(r"(?s)\x60{3}.*?\x60{3}|\x60[^\x60\n]+\x60|«[^»]+»","",body)
    if issue:=_language_issue(prose,language):return issue
    if language in ("ru","uk") and re.search(r"(?i)(?:^|[.!?]\s+|\n)(?:the|we|you|this|these|it|in|an|they|there)\s+(?:[a-z,-]+\s+){4}[a-z]+",prose):
        return "предложение на другом языке"
    other=r"\b(?:это|которые|для этого|что|использовать|является|позволяет|возможность)\b" if language=="uk" else r"\b(?:для цього|використовувати|цієї|що|дозволяє|можливість|який|перевірка)\b"
    if len(re.findall(other,prose.lower()))>=2:return "смешаны языки"
    if language=="en" and re.search(r"(?i)\b[а-яіїєґ]{2,}\s+[а-яіїєґ]{2,}\s+[а-яіїєґ]{2,}",prose):
        return "предложение на другом языке"
    if re.search(r"(?i)\[(?:нет данн\w*|немає даних|no data|unverified|требует проверки)\]",body):
        return "замени заглушки подтверждаемыми качественными описаниями без выдуманных чисел"
    if refs:
        import works117
        for line in body.splitlines():
            ids=re.findall(r"\[(\d{1,4})\]",line)
            if ids and not works117.measures(line)<=works117.measures(" ".join(refs[int(k)-1]["excerpt"] for k in ids)):
                return "замер не подтверждается именно указанным источником"
    table=[]
    code=False
    for line in [*body.splitlines(),""]:
        if line.lstrip().startswith(chr(96)*3):code=not code
        if code:continue
        if line.strip().startswith("|") and (line.count("|")<3 or not line.rstrip().endswith("|")):
            return "оборвана строка таблицы"
        if line.strip().startswith("|") and line.count("|")>=2:
            row=re.split(r"(?<!\\)\|",line.strip()[1:-1])
            if any(not reader_body(x).strip(" *_") for x in row) or len(row)<2:return "пустая ячейка"
            table.append(row)
        elif table:
            if (len(table)<3 or len(set(map(len,table)))!=1 or
                not all(re.fullmatch(r"\s*:?-{3,}:?\s*",c) for c in table[1])):
                return "нарушена структура таблицы"
            table=[]
    if conflict:=contradictions(body):return conflict
    if body.count(chr(96)*3)%2 or re.search(r"(?i)(?:[,;:—–]|\s(?:что|когда|или|и|для|потому|щоб|та|який|тому що|который|которые|которое|але|які|and|which|because|with|or|the))\s*$",reader_body(body)):
        return "обрыв текста"
    if plan:
        stripped=reader_body(body).rstrip("*_ )”»")
        if stripped and not stripped.endswith((".","?","!","…","|",chr(96))) and len(stripped.splitlines()[-1].split())>7:
            return "не закончено последнее предложение"
        task=plan.get("task","").lower()
        for ask,need,label in [
                (r"резюме|кратк\w+ итог",r"резюме|коротко|введени|вступ|главное|итог","резюме"),
                (r"\b(?:риски|ограничения|ризики|обмеження)\b",r"риск|огранич|ризик|обмеж|безопас|безпек","ограничения"),
                (r"\b(?:выводы?|висновки)\b",r"вывод|итог|заключ|виснов|рекоменд","вывод")]:
            if re.search(ask,task) and not re.search(need,body,re.I):return "не найден раздел «"+label+"»"
    return ""

def reader_body(text):
    """Source IDs live with the chat's source map, not in an orphaned file."""
    text=re.sub(r"[^\S\r\n]*(?:\[\d{1,4}\])+(?=\s|[.,!?;:|)]|$)","",text)
    text=re.sub(r"[ \t\u00a0\u202f]+(?=[.,!?;:](?:\s|$))","",text)
    # A full stop on each side of a removed reference is one stop. Preserve ellipses.
    return re.sub(r"(?<!\.)\.\.(?=\s|$)",".",text).strip()


def sections(body):
    """Count only headed blocks containing actual prose, a list or table."""
    blocks=re.split(r"(?m)^[ \t]*#{1,2}[ \t]+([^\n]+)(?:\n|$)",body)
    return [(blocks[i].strip("* "),blocks[i+1].strip()) for i in range(1,len(blocks),2)]

def coverage(body,plan):
    task=plan.get("task","")
    blocks=sections(body)
    labels=[name for name,part in blocks if part]
    if len(labels)!=len(blocks):return "пустой раздел"
    if len(set(name.casefold() for name in labels))!=len(labels):return "повтор заголовка раздела"
    n=plan.get("sections",0)
    if n and len(labels)!=n:return f"нужно ровно {n} непустых разделов с заголовками ##, получено {len(labels)}"
    for m in re.finditer(r'(?i)\b(?:разделы?|глав[аы]|розділ[иі]?|sections?|chapters?)\s*[:—-]?\s*((?:[«“"][^»”"\n]{1,60}[»”"][, \t]*(?:(?:и|та|і|and)\s+)?)+)',task):
        cursor=0
        for name in re.findall(r'[«“"]([^»”"\n]+)[»”"]',m[1]):
            if re.search(r"(?i)источник|джерел|sources",name):continue
            found=next((i for i in range(cursor,len(labels)) if name.casefold() in labels[i].casefold()),None)
            if found is None:return "проверь наличие и порядок заголовка «"+name+"»"
            cursor=found+1
    if plan.get("tasks") and len(labels)<len(plan["tasks"]):return "выдели каждое задание в отдельный раздел ##"
    if plan.get("table"):
        for row in body.splitlines():
            if row.strip().startswith("|") and not row.rstrip().endswith("|"):return "оборвана строка таблицы"
        if re.search(r"(?i)\bBYOK\b",task) and re.search(r"(?i)локал|gguf|local",task) and re.search(r"(?i)облак|облач|хмар|cloud",task):
            table="\n".join(l for l in body.splitlines() if l.strip().startswith("|"))
            if not all(re.search(s,table,re.I) for s in ("локал|gguf|local|на ПК","byok","облак|облач|хмар|cloud")):
                return "сравни локальный режим, BYOK и облако в одной таблице"
    for match in re.finditer(r"(?i)\b(\d{1,2})\s+(?:(?:главн|основн|ключов|основны|main)\w*\s+)?(риска?\w*|ризик\w*|отличи\w*|відмінност\w*|идей|ідей|risks|differences|ideas)\b",task):
        count=int(match[1])
        if count<=1:continue
        numbered=re.findall(r"(?m)^\s*(?:\*{0,2})(\d{1,2})[.)]\s*",body)
        sets=re.split(r"(?m)^(?=\s*(?:#{1,4}\s+|\*{0,2}1[.)]\s))",body)
        if all(str(i) in numbered for i in range(1,count+1)) and any(
                len(re.findall(r"(?m)^\s*\*{0,2}\d{1,2}[.)]\s*",group))==count for group in sets):continue
        if any(len(re.findall(r"(?m)^[ \t]*[-*•]\s+",group))==count for group in sets):continue
        return f"пункт «{match[0]}» требует отдельного списка из {count} пунктов"
    return ""

def contradictions(body):
    # Compare like-for-like row/column claims. Do not equate unrelated measures
    # or infer guarantees from the presence of a working URL.
    clean=re.sub(r"\[\d+\]|\*","",body).lower()
    prose="\n".join(l for l in clean.splitlines() if "|" not in l)
    # Only compare the same named subject, predicate and object.
    seen={}
    for sentence in re.split(r"(?<=[.!?])\s+|\n+",prose):
        claim=re.fullmatch(r"([\w -]{2,60}?)\s+(не |does not |do not )?(требует|поддерживает|нуждается в|вимагає|потребує|підтримує|requires?|supports?) ([\w -]{2,72})[.!]?",sentence.strip())
        if not claim:continue
        key=claim[1],claim[3].rstrip("s"),claim[4]
        if key in seen and seen[key]!=bool(claim[2]):return "противоположные утверждения об одном условии"
        seen[key]=bool(claim[2])
    for block in re.findall(r"(?m)(?:^[ \t]*\|[^\n]+\|[ \t]*(?:\n|$)){3,}",clean):
        rows=[[v.strip() for v in x.strip().strip("|").split("|")] for x in block.splitlines()]
        cells={}
        for row in rows[2:]:
            label=row[0]
            if label in cells and cells[label]!=row[1:]:return "различные значения в строках с одинаковым названием"
            cells[label]=row[1:]
            for key,val in zip(rows[0][1:],row[1:]):
                if not label or not key or val not in {"да","нет","ні","так","yes","no","низкая","высокая","низька","висока","low","high"}:continue
                pat=r"(?<!\w)"+re.escape(label)+r"\s*[,.:—–-]?\s+"+re.escape(key)+r"\s*[:—–-]?\s*(да|нет|ні|так|yes|no|низкая|высокая|низька|висока|low|high)\b"
                if any(m[1]!=val for m in re.finditer(pat,prose)):return "текст противоречит таблице"
    return ""


def final_issue(body,refs,language,plan,*,cited=True):
    """Validate the assembled text only. cited=False requires per-part citation checks first."""
    import documents117 as docs
    if not body.strip():return "пустой текст"
    task=plan.get("task","")
    if issue:=invalid(body,task):return issue
    if not cited:
        if issue:=_leak(body,refs):return issue
    if issue:=integrity(body,refs if cited else [],language,plan):return issue
    clean=reader_body(body)
    count=docs._words(clean)
    low,high=plan.get("low",0),plan.get("high",0)
    if count<low:return f"текст короче задания ({count} слов, минимум {low})"
    if high and count>high:return f"текст длиннее задания ({count} слов, максимум {high})"
    tables=re.findall(r"(?m)(?:^[ \t]*\|[^\n]+\|[ \t]*(?:\n|$)){3,}",re.sub(r"(?s)\x60{3}.*?\x60{3}","",clean))
    if plan.get("table") and not tables:
        return "не хватает запрошенной таблицы"
    if plan.get("comparison"):
        axes=("локал|gguf|local","byok","облак|облач|хмар|cloud","задерж|затр[иа]м|латент|скорост|latency",
              "приват|конфиден|конфіден|данн|privacy","стоим|цін|цена|затрат|вартіст|расход|cost","стабил|стабіл|над[её]ж|надійн|устойчив|stability")
        if not any(all(re.search(axis,t,re.I) for axis in axes) for t in tables):
            return "не все режимы и параметры сравниваются в одной таблице"
    if issue:=missing(clean,plan):return issue
    if re.search(r"(?im)^\s*#{1,6}\s+(?:источники|джерела|sources|references)\s*:?\s*$",clean):
        return "список источников должен оставаться в карте источников"
    if re.search(r"(?i)\b(?:TODO|TBD|FIXME|продолжение следует|продовження буде|to be continued|вставить текст|дописать позже)\b|\[\s*\.{3}\s*\]",clean):
        return "незаполненная часть документа"
    for _,part in sections(clean) or [("",clean)]:
        last=next((x.strip() for x in reversed(part.splitlines()) if x.strip() and not re.fullmatch(r"[-*_]{3,}",x.strip())),"")
        if not last or last.startswith("#"):return "раздел заканчивается пустым заголовком"
        if last.startswith("|") or last==chr(96)*3:continue
        if re.search(r"[,;:—–(]$|\[[^\]\n]*$|\([^)\n]*$",last):return "обрыв в конце раздела"
        if not re.match(r"^(?:[-*•]|\d+[.)])\s",last) and not last.rstrip("*_ )”»").endswith((".","!","?","…")):
            return "не закончено последнее предложение раздела"
    return ""
