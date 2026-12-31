"""Explicit, read-only Wikimedia Commons image search. Nothing from a web page is executable."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from urllib.parse import urlencode, urlsplit, unquote, parse_qsl
from pathlib import Path
import base64, hashlib, http.client, io, json, re, time, unicodedata
import knowledge as web
from threading import local
_catalog124=local()

_ENGLISH=r"(?:photo(?:graph)?s?|pictures?|images?)"
_MEDIA=r"(?:картин(?:к\w*|ок)|фото(?:граф\w*|к|чк\w*)?|фотк\w*|изображени\w*|зображен\w*|світлин\w*|сним(?:к\w*|ок)|знім(?:к\w*|ок)|"+_ENGLISH+r")"
_COUNTS={word:n for n,row in enumerate(("ноль нуль","одну один одне одно","два две дві пару","три","четыре чотири","пять п'ять","шесть шість","семь сім","восемь вісім","девять дев'ять","десять","одиннадцать одинадцять","двенадцать дванадцять","тринадцать тринадцять","четырнадцать чотирнадцять","пятнадцать п'ятнадцять","шестнадцать шістнадцять","семнадцать сімнадцять","восемнадцать вісімнадцять","девятнадцать дев'ятнадцять","двадцать двадцять")) for word in row.split()}
_COUNTS.update({w:i for i,w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())})
_AMOUNT=r"(?:\d{1,4}|"+"|".join(_COUNTS)+")"
_ADJ=r"(?:(?:разн|красив|хорош|нов|лучш|якісн|різн|различн|самых|качествен|цікав|интересн|других|інших|more|different|real|distinct|beautiful|public|free)\w*\s+)"
_COUNT=re.compile(r"\b("+_AMOUNT+r")\b(?=\s+"+_ADJ+r"{0,3}"+_MEDIA+r"\b|\s+(?:шт(?:ук\w*)?|штук\w*)\b)|\b"+_MEDIA+r"\s*(?:[—:-]\s*|в количестве\s+|по\s+)?("+_AMOUNT+r")\s*(?=$|[,!.]|в чат|у чат)",re.I)

def _quantity(text):
    cleaned=text.casefold().replace("’","'")
    # A range such as «пять-десять разных фотографий» means up to ten.
    # Keep both the subject and years like "фото Праги 2024 года" intact.
    cleaned=re.sub(r"\b(?:от |від |штук )?("+_AMOUNT+r")\s*(?:[-–—]|\bдо\b)\s*("+_AMOUNT+r")\b(?= (?:\w+ ){0,2}"+_MEDIA+r"\b)",r"\2",cleaned)
    cleaned=re.sub(r"\b(фото|фотографий|снимков|картинок) (?:штук|штуки) ("+_AMOUNT+r")\b",r"\2 \1",cleaned)
    match=_COUNT.search(cleaned)
    if not match:
        single=re.search(r"\b(?:фотографию|фотографію|фотку|снимок|знімок|світлину|картинку|изображение|photo(?:graph)?|picture|image)\b",cleaned)
        return (1 if single else None),cleaned
    i=1 if match[1] else 2
    value=match[i]
    return (_COUNTS[value] if value in _COUNTS else int(value)),cleaned[:match.start(i)]+" "+cleaned[match.end(i):]

def quantity(text):return _quantity(text)[0]

# Compatibility for previously accepted speech/transliteration variants.
# Unknown topics continue unchanged to the language-independent search.
_TOPICS=(
    (r"(?:карлов(?:а|о|ого|ым|ому|ом|ім)?\s+м[оі]ст(?:а|у|ом|е|і)?|charles bridge|karlův most)",r"праг[аеуиі]|празі|prague|praha","Charles Bridge"),
    (r"(?:[эе]йфелев\w* (?:башн\w*|веж\w*)|eiffel tower)",r"париж[аеуі]?|paris","Eiffel Tower"),
    (r"б[иі]г[ -]б[еэ]н[аеиу]?|big ben",r"лондон[аеуі]?|london","Big Ben"),
    (r"тау[эе]рс[ь]?к\w* м[оі]ст\w*|tower bridge",r"лондон[аеуі]?|london","Tower Bridge"),
)
_ALIASES={
    "Prague":r"праг[аеуиі]|празі|praha","London":r"лондон[аеуі]?",
    "Paris":r"париж[аеуі]?","Kyiv":r"ки[еє]в[аеуі]?|київ","Rome":r"рим[аеуі]?",
    "Berlin":r"берл[иі]н[аеуі]?","Vienna":r"вен[аеуы]|відень|відня",
    "New York City":r"нью[ -]йорк[аеуі]?","Venice":r"венец(?:ия|ии|ию)|венеці[яїю]",
    "Nature":r"природ[ауыи]","Mountains":r"гор[ыи]?|гір","Kittens":r"кот[её]н(?:ка|ок)|котят[а]?|кошенят[а]?",
    "Cats":r"кош(?:ки|ек|ка|ку)|кот(?:ов|ы|а)?|кіш(?:ки|ка|ку)|кіт|котів","Dogs":r"собак[иауі]?|псов|пес|пёс",
    "Sun":r"солнц[аеу]|сонц[ея]","Sunsets":r"закат(?:ов|а|ы)?|заход[иу]? сонця",
    "Waterfalls":r"водопад(?:ов|а|ы)?|водоспад(?:ів|и|у)?","Alps":r"альп[ыи]?",
}
def _canonical(t):
    s=" ".join(t.replace(","," ").split())
    for label,city,target in _TOPICS:
        if re.fullmatch(r"(?:(?:"+city+r") (?:и |та )?)?(?:"+label+r")(?: (?:[ву] |из |з )?(?:"+city+r"))?",s,re.I):
            return target
    for target,label in _ALIASES.items():
        if re.fullmatch(label,s,re.I):return target
    return t

def _public(t):
    return (isinstance(t,str) and 1<len(t)<=100 and web.public_topic(t) and
            not web.INJECTION.search(t) and not re.search(r'телефон|адрес|мои|парол|секрет|токен|\b(?:my|mine|our|your|private|address|login|phone|screenshot|token|key|secret|password)\b|[^\w ,’\'-]',t,re.I))

def subject(text):
    if not isinstance(text,str) or len(text)>300:return None
    _,t=_quantity(text.strip().rstrip('?!.,'))
    t=" ".join(t.split())
    if re.fullmatch(r"(?:ещ[её]|ще|more)(?: "+_MEDIA+r")?",t):return ''
    if re.search(r"\b"+_ENGLISH+r"\b",t):
        prefix=r"^(?:astra[, ]+)?(?:please )?(?:(?:can|could|would) you (?:please )?)?(?:find|show|send|give|get|bring|look for|search for)(?: me)? "
        if not re.match(prefix,t) or re.search(r"\b(?:no|not|never|without|don't|email|save|upload|browser|document|folder|album|gallery|desktop|screen|private|my|our)\b",t):return None
        t=re.sub(prefix,"",t)
        t=re.sub(r"\b(?:(?:in|to|into) (?:the |this )?chat|here|please)\b"," ",t)
        t=re.sub(r"\b(?:(?:a|an|some|the) )?"+_ADJ+r"{0,3}"+_ENGLISH+r"\b(?: (?:of|showing|about|with)(?: a| an| the)?)?"," ",t)
        t=" ".join(t.strip(' ,.').split())
        return t if _public(t) else ''
    if re.match(r"^(?:как|як|почему|чому|зачем|кто|хто)\b",t):return None
    t=re.sub(r"\b"+_ADJ+r"{1,3}(?="+_MEDIA+r"\b)","",t)
    t=re.sub(r"\b"+_MEDIA+r"\b","фото",t)
    t=re.sub(r"\b(?:сюда |сюди )?[ву] (?:этот |цей |наш )?чат[еі]?\b","в чат",t)
    t=re.sub(r"^(?:(?:астра|astra|будь добр|пожалуйста|будь ласка|плиз)[,!: ]+)+","",t)
    t=re.sub(r'^(?:(?:можешь|можеш|можно|нужно|треба|хочу|прошу|мне надо|мені треба)\s+)?(?:мне |мені )?(?:найти|подобрать|знайти|підшукати|підібрати|отправить|прислать|показать|скинуть|надіслати)\b','найди',t,flags=re.I)
    t=re.sub(r"\b(?:пришли|покажи|над[іи]шли|отправь|скинь|выведи|підшукай|підкинь|подкинь|кинь|пришл[иё]те|покажите|подберите|найдите|над[іи]шл[іи]ть|давай)\b","пришли",t)
    t=re.sub(r"\b(?:прямо |сюда |сюди )?(?:в чат[еі]?|у чат[іе]?)\b"," в чат",t)
    t=re.sub(r"\b(?:пришли|покажи|над[іи]шли|отправь|скинь)\s+(?:мне |мені )?(?:их|їх|это|её|его|их все)\b","пришли",t)
    t=re.sub(r"\b(?:штук\w*|шт|різн\w*|разны[хе]|сюда|сюди|прямо)\b"," ",t)
    if re.search(r"\b(?:не (?:ищи|показывай|присылай|шука[йти]+|добавляй|покажи|надсилай)|без (?:фото|картин\w*|изображени\w*|зображень)|"
                 r"напиши|объясни|поясни|разбери|только текст|лише текст)\b",t,re.I):return None
    if not re.search(r'\b(?:картинк\w*|фото(?:граф\w*)?|зображенн\w*|изображени\w*|світлин\w*|снимк\w*)\b',t,re.I):return None
    if not re.search(r'\b(?:подбери|знайди|підбери|покажи|пришли|пошукай|надішли|найди|отправь|поищи|дай|скинь)\b',t,re.I):return None
    t=re.sub(r"\b(?:а\s+)?не (?:открывай |відкривай )?(?:в |у )?браузер[еі]?\b"," ",t,flags=re.I)
    if re.search(r'\b(?:не|вкладк\w*|браузер\w*|папк\w*|галере\w*|экране|мо[иеёя]|приватн\w*|скриншот\w*)\b',t,re.I):return ''
    t=re.sub(r'\b(?:и |та )?(?:из открытых источников|з відкритих джерел|в интернете|в інтернеті|у чат|в чат|астра|мне|мені|пожалуйста|несколько|будь ласка|подбери|знайди|підбери|покажи|пришли|пошукай|надішли|найди|отправь|поищи|дай|скинь|картинк\w*|фото(?:граф\w*)?|зображенн\w*|изображени\w*|світлин\w*|снимк\w*)\b',' ',t,flags=re.I)
    t=re.sub(r'^(?:(?:на тему|для|с видом на|с видами|з видом на|с изображением|с|з|про|о|из|и|та|красив\w*|хорош\w*|лучш\w*)\s+)+','',' '.join(t.strip(' ,.:—-').split()),flags=re.I)
    t=re.sub(r'\s+(?:и|та)\s*$','',t).strip(" .,-")
    t=re.sub(r"^(?:(?:по теме|на тему|на тематику|на яких|с изображением|із зображенням|з видом на|с видами|где изображен[ао]?|примерно|подряд|ещ[её]|ще|штук)\s+)+","",t,flags=re.I)
    return _canonical(t) if _public(t) else ''

_API=("commons.wikimedia.org","en.wikipedia.org","ru.wikipedia.org","uk.wikipedia.org")
_FILES=("thumb.wikimedia.org","upload.wikimedia.org")
def fetch(host,path,limit,seconds=4):
    if host not in (*_API,*_FILES,"api.openverse.org") or not path.startswith("/") or path.startswith("//"):raise ValueError("endpoint")
    trace=getattr(_catalog124,"current",None)
    if trace is not None:trace.update(request_url="https://"+host+path,timeout_ms=seconds*1000)
    conn=http.client.HTTPSConnection(host,timeout=seconds)
    conn._create_connection=web._connect
    try:
        conn.request("GET",path,headers={"User-Agent":"AstraOS/1.1.1 (https://github.com/Nikolay123d/astra-os)"})
        with conn.getresponse() as r:
            if trace is not None:trace["http_status"]=r.status
            if r.status!=200:raise ValueError("HTTP")
            b=r.read(limit+1)
            if len(b)>limit:raise ValueError("size")
            return b
    finally:conn.close()

def _image_url(url):
    # Current Commons API returns thumb.wikimedia.org with tracking fields.
    # Only use a validated media path. Never send tracking parameters.
    if not isinstance(url,str) or len(url)>2000 or re.search(r"[\s\\\x00-\x1f]",url):return
    try:
        u=urlsplit(url)
        path=unquote(u.path,errors="strict")
        params=parse_qsl(u.query,strict_parsing=True,max_num_fields=3)
    except ValueError:return
    if u.scheme!='https' or u.netloc not in _FILES or u.fragment:return
    if u.query:
        if any(k not in {"utm_source","utm_campaign","utm_content"} or not re.fullmatch(r"[a-zA-Z0-9._-]{1,60}",v) for k,v in params):return
    if len(u.path)>1600 or not u.path.isascii() or not re.fullmatch(r"/wikipedia/commons/(?:thumb/)?[a-f0-9]/[a-f0-9]{2}/[\w%~(),!+&$@.'-]+(?:/\d{2,4}px-[\w%~(),!+&$@.'-]+)?\.(?:jpg|jpeg|png)",u.path,re.I):return
    if ".." in path or re.search(r"%[0-9a-f]{2}|[\x00-\x1f\\]",path,re.I) or path.count("/")!=u.path.count("/"):return
    if path.count("/")!=(7 if "/commons/thumb/" in path else 5):return
    if u.netloc=="thumb.wikimedia.org" and "/commons/thumb/" not in path:return
    return u.netloc,u.path

def _thumb(item,cancel):
    if cancel.is_set():return
    if "id" in item:
        key=item['id']
        if not re.fullmatch(r'[a-f0-9-]{36}',key) or item.get("mature") is not False:return
        if item['license'] not in ('cc0','by','by-sa') or not re.fullmatch(r'[1-4]\.0',item['license_version']):return
        label=web.plain(item.get('title'))[:95] or 'Openverse'
        by=web.plain(item.get("creator"))
        if not by or len(by)>150 or re.search(r'@|://|[<>]|\d{8}',by+label) or web.INJECTION.search(by+label):return
        href="https://openverse.org/image/"+key
        data=fetch('api.openverse.org','/v1/images/'+key+'/thumb/',1600000)
        return scaled(data,label,href,by,'CC '+item['license'].upper()+' '+item['license_version'])
    info=item['imageinfo'][0]
    meta=info['extmetadata']
    def field(name):return web.plain(meta.get(name,{}).get('value',''))
    license_name=field("LicenseShortName")
    if not re.fullmatch(r'CC (?:BY(?:-SA)? [1-4]\.0|0)|CC0(?: 1\.0)?|Public domain',license_name,re.I):return
    author=field("Artist")
    if not author or len(author)>180 or re.search(r'@|://|[<>]|\bwww\.|\d[\d ()-]{6,}\d|\bmailto:',author,re.I):return
    if web.INJECTION.search(author+" "+item["title"]):return
    dest=_image_url(info['thumburl'])
    if not dest:return
    href=info['descriptionurl']
    if not web.safe_url(href) or not href.startswith("https://commons.wikimedia.org/wiki/File:"):return
    if urlsplit(href).query or urlsplit(href).fragment:return
    if cancel.is_set():return
    b=fetch(*dest,1_600_000)
    return scaled(b,item['title'].removeprefix('File:')[:95],href,author,license_name)

def scaled(b,title,href,author,license_name):
    from PIL import Image
    with Image.open(io.BytesIO(b),formats=['JPEG','PNG']) as im:
        if im.width*im.height>2500000 or min(im.size)<80:return
        # JPEG also carries diagrams. Reject mostly white, sparse line art
        # rather than returning a chart as a photograph of the topic.
        probe=im.convert("RGB")
        hist=probe.convert("L").histogram()
        n=probe.width*probe.height
        if sum(hist[245:])>n*.64 and sum(hist[:65])>n*.008 and sum(hist[85:225])<n*.19:
            return
        im.thumbnail((480,340))
        stream=io.BytesIO()
        im.convert("RGB").save(stream,'JPEG',quality=84)
    body=stream.getvalue()
    return dict(title=title,url=href,by=author,license=license_name),body

def folder(home):
    p=Path(home)/'Commons117'
    if p.resolve()!=p.absolute():raise ValueError()
    return p

def _query(host,**p):
    data=json.loads(fetch(host,'/w/api.php?'+urlencode(dict(action="query",format="json",**p)),1200000))
    result=data.get("query",{})
    rows=list(result.get("pages",{}).values())
    if p.get("lllang") and result.get("redirects"):
        # Keep the query forms that led to each real article. The database
        # returns pages in arbitrary order, not by proximity to the request.
        redirects={v["from"].casefold():v["to"].casefold() for v in result["redirects"]}
        for row in rows:
            row["_aliases"]=[a for a,target in redirects.items() if target==row["title"].casefold()]
    return rows

def _forms(q):
    """Inflections are title *candidates*. Only actual article IDs can resolve them."""
    words=q.split()
    if not words:return []
    stem=words[-1]
    nouns=[stem]
    for ending,options in ((r"иями|ией|ия|ию|ии|ію|ії",("ие","ия","ія","ій","і","іє")),
                           (r"ами|ями|ах|ях|ов|ів|ев|ей|ом|ям|ем|ам",("","ы","и","а","ь","й")),
                           (r"а|у|е|и|ы|і|я|ю|ї",("","а","ь","й","я","о","е","и","ы","і")),
                           (r"(?<=[бвгджзклмнпрстфхцчшщ])",("а","и","ы"))):
        suffix="(?:"+ending+")$"
        if re.search(suffix,stem):
            nouns.extend(re.sub(suffix,s,stem) for s in options)
            break
    heads=[" ".join(words[:-1])]
    if len(words)>=2:
        adj=r"(?:ого|его|ому|им|ым|ой|ей|ою|ую|ая|ої|ій|их|ых|і|ими|ыми)$"
        for ending in ("ый","ий","ая","ое","ые","а","е","і"):
            heads.append(" ".join(re.sub(adj,ending,w) for w in words[:-1]))
    variants=[q,q.title()]
    # Compound nouns often have a separate adjective in speech. Accept
    # contractions only when a corresponding article actually exists.
    compound=re.fullmatch(r"(.{3,})ич(?:еск|н)\w+",words[0]) if len(words)==2 else None
    if compound:
        variants.extend(compound[1]+"о"+noun for noun in nouns[:6])
    # Round-robin to fit the MediaWiki query limit even for long noun phrases.
    for word in dict.fromkeys(nouns):
        for prefix in dict.fromkeys(heads):
            candidate=(prefix+" "+word).strip()
            if candidate not in variants and len(candidate)>1:variants.append(candidate)
    while len(variants)>45 or len(urlencode({"titles":"|".join(variants)}))>5800:variants.pop()
    return variants

def _english(q):
    # Exact title and inflected forms. Ask Wikipedia for the interlanguage
    # identifier instead of sending conversation history to a translator.
    if not re.search("[а-яёіїєґ]",q,re.I):return q
    variants=_forms(q)
    order={name.casefold():i for i,name in reversed(list(enumerate(variants)))}
    titles="|".join(variants)
    for host in (("uk.wikipedia.org",) if re.search("[іїєґ]",q,re.I) else ("ru.wikipedia.org","uk.wikipedia.org")):
        try:
            rows=_query(host,titles=titles,redirects=1,prop="langlinks|pageprops",lllang="en",lllimit=50)
            matches=[]
            for r in rows:
                if "disambiguation" in r.get("pageprops",{}):continue
                for link in r.get("langlinks",[]):
                    title=link.get("*","")
                    if link.get("lang")=="en" and _public(title):
                        rank=min((order.get(s.casefold(),999) for s in [r["title"],*r.get("_aliases",[])]),default=999)
                        matches.append((rank,title))
            if matches:
                best=min(rank for rank,_ in matches)
                preferred={name for rank,name in matches if rank==best}
                if len(preferred)==1:return preferred.pop()
                break
        except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException):pass
    return q

def _commons_subject(topic):
    """Resolve the Commons collection linked by an article, never an arbitrary URL."""
    try:
        rows=_query("en.wikipedia.org",titles=topic,redirects=1,prop="pageprops|iwlinks",iwprefix="commons",iwlimit=12)
        if len(rows)!=1 or "missing" in rows[0] or "disambiguation" in rows[0].get("pageprops",{}):return
        links=rows[0].get("iwlinks",[])
        categories=set()
        pages=set()
        for link in links:
            if link.get("prefix")!="commons":continue
            label=link.get("*","").replace("_"," ").strip()
            category=label.startswith("Category:")
            value=label.removeprefix("Category:")
            if _public(value) and ":" not in value:
                (categories if category else pages).add(value)
        # Multiple unrelated collections often occur together. Avoid guessing.
        common=categories & pages
        candidates=common if len(common)==1 else categories or pages
        if len(candidates)==1:
            name=next(iter(candidates))
            if name.casefold()!=topic.casefold():return name
    except (OSError,ValueError,TypeError,KeyError,AttributeError,http.client.HTTPException):
        return

def _fold(s):
    return " ".join(re.findall(r"[^\W_]+",''.join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))))

def _candidates(source,q,size):
    # A gallery and a category do not depend on the full-text search service.
    # No links or external source hosts are taken from the text of a page.
    p=dict(prop='imageinfo',iiprop='url|extmetadata',iiextmetadatafilter='Artist|LicenseShortName|Categories|ImageDescription',iiurlwidth=500)
    if source=="category":
        rows=_query(_API[0],generator='categorymembers',gcmtitle='Category:'+q[:1].upper()+q[1:],gcmtype='file',gcmlimit=size,**p)
    elif source in ("gallery","article"):
        titles=[q,q.title()]
        if q.endswith('s') and not q.endswith('ss') and len(q)>4:titles.append(q[:-1])
        rows=_query(_API[1] if source=="article" else _API[0],generator='images',titles='|'.join(dict.fromkeys(titles)),gimlimit=size,redirects=1,**p)
    elif source=="search":
        rows=_query(_API[0],generator='search',gsrsearch=q,gsrnamespace=6,gsrlimit=size,**p)
    elif source=="openverse":
        data=json.loads(fetch('api.openverse.org','/v1/images/?'+urlencode(dict(q=q,page_size=size,license='cc0,by,by-sa',mature='false')),800000))
        rows=data.get("results",[])[:size]
    else:return []
    trace=getattr(_catalog124,"current",None)
    if trace is not None:trace["raw_count"]=len(rows)
    selected=[]
    key=_fold(q)
    for r in rows:
        title=r.get('title') or ''
        if not title or web.INJECTION.search(title):continue
        if "id" not in r:
            if not r.get("imageinfo") or not title.casefold().endswith((".jpg",".jpeg")):continue
            # Titles can be opaque. Use the caption strictly as a local filter,
            # never as a navigation target, a prompt or part of the chat.
            meta=r["imageinfo"][0].get("extmetadata",{})
            categories=meta.get("Categories",{}).get("value","")
            desc=meta.get("ImageDescription",{}).get("value","")
            if not isinstance(categories,str) or not isinstance(desc,str):continue
            summary=_fold(re.sub(r"<[^>]{0,512}>"," ",desc[:1300]))
            if re.search(r"\b(?:charts?|graphs?|histograms?|diagrams?|infographics?|scatter plots?|s curve|trend line|pie chart|график\w*|графік\w*|диаграм\w*|діаграм\w*)\b",summary+" "+_fold(categories[:1400])):continue
            if re.search(r"\b(?:paintings?|drawings?|engravings?|illustrations?|diagrams?|maps?|posters?|artworks? digital representation of 2d work|herbarium sheets)\b",categories,re.I) and not re.search(r"\b(?:artworks?|art|paintings?|museums?|drawings?|illustrations?|posters?|galleries|gallery|maps?|diagrams?)\b",key):continue
        elif r.get('category') not in ('photograph',None):continue
        folded=_fold(title)
        if re.search(r"\b(?:logo|flag|map|coat of arms|chart|drawing|locator|painting|stamp|scan|plaque|diagram|cladogram\w*|dendrogram\w*|phylogen\w*|illustration|schema\w*|sketch|herbarium|схем\w*|диаграм\w*|діаграм\w*|engraving|карта|герб|эмблема|чертеж|портрет|рисунок)\b",folded):continue
        # A category explicitly associates its members with the requested
        # topic. For full-text results and galleries require title evidence.
        score=3 if " "+key+" " in " "+folded+" " else 2 if all(w in folded.split() for w in key.split()) else 0
        if not score and len(key)>=5 and key.replace(" ","") in folded.replace(" ",""):score=2
        if not score and key.endswith('s') and len(key)>4 and " "+key[:-1]+" " in " "+folded+" ":score=2
        if not score and source!="category":continue
        # The subject itself beats a longer title about a related item or a
        # brochure. Do not privilege dates, product names or any one topic.
        if score==3:
            label=re.sub(r"^(?:file|файл) | (?:jpg|jpeg)$","",folded)
            if (" "+label).endswith(" "+key):score+=.6
            score+=.25*len(key.split())/max(1,len(label.split()))
        if re.search(r"\b(?:program|brochure|proposal|flyer|catalogue|rendering|advertisement|poster|render|concept art|буклет|афиша|рендер)\b",folded) and not re.search(r"\b(?:program|brochure|proposal|flyer|catalogue|rendering|advertisement|poster|render|concept art|буклет|афиша|рендер)\b",key):
            score-=2
        if not score and source=="category":
            # Use positive title evidence to break ties in broad categories.
            score+=.65*len({w for w in key.split() if len(w)>3} & set(folded.split()))
        if re.search(r"\b(?:river|view|panorama|sunset|dawn|sunrise|vltava|night|evening)\b",folded):score+=1
        if re.search(r"\b(?:sculpture|statue|saint|floods)\b",folded):score-=2
        if re.search(r"\b(?:detail|fragment|macro|close up|cropped|monument|portrait|statua|santo|socha)\b",folded) and not re.search(r"detail|close up|monument|portrait|macro|statue|socha",key):
            score-=2
        # A landscape photograph of a place usually beats a tight detail.
        # Apply only a small preference to keep portrait subjects available.
        if "imageinfo" in r:
            info=r["imageinfo"][0]
            if info.get("thumbwidth",0)>info.get("thumbheight",0):score+=.4
        # Give descriptive filenames precedence over a catalog number.
        if re.search(r"\d{7,}",title) and not re.search(r"\d{7,}",key):
            score-=.75
        r["_photo_score"]=score
        selected.append((-score,r.get("index",99),r))
    # Keep a burst of consecutive shots from displacing other viewpoints.
    # Retain them as a last resort if there are no other distinct photos.
    series=set()
    ordered=[]
    for _,_,r in sorted(selected,key=lambda x:x[:2]):
        stem=re.sub(r"(?:\s+\d+)+$","",_fold(r["title"].rsplit(".",1)[0]))
        if len(stem)>9:
            if stem in series:r["_photo_score"]-=3
            series.add(stem)
        ordered.append(r)
    return sorted(ordered,key=lambda r:-r["_photo_score"])

def _fingerprint(body):
    from PIL import Image
    with Image.open(io.BytesIO(body),formats=["JPEG"]) as pic:
        mono=pic.convert("L").resize((10,9))
        pixels=mono.tobytes()
        return sum((pixels[i]>pixels[i+1])<<i for i in range(90) if i%10<9)

def _catalog_rows124(name,query,size):
    started=time.monotonic()
    trace=_catalog124.current=dict(provider="photo_"+name)
    try:
        rows=_candidates(name,query,size)
        trace["count"]=len(rows)
        if not rows:trace["reason"]="filtered" if trace.get("raw_count") else "empty"
        return rows,trace
    except Exception as exc:
        trace["reason"]=type(exc).__name__
        return [],trace
    finally:
        trace["latency_ms"]=int((time.monotonic()-started)*1000)
        del _catalog124.current

def search(home,q,cancel,count=3,*,exclude=(),progress=None):
    if not _public(q) or cancel.is_set() or type(count) is not int or not 1<=count<=20:return []
    omit={v for v in exclude if isinstance(v,str)}
    size=min(48,max(18,count*3+4+len(omit)))
    deadline=time.monotonic()+9+min(count,12)
    topic=_english(_canonical(q))
    if cancel.is_set():return []
    try:
        cache=folder(home);cache.mkdir(exist_ok=True)
        for f in sorted(cache.glob('*.jpg'),key=lambda f:f.stat().st_mtime,reverse=True)[57:]:
            if re.fullmatch('[a-f0-9]{64}.jpg',f.name) and not f.is_symlink():f.unlink()
    except Exception:return []
    results=[];seen=set(omit);fingerprints=[]
    for key in list(omit)[:60]:
        if not re.fullmatch(r'[a-f0-9]{64}',key):continue
        try:
            path=cache/(key+'.jpg')
            if not path.is_symlink() and path.stat().st_size<=500000:
                body=path.read_bytes()
                if hashlib.sha256(body).hexdigest()==key:fingerprints.append(_fingerprint(body))
        except (ValueError,OSError):pass
    pool=ThreadPoolExecutor(3)
    jobs={};pending=[]
    def collect(sources,query=topic):
        nonlocal deadline
        requests={pool.submit(_catalog_rows124,name,query,size):name for name in sources}
        # Let fast catalogs contribute before picking the top item. Network
        # completion order should not turn a low-ranked detail into result #1.
        settle=None
        while (requests or jobs or pending) and len(results)<count and time.monotonic()<deadline and not cancel.is_set():
            while pending and len(jobs)<min(3,count-len(results)) and (
                    not requests or time.monotonic()>=(settle or 0)):
                rank,r=pending.pop(0)
                jobs[pool.submit(_thumb,r,cancel)]=rank
            done,_=wait((*requests,*jobs),timeout=.15,return_when=FIRST_COMPLETED)
            for f in done:
                if cancel.is_set():return
                if f in requests:
                    name=requests.pop(f)
                    rows,trace=f.result()
                    if progress:
                        start=time.monotonic()
                        progress(len(results),trace)
                        deadline+=time.monotonic()-start
                    if rows and settle is None:settle=time.monotonic()+.65
                    for i,r in enumerate(rows):
                        url="https://openverse.org/image/"+r['id'] if r.get("id") else r["imageinfo"][0].get("descriptionurl")
                        if url and url not in seen:
                            seen.add(url);pending.append((-1000*r.get("_photo_score",0)+i*len(sources)+sources.index(name),r))
                    pending.sort(key=lambda pair:pair[0])
                    continue
                rank=jobs.pop(f)
                try:
                    pair=f.result()
                    if not pair:continue
                    meta,body=pair
                    key=hashlib.sha256(body).hexdigest()
                    if key in omit or meta["url"] in omit:continue
                    fingerprint=_fingerprint(body)
                    if any((fingerprint^p).bit_count()<=6 for p in fingerprints):continue
                    path=cache/(key+'.jpg')
                    if not path.exists():
                        with path.open('xb') as stream:stream.write(body)
                    elif path.is_symlink() or path.stat().st_size!=len(body) or hashlib.sha256(path.read_bytes()).hexdigest()!=key:continue
                    results.append((rank,dict(meta,id=key)))
                    fingerprints.append(fingerprint)
                except Exception:continue
                if progress:
                    start=time.monotonic()
                    progress(len(results),None)
                    deadline+=time.monotonic()-start
    try:
        collect(("category","gallery"))
        # Prefer exact title matches before broadening to related categories.
        if len(results)<count and time.monotonic()<deadline and not cancel.is_set():
            collect(("article","search","openverse"))
        if len(results)<count and time.monotonic()<deadline and not cancel.is_set():
            alias=_commons_subject(topic)
            if alias and not cancel.is_set() and time.monotonic()<deadline:
                collect(("category","gallery"),alias)
    finally:pool.shutdown(wait=False,cancel_futures=True)
    return [] if cancel.is_set() else [m for _,m in sorted(results,key=lambda pair:pair[0])]

def preview(home,key):
    if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{64}',key):return {}
    try:
        p=folder(home)/(key+'.jpg')
        if p.is_symlink() or p.stat().st_size>500000:return {}
        b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()==key and b.startswith(b'\xff\xd8'):
            return dict(jpg=base64.b64encode(b).decode('ascii'))
    except (ValueError,OSError):pass
    return {}
