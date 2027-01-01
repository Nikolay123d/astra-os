"""Local document export. No URL fetches, Office automation or model calls.

Only the citations supplied by the research layer become external relationships.
Drafts use the client's DPAPI wrapper. User-requested TXT/DOCX exports are plain files.
"""
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import threading
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import zipfile


_LOCK = threading.RLock()
_LIMIT = 2_000_000
TITLE_LIMIT = 1024
_DRAFT_LIMIT = 12_000_000
_SECRETS = (
    ("provider_key",re.compile(r"(?<!\w)(?:BSA(?=[a-z0-9_-]{20})|cf[ua]t_|sk_|tvly-|hf_|csk-|gsk_|nvapi-|sk-(?:or-|proj-)?|AIza|gh[pousr]_|github_pat_)[a-z0-9_-]{8,}",re.I)),
    ("private_key",re.compile(r"-----BEGIN [\w ]*PRIVATE KEY|\beyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+")),
    ("auth_url",re.compile(r"https?://[^/\s?#]*@|[?&](?:auth|authorization|token|key|pwd|pass|cookie|secret|signature|sig|sessionid|x-amz-signature)=[^\s&]+",re.I)),
    ("credential_assignment",re.compile(r"""(?ix)(?<!\w)(?:пароль|pass(?:word|phrase)|pwd|api[ _-]?(?:key|ключ)|ключ[ _-]?api|auth(?:orization)?|access[_ -]?token|токен|token|secret|cookie|sessionid|п[иі]н[ -]?код|pin|cvv|cvc|код (?:подтверждения|підтвердження|доступ[ау]))["']?\s*[:=]\s*["']?[^\s,;"']+""")),
    ("credential_value",re.compile(r"""(?ix)\bbearer\s+[a-z0-9._+/=-]{8,}|\b(?:мой|мій|my|вот)\s+(?:пароль|password|ключ|токен|token)\s+\S+|
        \b(?:пароль|password|api[ _-]?key|токен|token|п[иі]н[ -]?код|pin|cvv|cvc|код\s+(?:подтверждения|підтвердження|доступ[ау]))\s+(?:\d{3,}|(?=[^\s]{5,})(?=[^\s]*\d)[^\s]*[a-zа-яіїє]\S*|["'][^"']+["'])""")),
)

def secret_rule(text):
    """Return a stable diagnostic label, never the matching text."""
    for candidate in (text,unquote(text)) if "%" in text else (text,):
        for rule,pattern in _SECRETS:
            if pattern.search(candidate):return rule
    return ""
_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff\u202a-\u202e\u2066-\u2069]")
_TXT = {
    "en":("Sources","Chapter","Draft","Completed"),
    "ru": ("Источники","Глава","Черновик","Подготовлено глав"),
    "uk": ("Джерела","Розділ","Чернетка","Підготовлено розділів"),
}


def _require(ok, message="Проверь данные документа."):
    if not ok:
        raise ValueError(message)


def _text(value, limit=_LIMIT, line=False):
    _require(isinstance(value, str) and 0 < len(value) <= limit and value.strip(),
             "Проверь длину и содержимое текста.")
    _require(not secret_rule(value),
             "Убери пароли, ключи и данные для входа перед сохранением.")
    _require(not _INVALID.search(value), "Недопустимые символы в тексте.")
    return " ".join(value.split()) if line else value.strip().replace("\r\n","\n").replace("\r","\n")


def _format(fmt):
    _require(isinstance(fmt,str) and fmt.lower() in ("docx","txt","md"),"Доступны DOCX, Markdown и TXT.")
    return fmt.lower()


_DOC = (r"document|report|essay|article|file|документ\w*|файл\w*|реферат\w*|отч[её]т\w*|звіт\w*|доклад\w*|доповід\w*|"
        r"курсов\w*|дипломн\w*|диссертаци\w*|дисертаці\w*|исследовани\w*|дослідженн\w*|"
        r"книг[ауи]|рукопис\w*|эссе|есе|стать[юя]|статт[яю]|черновик\w*|чернетк\w*")
_PLAIN = r"txt|тхт|текстов(?:ый|ом|ий|ому)\s+(?:файл|документ)\w*"
_MARKDOWN = r"markdown|маркдаун|маркдовн|md"
_FORMAT = r"docx?|word|ворд[аеі]?|док[сх]|"+_MARKDOWN+"|"+_PLAIN
_CREATE = (r"write|create|prepare|compose|создай|создать|подготовь|подготовить|сделай|составь|собери|напиши|оформи|"
           r"сформируй|сгенерируй|створи|зроби|підготуй|склади|сформуй|хочу|нужен|нужна|треба|потріб\w+")
_EXPORT = r"сохрани|сохранить|экспортируй|выгрузи|скачай|перенеси|збережи|експортуй|завантаж|запиши"
_CHAPTER = r"глав\w*|раздел\w*|розділ\w*|част[ьиі]\w*|документ\w*|черновик\w*|чернет\w*|работ\w*|робот\w*|книг\w*"
_NUMBERS = {
    "один одна одну одній":1,"два две дві двух двох":2,"три трёх трех трьох":3,
    "четыре четырёх четырех чотири чотирьох":4,"пять п'ять пяти":5,"шесть шість":6,
    "семь сім":7,"восемь вісім":8,"девять дев'ять":9,"десять десяти":10,"одиннадцать одинадцять":11,
    "двенадцать дванадцять":12,"тринадцать тринадцять":13,"четырнадцать чотирнадцять":14,
    "пятнадцать п'ятнадцять":15,"двадцать двадцять":20,"тридцать тридцять":30,"пятьдесят п'ятдесят":50,
    "сорок":40,"шестьдесят шістдесят":60,"семьдесят сімдесят":70,"восемьдесят вісімдесят":80,"девяносто дев'яносто":90,
    "сто":100,"двести двісті":200,"пятьсот п'ятсот":500,"тысяча тысячу тисяча тисячу":1000,
}
_NUM = {name:number for words,number in _NUMBERS.items() for name in words.split()}
_TENS = "|".join(k for k,v in _NUM.items() if 20<=v<100)
_ONES = "|".join(k for k,v in _NUM.items() if v<10)
_LENGTH = re.compile(
    r"\b(?:(?:объ[её]м\w*|обсяг\w*|длиной|довжиною)\s*)?(?:(?:на|из|із|з|в|до|около|близько)\s+)?"
    r"(?P<count>\d{1,6}(?: \d{3})?|(?:"+_TENS+r") (?:"+_ONES+r")|"+'|'.join(_NUM)+r")\s*(?P<scale>тыс\.?|тысяч\w*|тис\.?|тисяч\w*)?\s*"
    r"(?P<unit>words?|sections?|chapters?|страниц\w*|сторін\w*|стр|стор|глав(?:а|ы|у|е|і)?|раздел(?:ы|а|ов)?|розділ(?:и|у|ів)?|слов\w*|слів|слівця)\b\.?",re.I)


def chat_only(text):
    # "Не добавляй В документ картинки" restricts the contents of the
    # requested file. "Не добавляй документ" and "не добавляй в чат файл"
    # still prohibit delivering it. Keep matching later independent refusals.
    # A UI element belongs in the chat even when the requested deliverable
    # is a separate file. Mask only that clause, never a later refusal.
    if re.search(r"(?i)\b(?:для скачивания|для завантаження|кнопка скачивания|кнопка завантаження)\b",text) or requested_name(text):
        text=re.sub(r"(?i)\b(?:покажи|выведи|виведи)\s+(?:мне |мені )?[ву] чат[еі]?\s+"
                    r"(?:карточку подключения|картку підключення|кнопку (?:скачивания|завантаження)|"
                    r"диагностику поиска|діагностику пошуку|статус (?:поиска|пошуку|экспорта|експорту))\b"," ",text)
    into_document=(r"(?:\s+(?!(?:файл|документ|вложени|отч[её]т|docx|txt|markdown))[\w-]+){0,3}"
                   r"\s+(?:в|во|у|до|внутрь)\s+(?:(?:этот|сам|самый|итоговый|готовый|новый|"
                   r"текстовый|выходной|основной|конечный|мой|наш|цей|підсумковий|готовий|"
                   r"текстовий|markdown|md|docx|txt)\s+){0,2}(?:документ\w*|файл\w*|отч[её]т\w*|markdown|docx|txt)\b")
    return bool(re.search(
        r"(?i)\b(?:без (?:создания |створення |отдельного )?(?:файл\w*|документ\w*|вложени\w*|вкладен\w*|сохранени\w*|збереженн\w*)|"
        r"(?:файл\w*|документ\w*) (?:мне |мені )?не (?:нуж\w*|потріб\w*|надо|треба|созда\w*|створ\w*|дела\w*|сохраня\w*)|"
        r"не (?:надо |нужно |треба |нужно мне |стоит )?(?:созда\w*|створ\w*|дела\w*|роби\w*|готов\w*|формир\w*|сохра\w*|збер\w*|делай|"
        r"(?:пиши|добавляй|додавай)(?!"+into_document+r")|прилож\w*|прикреп\w*|експортуй|экспортируй)"
        r"(?:\s+[\w-]+){0,4}\s+(?:файл\w*|документ\w*|вложени\w*|docx|txt|markdown|отч[её]т\w*)|"
        r"(?:ответь|отвечай|напиши|пришли|пиши|відповідай|відповідь|выведи|покажи|виведи|лише|только|просто)\s+(?:(?:прямо|сразу|здесь|тут|только|лише|сам текст|текст|мне|мені)\s+){0,3}(?:[ву] чат[еі]?|здесь|тут)|"
        r"(?:только|лише) (?:связный |звичайний )?текст|do not create (?:a )?file|no file)\b",text))

def single_request(text):
    """Collapse an exact duplicate long paste, retaining paragraph boundaries."""
    text=text.strip()
    if len(text)>=300:
        middle=len(text)//2
        if text[:middle].rstrip()==text[middle:].lstrip():
            return text[:middle].rstrip()
    return text


_QUOTED_CONTROL=re.compile(
    r'(?i)[«“"\x60]\s*(?:наступний розділ|следующая глава|next chapter|повторить экспорт|повторити експорт|retry export)\s*[»”"\x60]')


def implementation_brief(text):
    """Software changes can mention document prompts and example deliverables."""
    header=" ".join(text[:512].casefold().split())
    header=re.sub(r"^(?:(?:астра|astra|ну|пожалуйста|будь ласка|please)[,!: ]+)+","",header)
    return bool(re.match(
        r"(?:(?:доработай|доработать|исправь|поправь|измени|обнови|улучши|настрой|перепиши|реализуй|оптимизируй|"
        r"доопрацюй|виправ|налаштуй|зміни|онови|реалізуй|покращ|fix|implement|update|improve|refactor)\s+"
        r"|(?:сделай|зроби)\s+так[, ]+\s*(?:чтобы|щоб)\s+)"
        r"(?:(?:в|у|the|our|наш\w*|эт\w*|цей|эту|нов\w*|весь|текущ\w*|поисков\w*|пошуков\w*|голосов\w*|"
        r"программн\w*|програмн\w*|документн\w*|search)\s+){0,5}"
        r"(?:пайплайн\w*|pipeline|контур\w*|модул\w*|механизм\w*|интерфейс\w*|інтерфейс\w*|парсер\w*|"
        r"обработчик\w*|обробник\w*|маршрутизатор\w*|роутер\w*|клиент\w*|клієнт\w*|приложени\w*|застосун\w*|"
        r"astra\s+os|астра\s+ос|код|логику|логіку|router|parser|module)\b",header))


def language(text):
    text=_QUOTED_CONTROL.sub("",text)
    # Explicit output language overrides the language of the instructions.
    for pattern,code in [(r"англійською|английском|по-английски|in English|language\s*[:=]\s*English","en"),
                         (r"українською|украинском|по-украински|in Ukrainian|language\s*[:=]\s*Ukrainian","uk"),
                         (r"російською|русском|по-русски|in Russian|language\s*[:=]\s*Russian","ru")]:
        if re.search(r"\b(?:"+pattern+r")\b",text,re.I):return code
    if re.search(r"(?i)\b(?:створи|підготуй|зроби|збережи|джерел\w*|звіт\w*|слів|розділ\w*|надішли|знайди)\b|[іїґє]",text):return "uk"
    if re.search(r"(?i)\b(?:write|create|prepare|compose|yes, draft)\b",text):return "en"
    return "ru"


def requested_name(text):
    # Only a plain basename can be suggested. Reject paths, device names,
    # compound extensions, leading dots and embedded NTFS stream names.
    for m in re.finditer(r"(?i)(?:^|[\s«\x60\"“'(])([\w][\w-]{0,54})\.(docx|txt|md)(?=$|[\s,;!?»\x60\"”')]|[.](?:\s|$))",text):
        if not re.fullmatch(r"(?i)(?:con|nul|prn|aux|com[0-9¹²³]|lpt[0-9¹²³])",m[1]):
            return m[1]+"."+m[2].lower()
    return ""


def _document_control(phrase):
    """Only a standalone instruction can address a previous turn.

    A chapter heading, a requested progress column or a delivery instruction
    in a new brief must never select an old document.
    """
    command=re.sub(r"(?i)^(?:(?:астра|astra|пожалуйста|будь ласка|please)[,!: ]+){1,2}","",phrase)
    command=re.sub(r"(?i)(?:,?\s+(?:пожалуйста|будь ласка|please))?[.!? ]*$","",command)
    if not command or len(command)>200:return ""
    def matches(pattern):
        return bool(re.fullmatch(pattern,command,re.I))
    draft=(r"(?:(?:этот|эту|текущую|текущий|предыдущий|последний|весь|всю|мой|цей|цю|поточну|всю|"
           r"поточний|останній|увесь|the|this|my)\s+)?(?:черновик|чернетку|документ|работу|роботу|книгу|"
           r"главу|раздел|розділ|draft|document|chapter)(?:\s+(?:целиком|повністю))?")
    next_part=r"(?:(?:следующ(?:ую|ая)|новую) глав[уа]|следующий раздел|наступний розділ|(?:the )?next chapter)"
    if matches(r"(?:(?:покажи|узнай|проверь|какой|який|перевір|show)\s+)?(?:статус|прогресс|прогрес|status|progress)"
               r"\s+(?:(?:моего|этого|текущего|цього|мого|поточного|of the) )?"
               r"(?:документа|черновика|чернетки|работы|роботи|книги|главы|раздела|розділу|написания документа|draft|document)"
               r"|(?:какие|сколько|які|скільки) (?:глав[ыа]?|раздел(?:ы|ов)|розділ(?:и|ів))(?: уже| вже)?"
               r" (?:готов[оыі]|написано|написаны|написані|осталось|залишилось|залишилося|є)"
               r"|(?:сколько|скільки) (?:готово|написано|осталось|залишилося) (?:глав|разделов|розділів)"):
        return "status"
    if matches(r"(?:(?:напиши|продолжи|продолжай|добавь|додай|продовжити|продовжуй|продовж|write|add) )?"+next_part+
               r"|(?:продолжи|продолжай|продовжуй|продовж|допиши|continue|resume) "+draft+
               r"|(?:добавь|додай) (?:главу|раздел|розділ)"):
        return "append"
    previous=(r"(?:(?:последний|предыдущий|этот|твой|попередню|останню|цю|твою|the previous|the last|this) )?"
              r"(?:ответ|відповідь|результат|answer|response)|это|це|"+draft)
    destination=(r"(?:(?:в|у|как|як|as|to|into) )?(?:(?:один |отдельный |окремий |a )?(?:файл|документ|file)"
                 r"(?: (?:в |у )?(?:формате |форматі )?(?:"+_FORMAT+r"))?|(?:формате |форматі )?(?:"+_FORMAT+r"))")
    if matches(r"(?:"+_EXPORT+r"|save|export|оформи)(?: мне| мені)? (?:(?:"+previous+r")(?: "+destination+r")?|"+destination+r")"
               r"|(?:"+_CREATE+r") (?:из (?:этого|предыдущего|последнего) ответа|(?:з|із) (?:цієї|попередньої) відповіді) "+destination+
               r"|(?:"+_CREATE+r") "+destination+r" (?:из (?:этого|предыдущего|последнего) ответа|(?:з|із) (?:цієї|попередньої) відповіді)"):
        return "export"
    return ""


_TOPIC_FIELD=r"(?:тема|topic|subject)"
_TITLE_FIELD=r"(?:(?:заголовок|название|назва|title)(?:[ \t]+(?:документа|документу|статьи|статті|отч[её]та|звіту|работы|роботи))?)"
_FIELD_BREAK=re.compile(
    r"(?i)^(?:[-*•#>|]\s|\d{1,3}[.)]\s|(?:раздел|глава|розділ|chapter|section)\s+\d|"
    r"(?:\*\*)?(?:заголовок|название|назва|тема|формат|файл|об[ъь]?[её]м|обсяг|структура|план|язык|мова|"
    r"требования|вимоги|задача|задание|завдання|условия|стиль|источники|джерела|содержание|title|topic|"
    r"format|filename|structure|requirements|language|sources|length|output)\b[^:\n]{0,20}:|"
    r"(?:сохрани|сделай|подготовь|создай|добавь|укажи|напиши|включи|выдай|используй|не|"
    r"збережи|підготуй|вкажи|створи|використай|додай|save|write|include|use|до\s+\d+)\b)")


def _named_heading(text,*,title=False):
    """Read the fields from the original brief, before stripping lengths and format names."""
    field=_TITLE_FIELD if title else _TOPIC_FIELD
    label=re.search(r"(?im)(?:^|[ \t])(?:\*\*)?"+field+r"(?:\*\*)?[ \t]*:[ \t]*(?:\*\*)?[ \t]*",text)
    if not label:
        lead=r"(?:с заголовком|под названием|під назвою|із заголовком|titled)" if title else r"(?:на тему|по теме|за темою|про|о|об|about|on)"
        label=re.search(r'(?i)\b'+lead+r'\s*:?\s*(?=[«“"\x60])',text)
    if not label:return ""
    tail=text[label.end():].lstrip()
    if not tail:return ""
    if tail[0] in '«“"\x60':
        close={"«":"»","“":"”"}.get(tail[0],tail[0])
        depth=1
        for end,ch in enumerate(tail[1:],1):
            if ch==close:depth-=1
            elif ch==tail[0]:depth+=1
            if not depth:return " ".join(tail[1:end].split())
    lines=[]
    for raw in tail.splitlines():
        s=raw.strip()
        if not s or lines and (_FIELD_BREAK.match(s) or lines[-1].endswith((".","?","!"))):break
        lines.append(s)
    value=" ".join(lines).strip()
    # Keep punctuation in names such as "v2.1", "API/квот: ...", "X — Y".
    value=re.split(r"(?i)(?<=[.;!?])\s+(?=(?:сохрани|добавь|включи|напиши|выдай|збережи|додай|"
                   r"include|save|до \d+)\b|\d+[.)]\s|формат:|объём:|структура:)",value,maxsplit=1)[0]
    return re.sub(r"^#\s+","",value.strip(" *"))


def document_heading(text,topic):
    """A search subject and a heading may differ. Never apply query limits to the H1."""
    brief=single_request(text)
    explicit=_named_heading(brief,title=True) or _named_heading(brief)
    if explicit:return explicit
    # Do not let formatting instructions form part of an inferred title.
    extras=r"(?:выводами|таблиц[ео]й|примерами|источниками|висновками|джерелами|таблицею)"
    topic=re.sub(r"(?i)\s+(?:с|со|з|із)\s+"+extras+r"(?:(?:,\s*|\s+(?:и|та|і)\s+)"+extras+r")*[,. ]*$","",topic)
    topic=re.split(r"(?i)[.!?;]\s+(?=(?:проверь|используй|сопоставь|сравни|укажи|опиши|составь|"
                   r"укажіть|порівняй|вкажи|використай|check|compare|describe)\b)",topic,maxsplit=1)[0]
    return " ".join(topic.split())


def parse_request(text):
    """Return a structured intent or None. A missing size is 0, not an estimate."""
    if not isinstance(text,str) or not text.strip() or len(text)>32000:
        return None
    if implementation_brief(text) or re.search(r"(?i)\b(?:do not|don.t|never)\s+(?:write|create|prepare|export)\b",text):return None
    phrase=" ".join(_QUOTED_CONTROL.sub("",single_request(text)).replace("’","'").split())
    def has(pattern):
        return re.search(r"\b(?:"+pattern+r")\b",phrase,re.I)
    control=_document_control(phrase)
    if chat_only(phrase) or has(r"не\s+(?:"+_CREATE+"|"+_EXPORT+r"|продолжай|продовжуй|добавляй (?:главу|раздел))") or (not control and re.match(
            r"(?i)^(?:астра[,! ]+)?(?:как|як|почему|чому|что такое|що таке|где|де)\s+",phrase)):
        return None
    fmt=has(_FORMAT)
    doc=has(_DOC) or (has(r"работу|роботу") and (has(r"тем[уе]|темою|по главам|за розділами") or _LENGTH.search(phrase)))
    exp=has(_EXPORT)
    if control:
        action=control
    elif (doc or fmt) and has(_CREATE) and exp and not has(r"(?:предыдущ\w*|последн\w*|этот|попередн\w*|цю) (?:ответ\w*|відповід\w*)|сохрани это|оформи это") and (
            re.search(r"(?i)(?:^|\s)1[.)]\s+.+?\s2[.)]\s",phrase)
            or has(r"напиши|придумай|объясни|сгенерируй|склади|підготуй|зроби|придумай")
            and has(r"на тему|по теме|про|о|об|о том|написать|задани\w*")):
        action="create"
    elif (doc or fmt) and exp and has(r"на тему|по теме|за темою|тема|про|о|об|about|topic"):
        action="create"
    elif (fmt or doc) and (has(_CREATE) or re.match(r"(?i)^(?:реферат|отчёт|звіт|документ) (?:о |про |на тему )",phrase)):
        # A document as the subject of a question is not an output request.
        subject=r"(?!про\b|о\b|об\b|почему\b|як\b|как\b|что\b|що\b|зачем\b|поясн\w*|пример\w*|функци\w*|код\b|структур\w*)[\w-]+"
        deliverable=(r"document|report|essay|article|file|документ|файл|реферат|отч[её]т|звіт|доклад|доповідь|курсовую|курсову|дипломную|дипломну|"
                     r"(?:мини-|міні-)?(?:диссертацию|дисертацію)|исследование|дослідження|книгу|рукопись|рукопис|эссе|есе|статью|статтю|черновик|чернетку|работу|роботу")
        headline=re.sub(r"(?i)\b(?:за один (?:проход|підхід|раз)|в один (?:проход|заход)|одним заходом|in one (?:pass|go))\s*(?:\([^()]{0,360}\))?"," ",phrase)
        if not re.search(r"(?i)\b(?:"+_CREATE+r")\b(?:[ \t,:-]+"+subject+r"){0,6}[ \t,:-]+(?:"+deliverable+r"|"+_FORMAT+r")\b|"
                         r"^(?:реферат|отчёт|звіт|документ) (?:о |про |на тему )|\b(?:в|у) (?:один |єдиний )?(?:файл|документ|(?:формате |форматі )?(?:"+_FORMAT+r"))\b",headline):
            return None
        action="create"
    else:
        return None
    uk=bool(has(r"українськ\w*|украинск\w*|створи|підготуй|зроби|збережи|проєкт\w*|джерел\w*|сторін\w*|розділ\w*|слів|зві\w*|чернет\w*|продовж\w*|додай|відповідь"))
    kind="md" if has(_MARKDOWN) else "txt" if has(_PLAIN) and not has(r"docx?|word|ворд[аеі]?") else "docx"
    counts=dict(words=0,pages=0,chapters=0)
    filename=requested_name(phrase)
    if filename:
        kind=filename.rsplit(".",1)[1]
        counts["filename"]=filename
        phrase=re.sub(re.escape(filename)," ",phrase,count=1,flags=re.I)
    bounds=re.search(r"(?i)\b(?:(?:от|від|from|between)\s+)?(\d{1,5}(?: \d{3})?)\s*(?:[-–—‑]|до|to|and)\s*(\d{1,5}(?: \d{3})?)\s+(?:слов\w*|слів|words?)\b",phrase)
    ceiling=None
    if bounds:
        counts.update(word_min=int(bounds[1].replace(" ","")),word_max=int(bounds[2].replace(" ","")))
    elif ceiling:=re.search(r"(?i)\b(up to|at most|до|максимум|не более|не більше|не длиннее|не більш ніж|ровно|рівно|exactly|строго|точно)\s+(\d{1,5}(?: \d{3})?)\s+(?:слов\w*|слів|words?)\b",phrase):
        size_limit=int(ceiling[2].replace(" ",""))
        counts.update(word_min=size_limit if ceiling[1].lower() in {"ровно","рівно","exactly","строго","точно"} else 0,word_max=size_limit)
    def size(match):
        raw=match["count"].lower()
        n=int(raw.replace(" ","")) if raw[0].isdecimal() else sum(_NUM[k] for k in raw.split())
        unit=match["unit"].lower()
        key="chapters" if unit.startswith(("section","chapter","глав","раздел","розділ")) else "words" if unit.startswith(("word","слов","слів")) else "pages"
        counts[key]=n*(1000 if match["scale"] else 1)
        return " "
    topic=_LENGTH.sub(size,phrase)
    span=bounds or ceiling
    if span:
        topic=_LENGTH.sub(" ",phrase[:span.start()]+" "+phrase[span.end():])
        counts["words"]=counts["word_max"]
    topic=re.sub(r"(?i)\s+(?:с|со|з|із)\s+(?:(?:проверенн|підтверджен|перевірен|официальн|офіційн|реальн)\w+\s+)?(?:источник(?:ом|ами)|джерелами|выводом|висновком)\b(?:\s+(?:и|та|і)\s+(?:вывод\w*|виснов\w*|заключением))?"," ",topic)
    topic=re.sub(r"(?i)\s+(?:на|объ[её]мом|обсягом)\s*[.?!]?\s*$","",topic)
    quote=next((m for m in re.finditer(r'[«“"]([^»”"]+)[»”"]',topic)
                if not re.fullmatch(r"(?i)(?:источники|джерела|ссылки|sources|источники и проверка|резюме|введение|выводы?|безопасность|что нужно проверить вручную|нет данных|требует проверки)",m[1].strip())),None)
    declared=_named_heading(single_request(text)) if action=="create" else ""
    from document_spec127 import sections
    instructions=sections(text)
    if len(instructions)>=2:
        counts.update(chapters=len(instructions),chapter_inputs=instructions)
    if declared:
        topic=declared
    elif quote:
        topic=quote[1].strip(" «»“”.")
    else:
        topic=re.sub(r"\b(?:(?:в|у|как|як|у вигляді|в формате|у форматі|формат)\s+)?(?:"+_FORMAT+r")\b"," ",topic,flags=re.I)
        topic=re.sub(r"\b(?:со? (?:ссылками на )?(?:перво)?источник(?:ами|и)|на основе источников|"
                     r"і?з посиланнями(?: на джерела)?|і?з джерелами|по главам|за розділами|"
                     r"пожалуйста|будь ласка|на русском(?: языке)?|українською(?: мовою)?|на украинском(?: языке)?)\b"," ",topic,flags=re.I)
        marker=re.search(r"(?i)\b(?:on|about|на тему|по теме|за темою|тема(?=\s*:)|про|о|об)\s*[:—-]?\s+",topic)
        if marker:
            topic=topic[marker.end():]
        else:
            topic=re.sub(r"(?i)^(?:привет[,! ]+)?(?:астра|astra)[,!: ]+","",topic)
            topic=re.sub(r"(?i)\b(?:"+_CREATE+"|"+_EXPORT+r"|мне|мені|для меня|для мене|в формате|у форматі)\b"," ",topic)
            topic=re.sub(r"(?i)\b(?:(?:курсов\w*|дипломн\w*) (?:работу|роботу)|"+_DOC+r"|работ[ау]|робот[ау])\b"," ",topic,count=1)
            topic=re.sub(r"(?i)^\W*(?:по|за|на|для|в|у)\s+","",topic)
        topic=re.sub(r"(?i)\b(?:без (?:интернета|ссылок|пошуку|пошука|поиска|источников|джерел)|по (?:главам|источникам)|"
                     r"(?:не ищи|не добавляй|не шукай|не додавай) (?:ссылки|источники|джерела|посилання))\b"," ",topic)
        topic=" ".join(topic.split()).strip(" .,:;!?–—-")
    if not quote and not declared:
        topic=re.split(r"(?i)[.;]\s+(?:[1-9][.)]|таблиц|включ|порівн|потріб|додай|добавь|збережи|сохрани|раздел|розділ|structure|include|save\b)|\s+(?:на английском|англійською|in English|with sources)\b",topic)[0].strip(" .")
    if control:topic=""
    if action=="create" and not quote and not declared:
        focus=re.search(r'(?i)\b(?:что такое|що таке|как работает|тема\s*:)\s*([^?!;:\n]{2,130}?)(?=\s+(?:и чем|та чим|[2-9][.)])|[.?!;:]|$)',phrase)
        if focus:topic=focus[1].strip(" «»")
    if action=="create" and instructions and not declared:
        from document_spec127 import extract_document_spec
        topic=extract_document_spec(text,{"topic":topic}).clean_topic
    return dict(action=action,topic=topic,format=kind,language=language(text),**counts)


def _citations(sources):
    refs={}
    for row in sources or ():
        if not isinstance(row,dict):
            continue
        url=row.get("url")
        if not isinstance(url,str) or not 1<=len(url)<=2048 or re.search(r'[\s\\<>"\x00-\x1f]',url):
            continue
        try:
            split=urlsplit(url)
            domain=(split.hostname or "").encode("idna").decode("ascii")
            if split.scheme!="https" or split.username is not None or split.port not in (None,443):
                continue
            if not re.fullmatch(r"(?:[a-z0-9-]+\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]+)",domain) or domain.endswith((".local",".internal",".localhost",".lan",".home",".invalid")):
                continue
            ref={"title":_text(row.get("title") or domain,400,True),"url":_text(url,2048)}
            if "verified" in row or "status" in row:
                ref["verified"]=row.get("verified") is True and row.get("status","verified") in {"verified","fetched"} and row.get("source_kind")!="snippet"
                ref["status"]="verified" if ref["verified"] else "unverified"
            if row.get("note"):
                ref["note"]=_text(row["note"],200,True)
        except (ValueError,UnicodeError):
            continue
        refs.setdefault(url,ref)
        _require(len(refs)<=100,"Слишком много источников в одном разделе.")
    return list(refs.values())


def annotate_sources(sources,language="ru",chapter=0):
    """Keep provenance tied to the actual section, including legacy drafts."""
    _require(language in _TXT and type(chapter) is int and 0<=chapter<=200)
    refs=_citations(sources)
    for ref in refs:
        note=ref.get("note") or {"ru":"Подготовка текста","uk":"Підготовка тексту","en":"Text preparation"}[language]
        # A source used in more than one chapter has a separate use in each.
        if chapter:
            note=re.sub(r"(?i)^(?:глава|розділ|chapter) \d+ · ","",note)
            note=f"{_TXT[language][1]} {chapter} · {note}"
        ref["note"]=note[:200].rstrip()
    return refs


def _dir(home):
    home=Path(home).absolute()
    dest=home/"Documents117"
    _require(home.resolve()==home and dest.resolve()==dest,"Папка документов недоступна.")
    dest.mkdir(parents=True,exist_ok=True)
    _require(dest.resolve(strict=True)==dest and dest.is_dir())
    return dest


def _regular(path,maximum):
    try:
        st=path.lstat()
        _require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and path.resolve(strict=True)==path
                 and not getattr(st,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT
                 and 0<st.st_size<=maximum)
    except OSError as exc:
        raise ValueError("Файл недоступен.") from exc


def resolve_file(home,name,sha256):
    _require(isinstance(name,str) and re.fullmatch(r"[\w -]{1,60}-[0-9a-f]{16}\.(?:docx|txt|md)",name))
    _require(isinstance(sha256,str) and re.fullmatch("[0-9A-Fa-f]{64}",sha256))
    path=_dir(home)/name
    _regular(path,32_000_000)
    with path.open("rb") as f:
        actual=hashlib.file_digest(f,"sha256").hexdigest()
    _require(hmac.compare_digest(actual,sha256.lower()),"Документ изменился. Подготовь его ещё раз.")
    return path


_W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_REL="http://schemas.openxmlformats.org/package/2006/relationships"
_CONTENT="http://schemas.openxmlformats.org/package/2006/content-types"
ET.register_namespace("w",_W)
ET.register_namespace("r",_R)


def _w(parent,tag,**attrs):
    return ET.SubElement(parent,"{"+_W+"}"+tag,{"{"+_W+"}"+k:str(v) for k,v in attrs.items()})


def _styles(language):
    root=ET.Element("{"+_W+"}styles")
    for key,face,size,color,space,outline in [
            ("Normal","Calibri",23,"24354A",0,None),
            ("Title","Cambria",52,"142E4A",0,None),
            ("Heading1","Cambria",36,"115365",360,0),
            ("Heading2","Calibri",28,"12636A",240,1),
            ("Note","Calibri",20,"4D647A",0,None),
            ("Link","Calibri",20,"006974",0,None)]:
        style=_w(root,"style",type="paragraph",styleId=key)
        _w(style,"name",val=key)
        if key=="Normal":
            style.set("{"+_W+"}default","1")
        else:
            _w(style,"basedOn",val="Normal")
        _w(style,"next",val="Normal")
        pp=_w(style,"pPr")
        if outline is not None or key=="Title":
            _w(pp,"keepNext")
            _w(pp,"keepLines")
        _w(pp,"widowControl")
        _w(pp,"spacing",before=space,after=150 if key!="Title" else 320,line=290,lineRule="auto")
        if outline is not None:
            _w(pp,"outlineLvl",val=outline)
        rp=_w(style,"rPr")
        _w(rp,"rFonts",ascii=face,hAnsi=face,cs=face)
        if size>24:
            _w(rp,"b")
        _w(rp,"color",val=color)
        _w(rp,"sz",val=size)
        if key=="Link":
            _w(rp,"u",val="single")
        _w(rp,"lang",val={"uk":"uk-UA","ru":"ru-RU","en":"en-US"}[language])
    return root


def _docx(lines,language):
    package=ET.Element("Relationships",xmlns=_REL)
    ET.SubElement(package,"Relationship",Id="rId1",Type=_R+"/officeDocument",Target="word/document.xml")
    rels=ET.Element("Relationships",xmlns=_REL)
    ET.SubElement(rels,"Relationship",Id="rId1",Type=_R+"/styles",Target="styles.xml")
    ET.SubElement(rels,"Relationship",Id="rId2",Type=_R+"/footer",Target="footer1.xml")
    types=ET.Element("Types",xmlns=_CONTENT)
    ET.SubElement(types,"Default",Extension="rels",ContentType="application/vnd.openxmlformats-package.relationships+xml")
    ET.SubElement(types,"Default",Extension="xml",ContentType="application/xml")
    for name,key in [("document","document.main"),("styles","styles"),("footer1","footer")]:
        ET.SubElement(types,"Override",PartName="/word/"+name+".xml",
                      ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml."+key+"+xml")
    footer=ET.Element("{"+_W+"}ftr")
    para=_w(footer,"p")
    meta=_w(para,"pPr")
    _w(meta,"pStyle",val="Note")
    _w(meta,"jc",val="right")
    _w(para,"fldSimple",instr=" PAGE ")
    doc=ET.Element("{"+_W+"}document")
    body=_w(doc,"body")
    links={}
    for style,text,url,page in lines:
        para=_w(body,"p")
        meta=_w(para,"pPr")
        _w(meta,"pStyle",val=style)
        if page:
            _w(meta,"pageBreakBefore")
        if url:
            if url not in links:
                rid="rId"+str(len(links)+3)
                links[url]=rid
                ET.SubElement(rels,"Relationship",Id=rid,Type=_R+"/hyperlink",Target=url,TargetMode="External")
            para=_w(para,"hyperlink")
            para.set("{"+_R+"}id",links[url])
        for i in range(0,len(text),4000):
            span=_w(_w(para,"r"),"t")
            span.set("{http://www.w3.org/XML/1998/namespace}space","preserve")
            span.text=text[i:i+4000]
    section=_w(body,"sectPr")
    ref=_w(section,"footerReference",type="default")
    ref.set("{"+_R+"}id","rId2")
    _w(section,"pgSz",w=11906,h=16838)
    _w(section,"pgMar",top=1247,bottom=1247,left=1474,right=1247,header=630,footer=630,gutter=0)
    parts={"[Content_Types].xml":types,"_rels/.rels":package,"word/document.xml":doc,
           "word/styles.xml":_styles(language),"word/footer1.xml":footer,"word/_rels/document.xml.rels":rels}
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,element in parts.items():
            z.writestr(name,ET.tostring(element,encoding="utf-8",xml_declaration=True))
    with zipfile.ZipFile(out) as z:
        _require(set(z.namelist())==set(parts))
        for name in parts:
            ET.fromstring(z.read(name))
    return out.getvalue()


def _without_duplicate_h1(text,title):
    from editorial120 import strip_title
    return strip_title(text,title)


def _lines(title,parts,language,planned):
    from editorial120 import same_heading
    from export_gate127 import similar
    sources,chapter,draft,done=_TXT[language]
    yield "Title",title,None,False
    if planned>len(parts):
        yield "Note",f"{draft}  ·  {done} {len(parts)}/{planned}",None,False
    for i,part in enumerate(parts,1):
        chapter_heading=part["title"] and not same_heading(part["title"],title) and not (i==1 and similar(part["title"],title))
        if i==1 and not chapter_heading and planned>1:
            heading={"ru":"Введение","uk":"Вступ","en":"Introduction"}[language]
            if similar(heading,title):heading={"ru":"Обзор","uk":"Огляд","en":"Overview"}[language]
            label="Раздел" if language=="ru" and part["title"].lower().startswith("раздел ") else chapter
            yield "Heading1",f"{label} 1. {heading}",None,False
            chapter_heading=True
        elif chapter_heading:
            name=part["title"]
            if not re.match(r"(?i)^(?:глава|розділ|раздел|chapter)\s+\d+",name):
                name=f"{chapter} {i}. {name}"
            yield "Heading1",name,None,i>1
        code=False
        content=_without_duplicate_h1(part["text"],title)
        for line in _without_duplicate_h1(content,part["title"]).splitlines():
            if line.lstrip().startswith(chr(96)*3):
                code=not code
                continue
            if not line.strip():
                continue
            kind="Normal"
            if not code:
                line=line.strip()
                m=re.fullmatch(r"(#{1,6})\s+(.+)|\*\*(.{1,180})\*\*",line)
                if m:
                    kind="Heading2" if chapter_heading or (m[1] and len(m[1])>2) else "Heading1"
                    line=m[2] or m[3]
                    if line in (title,part["title"]) or (kind=="Heading1" and similar(line,title)):
                        continue
                elif re.match(r"[-*]\s+",line):
                    line="• "+line[2:].strip()
            yield kind,line,None,False
    bibliography={}
    for i,part in enumerate(parts,1):
        for ref in annotate_sources(part["sources"],language,i if planned else 0):
            entry=bibliography.setdefault(ref["url"],[ref["title"],[],ref.get("verified") is True])
            if ref["note"] not in entry[1]:entry[1].append(ref["note"])
            entry[2]=entry[2] and ref.get("verified") is True
    if bibliography:
        yield "Heading2",sources,None,False
        for url,(label,notes,checked) in bibliography.items():
            yield "Link",label+"  ·  "+url,url,False
            status={"ru":("Проверено","Не проверено"),"uk":("Перевірено","Не перевірено"),"en":("Verified","Unverified")}[language][not checked]
            yield "Note",status+" · "+" / ".join(notes),None,False


def _words(text):
    return sum(1 for _ in re.finditer(r"\w+(?:[-'’]\w+)*",text))

def _markdown(lines):
    # A model cannot supply raw tags, inline images or file/action links. Only
    # the separately validated URL field may generate Markdown link syntax.
    table=[]
    for kind,line,url,_ in lines:
        if url:line=line.removesuffix(url).rstrip().removesuffix("·").rstrip()
        line=re.sub(r"([\\\[\]<>])",r"\\\1",line)
        if kind=="Normal" and line.count("|")>=2:
            table.append(line)
            continue
        if table:
            yield "\n".join(table)
            table.clear()
        if url:
            yield "["+line+"](<"+url+">)"
        elif kind=="Title":yield "# "+line
        elif kind=="Heading1":yield "## "+line
        elif kind=="Heading2":yield "### "+line
        elif line.startswith("• "):yield "- "+line[2:]
        else:yield line
    if table:yield "\n".join(table)


def _export(home,title,parts,fmt,language,planned=0,filename="",*,clean=False):
    _require(language in _TXT and parts,"Добавь текст документа.")
    fmt=_format(fmt)
    title=_text(title,TITLE_LIMIT,True)
    _require(sum(len(p["text"]) for p in parts)<=_LIMIT,"Раздели работу на несколько документов.")
    # Keep evidence in the protected chat and draft. A separate export view
    # prevents technical verification labels leaking into a reader's copy.
    printed=parts
    if clean:
        from editorial120 import clean_body,reader_body,strip_title
        printed=[]
        for part in parts:
            text=strip_title(clean_body(part["text"],title),part["title"])
            if part["sources"]:text=reader_body(text)
            _require(text.strip(),"После вычитки раздел остался пустым.")
            printed.append(dict(part,sources=[],text=text))
    lines=list(_lines(title,printed,language,planned))
    _require(len(lines)<=30000 and sum(len(row[1]) for row in lines)<=4_000_000,"Слишком много разделов.")
    if fmt=="docx":
        data=_docx(lines,language)
    elif fmt=="md":
        rendered="\n\n".join(_markdown(lines))+"\n"
        if clean:
            from export_gate127 import ExportGate
            ExportGate.markdown(rendered,title)
        data=rendered.encode("utf-8")
    else:
        # Preserve table rows as consecutive lines even in the plain text format.
        plain=[]
        previous_table=False
        for kind,line,_,_ in lines:
            table=kind=="Normal" and line.count("|")>=2
            if plain and not (table and previous_table):plain.append("")
            plain.append(line)
            previous_table=table
        data=("\r\n".join(plain)+"\r\n").encode("utf-8-sig")
    expected=hashlib.sha256(data).hexdigest()
    part=re.sub(r"[^\w -]"," ",title)
    part=" ".join(part.split())[:55].strip(" -") or "Astra"
    if filename:
        _require(filename==requested_name(filename) and filename.endswith("."+fmt),"Проверь имя и формат файла.")
        part=filename.rsplit(".",1)[0]
    folder=_dir(home)
    path=folder/(part+"-"+secrets.token_hex(8)+"."+fmt)
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    resolve_file(home,path.name,expected)
    return dict(name=path.name,suggested=part+"."+fmt,path=str(path),format=fmt,size=len(data),sha256=expected,
                words=sum(_words(p["text"]) for p in printed),
                sources=len({s["url"] for p in parts for s in p["sources"]}))


def save_document(home,title,text,sources=(),fmt="docx",language="ru",*,filename="",clean=False):
    part=dict(title="",text=_text(text),sources=_citations(sources))
    return _export(home,title,[part],fmt,language,filename=filename,clean=clean)


def _draft_path(home,identifier):
    _require(isinstance(identifier,str) and re.fullmatch("[0-9a-f]{32}",identifier),"Черновик не найден.")
    return _dir(home)/(identifier+".dpapi")


def _persist(home,state,create=False):
    from expert_api import protect
    path=_draft_path(home,state["id"])
    raw=json.dumps(state,ensure_ascii=False,separators=(",",":")).encode()
    _require(len(raw)<=_DRAFT_LIMIT-8192,"Слишком большой черновик.")
    protected=protect(raw)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        f.write(protected)
        f.flush()
        os.fsync(f.fileno())
    try:
        if create:
            _require(not os.path.lexists(path))
        else:
            _regular(path,_DRAFT_LIMIT)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def _load(home,identifier):
    from expert_api import protect
    path=_draft_path(home,identifier)
    _regular(path,_DRAFT_LIMIT)
    try:
        state=json.loads(protect(path.read_bytes(),True))
        _require(state["id"]==identifier and state["schema"]==1)
        return state
    except (OSError,ValueError,TypeError,KeyError) as exc:
        raise ValueError("Не удалось открыть защищённый черновик.") from exc


def _status(state):
    completed=len(state["parts"])
    plan=state["chapters"]
    return dict(id=state["id"],title=state["title"],language=state["language"],format=state["format"],
                chapters=plan.copy(),completed=completed,remaining=len(plan)-completed,
                next=plan[completed] if completed<len(plan) else "",words=state["words"])


def start_draft(home,title,chapters,fmt="docx",language="ru",*,research=False,offline=False):
    _require(language in _TXT)
    if type(chapters) is int and 1<=chapters<=200:
        chapters=[f"{_TXT[language][1]} {i+1}" for i in range(chapters)]
    _require(isinstance(chapters,(list,tuple)) and 1<=len(chapters)<=200,"Нужен план от 1 до 200 глав.")
    state=dict(schema=1,id=secrets.token_hex(16),title=_text(title,TITLE_LIMIT,True),language=language,
               chapters=[_text(ch,240,True) for ch in chapters],format=_format(fmt),parts=[],words=0,
               research=bool(research),offline=bool(offline))
    with _LOCK:
        _persist(home,state,True)
        return _status(state)


def draft_status(home,draft_id):
    with _LOCK:
        return _status(_load(home,draft_id))

def draft_options(home,draft_id):
    """Only explicit public research intent persists. Never return prior chapter contents."""
    with _LOCK:
        state=_load(home,draft_id)
        return bool(state.get("research",True)),bool(state.get("offline",False))


def draft_context(home,draft_id):
    """Local only. Caller must still enforce mode, network consent and draft_options."""
    from research113 import privacy_rule
    with _LOCK:
        state=_load(home,draft_id)
    parts=state["parts"]
    lang=state["language"]
    recent=parts[-2:]
    snippets=[]
    sources=[]
    for i,part in enumerate(recent,len(parts)-len(recent)+1):
        refs=annotate_sources(part["sources"],lang,i)
        # Fail closed on the complete section, even if the private data falls
        # outside the excerpt. Never include a filename or the draft ID.
        if any(privacy_rule(s) for s in (part["title"],part["text"])) or any(
                privacy_rule(s) or privacy_rule(unquote(s)) for ref in refs for s in ref.values() if isinstance(s,str)):
            raise ValueError("Убери конфиденциальные данные из предыдущих глав.")
        name=part["title"]
        if not re.match(r"(?i)^(?:глава|розділ|раздел)\s+\d+",name):
            name=f"{_TXT[lang][1]} {i}. {name}"
        body=" ".join(part["text"].split())
        budget=1198//len(recent)-len(name)-1
        if len(body)>budget:
            head=(budget-3)//2
            body=body[:head]+" … "+body[-(budget-head-3):]
        snippets.append(name+"\n"+body)
        sources.extend(refs)
    prior="\n\n".join(snippets)
    _require(not privacy_rule(prior),"Убери конфиденциальные данные из предыдущих глав.")
    return {"prior":prior,"sources":sources}


def add_chapter(home,draft_id,title,text,sources=()):
    with _LOCK:
        state=_load(home,draft_id)
        pos=len(state["parts"])
        _require(pos<len(state["chapters"]),"Все главы уже сохранены.")
        name=_text(title or state["chapters"][pos],240,True)
        body=_text(text)
        _require(not any(p["title"]==name and p["text"]==body for p in state["parts"]),"Глава уже сохранена.")
        _require(sum(len(p["text"]) for p in state["parts"])+len(body)<=_LIMIT,"Черновик слишком большой.")
        state["chapters"][pos]=name
        state["parts"].append(dict(title=name,text=body,sources=_citations(sources)))
        state["words"]+=_words(body)
        _persist(home,state)
        return _status(state)


def export_draft(home,draft_id,fmt=None,*,clean=False,filename=""):
    with _LOCK:
        state=_load(home,draft_id)
    if "checks" in (state.get("run") or {}):
        from export_gate127 import recover
        _require(not recover(state),"Контрольная сумма раздела изменилась. Возобнови сборку документа.")
    title=state["title"]
    # Older builds shortened the H1 before writing the draft. Repair a re-export
    # only when the original explicit field reproduces that exact legacy prefix.
    # Do not mutate the encrypted draft or guess the title from generated prose.
    task=(state.get("run") or {}).get("task")
    if isinstance(task,str) and task:
        full=document_heading(task,"")
        former=re.split(r"[.;!?\n]|(?:\s+[-—]\s+)",full,maxsplit=1)[0].strip()[:150].strip()
        line_end=any(line.strip().rstrip('»”"').endswith(title) for line in task.splitlines()[:-1])
        if (len(title)<len(full)<=TITLE_LIMIT and full.startswith(title)
                and (len(full)>165 and title==former or len(title)>=16 and line_end)):
            from research113 import privacy_rule
            if not privacy_rule(full):title=full
    return _export(home,title,state["parts"],fmt or state["format"],state["language"],len(state["chapters"]),clean=clean,filename=filename)
