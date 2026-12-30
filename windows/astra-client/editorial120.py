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
       "Остальное обозначай [нет данных]. Проверки и сохранение выполняет приложение.")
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

    def record(self,rows,*,fresh=True):
        keys=[]
        for r in rows:
            key=urldefrag(r["url"])[0]
            current=dict(r)
            verified=fresh and r.get("verified") is True and r.get("source_kind")!="snippet" and r.get("status")!="unverified"
            current.update(verified=verified,status="verified" if verified else "unverified")
            if key in self.rows:
                self.hits+=1
                if verified and not self.rows[key]["verified"]:self.rows[key]=current
            else:
                self.misses+=1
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
            row.update(id="S"+str(i),excerpt=row["excerpt"][:600],cache_hit=False)
        if self.search=="verified" and self.rows and not self.records:
            self.checked=None
            self.search="unverified"
        return self.records

    def tools(self):
        return {"search":self.search,"export":self.export}

    def finish(self,meta):
        audit(self.client,event="source_manifest",manifest=self.id,version=2,cache_hit=self.hits,
              cache_miss=self.misses,search=self.search,export=self.export)
        meta.update(toolStatus=self.tools(),sourceManifest=dict(version=2,id=self.id,checkedAt=self.checked,
                   cache_hit=self.hits,cache_miss=self.misses,count=len(self.rows),no_sources=not self.records,
                   entries=self.records,sections=self.links))

def clean_body(text):
    # All bibliography labels and status markers come from the tool layer.
    text=re.split(r"(?im)^[ \t]*(?:#{1,6}\s*|\*\*)?(?:\d+[.)]\s*)?(?:источники|джерела|ссылки|sources|references)"
                  r"(?:\s+(?:и|та|&|and)\s+(?:проверка|верификация|статус|проверки|перевірка|verification|ссылки))?"
                  r"\s*(?:\([^\n)]{1,55}\))?[:* \t]*$",text)[0].strip()
    text=re.sub(r"(?i)\bстатeless\b","stateless",text)
    text=re.sub(r"(?i)\\?\[S?(\d{1,4})\\?\]",r"[\1]",text)
    text=re.sub(r"\[(\d+(?:\s*,\s*\d+)+)\]",lambda m:"".join("["+n.strip()+"]" for n in m[1].split(",")),text)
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
    return ""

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
    heading="Основний текст" if lang=="uk" else "Основной текст"
    for line in text.splitlines():
        m=re.match(r"^\s*#{1,6}\s+(.+)$",line)
        if m:heading=re.sub(r"\[\d+\]","",m[1]).strip("* ")[:100]
        for n in re.findall(r"\[(\d{1,4})\]",line):
            number=int(n)
            if not 1<=number<=len(records) or (heading,number) in seen:continue
            seen.add((heading,number))
            result.append(dict(section=heading,source=records[number-1]["id"],tier=records[number-1]["tier"]))
    return result[:80]

def integrity(body,refs,language,plan=None):
    """Detect broken tables, truncated prose, foreign sentences and ungrounded references."""
    if not body:return "пустой текст"
    cites=re.findall(r"\[(\d{1,4})\]",body)
    if any(not 1<=int(n)<=len(refs) for n in cites):return "ссылка на отсутствующую выдержку"
    if refs and not cites:return "нет привязки тезисов к выдержкам"
    if re.search(r"\[(?:S\d+|источник\s*\d+|source\s*\d+)\]",body,re.I):return "неверный номер ссылки"
    if re.search(r"[а-яіїєґ]{3,}[a-z]{3,}|[a-z]{3,}[а-яіїєґ]{3,}",body,re.I):return "смешаны алфавиты в слове"
    # Allow proper nouns, code, terms and quoted publication titles.
    prose=re.sub(r"(?s)\x60{3}.*?\x60{3}|\x60[^\x60\n]+\x60|«[^»]+»","",body)
    if language in ("ru","uk") and re.search(r"(?i)(?:^|[.!?]\s+|\n)(?:the|we|you|this|these|it|in|an|they|there)\s+(?:[a-z,-]+\s+){4}[a-z]+",prose):
        return "предложение на другом языке"
    other=r"\b(?:это|которые|для этого|что|использовать|является|позволяет|возможность)\b" if language=="uk" else r"\b(?:для цього|використовувати|цієї|що|дозволяє|можливість|який|перевірка)\b"
    if len(re.findall(other,prose.lower()))>=2:return "смешаны языки"
    table=[]
    for line in [*body.splitlines(),""]:
        if line.strip().startswith("|") and line.count("|")>=2:
            row=re.split(r"(?<!\\)\|",line.strip().strip("|"))
            if any(not x.strip() for x in row) or len(row)<2:return "пустая ячейка"
            table.append(row)
        elif table:
            if (len(table)<3 or len(set(map(len,table)))!=1 or
                not all(re.fullmatch(r"\s*:?-{3,}:?\s*",c) for c in table[1])):
                return "нарушена структура таблицы"
            table=[]
    if body.count(chr(96)*3)%2 or re.search(r"(?i)(?:[,;:—–]|\s(?:что|когда|или|и|для|потому|щоб|та|який))\s*$",body):
        return "обрыв текста"
    if plan:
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
    return re.sub(r"[ \t\u00a0\u202f]+(?=[.,!?;:](?:\s|$))","",text).strip()
