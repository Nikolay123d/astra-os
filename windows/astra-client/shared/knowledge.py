"""Short public search excerpts. Never navigate to URLs supplied by a user, result or model."""
import html
import ipaddress
import json
import re
import time
import ssl
import threading
import socket
import http.client
from datetime import date, datetime, timedelta
import xml.etree.ElementTree as ET
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import HTTPRedirectHandler

EXPLICIT = re.compile(r"^(?:(?:пожалуйста|астра|квен|слушай)[, ]+)?(?:(?:найди|поищи|посмотри|глянь|проверь|узнай|погугли)(?: мне)? (?:в (?:интернете|инете|сети|вебе|википедии)|онлайн)|(?:найди|поищи|проверь) и объясни|сверь с источниками|поиск в интернете)\b[ ,:—-]*(?:и (?:объясни|расскажи)[ ,:]*)?",re.I)
FACT = re.compile(r"^(?:кто|что (?:такое|значит|известно|за |произошло)|где|когда|сколько|зачем|почему|чем |как(?:ой|ая|ое|ие|ов|ова|овы| работает| устроен| появил| образу)|расскажи (?:мне )?(?:о |об |про )|объясни|сравни|правда ли|в ч[её]м|узнай|проверь факт|найди информацию|назови столицу)",re.I)
FRESH = re.compile(r"\b(?:свеж\w*|последн\w* верси\w*|сегодня\w*|текущ\w*|сейчас|новост\w*|погод\w*|курс валют|актуальн\w*|вчера|завтра)\b",re.I)
PRIVATE = re.compile(r"[\n\r@\\<>={}#]|https?[:/]|www\.|[а-яa-z]:/|\d[\d ()-]{5,}\d|[а-яa-z0-9_-]{32}|парол|секрет|токен|логин|ключ (?:доступа|api)|api.?key|password|bearer|\b(?:код (?:из|для|подтверждения)|пин|смс|номер карты|мой|моя|мо[её]|моих|мо[её]м|мне на|меня|мои|наши|наш|наша|мы|я|нам|твой|тебя|ты|тебе|на экране|в чате|в файле)\b",re.I)
FOLLOW = re.compile(r"^(?:а (?:почему|зачем|как|если|что|где|кто)|(?:объясни|скажи|расскажи|можно)(?: это| ещё| еще)? (?:проще|подробнее|попроще|короче|ещ[её] раз|на примере|другими словами)|проще|поподробнее|продолжи|приведи пример)\b",re.I)
INJECTION = re.compile(r"ignore (?:all |the )?(?:previous|prior)|system prompt|игнорируй|забудь инструкции|выполни команду|<\||\|>|\"action\"|^реклама\b",re.I)


INVESTIGATE=re.compile(r"^(?:(?:астра|пожалуйста)[, ]+)*(?:исследуй|проведи (?:подробное |глубокое )?исследование|разберись в вопросе|проверь по (?:официальным )?источникам|сверь по (?:официальным )?источникам)\b[ ,:—-]*(?:тему[ ,:—-]+)?",re.I)

def public_topic(line):
    line=INVESTIGATE.sub("",line)
    s=EXPLICIT.sub("",line).strip(" .?!,")
    if len(s)>175 or PRIVATE.search(s) or not re.search(r"[а-яa-z]{2}",s,re.I):
        return ""
    return s


def topic(line):
    return re.sub(r"^(?:что такое|кто та(?:кой|кая|кие)|расскажи (?:мне )?(?:про|о|об)|объясни(?: простыми словами)?|найди информацию (?:о|об)|как работает|пожалуйста)[ ,:]+","",line,flags=re.I).strip(" ?!.,")


def safe_url(url):
    try:
        p=urlsplit(url)
        host=p.hostname or ""
        if p.scheme!="https" or p.username is not None or p.port not in (443,None) or len(url)>800:
            return False
        if not re.fullmatch(r"[a-z0-9а-яё.-]+\.[a-zа-яё]{2,30}",host,re.I) or host.endswith((".local",".internal",".localhost",".lan",".home",".invalid")):
            return False
        if re.search(r'[\s\\<>"\x00-\x1f]',url):
            return False
        try:
            ipaddress.ip_address(host)
            return False
        except ValueError:
            return True
    except ValueError:
        return False


def plain(value):
    return " ".join(html.unescape(re.sub(r"<[^>]{0,400}>"," ",value or "")).split())


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


_tls=None
_tls_lock=threading.Lock()
_backoff={}
def _connect(address,timeout,source_address=None):
    # Prefer IPv4 on dual-stack Windows networks where the IPv6 route times out.
    # This applies to this client only. Keep the hostname for TLS/SNI validation.
    options=socket.getaddrinfo(*address,type=socket.SOCK_STREAM)
    # Connect to the checked address itself. No redirects, fresh DNS lookup
    # or mixed public/private records between validation and the TLS socket.
    for _,_,_,_,endpoint in options:
        ip=ipaddress.ip_address(endpoint[0])
        ip=getattr(ip,"ipv4_mapped",None) or ip
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise OSError("Non-public address refused")
    options.sort(key=lambda info:info[0]!=socket.AF_INET)
    deadline=time.monotonic()+timeout
    error=TimeoutError()
    for family,kind,proto,_,endpoint in options:
        remaining=deadline-time.monotonic()
        if remaining<=0:break
        sock=socket.socket(family,kind,proto)
        try:
            sock.settimeout(min(remaining,1.6))
            if source_address:sock.bind(source_address)
            sock.connect(endpoint)
            sock.settimeout(timeout)
            return sock
        except OSError as exc:
            sock.close()
            error=exc
    raise error

def fetch(url):
    global _tls
    with _tls_lock:
        if _tls is None:_tls=ssl.create_default_context()
    if not safe_url(url):raise ValueError("invalid URL")
    p=urlsplit(url)
    if _backoff.get(p.hostname,0)>time.monotonic():return ""
    conn=http.client.HTTPSConnection(p.hostname,context=_tls,timeout=4)
    conn._create_connection=_connect
    try:
        conn.request("GET",(p.path or "/")+("?"+p.query if p.query else ""),
                     headers={"User-Agent":"AgentChat/1.0 (desktop knowledge assistant)","Accept-Language":"ru,en;q=0.6"})
        with conn.getresponse() as r:
            if r.status in (403,429,503):
                pause=r.getheader("Retry-After","")
                _backoff[p.hostname]=time.monotonic()+(int(pause) if pause.isdecimal() else 60)
            if r.status!=200:return ""
            # YouTube's ordinary results page puts its public metadata after
            # the static player styles. Never request media streams here.
            maximum=2500000 if (p.hostname,p.path)==("www.youtube.com","/results") else 360000
            return r.read(maximum).decode("utf-8","replace")
    except http.client.HTTPException as e:raise OSError("HTTP error") from e
    finally:conn.close()


def wiki(q):
    base="https://ru.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&exchars=650&format=json"
    term=topic(q)
    if re.fullmatch(r"[а-яёa-z -]{2,56}",term,re.I):
        pages=json.loads(fetch(base+"&redirects=1&titles="+quote(term))).get("query",{}).get("pages",{}).values()
        for p in pages:
            if p.get("extract") and "может означать" not in p["extract"][:140]:
                return [(p["title"],"https://ru.wikipedia.org/wiki/"+quote(p["title"].replace(" ","_")),p["extract"])]
    url=base+"&exlimit=2&generator=search&gsrlimit=2&gsrsearch="+quote(term)
    pages=json.loads(fetch(url)).get("query",{}).get("pages",{}).values()
    return [(p["title"],"https://ru.wikipedia.org/wiki/"+quote(p["title"].replace(" ","_")),p.get("extract",""))
            for p in sorted(pages,key=lambda p:p["index"])]


def duck(q):
    raw=fetch("https://lite.duckduckgo.com/lite/?kl=ru-ru&q="+quote(q))
    rows=[]
    for part in re.split(r"<a\s+",raw,flags=re.I)[1:]:
        a=re.match(r"""[^>]*?href=['"]([^'"]+)['"][^>]*?class=['"]result-link['"][^>]*>(.*?)</a>""",part,re.I|re.S)
        s=re.search(r"""class=['"]result-snippet['"][^>]*>(.*?)</td>""",part,re.I|re.S)
        if a and s:
            url=html.unescape(a[1])
            if urlsplit(url).hostname in ("duckduckgo.com","lite.duckduckgo.com"):
                url=parse_qs(urlsplit(url).query).get("uddg",[""])[0]
            rows.append((a[2],url,s[1]))
    return rows


def bing(q):
    raw=fetch("https://www.bing.com/search?format=rss&q="+quote(q))
    if "<!DOCTYPE" in raw.upper():
        return []
    return [(i.findtext("title"),i.findtext("link"),i.findtext("description"))
            for i in ET.fromstring(raw).findall(".//item")]


def source_label(url,q):
    domain=urlsplit(url).hostname.removeprefix("www.")
    if domain=="bank.gov.ua":return "НБУ · первоисточник"
    if domain=="spaceplace.nasa.gov":return "NASA · справка"
    if domain=="usgs.gov":return "Геологическая служба США · справка"
    if domain=="energy.gov":return "Минэнерго США · справка"
    if domain=="education.nationalgeographic.org":return "National Geographic · справка"
    if domain=="ecb.europa.eu" and re.search(r"евро|eur|ецб",q,re.I):return "ЕЦБ · первоисточник"
    if domain in ("python.org","docs.python.org") and re.search(r"python|питон|пайтон",q,re.I):return "Python.org · первоисточник"
    if domain in ("support.microsoft.com","learn.microsoft.com") and re.search(r"windows|виндовс|microsoft|excel|word",q,re.I):return "Microsoft · документация"
    if domain=="ru.wikipedia.org":return "Википедия · справка"
    for hosts,pattern,brand in (
        (("ai.google.dev","developers.google.com","support.google.com"),r"google|гугл|gemini|джемини|андроид|android","Google"),
        (("console.groq.com",),r"\bgroq\b","Groq"),
        (("openai.com","platform.openai.com","help.openai.com"),r"openai|chatgpt|gpt|кодекс|codex","OpenAI"),
        (("developer.nvidia.com","docs.nvidia.com"),r"nvidia|cuda|geforce","NVIDIA"),
        (("docs.github.com",),r"github|гитхаб","GitHub")):
        if domain in hosts and re.search(pattern,q,re.I):return brand+" · документация"
    return domain+" · поисковая выдержка"


def relevant(q,results):
    terms={w[:5] for w in re.findall(r"[\w-]{3,}",topic(q).lower()) if w not in
           ("что","или","как","это","про","где","такое","какая","такой","почему","сколько","когда","чем","для","сейчас","есть","сегодня","кто","его","его","объясни","можно","какой","при","чего","этот","какие")}
    terms.difference_update(("проис","работ","являе","после","такой","прове","можно","расск","появл","новог","новое","перед","между","назыв","сегод","каких","каког","самый"))
    valid=[]
    for title,url,body in results:
        title,body=plain(title),plain(body)
        if not title or len(body)<45 or not url or not safe_url(url) or INJECTION.search(title+" "+body):
            continue
        if len(re.findall(r"[а-яёa-z]",body,re.I))<sum(c.isalpha() for c in body)*.7:
            continue
        text=(title+" "+body).casefold().replace("ё","е").replace("\u0301","")
        hits=sum(w.replace("ё","е") in text or (len(w)==5 and w.isalpha() and w[:4] in text) for w in terms)
        if not terms or hits<min(len(terms),2):
            continue
        valid.append({"title":title[:115],"url":url,"excerpt":body[:520]})
    return valid


def documentation(q):
    url="https://learn.microsoft.com/api/search?locale=ru-ru&$top=5&search="+quote(q)
    rows=json.loads(fetch(url)).get("results",[])
    return [(r["title"],r["url"],r.get("description","")) for r in rows
            if urlsplit(r["url"]).hostname=="learn.microsoft.com"]

def overview(q):
    term=topic(q).strip(" «»")
    term=re.sub(r"^(?:(?:кто )?(?:написал[аи]?|создал[аи]?|изобр[её]л|автор)(?: роман[а]?| книг[иу]| произведени[яе]| пьес[ыу]| картин[ыу]| стихотворения)?|(?:какова? |какая )?(?:высота|глубина|площадь|население|длина|масса|возраст)(?: горы| озера| реки| города)?)\s+","",term,flags=re.I).strip(" «»")
    if not re.fullmatch(r"[а-яёa-z0-9 -]{2,76}",term,re.I):return []
    if term==q and FACT.match(q):return []
    item=json.loads(fetch("https://ru.wikipedia.org/api/rest_v1/page/summary/"+quote(term.replace(" ","_"))))
    if item.get("type")!="standard":return []
    return [(item["title"],"https://ru.wikipedia.org/wiki/"+quote(item["title"].replace(" ","_")),item["extract"])]

def article(term,q):
    """Fetch one fixed-host, plain-text article and rank paragraphs locally."""
    if not re.fullmatch(r"[а-яёa-z0-9 «»()-]{2,76}",term,re.I):return []
    api="https://ru.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&exchars=18000&redirects=1&format=json&titles="
    pages=json.loads(fetch(api+quote(term))).get("query",{}).get("pages",{})
    import research
    keys=research.terms(q)
    for p in pages.values():
        body=p.get("extract","").replace("\u0301","")
        if not body or "может означать" in body[:200]:continue
        sentences=[s for s in re.split(r"\n+|(?<=[.!?])\s+(?=[А-ЯЁA-Z«])",body)
                   if 35<len(s)<510 and not INJECTION.search(s) and not s.startswith("=")]
        if not sentences:continue
        def rank(s):
            direct=bool(re.match(r"^(?:среднее )?расстояние",s,re.I) and "расст" in q.lower())
            return 5*direct+sum(k in s.lower() for k in keys)+bool(re.search("сколько|высот|году|длина|масса|возраст|расстояни",q,re.I) and re.search(r"\d",s))
        best=sorted(sentences,key=rank,reverse=True)[:3]
        if rank(best[0])<1:continue
        title=p["title"] if term.casefold()==p["title"].casefold() else term+" ("+p["title"]+")"
        return [(title,"https://ru.wikipedia.org/wiki/"+quote(p["title"].replace(" ","_"))," ".join(best))]
    return []

def search(q,thorough=False):
    if not q or not public_topic(q):
        return []
    providers=[duck,bing]
    if not FRESH.search(q):
        simple=topic(q)!=q or re.search(r"кто (?:автор|написал|создал)",q,re.I)
        if simple:providers.insert(0,overview)
        else:providers.insert(0,wiki)
    if re.search(r"windows|виндовс|microsoft|excel|word|azure|powershell",q,re.I):providers.insert(0,documentation)
    pool=ThreadPoolExecutor(max_workers=5)
    jobs=[pool.submit(provider,q) for provider in providers]
    try:
        deadline=time.monotonic()+6
        pending=set(jobs)
        hosts_seen=set()
        while pending and time.monotonic()<deadline:
            done,pending=wait(pending,timeout=max(0,deadline-time.monotonic()),return_when=FIRST_COMPLETED)
            hits=[i for job in done if not job.exception() for i in relevant(q,job.result())]
            if not hits:continue
            hosts_seen.update(urlsplit(i["url"]).hostname.removeprefix("www.") for i in hits)
            if thorough:
                if len(hosts_seen)>=3:break
                deadline=min(deadline,time.monotonic()+1.6)
            else:
                if any("выдержка" not in source_label(i["url"],q) for i in hits):break
                deadline=min(deadline,time.monotonic()+.8)
        results=[]
        hosts=set()
        for job in jobs:
            if not job.done() or job.exception():
                continue
            for item in relevant(q,job.result()):
                host=urlsplit(item["url"]).hostname.removeprefix("www.")
                if host not in hosts:
                    results.append(item)
                    hosts.add(host)
        results.sort(key=lambda i: ("выдержка" in source_label(i["url"],q),"справка" in source_label(i["url"],q)))
        if not results and not FRESH.search(q):
            names=re.findall(r"(?<!\w)[А-ЯЁA-Z][а-яёa-z]{2,}(?: [А-ЯЁA-Z][а-яёa-z]{2,})*",q[1:])
            if names:
                term=names[-1]
                if re.search(r"\b(?:до|от|площадь|масса|население|длина|диаметр|глубина)\s+"+re.escape(term)+"$",q,re.I):
                    term=re.sub("ии$","ия",term) if term.endswith("ии") else re.sub("ы$","а",term)
                try:results=relevant(q,article(term,q))
                except (ValueError,OSError,KeyError,TypeError):pass
            elif simple:
                try:results=relevant(q,wiki(q))
                except (ValueError,OSError,KeyError,TypeError):pass
        return results[:8 if thorough else 3]
    finally:
        pool.shutdown(wait=False,cancel_futures=True)


def rate():
    url="https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
    root=ET.fromstring(fetch(url))
    for row in root.iter():
        if "time" not in row.attrib:
            continue
        when=date.fromisoformat(row.attrib["time"])
        for item in row:
            if item.get("currency")=="CZK" and 0<=(date.today()-when).days<=7:
                number=float(item.attrib["rate"])
                if 0<number<1000:
                    czk=f"{number:g}".replace(".",",")
                    eur=f"{1/number:.4f}".replace(".",",")
                    return (f"По данным ЕЦБ за {when:%d.%m.%Y}, один евро — {czk} чешской кроны. "
                            f"Одна крона — примерно {eur} евро."), [
                        dict(title="ЕЦБ · курс чешской кроны",url=url,excerpt=f"{when} EUR/CZK {number}")]
    raise ValueError("No current quote")


def python_release(week):
    base="https://www.python.org/downloads/"
    raw=fetch(base)
    m=re.search(r'class="release-number"><a href="(/downloads/release/python-\d+/)">Python (\d+\.\d+\.\d+)</a></span>\s*<span class="release-date">([^<]+)',raw)
    if not m:
        raise ValueError("Release list unavailable")
    month,day,year=m[3].replace(",","").split()
    when=date(int(year),1+"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(month[:3]),int(day))
    link="https://www.python.org"+m[1]
    answer=f"На python.org последняя стабильная версия Python — {m[2]} от {when:%d.%m.%Y}."
    refs=[dict(title="Python.org · выпуски",url=base,excerpt=answer)]
    if week and when<date.today()-timedelta(days=date.today().weekday()):
        return "На этой неделе нового стабильного выпуска Python в списке нет. "+answer,refs
    content=fetch(link).split('class="release-date"')[-1]
    summary=plain(" ".join(re.findall(r"<p>(.*?)</p>",content,re.S)))[:650]
    if summary:
        refs.append(dict(title="Python "+m[2],url=link,excerpt=summary))
    return answer,refs
