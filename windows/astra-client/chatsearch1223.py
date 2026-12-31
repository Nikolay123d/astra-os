"""Local policy for ordinary questions. Never hand a conversation to a search provider."""
import re
from typing import NamedTuple
import research113 as lookup


class Route(NamedTuple):
    kind:str
    query:str


_PRIVATE=re.compile(
    r"\b(?:мой|мо[её]м?|мои\w*|меня|мне|мной|наши?\w*|твой|тебе|тебя|тобой|ты|вы|я|"
    r"мо[їє]\w*|мені|мене|мій|ваш\w*|ти|тво[яїі]\w*|нас|нам|мной|себ[яе]|собой|собою|себе|сво[йюяі]\w*|"
    r"i|my|our|ours|you|your|mine|we|profile|password|confidential|"
    r"личн\w*|персональн\w*|сотрудник\w*|заказ\w*|пациент\w*|приватн\w*|профил\w*|профіл\w*|"
    r"компьютере|экране|екрані|вкладк\w*|вкладц\w*|буфер\w*|рабочем столе|"
    r"истори\w* (?:чат\w*|запрос\w*|браузер\w*)|переписк\w*|сообщени\w*|контекст беседы|"
    r"листуванн\w*|парол\w*|диалог\w*|сесси\w*|аккаунт\w*|обліков\w*|скриншот\w*|"
    r"запомни|помнишь|напомни|remember|conversation|messages?|files?|файл\w*|"
    r"моделью отвечаешь|чат[ауе]?|чаті|астра|astra|сколько (?:ему|ей|им) лет|сын\w*|дочер\w*|мужа|жены)\b|"
    r"[@\\#<>={}~|;]|\b[\w.-]+\.(?:com|org|io|net|ua|ru|dev|local|cz)\b|\d{6,}|\b[a-z]+\d{4,}\b",re.I)
_CODE_OR_CREATIVE=re.compile(
    r"[\x60\[\]]|(?:^|\s)(?:def |class |const |import |select .+ from |function )|"
    r"\b(?:код(?:а|ом|е|у|ы)?|скрипт\w*|программ[уы]|исправь|допиши|сгенерируй|напиши|стих\w*|шутк\w*|придумай|"
    r"отредактируй|переведи|сочини|обработай|функци[юя]|ошибк\w*|реши|посчитай|вычисли|"
    r"напиши|переклади|виправ|функці[юя]|помилк\w*|розв’яжи|вигад\w*|вірш\w*|"
    r"code|script|write|implement|debug|refactor|translate|compose|poem|joke|traceback|exception|"
    r"jsonl|powershell|curl|cmd|bash|js|npm|pip)\b|[\w.]+\s*\([^)]*\)",re.I)
_CHAT=re.compile(
    r"^(?:привет|привіт|благодарю|добрый день|спасибо|да|нет|дякую|hello|hi|thanks|yes|no|"
    r"как (?:дела|жизнь|самочувствие|настроение|поживаешь|прош[её]л день)|"
    r"как (?:быть|поступить|лучше|насч[её]т)|что (?:делаешь|думаешь|посоветуешь|скажешь|порекомендуешь|дальше|за бред)|"
    r"как (?:сделать|написать|создать|настроить|поставить|исправить|открыть|закрыть|включить|поменять)|"
    r"почему (?:так |это |она |он |они )|(?:кто|где) (?:он|она|они)|как это|что это|чем занимаешься|"
    r"что (?:умеешь|помнишь|можешь)|почему .*не (?:работает|запускается|отвечает)|"
    r"расскажи (?:историю|сказку|анекдот|что-нибудь)|(?:а |и )?(?:почему|зачем|когда|сколько|где|как|и что|откуда)(?: так)?$|"
    r"як (?:справи|настрій|це|зробити|налаштувати)|що (?:це|думаєш|робиш|далі)|"
    r"how (?:to|are|is it going)|what (?:about|next|is this|is that|are we)|tell me a story)\b",re.I)
_FACT=re.compile(
    r"^(?:(?:в|у|на|с|из|от|для|до|про|при|по|за|о|об|з|до|від|через) )?"
    r"(?:что|кто|когда|где|откуда|куда|отчего|почему|зачем|сколько|чего|чем|ч[её]м|како\w*|каки\w*|кака\w*|"
    r"кого|чья|чь[её]й?|чьи|как (?:работа\w*|действу\w*|образу\w*|происход\w*|устро\w*|появ\w*|возник\w*|"
    r"формиру\w*|называ\w*|выгляд\w*|был\w*|влия\w*|постро\w*|развива\w*)|"
    r"правда ли,?|высота|длина|площадь|население|столица|расстояние|масса|разниц\w*|"
    r"объясни|сравни|назови|расскажи (?:про|об?)|"
    r"що|хто|коли|де|звідки|чому|навіщо|скільки|як (?:працю\w*|влаштован\w*|назива\w*|виник\w*)|"
    r"яки\w*|яка|яке|які|порівняй|поясни|розкажи про|"
    r"what|why|which|who|whose|when|where|how (?:many|much|long|old|far|do|does|did|is|was|were)|"
    r"explain|compare|tell me about|population of|capital of|is it true)\s+\S",re.I)
_NOW=re.compile(
    r"\b(?:что нового|що нового|сейчас|сегодня|завтра|вчера\w*|вчора\w*|yesterday|свеж\w*|текущ\w*|актуальн\w*|последни\w*|сегодняшн\w*|на данный момент|"
    r"цен[ауы]|стоимость|стоит|бирж\w*|котиров\w*|курс\w* валют\w*|новости|новостях|расписани\w*|"
    r"сьогодні|зараз|завтра|останн\w*|новини|ціни|вартість|розклад|курс\w* валют\w*|"
    r"weather|forecast|exchange rates?|stock price|prices?|today|now|current|latest|live|news|tomorrow)\b",re.I)

def plan(text,turns):
    """Return no route for conversation, code, personal context or an explicit opt-out."""
    if (not text or lookup.no_search(text) or not lookup._public(text)
            or re.search(r"(?i)\b(?:не используй сеть|не виходь у мережу|не гугли|без веба|без мережі|"
                         r"offline|without (?:search|searching|browsing|internet|the web)|don['’]t (?:search|browse))\b",text)):
        return None
    q=lookup.research.INTRO.sub("",text).strip(" .?!,")
    if not q or _PRIVATE.search(q) or _CODE_OR_CREATIVE.search(q) or _CHAT.search(q):return None
    if lookup._service(q):
        context=lookup.weather_context(q,turns[-2:])
        if context and lookup._public(context) and not _PRIVATE.search(context):q=context
        return Route("service",q)
    if re.search(r"(?i)\b(?:это[ймту]?|этого|эту|его|него|её|нее|неё|предыдущ\w*|прошл\w* ответ\w*|"
                 r"них|попередн\w*|цього|цей|него|про нього|this|that|them|those|him|her|yourself)\b",q):return None
    # Weather can resolve a short city or date against the last weather card.
    # The search layer sees only the reconstructed forecast, never the history.
    context=None if _FACT.search(q) else lookup.weather_context(q,turns[-2:])
    if context and lookup._public(context) and not _PRIVATE.search(context) and not _CODE_OR_CREATIVE.search(context):
        return Route("service",context)
    explicit=lookup.wants_sources(q) or lookup.web.EXPLICIT.search(q) or lookup.web.INVESTIGATE.search(q)
    if not explicit and not (_FACT.search(q) or lookup.QUESTION.search(q) or lookup.REQUEST.search(q)):return None
    if not lookup._public(q) or not lookup._terms(q) or lookup.research.refresh(q):return None
    return Route("live" if _NOW.search(q) else "fact",q)
