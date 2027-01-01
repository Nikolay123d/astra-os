"""Separate a public subject from instructions before discovery or display."""
from dataclasses import dataclass
import re

SECTION = re.compile(r"(?im)^[ \t]*(?:(?:[-*•]|\d{1,2}[.)])[ \t]+)?(?:раздел|глава|розділ|chapter|section)[ \t]+([1-9]\d?)[ \t]*[.)—:–-][ \t]+([^\n]+)")
META = re.compile(r"(?i)\b(?:документ(?:а|ов|ы|у|е|ом)?|розділ\w*|раздел\w*|глав[ауы]|без дублей|без повторов|h[1-6]|(?:нет|без)\s+(?:api[- ]?)?ключ\w*|ключа|markdown|таблиц\w*|экспорт\w*|тайм[ -]?аут\w*|очеред[ьи]\w*|визуал[ауы]?|диагностик\w*|домен\w*|заголов\w*|скачиван\w*|слов[ао]?|чата|lazy.byok|document|export|table|section|timeout|queue|no key|words?)\b|\b\d+/\d+\b")
DELIVERY = re.compile(r"(?i)^(?:требования к (?:выводу|ответу|оформлению)|обнови заголовок|без дублей|для визуала|в ответе в чате|диагностика поиска|оформление|output requirements|format requirements|вимоги до оформлення)\b")
FILLER = re.compile(r"(?i)^(?:напиши|подготовь|создай|составь|сделай|зачем|почему|объясни|опиши|изучи|раскрой|сравни|как|тема|аналитический|аналитическую|отч[её]т|статья|статью|файл|за|один|проход|цель|строго|для|нужен|нужна|нужно|только|с|без|в|на|по|о|об|и|от|к|про|что|такое|чем|она|оно|кратко|введение|основы|выводы|добавь|минимум|после|не|нет|требования|теории|include|explain|create|what|how|why|the|of|to|for|in|a|an|and|report|write|file|please|звіт|створи|як|що|таке)$")
WORD = re.compile(r"[^\W_]+(?:[-.][^\W_]+)*",re.U)
# Shared bilingual technical vocabulary. Unrecognized nouns pass through unchanged.
LEX = [(r"жидкостн\w*|рідинн\w*","liquid"),(r"двухфазн\w*|двофазн\w*","two-phase"),
       (r"охлажден\w*|охолоджен\w*","cooling"),(r"погружн\w*","immersion"),
       (r"сервер\w*","server"),(r"ии|ші","AI"),(r"электросет\w*","grid"),
       (r"накопител\w*|хранени\w*","storage"),(r"энерги\w*","energy"),
       (r"подводн\w*","subsea"),(r"кабел\w*","cables"),(r"батаре\w*|аккумулятор\w*","battery"),
       (r"водород\w*","hydrogen"),(r"беспилотн\w*","unmanned"),(r"связ[ьи]","communications")]

@dataclass
class DocumentSpec:
    clean_topic: str
    target_filename: str | None
    sections: list[str]
    search_queries: list[str]
    subject_payload: str
    format_constraints: list[str]
    error: str = ""

def sections(raw):
    found=SECTION.findall(raw)
    if not found or any(int(n)!=i for i,(n,_) in enumerate(found,1)):return []
    return [s.strip() for n,s in found]

def safe_query(q):
    return bool(q and len(q)>=3 and not META.search(q) and not re.search(r"[@\\]|https?://",q,re.I)
                and any(len(w)>=2 and not FILLER.fullmatch(w) and not w.isdigit() for w in WORD.findall(q)))

def _subject(s):
    s=re.split(r"(?i)[.!?;]\s+|\s+(?:и\s+)?(?:чем|почему|как|включи|добавь|нужна|сравни|опиши|сохрани|без кэша|со ссылками|с источниками|с таблицей|with a table)\b",s,maxsplit=1)[0]
    s=re.split(r"(?i)(?:\s+[-—]\s+|\s+)(?=за один проход|до \d+|объ[её]мом|на \d+|без дублей|от \d+|\d+ слов)",s,maxsplit=1)[0]
    s=re.sub(r"(?i)\b(?:нужно|требуется|необходимо)\b"," ",s)
    s=re.sub(r"(?i)\b(?:локальному|периферийному)\s+(ИИ|ШІ)\b",r"локальный \1",s)
    s=re.sub(r"(?i)\bна краю сети\s*\(edge\)", "(edge)",s)
    s=re.sub(r"(?i)^(?:зачем |почему )?локальный ИИ \(edge\) (.+)",r"\1 для периферийного ИИ (edge)",s)
    words=s.strip(' .«»"*:—').split()
    while words and FILLER.fullmatch(words[0].strip(',:.')):words.pop(0)
    words=words[:12]
    while words and re.fullmatch(r"(?i)и|в|на|для|с|по|and|for|of",words[-1]):words.pop()
    return ' '.join(words).strip('.,:; «»"')

def _variants(topic):
    tokens=[w for w in WORD.findall(topic) if not FILLER.fullmatch(w)]
    translated=[]
    for w in tokens:
        term=next((v for pattern,v in LEX if re.fullmatch(pattern,w,re.I)),w if w.isascii() else "")
        if term and term not in translated:translated.append(term)
    if len(translated)>=2 and "cooling" in translated:
        translated.sort(key=lambda t:{"liquid":0,"two-phase":1,"cooling":2,"edge":3,"AI":4}.get(t,5))
    angle=' '.join(translated) if len(translated)>=2 else ' '.join(tokens)
    options=[topic,angle,angle+" technical specifications",topic+" исследования",angle+" case studies"]
    return list(dict.fromkeys(q for q in options if safe_query(q)))[:5]

def extract_document_spec(raw_prompt,parsed=None):
    import documents117 as docs
    raw=docs.single_request(raw_prompt)
    spec=parsed if parsed is not None else docs.parse_request(raw) or {}
    filename=docs.requested_name(raw) or None
    outline=sections(raw)
    constraints=[]
    for line in raw.splitlines():
        li=re.sub(r"^\s*(?:[-*•]|\d+[.)])?\s*","",line)
        if DELIVERY.search(li) or META.search(li):constraints.append(li)
    explicit=docs._named_heading(raw) or docs._named_heading(raw,title=True)
    seed=explicit or spec.get("topic","")
    if not explicit and outline:
        lead=raw[:SECTION.search(raw).start()].strip()
        head=(docs.parse_request(lead) or {}).get("topic","")
        if not safe_query(head) or re.search(r"(?i)один проход|строго|цель|открыт\w+ публикаци|^аналитическ",head):
            head=outline[0]
        seed=head
    if not explicit and not outline:
        lead=[]
        for line in raw.splitlines():
            if DELIVERY.match(line.lstrip(' -*•')):break
            lead.append(line)
        if len(lead)<len(raw.splitlines()):seed=(docs.parse_request('\n'.join(lead)) or {}).get("topic","")
    topic=_subject(seed)
    if explicit and safe_query(explicit):
        topic=" ".join(explicit.split()[:12]).rstrip(",;:—-")
    if META.search(topic):
        topic=_subject(META.split(topic,1)[0])
    if not safe_query(topic) and outline:
        topic=_subject(outline[0])
    if not safe_query(topic) or docs.secret_rule(topic):
        return DocumentSpec("",filename,outline,[],"",constraints,"INVALID_TOPIC_EXTRACTION")
    if outline and not explicit:topic=topic[0].upper()+topic[1:]
    return DocumentSpec(topic,filename,outline,_variants(topic),seed,constraints)
