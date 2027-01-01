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
        except (ValueError,OSError,TypeError) as exc:
            import logging
            logging.getLogger(__name__).warning("Metric unavailable (%s)",type(exc).__name__)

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
        self.providers=[]
        self.mode="standard"
        self.reason=""
        self.review=[]

    def trace(self,attempts):
        for raw in attempts:
            row={k:raw.get(k) for k in ("provider","http_status","latency_ms","reason","level","count")}
            # The protected local transcript may include the URL of a public
            # request. Metrics must never include subjects, URLs or response text.
            audit(self.client,event="search_provider",manifest=self.id,**row)
            import research113
            if isinstance(raw,research113._ProviderEvent):row=raw.diagnostic()
            self.providers.append(row)

    def fallback(self):
        self.search="unavailable"
        self.mode="search_unavailable_llm_fallback"
        self.reason="no_usable_results" if self.providers else "search_unavailable"

    def notice(self):
        return {"ru":"Поиск не дал пригодных материалов. Ответ модели без внешней проверки фактов.",
                "uk":"Пошук не дав придатних матеріалів. Відповідь моделі без зовнішньої перевірки фактів.",
                "en":"Search returned no usable material. This model response has no external fact check."}[self.language]

    def record(self,rows,*,fresh=True):
        keys=[]
        for r in rows:
            key=urldefrag(r["url"])[0]
            import research113
            current=r if fresh and isinstance(r,getattr(research113,"_CurrentRead",())) else dict(r)
            verified=fresh and r.get("verified") is True and r.get("source_kind")!="snippet" and r.get("status") not in {"unverified","unavailable"}
            cached=verified and r.get("cache_hit") is True and r.get("status")=="cached"
            current.update(verified=verified,status="cached" if cached else "verified" if verified else "unverified")
            if cached:self.hit_keys.add(key)
            if not fresh or key in self.rows:
                self.hit_keys.add(key)
            if key in self.rows:
                self.hits+=1
                if verified and not self.rows[key]["verified"]:self.rows[key]=current
            else:
                if fresh and not cached:self.misses+=1
                else:self.hits+=1
                self.rows[key]=current
            if key not in keys:keys.append(key)
        if keys:
            self.search="verified" if all(self.rows[k]["verified"] for k in keys) else "unverified"
            if all(self.rows[k]["status"]=="cached" for k in keys):self.search="cached"
            if self.search=="verified":self.checked=datetime.now(timezone.utc).isoformat(timespec="seconds")
        return [self.rows[k] for k in keys]

    def attach(self,materials):
        """Freeze only excerpts retrieved for this turn. Never rehydrate old receipts."""
        import research113
        allowed={urldefrag(s["url"])[0] for s in self.rows.values() if s.get("verified")}
        rows=research113.source_records(materials,verified_only=True,limit=12)
        import hashlib
        from urllib.parse import urlsplit
        if self.search=="cached":
            rows=[]
            for row in materials:
                if not row.get("cache_hit") or row.get("status")!="cached" or not row.get("fetched_at"):continue
                if urlsplit(row["url"]).scheme!="https" or not research113._safe_content(row.get("excerpt")):continue
                if hashlib.sha256(row["excerpt"].encode()).hexdigest()!=row.get("sha256"):continue
                rows.append(row)
        self.records=[{k:v for k,v in row.items() if k in
                     ("id","url","title","tier","fetched_at","excerpt","status","verified","source_kind","section","sha256","body_sha256")}
                     for row in rows if urldefrag(row["url"])[0] in allowed]
        for i,row in enumerate(self.records,1):
            key=urldefrag(row["url"])[0]
            row.update(id="S"+str(i),cache_hit=key in self.hit_keys)
            row["sha256"]=hashlib.sha256(row["excerpt"].encode()).hexdigest()
            if self.rows[key].get("body_sha256"):row["body_sha256"]=self.rows[key]["body_sha256"]
        if self.search=="verified" and self.rows and not self.records:
            self.checked=None
            self.search="unverified"
        return self.records

    def tools(self):
        return {"search":self.search,"export":self.export}

    def finish(self,meta):
        # This is the boundary between internal lookup flags and the versioned UI receipt.
        by_url={urldefrag(r["url"])[0]:dict(r,status="cached" if r.get("cache_hit") else "fetched") for r in self.records}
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
        if hasattr(self,"topic"):
            from collections import Counter
            from research113 import _domains
            stats=Counter()
            for item in self.providers:stats.update(item.get("rejected") or {})
            used={r["source"] for r in self.links}
            cited=[r for r in self.records if r.get("id") in used]
            planned=(self.progress or {}).get("planned",1)
            done=(self.progress or {}).get("done",0)
            floor=max(3,getattr(self,"domain_target",0))
            domains=len(_domains(self.records))
            domain_count=len(_domains(cited))
            complete=bool(meta.get("file")) and not meta.get("partialDocument") and (not self.progress or done==planned)
            verdict=("PARTIAL" if meta.get("partialDocument") else
                    "PASS" if complete and domain_count>=floor else "HOLD")
            if verdict=="HOLD" and complete and self.records and domain_count<floor:
                meta["insufficientEvidence"]=True
            if getattr(self,"optional_visual",False):
                meta.setdefault("visual127",dict(status="skipped",provider="none",diagnostic_code="CONDITIONAL_ONLY",elapsed_ms=0,artifact_path=None))
            from urllib.parse import parse_qs,urlsplit
            executed=[]
            for row in self.providers:
                fields=parse_qs(urlsplit(row.get("request_url","")).query)
                query=row.get("public_query") or next((fields[k][0] for k in ("q","query","search","srsearch","gsrsearch") if fields.get(k)),"")
                if query and query not in executed:executed.append(query)
            self.diagnostics=dict(
                topic_extraction=dict(clean_topic=self.topic.clean_topic,search_queries=self.topic.search_queries,
                                      executed=executed,error=self.topic.error or ("INVALID_TOPIC_EXTRACTION" if self.reason=="INVALID_TOPIC_EXTRACTION" else "")),
                transport=[dict(provider=p.get("provider"),status=p.get("http_status"),reason=p.get("reason"),
                    timeout_ms=p.get("timeout_ms"),latency_ms=p.get("latency_ms"),
                    redirects=[h["target"] for h in p.get("requests",[]) if h.get("target")]) for p in self.providers],
                filtering=dict(rejected=dict(stats),domains=domains,cited_domains=domain_count,minimum=floor),
                export_gate=dict(verdict=verdict,done=done,planned=planned,checks=getattr(self,"checks",[]),
                                 allocation=getattr(self,"allocation",[]),sanitized=bool(meta.get("file")),
                                 tables=getattr(self,"table_count",0),export=self.export))
            audit(self.client,event="topic_extraction",manifest=self.id,query_count=len(executed),invalid=bool(self.topic.error))
            audit(self.client,event="transport",manifest=self.id,providers=len(self.providers),
                  redirects=sum(len(row["redirects"]) for row in self.diagnostics["transport"]))
            audit(self.client,event="filtering",manifest=self.id,rejected=sum(stats.values()),domains=domains)
            audit(self.client,event="export_gate",manifest=self.id,verdict=verdict,domains=domains,cited_domains=domain_count,done=done,planned=planned)
        if self.progress:meta["document"]=self.progress
        if self.mode=="search_unavailable_llm_fallback":
            meta.update(verification="unverified",no_external_sources=True,search_used=False)
            if meta.get("failedDocument"):meta["noSpeech"]=True
        meta["documentLanguage"]=self.language
        audit(self.client,event="source_manifest",manifest=self.id,version=3,cache_hit=self.hits,
              cache_miss=self.misses,search=self.search,export=self.export)
        meta.update(toolStatus=self.tools(),sourceManifest=dict(version=3,id=self.id,checkedAt=self.checked,
                   cache_hit=bool(self.hits),cache_hits=self.hits,cache_miss=self.misses,
                   search=self.search,search_attempted=bool(self.providers),
                   mode=self.mode,reason=self.reason,search_used=bool(self.records),providers=self.providers,review=self.review,count=len(entries),no_sources=not self.records,
                   entries=entries,sections=self.links))
        if hasattr(self,"diagnostics"):meta["sourceManifest"]["diagnostics"]=self.diagnostics

def same_heading(candidate,title):
    """Match a full heading or the long title before a trailing subtitle."""
    def norm(s):
        s=" ".join(s.casefold().replace("ё","е").split()).strip(" *_#.:«»“”\"")
        return re.sub(r"(?i)^(?:глава|раздел|розділ|chapter|section)\s+\d+[.:)]?\s+","",s)
    if not title:return False
    head,full=norm(candidate),norm(title)
    if not head:return False
    if head==full:return True
    return (len(head)>=32 and len(head.split())>=5 and full.startswith(head)
            and bool(re.match(r"^(?:\s+[-–—]\s+|:\s+)",full[len(head):])))


def strip_title(text,title):
    """Some generated titles wrap onto multiple lines. Consume only a match."""
    while title and text:
        header=re.match(r"^(?:#{1,2}[ \t]+|\*\*(?=[^\n]+\*\*[ \t]*(?:\n|$)))",text)
        if not header:break
        lead=""
        rest=text[header.end():]
        while rest and len(lead)<=len(title)+32:
            line,_,rest=rest.partition("\n")
            if not line.strip() or line.startswith("#"):return text
            lead+=" "+line
            if same_heading(lead,title) and not (rest and lead.rstrip().endswith((":","—","–","-"))
                                                 and len(" ".join(lead.split())) < len(title)):
                text=rest.lstrip("\n")
                break
        else:break
    return text


_ASIDE=re.compile(
    r"(?i)^(?:"
    r"(?:визуализация|візуалізація|иллюстрация|ілюстрація|illustration|visuali[sz]ation|image)[ *_:—–-]+"
    r"(?:для (?:данн|эт|цього)|рекоменду|предлагается|пропонується|встав|добав|додай|создайте|створіть|"
    r"for this (?:document|article)|insert\b|add\b|recommend|suggest|I recommend)"
    r"|(?:промпт для (?:изображения|генерации)|описание для генерации|запит для генерації|image prompt|"
    r"служебная (?:пометка|информация)|службова примітка|editor.s note to the author|"
    r"статус экспорта|статус експорту|export status|source_manifest|cache_hit|toolStatus|"
    r"статус генерации|статус перевірки джерел|статус проверки источников)[ *_]*[:=]"
    r"|(?:из-за отсутствия|ввиду отсутствия|через відсутність|без|no) (?:активного )?(?:api[- ]?)?ключа? (?:для )?генерац"
    r")")


def _trim_asides(text):
    # Strip only terminal production instructions. Do not remove captions,
    # thematic headings, examples from code blocks or genuine reader caveats.
    lines=text.splitlines()
    if sum(s.lstrip().startswith(chr(96)*3) for s in lines)%2:return text
    while lines:
        last=lines[-1].strip(" \t#>*_")
        if not _ASIDE.match(last):break
        lines.pop()
        while lines and (not lines[-1].strip() or re.fullmatch(r"[-*_]{3,}",lines[-1].strip())):
            lines.pop()
    return "\n".join(lines)


def clean_body(text,title=""):
    # All bibliography labels and status markers come from the tool layer.
    text=re.sub(r"(?im)^[ \t]*(?:#{1,6}[ \t]*|\*\*)?(?:\d+[.)]\s*)?(?:источники|джерела|ссылки|sources|references|"
                  r"диагностика поиска|діагностика пошуку|search diagnostics|карта источников|мапа джерел|source map|"
                  r"манифест источников|маніфест джерел|source manifest|лог генерации|журнал генерації|generation log)"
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
    text=re.sub(r"(?i)\[(?:unverified|verified|требует проверки|не проверено|проверено)\]", "",text).strip()
    if title:text=strip_title(text,title)
    from export_gate127 import clean
    return clean(_trim_asides(text))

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
    text=re.sub(r"(\[\d{1,4}\])(?:\s*,[ \t]*)(?=\[\d{1,4}\])",r"\1 ",text)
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
    from export_gate127 import noise,check_table,minimum_rows
    if issue:=noise(body,task,refs):return issue
    if plan.get("table") and (issue:=check_table(body,minimum_rows(task))):return issue
    if issue:=invalid(body,task):return issue
    if issue:=_scope_issue(body,refs,task,language):return issue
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
    return section_end_issue(clean)


def section_end_issue(clean):
    """Check each draft before checkpointing so a retry edits the right section."""
    for _,part in sections(clean) or [("",clean)]:
        last=next((x.strip() for x in reversed(part.splitlines()) if x.strip() and not re.fullmatch(r"[-*_]{3,}",x.strip())),"")
        if not last or last.startswith("#"):return "раздел заканчивается пустым заголовком"
        if last.startswith("|") or last==chr(96)*3:continue
        if re.search(r"[,;:—–(]$|\[[^\]\n]*$|\([^)\n]*$",last):return "обрыв в конце раздела"
        if not re.match(r"^(?:[-*•]|\d+[.)])\s",last) and not last.rstrip("*_ )”»").endswith((".","!","?","…")):
            return "не закончено последнее предложение раздела"
    return ""


# Conservative, local review of a generated draft. External content can prove a
# matching claim but must never become part of the repair instruction.
_UNIT = {
    "%": r"%|percent(?:age)?|процент\w*|відсот\w*",
    "ms": r"ms|мс|мсек|millisecond\w*|миллисекунд\w*|мілісекунд\w*",
    "s": r"s|sec(?:ond)?s?|с|сек|секунд\w*",
    "gb": r"gb|гб|гигабайт\w*|гігабайт\w*|gigabytes?",
    "mb": r"mb|мб|мегабайт\w*|megabytes?",
    "usd": r"usd|доллар\w*|долар\w*|dollars?",
    "eur": r"евро|євро|eur|euros?",
    "kw":r"(?:kw|квт|kilowatts?|к[іи]ловатт?(?:а|ов|ів)?)(?![⋅·-]?(?:h|ч|год)\b)",
    "mw":r"(?:mw|мвт|megawatts?|мегаватт?(?:а|ов|ів)?)(?![⋅·-]?(?:h|ч|год)\b)",
    "gw":r"(?:gw|гвт|gigawatts?|г[іи]гаватт?(?:а|ов|ів)?)(?![⋅·-]?(?:h|ч|год)\b)",
    "kwh":r"kwh|квт[⋅·-]?ч|квт[⋅·-]?год",
    "w":r"ватт\w*|ват(?:и|ів)?|w|вт",
    "tps":r"(?:tokens?|токен\w*)\s*(?:/|в |за |per )\s*(?:с|секунд\w*|s|sec(?:ond)?s?)",
    "rps":r"rps|(?:requests?|запрос\w*|запит\w*)\s*(?:/|в |за |per )\s*(?:с|секунд\w*|s|sec(?:ond)?s?)",
    "fps":r"fps|кадр\w*\s*(?:/|в |за )\s*(?:с|секунд\w*)",
    "x":r"[xх×]|раз(?:а|ів)?|times",
}
_UNIT_TEXT="|".join(_UNIT.values())
_NUMERIC=r"\d+(?:[.,]\d+)?(?:\s*[-–—‑]\s*\d+(?:[.,]\d+)?)?"
_METRIC=re.compile(r"(?<![\w.,])(?:(?P<money>[$€])\s*(?P<value>"+_NUMERIC+r")|(?P<number>"+_NUMERIC+r")\s*(?P<unit>"+_UNIT_TEXT+r")(?!\w))")
_HEADER_UNIT=re.compile(r"(?:[,(/]|\s)\s*("+_UNIT_TEXT+r")\s*\)?$")
_PERCENT_RANGE=re.compile(r"(\d+(?:[.,]\d+)?)\s*%\s*([-–—‑])\s*(?=\d+(?:[.,]\d+)?\s*%)")
_AXES={
    "latency":r"задержк|затримк|время ответа|час відповіді|latency|response time",
    "speed":r"скорост|швидкіст|быстрее|швидше|faster|speed|throughput|пропускн",
    "cost":r"стоимост|вартіст|цен[аыу]|цін[аиу]|дешев|дорож|дорог|cost|price|cheaper|expensive",
    "quality":r"точност|точніст|accuracy",
    "scale":r"масштаб[иоу]|scalability",
    "stability":r"стабил|стабіл|надежност|над[іе]йн|reliability|stability",
    "privacy":r"приватн|конф[іи]денц|privacy",
    "energy":r"мощност|потужніст|power",
}
_RATING=re.compile(r"(?:очень |дуже |very )?(?:высок\w*|висок\w*|низк\w*|низьк\w*|средн\w*|середн\w*|минимальн\w*|мінімальн\w*|ограниченн\w*|обмежен\w*|low|medium|high|limited)")
_ABSOLUTE=re.compile(r"\b(?:всегда|завжди|гарантированно|гарантовано|always|guaranteed|сам[а-яіїє]*|найбільш|most|the most|наиболее)\s+(?:\w+\s+){0,2}(?:лучше|краще|над[іе]йн\w*|безопас\w*|безпеч\w*|дешев\w*|быстр\w*|стаб[иі]л\w*|дороже|швид\w*|выше|ниже|вищ\w*|нижч\w*|faster|more reliable|better|cheaper|reliable|secure)\b|\b(?:найшвидш\w*|надійніш\w* за всі|fastest|cheapest|the best)\b")
_RELATIVE=re.compile(r"\b(?:быстрее|дешевле|дороже|выше|ниже|надежнее|стабильнее|швидше|дешевше|краще|вища|нижча|faster|cheaper|higher|lower|more reliable)\b")
_CONDITIONAL=re.compile(r"\b(?:если|может|могут|зависит|зависят|при условии|как правило|часто|обычно|якщо|може|можуть|залеж\w*|зазвичай|might|may|can|depends|typically|often|if)\b")
_EXAMPLE=re.compile(r"\b(?:условн\w* (?:пример|данн\w*)|припустимо|допустим|предположим|для примера|навчальн\w* приклад|умовн\w+ (?:приклад|дані)|hypothetical|assume|for illustration|illustrative example)\b")


def _measurements(text,*headers):
    """Match complete quantity + unit, including a table's inherited unit."""
    text=_PERCENT_RANGE.sub(r"\1\2",text)
    if re.fullmatch(_NUMERIC,text.strip()):
        for header in headers:
            if match:=_HEADER_UNIT.search(header):
                text=text+" "+match[1]
                break
    for m in _METRIC.finditer(text):
        value=re.sub(r"\s+","",m["value"] or m["number"]).replace(",",".")
        unit={"$":"usd","€":"eur"}.get(m["money"])
        if unit is None:
            unit=next(k for k,pat in _UNIT.items() if re.fullmatch(pat,m["unit"]))
        # A lone Cyrillic 'с' before another word is often a preposition.
        if m["unit"]=="с" and re.match(r"\s+[\w]",text[m.end():]) and not re.search(r"время|ответ|затрим|задерж|час відповіді|тривал|занима|дли[лт]",text):
            continue
        if unit=="x" and not re.search(r"скорост|швид|быстр|дешев|выше|ниже|больше|меньше|ускор|faster|speed|slower|higher|lower",text+" "+" ".join(headers)):continue
        yield re.sub("[–—‑]","-",value),unit


def _wrong_direction(text):
    """Reject explicit orderings that contradict disjoint ranges in the same unit."""
    for relation in re.finditer(r"\b(превышает|перевищує|больше чем|выше чем|більше ніж|exceeds|higher than|less than|lower than|меньше чем|ниже чем|менше ніж)\b",text):
        left=list(_measurements(text[:relation.start()]))
        right=list(_measurements(text[relation.end():].split(", но ")[0]))
        if len(left)!=1 or not right or re.search(r"\b(?:не|not)\s*$",text[:relation.start()]):continue
        if len(right)>1 and not re.search(r"\)\s+(?:и|і|та|and)\s+",text[relation.end():]):continue
        first=list(map(float,left[0][0].split("-")))
        less=relation[1].startswith(("less","lower","меньше","ниже","менше"))
        for n,unit in right:
            if unit!=left[0][1]:continue
            second=list(map(float,n.split("-")))
            if (min(first)>=max(second) if less else max(first)<=min(second)):return True
    return False


def _facts(text):
    """Yield source line, column header, row label, claim and citation markers."""
    headers=[]
    code=False
    for index,line in enumerate(text.splitlines(),1):
        line=line.strip().casefold().replace("ё","е").replace("*","").replace(chr(160)," ")
        if line.startswith(chr(96)*3):code=not code;continue
        if code:continue
        if line.startswith("|") and line.endswith("|"):
            cells=[s.strip() for s in re.split(r"(?<!\\)\|",line[1:-1])]
            if not headers:headers=cells;continue
            if all(re.fullmatch(r":?-{2,}:?",c) for c in cells):continue
            for key,cell in zip(headers[1:],cells[1:]):
                yield index,reader_body(key),reader_body(cells[0]),reader_body(cell),cell if "[" in cell else line
            continue
        headers=[]
        if line.startswith("#"):continue
        for claim in re.split(r"(?<=[.!?;])\s+(?!\[)",line):
            if claim:yield index,"","",reader_body(claim),claim


def _mcp_confusion(key,label,value):
    local=r"\b(?:локальн\w*|прям\w*|звичайний|local|direct)\s+(?:вызов\w*|виклик\w*|функц\w*|(?:function )?call|function)\b|\bfunction calling\b"
    inside=r"\b(?:внутри (?:самой )?модели|усередині моделі|всередині моделі|внутр[іи] llm|inside (?:the )?(?:model|llm)|within (?:the )?model)\b"
    remote=r"\b(?:внешн\w*|удаленн\w*|віддален\w*|зовнішн\w*|remote|external)\s+(?:mcp[- ])?(?:сервер\w*|server)\b"
    mcp=r"\b(?:mcp|model context protocol)\b"
    axis=key+" "+label
    if re.search(r"\b(?:не|нет|ні|not|never|without|ни|або|либо|или|or)\b",value):return False
    if (re.search(local,axis+" "+value) and re.search(inside,value)):return True
    if _CONDITIONAL.search(value):return False
    if re.search(mcp,axis) and re.search(remote,value):
        return not re.search(r"пример|приклад|example|вариант|варіант|сценар|конкретн",axis+" "+value)
    return bool(re.search(mcp+r"\s+(?:[-–—:]\s*|(?:это|requires|требует|только|всегда|это всегда|це|потребує|завжди|is|only)\s+){1,3}"+remote,value))


def _polarity(text):
    """Collect only simple declarative claims with an explicit subject and object."""
    for x in re.split(r"(?<=[.!?])\s+|\n+",text):
        m=re.fullmatch(r"([\w -]{2,52}?)\s+(не |does not |do not )?(поддерживает|требует|підтримує|вимагає|requires?|supports?) ([\w -]{2,60})[.!]?",x.strip())
        if m and not _CONDITIONAL.search(x):
            yield (m[1],m[3].rstrip("s"),m[4]),bool(m[2])


def _opposite_cell(key,label,value,parts):
    # A short yes/no cell can contradict "A requires X" without repeating the
    # verb. Use full label and column matches, never just a shared keyword.
    if not key or not label:return False
    labels={"да":True,"так":True,"yes":True,"нет":False,"ні":False,"no":False}
    val=value.strip(". ")
    if val not in labels:return False
    found=set()
    for text in parts:
        for (subject,_,obj),neg in _polarity(text):
            if (subject,obj) not in ((label,key),(key,label)):continue
            found.add(not neg)
    return len(found)==1 and labels[val] not in found


def _axis_labels(s):
    return {k for k,p in _AXES.items() if re.search(p,s)}


def _matching_rank(value,key,label,axes,parts):
    statement=value.strip(". ")
    for part in parts:
        if not statement or statement not in part:continue
        if re.search(r"\b(?:не|not)\s+"+re.escape(statement),part):continue
        if key and (not (label in part or key in part) or not axes.intersection(_axis_labels(part))):
            continue
        return True
    return False


# Topic anchors are a rejection check for obvious mismatches, not a way to
# certify facts. Matching just one subtopic is enough for a chapter. Keep
# the request out of the reviewer payload, including filenames and paths.
_NOISE=set("""
обзор анали стать докум текст напиш соста созда отчет включ работ разде введе заклю вывод итого
сравн факто выбор метри табли данны данно котор кажды могут будет после этого други также между перед
подго опиши форма загол источ главу главе главы риски приме време годах слова файла прове обозн
новые новых услов основ конце значе задач главн систе метод случа первы второ поста испол предс часть
поиск скачи сдела прикр полны требо сохра живой подро txt docx markd
огляд розді висно прикл статт статі склад підго джере умови части викор аналі порів даних
about write artic repor sourc intro concl secti chapt analy overv table examp syste which these their
other where while could would based impor above first below there those using after
""".split())


def _anchors(s):
    stems=set()
    for word in re.findall(r"[a-zA-Zа-яА-ЯёЁіїєґІЇЄҐ]{3,}",s):
        if len(word)<5 and not word.isupper():continue
        key=word.casefold().replace("ё","е")[:5]
        if key not in _NOISE:stems.add(key)
    return stems


def _same_script(a,b,minimum):
    # Never require lexical overlap in a translation.
    for alphabet in (True,False):
        if sum(x.isascii()==alphabet for x in a)>=minimum and sum(x.isascii()==alphabet for x in b)>=minimum:return True
    return False


def review_terms(task,body):
    """Only reuse vocabulary that the reviewer already receives in the draft."""
    focus=_anchors(task or "")
    words=re.findall(r"[a-zA-Zа-яА-ЯёЁіїєґІЇЄҐ]{3,32}",body)
    return list(dict.fromkeys(w for w in words if w.casefold().replace("ё","е")[:5] in focus))[:20]


def _scope_issue(body,refs,task,language):
    focus=_anchors(task or "")
    sources={i:((r.get("title") or "")+" "+r["excerpt"]) for i,r in enumerate(refs or (),1)
             if r.get("verified") is not False and r.get("source_kind")!="snippet"
             and r.get("status") not in {"unverified","unavailable"} and r.get("excerpt")}
    terms={n:_anchors(s) for n,s in sources.items()}
    support=set().union(*terms.values())
    def problem(n,ru,uk,en):
        if language=="uk":return f"Рядок {n}. "+uk
        if language=="en":return f"Line {n}. "+en
        return f"Строка {n}. "+ru
    code=table=False
    chunks=[]
    heading=0
    for n,line in enumerate(body.splitlines(),1):
        item=line.strip()
        if item.startswith(chr(96)*3):code=not code;continue
        if code or not item or not item.startswith("|"):table=False
        if code or not item:continue
        if item.startswith("#"):
            heading=n
            chunks.append((n,_anchors(item),set()))
            continue
        anchors=_anchors(item)
        if heading:chunks[-1][2].update(anchors)
        if item.startswith("|") and not table:
            table=True
            continue
        if focus and anchors.intersection(focus):
            for m in re.finditer(r"(?i)\b(?:в отличие от|по сравнению с|на відміну від|порівняно з|unlike|compared (?:to|with))\s+([^,.;\n]{8,145}),",item):
                other=_anchors(m[1])
                if (len(other)>=3 and not other.intersection(focus|support)
                        and _same_script(other,focus,2) and (not support or _same_script(other,support,2))):
                    return problem(n,"Убери постороннее сравнение или свяжи его с темой и конкретной выдержкой.",
                                   "Прибери стороннє порівняння або підтвердь його джерелом.",
                                   "Remove the unrelated comparison or ground it in the cited material.")
        ids={int(i) for i in re.findall(r"(?i)\[s?(\d{1,4})\]",item)}
        if not sources or not ids.issubset(sources):continue
        selected=set().union(*(terms[i] for i in ids)) if ids else support
        if item.startswith("|"):
            # A named product in a table must occur in the linked material.
            # Generic labels and translated descriptive headings are not names.
            label=item[1:].partition("|")[0].strip("* ")
            names=re.findall(r"\b(?:[a-zA-Z]+[a-z][A-Z][a-zA-Z]+|[A-Z][a-z]+(?: [A-Z][a-z]+){2,}|[A-Z][A-Za-z]+-?[0-9]{2,}[A-Za-z]*)\b",label)
            for name in names:
                token=re.sub(r"[\s-]+","",name.casefold())
                short="".join(word[0] for word in name.split())
                if not any(token in re.sub(r"[\s-]+","",sources[i].casefold()) or
                           (len(short)>=3 and re.search(r"\b"+short+r"\b",sources[i])) for i in (ids or sources)):
                    return problem(n,"Укажи название из выдержки в этой строке таблицы или убери неподтверждённое название.",
                                   "Звір назву в рядку таблиці з джерелом.","Check the product name in this table row against its evidence.")
        elif ids and not anchors.intersection(selected) and _same_script(anchors,selected,5) and anchors.intersection(support-selected):
            return problem(n,"Сверь номер ссылки с содержанием абзаца. Указанная выдержка относится к другому вопросу.",
                           "Звір номер посилання зі змістом абзацу.","Check the cited excerpt against the paragraph.")
    if not focus:return ""
    # A paragraph copied from an unrelated result cannot validate itself.
    # Use this stricter test only when another source directly anchors the
    # task. Preserve short snippets and cross-language sources.
    linked=support
    if focus.intersection(support):
        linked=set().union(*(s for s in terms.values() if s.intersection(focus) or not _same_script(s,focus,3)))
    for n,label,words in chunks:
        # Reject a wholly alien, substantive section. A short transition,
        # a translated description or a related chapter is not a mismatch.
        if (len(label)>=2 and len(words)>=6 and not (label|words).intersection(focus|linked)
                and _same_script(words,focus,2) and (not support or _same_script(words,support,2))):
            return problem(n,"Раздел не связан с заданием и материалами. Перепиши его по теме, без посторонних сравнений.",
                           "Перепиши сторонній розділ за темою та джерелами.","Rewrite the unrelated section using the requested topic and evidence.")
    return ""


_REGION_COLUMN=re.compile(r"(?i)\b(?:регион|регіон|географ|стран[аы]|країн|region|countr|geograph|location)")
_STATUS_COLUMN=re.compile(r"(?i)\b(?:статус|стади|стаді|зрелост|зрілост|status|stage|maturity|готовность|готовність)")
_CLASS_COLUMN=re.compile(r"(?i)\b(?:класс|клас|тип|вид)\s+([а-яёіїєґ-]{5,})|\b([a-z-]{4,})\s+(?:class|type)\b")
_UNCERTAIN=re.compile(r"(?i)^(?:не подтвержден[оаы]?|не підтверджено|не установлен[оаы]?|не вказано|не указан[оаы]?|"
                      r"нет (?:проверенных |подтвержденных )?данных|данных нет|немає даних|not (?:confirmed|specified|verified)|unknown|no data)"
                      r"(?: (?:в (?:прочитанных |доступных )?источниках|у прочитаних джерелах|by the reviewed sources))?[.]?$")
_UNCONFIRMED=dict(ru="Не подтверждено в прочитанных источниках",
                  uk="Не підтверджено у прочитаних джерелах",en="Not confirmed by the reviewed sources")


def _column_terms(text):
    words=re.findall(r"[a-zа-яёіїєґ0-9]{2,}",text.casefold().replace("ё","е"))
    return {w[:6] for w in words if w not in {
        "для","или","это","the","and","for","на","из","по","год","году","стадия","этап","статус","status","stage"}}


def table_evidence(body,refs,lang,task):
    """Validate class membership before accepting named rows. Never create items
    to reach a requested minimum. Only replace unverifiable metadata cells."""
    if "|" not in body or not refs:return body,"",0
    evidence={}
    for i,r in enumerate(refs,1):
        if (not r.get("excerpt") or r.get("verified") is False or r.get("source_kind")=="snippet"
                or r.get("status") in {"unverified","unavailable"}):continue
        evidence[i]=(r.get("title","")+" "+r["excerpt"]).replace("ё","е")
    acronyms=set(re.findall(r"\b[A-ZА-ЯІЇЄҐ]{3,8}\b",task or ""))-{"TXT","DOCX","API","URL","PDF"}
    changed=0
    issue=""
    headers=[]
    result=body.split("\n")
    code=False
    def ids(s):return {int(x) for x in re.findall(r"(?i)\[s?(\d{1,4})\]",s)}
    for i,line in enumerate(result):
        item=line.strip()
        if item.startswith(chr(96)*3):code=not code
        if code or not (item.startswith("|") and item.endswith("|")):
            headers=[]
            continue
        cells=[c.strip() for c in re.split(r"(?<!\\)\|",item[1:-1])]
        if not headers:
            headers=cells
            continue
        if len(cells)!=len(headers) or all(re.fullmatch(r":?-{2,}:?",c) for c in cells):continue
        row_ids=ids(line)
        if not row_ids.issubset(evidence):continue  # invalid citations must still fail validation
        label=reader_body(cells[0]).strip(" *")
        # A place or a status in the same paper about a different entity
        # is not support. Look inside a single sentence on the named entity.
        subject=_column_terms(re.sub(r"\([^)]*\)","",label))
        if not subject:continue
        dirty=False
        for col,header in enumerate(headers[1:],1):
            value=reader_body(cells[col]).strip("* ").replace("ё","е")
            belongs=_CLASS_COLUMN.search(header)
            if belongs and belongs[0].casefold() in (task or "").casefold():
                requested=(belongs[1] or belongs[2]).casefold()[:5]
                classification=label+" "+value
                # The requested type must be visible in the classification,
                # either spelled out or as an abbreviation from the brief.
                if (requested not in classification.casefold()
                        and not acronyms.intersection(re.findall(r"\b[A-ZА-ЯІЇЄҐ]{3,8}\b",classification))):
                    issue=issue or {"ru":f"Строка {i+1}. Во всех строках сравнивай именно объекты указанного в заголовке класса или их операторов. В назначении назови класс явно. Не подменяй объект местом, инфраструктурой или смежным продуктом. Бери примеры из выдержек.",
                                    "uk":f"Рядок {i+1}. Порівняй об’єкти потрібного класу, назви клас прямо та звір приклади з джерелами.",
                                    "en":f"Line {i+1}. Name the requested class explicitly. Compare only members or their operators, using evidence."}[lang]
            status=_STATUS_COLUMN.search(header)
            if not (status or _REGION_COLUMN.search(header)) or _UNCERTAIN.fullmatch(value):continue
            years=set(re.findall(r"\b(?:19|20)\d{2}\b",header)) if status else set()
            needed=_column_terms(value)|years
            backed=False
            for idx in (ids(cells[col]) or row_ids or evidence):
                src=evidence[idx]
                for sentence in re.split(r"(?<=[.!?;])\s+|\n+",src):
                    words=_column_terms(sentence)
                    if (subject.intersection(words) and needed and needed<=words
                            and not re.search(r"(?i)\b(?:не|ни|no|not|never|without|планиру\w*|очіку\w*|planned|expected|proposed)\b",sentence)):
                        backed=True
                        break
                if backed:break
            if not backed:
                # Do not keep a citation attached to a value it never established.
                cells[col]=_UNCONFIRMED[lang]
                changed+=1
                dirty=True
        if dirty:result[i]="| "+" | ".join(cells)+" |"
    if changed and not issue:
        issue={"ru":"Уточни статус на требуемый год и географию каждой строки по выдержкам о том же объекте. При нехватке данных напиши «Не подтверждено в прочитанных источниках».",
               "uk":"Звір статус за вказаний рік і регіон для кожного об’єкта. Непідтверджені дані познач явно.",
               "en":"Verify each status in the requested year and each location against evidence for the same item. Mark any unsupported cells explicitly."}[lang]
    return "\n".join(result),issue,changed


def evidence_issue(body,refs,language,task):
    """Return one actionable correction. No model calls, no source text in feedback."""
    sources={}
    for i,r in enumerate(refs or (),1):
        if (r.get("verified") is False or r.get("status") in {"unverified","unavailable"}
                or r.get("source_kind")=="snippet"):continue
        excerpt=(r.get("excerpt") or "").casefold().replace("ё","е")
        if excerpt:sources[i]=excerpt
    mcp=is_mcp((task or "")+"\n"+body) or bool(re.search(r"(?i)\bmcp\b",body))
    examples=_EXAMPLE.search((task or "").casefold()) or (not refs and re.search(r"(?i)пример|приклад|example|гипотетич|задач[ауі]|вымышлен|вигадан",task or ""))
    if issue:=contradictions(body):return issue
    if issue:=table_evidence(body,refs,language,task)[1]:return issue
    if issue:=_scope_issue(body,refs,task,language):return issue
    prose="\n".join(value for _,k,_,value,_ in _facts(body) if not k)
    for line,key,label,value,raw in _facts(body):
        def error(ru,uk,en):
            if language=="uk":return f"Рядок {line}. "+uk
            if language=="en":return f"Line {line}. "+en
            return f"Строка {line}. "+ru
        if not value or value.endswith("?"):continue
        claim=(label+" "+key+" "+value).strip()
        if _wrong_direction(value):
            return error("Проверь знак сравнения. Числа или диапазоны показывают обратное.",
                         "Перевір знак порівняння. Діапазони показують протилежне.",
                         "The order of these quantities contradicts the comparison.")
        if mcp and _mcp_confusion(key,label,value):
            return error("Не помещай исполнение функции внутрь модели. Модель предлагает вызов, код запускает приложение. MCP-сервер может быть локальным или удалённым.",
                         "Не приписуй моделі виконання функції. Код запускає застосунок. MCP-сервер може бути локальним або віддаленим.",
                         "The model proposes a call. Application code runs it. MCP servers may be local or remote.")
        ids={int(i) for i in re.findall(r"\[s?(\d{1,4})\]",raw)}
        selected=[sources[n] for n in ids if n in sources] if ids else list(sources.values())
        if ids and len(selected)!=len(ids):
            return error("Укажи реально полученную выдержку.","Вкажи отриманий уривок.","Use a retrieved excerpt.")
        if _opposite_cell(key,label,value,[prose]) or _opposite_cell(key,label,value,selected):
            return error("Ответ в ячейке противоречит тексту или выдержке. Проверь условие.",
                         "Значення в таблиці суперечить тексту або джерелу.",
                         "The table contradicts the prose or the cited evidence. Check the condition.")
        if _EXAMPLE.search(claim):continue
        axes=_axis_labels(claim)
        parts=[s for text in selected for s in re.split(r"(?<=[.!?;])\s+|\n+",text)]
        if not examples or refs:
            for measure in _measurements(value,key,label):
                valid=False
                for part in parts:
                    if measure not in _measurements(part):continue
                    other=_axis_labels(part)
                    if not axes or not other or axes & other:valid=True;break
                if not valid:
                    return error("Нет подтверждения измерения и единицы в указанном источнике. Удали цифру, опиши факторы.",
                                 "Значення з одиницею виміру не підтверджено. Заміни його описом чинників.",
                                 "The cited evidence does not support this measurement. Describe factors without the number.")
        if examples and not refs:continue
        for name,negated in _polarity(value):
            support={neg for s in selected for pair,neg in _polarity(s) if pair==name}
            if support and negated not in support:
                return error("Утверждение противоположно выдержке. Проверь отрицание.","Твердження суперечить джерелу. Перевір заперечення.","The excerpt says the opposite. Check negation.")
        if re.search(r"\b(?:не|ні|not|never|cannot|нельзя|неможливо)\s+(?:всегда|завжди|always|сам\w+|наиболее|most|быстрее|дешевле|faster|cheaper|гарант\w+|сказать|стверджувати)\b",value):continue
        absolute=_ABSOLUTE.search(value)
        rating=key and axes and _RATING.fullmatch(value.strip(". "))
        relative=(_RELATIVE.search(value) and (axes or re.search(r"чем|ніж|than",value)) and not _CONDITIONAL.search(value))
        if not (absolute or rating or relative):continue
        if _matching_rank(value,key,label,axes,parts):continue
        return error("Не ранжируй варианты без сопоставимых данных. Вместо категоричной оценки укажи условия и факторы.",
                     "Не ранжуй варіанти без порівнянних даних. Опиши умови й чинники.",
                     "Avoid rankings unsupported by comparable data. State the relevant conditions and factors.")
    return ""
