"""Public video metadata only. No stream extraction, automatic playback or login."""
import json
import re
import time
from urllib.parse import quote,unquote,urlsplit

import research113 as lookup

RT="https://www.rottentomatoes.com"
YT="https://www.youtube.com"
NASA="https://images.nasa.gov/details/"
_MOVIE=re.compile(r"\b(?:кин[оа]|кинофильм\w*|фильм\w*|фільм\w*|ужастик\w*|хоррор\w*|ужасы|жахи|movies?|films?)\b",re.I)
_VIDEO=re.compile(r"\b(?:видеоролик\w*|видео|відео|ролик\w*|ютуб\w*|ютюб\w*|youtube|videos?|трейлер\w*)\b",re.I)
_FIND=re.compile(r"\b(?:выбери|знайди|покажи|пришли|пошукай|хочу|порекомендуй|порадь|присылай|посмотреть|подбери|поищи|найди|предложи|порекомендуй|посоветуй|скинь|дай|анализ\w*|проанализируй|подборк\w*|лучши\w*|топ|подивитися|рейтинг\w*|find|recommend|top|show|best)\b",re.I)
_UI=re.compile(r"\b(?:вкладк\w*|скачай|сохрани|сгенерир\w*|документ\w*|файл\w*|статью|статтю|скриншот\w*|перемотай|пауз\w*|продолжи|следующ\w*|на весь экран|громк\w*|тише|запиши)\b",re.I)
_GENRES=(
    ("horror",r"ужас|ужастик|хоррор|жах|страшн|horror"),
    ("comedy",r"комеди|комеді|comedy"),
    ("thriller",r"триллер|трилер|thriller"),
    ("sci_fi",r"фантасти|фантастик|science fiction|sci.fi"),
    ("animation",r"мультфильм|анімаці|анимаци|animation"),
    ("documentary",r"документальн|documentary"),
    ("action",r"боевик|бойовик|action"),("drama",r"драм|drama"),
    ("romance",r"романтич|мелодрам|romance"),
)

def intent(text):
    if not isinstance(text,str) or len(text)>350 or _UI.search(text) or lookup.no_search(text):return False
    return bool((_MOVIE.search(text) or _VIDEO.search(text)) and
                (_FIND.search(text) or re.match(r"\s*(?:фильм\w*|фільм\w*|видео|відео|ютуб|ролик\w*|трейлер\w*|videos?|movies?)\b",text,re.I)))

def allow_url(url):
    if not isinstance(url,str) or len(url)>410:return False
    if re.fullmatch(r"https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}",url):return True
    if re.fullmatch(r"https://www\.rottentomatoes\.com/m/[A-Za-z0-9_-]{1,160}",url):return True
    if url.startswith(NASA):
        part=url[len(NASA):]
        return bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_() -]{1,170}",unquote(part))
                    and quote(unquote(part),safe="")==part)
    return False

def _clean(value,n=130):
    if not isinstance(value,str):return ""
    value=" ".join(value.split())
    if not lookup._safe_content(value) or lookup.privacy_rule(value):return ""
    return value[:n].rstrip()

def _topic(text):
    quoted=re.search(r'[«“"]([^»”"]{2,110})[»”"]',text)
    if quoted:return quoted[1]
    query=re.sub(r"(?i)\b(?:на|из|в|з|у)\s+(?:ютуб\w*|youtube|ютюб\w*|интернете|сети|чате|чат)\b"," ",text)
    query=_FIND.sub(" ",_VIDEO.sub(" ",_MOVIE.sub(" ",query)))
    query=re.sub(r"(?i)\b(?:астра|мне|мені|пожалуйста|будь ласка|на вечер|на вечір|с рейтингом|по рейтингу|официальны\w*|интересны\w*|ссылк\w*|доступны\w*|новы\w*|свежи\w*|please|the best|about|for|some|me)\b"," ",query)
    query=" ".join(query.split()).strip(" ,.!?—-")
    query=re.sub(r"(?i)^(?:(?:в|о|об|про|на|по теме|из|до|і|и|с|з|of|for)\s+|\d{1,2}\s+)+","",query)
    return query[:125]

def _genre(text):
    return next((g for g,rx in _GENRES if re.search(rx,text,re.I)),"")

def _jsonld(raw):
    for data in re.findall(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',raw,re.S|re.I):
        try:obj=json.loads(data)
        except (ValueError,RecursionError):continue
        if isinstance(obj,dict):yield obj

def _score(row):
    rating=row.get("aggregateRating") or {}
    if (rating.get("name")!="Tomatometer" or str(rating.get("bestRating"))!="100"
        or not re.fullmatch(r"\d{1,3}",str(rating.get("ratingValue")))):return None
    value=int(rating["ratingValue"])
    count=int(rating.get("reviewCount") or 0)
    if value>100 or count<=0:return None
    return value,count

def _movie_links(text):
    genre=_genre(text)
    requested=re.search(r"\b(?:19|20)\d{2}\b",text)
    year=requested[0] if requested else ""
    query=_topic(text)
    named=bool(re.search(r'[«“"]',text)) or not genre and bool(query and not query.isdecimal())
    if named:
        raw=lookup.web.fetch(RT+"/search?search="+quote(query,safe=""))
        links=re.findall(r'href="(https://www\.rottentomatoes\.com/m/[a-zA-Z0-9_-]+)"',raw)
        return [(u,year,"",query) for u in list(dict.fromkeys(links))[:4] if allow_url(u)]
    raw=lookup.web.fetch(RT+"/browse/movies_at_home"+("/genres:"+genre if genre else ""))
    candidates={}
    for ld in _jsonld(raw):
        items=ld.get("itemListElement",{})
        for item in (items.get("itemListElement",[]) if isinstance(items,dict) else items):
            if item.get("@type")!="Movie" or year and item.get("dateCreated")!=year:continue
            url=item.get("url","")
            if not url.startswith(RT+"/m/") or not allow_url(url):continue
            candidates[url]=_score(item) or (-1,0)
    return [(u,year,genre,"") for u in sorted(candidates,key=candidates.get,reverse=True)[:6]]

def _movie(url,year,genre,query):
    if not allow_url(url) or not url.startswith(RT+"/m/"):return
    raw=lookup.web.fetch(url)
    for row in _jsonld(raw):
        if row.get("@type")!="Movie" or row.get("url")!=url:continue
        name=_clean(row.get("name"))
        date=str(row.get("dateCreated",""))[:4]
        genres=_clean(", ".join(row.get("genre") or []),90)
        if not name or not re.fullmatch(r"(?:19|20)\d\d",date) or year and date!=year:continue
        if genre and genre.replace("_","") not in re.sub("[^a-z]","",genres.lower()):continue
        if query and not lookup._terms(query)&lookup._terms(name) and query.lower() not in name.lower():continue
        score=_score(row)
        director=_clean(", ".join(d.get("name","") for d in row.get("director",[])[:2]),85)
        description=" · ".join(filter(None,[genres,"Режиссёр "+director if director else "",
                        str(score[1])+" рецензий" if score else ""]))
        return dict(kind="movie",title=name.removesuffix(" ("+date+")"),url=url,year=date,
                    source="Rotten Tomatoes",rating=(str(score[0])+"%") if score else "",
                    ratingSource="Tomatometer" if score else "",duration="",description=description)

def _video_ids(query):
    raw=lookup.web.fetch(YT+"/results?search_query="+quote(query,safe=""))
    # Read JSON as data, never evaluate scripts returned by a website.
    found=re.search(r"\bytInitialData\s*=\s*(?=\{)",raw)
    if not found:return []
    data=json.JSONDecoder().raw_decode(raw,found.end())[0]
    matches={}
    keys=lookup._terms(query)
    def scan(item):
        if len(matches)>=6:return
        if isinstance(item,list):
            for entry in item:scan(entry)
        elif isinstance(item,dict) and "videoRenderer" in item:
            row=item["videoRenderer"]
            if not any(b.get("metadataBadgeRenderer",{}).get("style")=="BADGE_STYLE_TYPE_VERIFIED" for b in row.get("ownerBadges",[])):return
            ident=row.get("videoId","")
            title=_clean("".join(t.get("text","") for t in row.get("title",{}).get("runs",[])))
            if not re.fullmatch("[a-zA-Z0-9_-]{11}",ident) or not title:return
            if keys and not keys&lookup._terms(title):return
            duration=row.get("lengthText",{}).get("simpleText","")
            if not re.fullmatch(r"(?:\d{1,3}:)?\d{1,2}:\d\d",duration):return
            matches[ident]=(ident,duration,title)
        elif isinstance(item,dict):
            for entry in item.values():scan(entry)
    scan(data.get("contents",{}))
    return list(matches.values())[:4]

def _youtube(ident,duration,title):
    url=YT+"/watch?v="+ident
    if not allow_url(url):return
    meta=json.loads(lookup.web.fetch(YT+"/oembed?url="+quote(url,safe="")+"&format=json"))
    author=_clean(meta.get("author_name"),85)
    if not author or not _clean(meta.get("title")) or meta.get("type")!="video" or meta.get("provider_name")!="YouTube":return
    return dict(kind="video",title=title,url=url,year="",source="YouTube · "+author,rating="",ratingSource="",
                duration=duration,description="Подтверждённый канал YouTube")

def _nasa(query):
    terms={r"\bмарс\w*":"Mars",r"\bлун\w*":"Moon",r"\bсолнц\w*":"Sun",r"\bкосмос\w*":"space",r"\bземл\w*":"Earth"}
    topic=next((en for rx,en in terms.items() if re.search(rx,query,re.I)),query)
    raw=lookup.web.fetch("https://images-api.nasa.gov/search?media_type=video&page_size=8&q="+quote(topic,safe=""))
    videos=[]
    for item in json.loads(raw)["collection"]["items"]:
        data=item["data"][0]
        url=NASA+quote(data["nasa_id"],safe="")
        name=_clean(data.get("title"))
        if allow_url(url) and name and data.get("media_type")=="video":
            videos.append((url,name,str(data.get("date_created",""))[:4]))
    return videos[:4]

def _nasa_detail(url,name,year):
    if not allow_url(url) or not url.startswith(NASA) or not lookup.web.fetch(url):return
    return dict(kind="video",title=name,url=url,year=year if year.isdigit() else "",source="NASA",
                rating="",ratingSource="",duration="",description="NASA Image and Video Library")

def search(text,cancel,*,online=False,timeout=10):
    if online is not True:return "Для поиска видео разреши доступ к интернету.",[]
    if cancel.is_set():return "Остановлено.",[]
    q=lookup._public(text)
    if not q or lookup.privacy_rule(text) or lookup.no_search(text):
        return "Укажи общедоступную тему без личных данных или ссылок.",[]
    movies=bool(_MOVIE.search(q) and not re.search(r"трейлер|ютуб|youtube",q,re.I))
    topic=_topic(q)
    if not movies and len(topic)<2:return "На какую тему найти видео?",[]
    nasa=not movies and re.search(r"\b(?:nasa|наса)\b",q,re.I) and not re.search(r"ютуб|youtube",q,re.I)
    discover,read,args=(_movie_links,_movie,(q,)) if movies else (_nasa,_nasa_detail,(topic,)) if nasa else (_video_ids,_youtube,(topic,))
    end=time.monotonic()+max(.01,min(12,float(timeout)))
    results=[]
    for _,rows in lookup._bounded([(discover,args)],cancel,timeout*.55):
        if cancel.is_set() or time.monotonic()>=end:break
        for i,row in lookup._bounded([(read,x) for x in rows],cancel,end-time.monotonic()):
            if row and allow_url(row["url"]):results.append((i,row))
    if cancel.is_set():return "Остановлено.",[]
    if not results:return "Не удалось подтвердить карточки по этому запросу. Уточни тему или название.",[]
    cards=[x for _,x in sorted(results)]
    if movies:
        scored=[c for c in cards if c["rating"]]
        if scored:
            scored.sort(key=lambda c:int(c["rating"].rstrip("%")),reverse=True)
            return "Фильмы по доле положительных рецензий критиков среди найденных карточек Rotten Tomatoes. Доступность просмотра зависит от региона и сервиса.",scored[:5]
        return "Нашла карточки фильмов. Подтверждённых оценок критиков нет.",cards[:5]
    return "Проверила карточки видео. Нажми на название, чтобы открыть ролик на сайте.",cards[:4]
