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

    def tools(self):
        return {"search":self.search,"export":self.export}

    def finish(self,meta):
        audit(self.client,event="source_manifest",manifest=self.id,version=1,cache_hit=self.hits,
              cache_miss=self.misses,search=self.search,export=self.export)
        meta.update(toolStatus=self.tools(),sourceManifest=dict(version=1,id=self.id,checkedAt=self.checked,
                   cache_hit=self.hits,cache_miss=self.misses,count=len(self.rows)))

def clean_body(text):
    # All bibliography labels and status markers come from the tool layer.
    text=re.split(r"(?im)^[ \t]*(?:#{1,6}\s*|\*\*)?(?:\d+[.)]\s*)?(?:источники|джерела|ссылки|sources|references)"
                  r"(?:\s+(?:и|та|&|and)\s+(?:проверка|верификация|статус|проверки|перевірка|verification|ссылки))?"
                  r"\s*(?:\([^\n)]{1,55}\))?[:* \t]*$",text)[0].strip()
    text=re.sub(r"(?i)\bстатeless\b","stateless",text)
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
