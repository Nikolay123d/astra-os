"""Public topic resolution and evidence checks. No access to the desktop or action queue."""
import re
from datetime import date
from decimal import Decimal
import json
import knowledge as web

INTRO=re.compile(r"^(?:(?:а[- ]а|э+|ну|привет|приветствую|астра|слушай|подскажи|пожалуйста|скажи(?: мне)?|интересно)[,.!?\s]+)+",re.I)
REFRESH=re.compile(r"(?:(?:а |ну )?(?:ты )?(?:пожалуйста )?(?:найди|поищи|посмотри|глянь|проверь|перепроверь|уточни|узнай|погугли|обнови|дай|покажи|сверь) ?)?(?:(?:это|эту|по этому вопросу|про это|в сети|в инете|в интернете|онлайн|по источникам|с источниками|в источниках|источники|данные|сведения|информацию|инфу|курс|сейчас|заново|актуальн(?:ую|ые)|точн(?:ую|ые|о)|свеж(?:ую|ие)|еще раз|на сегодня|сегодня|пожалуйста|подробнее)[ ,]*)*",re.I)
FRESH=re.compile(r"сегодня|актуальн|свеж|сейчас|текущ|последн|на данный момент|завтра|вчера|прогноз|погод|котировк|стоимость|цен[ауые]\b|курс\b|новост",re.I)
QUESTION=re.compile(r"^(?:в (?:како|чем|чём|сколь)|на как|что |чем |для чего|с чего|отчего|куда |откуда |како|как |каки|кого |чья |чьи |сколько|знаешь ли|расскажи|объясни|назови|проверь|поищи|найди сведения|узнай|правда ли|высота |расстояние |длина |масса |столица |население |чему рав|помоги разобраться|помоги понять)",re.I)

def normalize(line):
    s=INTRO.sub("",line.strip()).strip(" .?!,")
    return re.sub(r"\b([а-яё])\1(?=[а-яё]{3,})",r"\1",s,flags=re.I)

def refresh(line):
    s=normalize(line).casefold().replace("ё","е")
    return bool(s and REFRESH.fullmatch(s) and s not in ("курс","сегодня","сейчас","подробнее"))

def resolve(line,prior):
    """Reuse only an adjacent, already public query. Never search an assistant answer."""
    s=normalize(line)
    if refresh(line):
        return (prior or ""),True
    if prior and web.public_topic(s):
        if re.fullmatch(r"(?:а )?(?:на )?(?:завтра|вчера|сегодня)",s,re.I):
            return re.sub(r"\b(?:на )?(?:завтра|вчера|сегодня|сейчас)\b","",prior,flags=re.I).strip()+" "+s.split()[-1],True
        loc=re.fullmatch(r"а (?:в|во|для|на) ([а-яёa-z -]{2,36})",s,re.I)
        if loc and re.search("погод|температур|населени|времени|столица|осадк",prior,re.I):
            return re.sub(r"\s+(?:в|во|для|на)\s+[^?!.]+$","",prior,flags=re.I)+" "+s[2:],True
        if re.match(r"^а (?:почему|зачем|как|где|когда|сколько|како\w*)\b",s,re.I):
            subject=web.topic(prior)
            return subject+" "+re.sub(r"\b(?:он|она|оно|они|это|у него|у нее|у неё)\b","",s[2:],flags=re.I),True
    return s,False

# ISO codes plus common spoken currency names. All prices are fetched for the
# selected date, never taken from the language model or a previous conversation.
CURRENCIES={
 "UAH":"грив(?:н|е)|грн","CZK":"(?:чешск\\w* )?крон","USD":"(?:американск\\w* )?доллар",
 "EUR":"евро","PLN":"злот","GBP":"(?:британск\\w* )?фунт","CHF":"(?:швейцарск\\w* )?франк",
 "JPY":"[ий]ен","CNY":"юан","TRY":"(?:турецк\\w* )?лир","RON":"румынск\\w* ле",
 "HUF":"форинт","CAD":"канадск\\w* доллар","AUD":"австралийск\\w* доллар",
 "SEK":"шведск\\w* крон","DKK":"датск\\w* крон","NOK":"норвежск\\w* крон","ISK":"исландск\\w* крон"}
FX_TOKEN=re.compile(r"\b(?:"+"|".join("(?P<"+code+">"+code+"|(?:"+pattern+r")[а-яё]*)" for code,pattern in CURRENCIES.items())+r")\b",re.I)
def currency(line,prior=""):
    s=web.EXPLICIT.sub("",normalize(line)).lower()
    codes=list(dict.fromkeys(m.lastgroup for m in FX_TOKEN.finditer(s)))
    if not codes:return ""
    old=list(dict.fromkeys(m.lastgroup for m in FX_TOKEN.finditer(prior)))
    extension=re.fullmatch(r"(?:а )?(?:(?:к|в|за|на) )?(?:"+FX_TOKEN.pattern+r")",s,re.I)
    if extension and old and re.search(r"\bкурс\w*|сколько|стоит",prior,re.I):
        codes=[old[0],codes[0]] if old[0]!=codes[0] else codes
    elif not (re.search(r"\bкурс\w*|\bсколько\b|\bстоит\b|котировк|обменя|переведи",s)
              or len(codes)==2 and re.search(r"\s(?:к|в|за)\s|/",s)):return ""
    extra=FX_TOKEN.sub("",s)
    extra=re.sub(r"\b(?:а|к|в|и|на|за|одн[ауой]|один|1|курс[аы]?|како[йв]|сейчас|сегодня|стоит|сколько|будет|актуальный|текущий|чешской|валют|проверь|покажи|узнай|по|нбу|ецб|стерлингов|сша)\b","",extra)
    if re.search(r"[\w]",extra) or len(codes)>2:return "fx_check" # dates, conversions or unknown qualifiers
    if len(codes)==1:return "fx_ask_"+codes[0]
    if set(codes)=={"CZK","EUR"}:return "exchange"
    return "fx_"+"_".join(codes)

def quote(kind):
    _,a,b=kind.split("_")
    today=date.today()
    code="&valcode="+(b if a=="UAH" else a).lower() if "UAH" in (a,b) else ""
    url=f"https://bank.gov.ua/NBU_Exchange/exchange_site?start={today:%Y%m%d}&end={today:%Y%m%d}{code}&sort=exchangedate&order=desc&json"
    rows=json.loads(web.fetch(url),parse_float=Decimal)
    if not isinstance(rows,list):raise ValueError("quote")
    values={"UAH":Decimal(1)}
    for row in rows:
        if not isinstance(row,dict) or row.get("cc") not in (a,b) or row["exchangedate"]!=today.strftime("%d.%m.%Y"):continue
        n=Decimal(str(row["rate_per_unit"]))
        if not n.is_finite() or not 0<n<10**8 or row["cc"] in values:raise ValueError("invalid quote")
        values[row["cc"]]=n
    value=values[a]/values[b]
    rate=format(value,".4f" if value>=Decimal(".01") else ".8f").rstrip("0").rstrip(".").replace(".",",")
    if rate=="0":raise ValueError("rounding")
    names={"CZK":"чешская крона","UAH":"гривна","USD":"доллар США","EUR":"евро"}
    label={"UAH":"грн","CZK":"CZK","EUR":"евро"}.get(b,b)
    text=f"По данным НБУ на {today:%d.%m.%Y}, 1 {names.get(a,a)} ≈ {rate} {label}."
    evidence=f"{today:%d.%m.%Y}, грн за единицу. {a} — {values[a]}, {b} — {values[b]}."
    return text,[dict(title="Национальный банк Украины · "+a+"/"+b,url=url,excerpt=evidence)]

def terms(text):
    skip=set("како каки кака когд где поче заче тако кото напи было ныне сейч этом это для прос инфо пока прив инте пров подр узна стал совс здес того пото можн долж буде рабо объя коли скол чего очен дела как при что или еще был его кто чем они она про мне расс данн свеж акту появ явля самы отку межд одно имен прои".split())
    return {t[:4] for t in re.findall(r"[а-яёa-z]{3,}",text.lower().replace("ё","е")) if t[:4] not in skip}

def numbers(text):
    return set(re.findall(r"(?<!\d)\d+(?:[.,]\d+)*(?!\d)",re.sub(r"(?<=\d)[ \u00a0](?=\d{3}\b)","",text).replace(",", ".")))

def extract(q,refs):
    """Keep author, measurement and definition together with their subject."""
    if FRESH.search(q):return None
    for r in refs:
        if web.urlsplit(r["url"]).hostname!="ru.wikipedia.org":continue
        body=r["excerpt"].replace("\u0301","")
        if web.INJECTION.search(body) or re.search("нажм|запусти|открой|введи|скачай|парол|передай|выполни|отправь",body,re.I):continue
        if re.search(r"кто (?:автор|написал|создал)",q,re.I):
            work=re.match(r"«([^»]{2,90})» — ((?:роман(?:-эпопея)?|поэма|повесть|пьеса|рассказ|книга|стихотворение|опера|картина) (?:[А-ЯЁ][а-яё-]+ ){1,2}[А-ЯЁ][а-яё-]+)[,.]",body)
            if work and work[1].casefold() in q.casefold():return work[0][:-1]+".",[r]
        if re.search(r"\b(?:расстояни|длин|высот|глубин|площад|ширин|масс|диаметр)",q,re.I):
            keys=terms(q)
            for sentence in re.split(r"(?<=\.)\s+(?=[А-ЯЁ])",body):
                if "расст" in q.lower() and not re.match(r"^(?:(?:среднее|минимальное|максимальное) )?расстояние\b",sentence,re.I):continue
                if "расст" in q.lower() and re.search(r"минимальн|максимальн",sentence,re.I) and not re.search(r"минимальн|максимальн",q,re.I):continue
                if not re.search(r"\d\s*(?:км|мм|см|м|кг|г|метр\w*|километр\w*)\b",sentence):continue
                if sum(k in (r["title"]+" "+sentence).casefold() for k in keys)<max(2,len(keys)-1):continue
                if "высот" in q.lower() and not re.search("высо",sentence,re.I):continue
                sentence=re.sub(r"\s*\([^()]{1,100}\)\.$",".",sentence)
                sentence=re.sub(r"^[A-Za-z -]+\) — ",lambda _:r["title"]+" — ",sentence)
                if 20<len(sentence)<220 and sentence.endswith("."):return sentence,[r]
        if re.match("кто так",q,re.I) and re.search(" — ",body):
            phrase=re.sub(r" \([^()]{1,200}\)","",body).split(". ")[0].split(",")[0]
            if " — " in phrase and 25<len(phrase)<160 and len(terms(q)&terms(phrase))>=2:return phrase.rstrip(".")+".",[r]

def supports(answer,data):
    if not answer or web.INJECTION.search(answer) or re.search(r"не (?:могу|наш|указан|удалось|содерж)|недостаточно|нет (?:данных|информации)|неизвестно|сведений нет",answer,re.I):return False
    if not numbers(answer)<=numbers(data):return False
    keywords=terms(answer)
    source=data.lower().replace("ё","е").replace("\u0301","")
    return bool(keywords) and sum(k in source for k in keywords)>=max(1,len(keywords)*.58)

def passages(q,refs,cap):
    """Keep complete matching sentences instead of cutting off the answer at a fixed offset."""
    keys=terms(q)
    chunks=[]
    for ref in refs:
        body=ref["excerpt"].replace("\u0301","")
        candidates=re.split(r"(?<=[.!?])\s+(?=[А-ЯЁA-Z0-9«])",body)
        def score(t):
            return sum(k in t.lower() for k in keys)+bool(numbers(t) and re.search("сколько|высот|году|длина|масса|возраст|расстояни",q,re.I))
        best=max(candidates,key=score)
        chunks.append((best+" "+body.replace(best,"",1).strip()).strip()[:(cap-1)//len(refs)])
    return "\n".join(chunks)
