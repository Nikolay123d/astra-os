"""Explicit, read-only Wikimedia Commons image search. Nothing from a web page is executable."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlencode, urlsplit
from pathlib import Path
import base64, hashlib, http.client, io, json, os, re, secrets, time
import knowledge as web

_MEDIA=r"(?:картин(?:к\w*|ок)|фото(?:граф\w*)?|зображен\w*|изображени\w*|світлин\w*|сним(?:к\w*|ок)|знім(?:к\w*|ок))"
_COUNTS={word:n for n,row in enumerate(("ноль нуль","одну один одне одно","два две дві пару","три","четыре чотири","пять п'ять","шесть шість","семь сім","восемь вісім","девять дев'ять","десять","одиннадцать одинадцять","двенадцать дванадцять","тринадцать тринадцять","четырнадцать чотирнадцять","пятнадцать п'ятнадцять","шестнадцать шістнадцять","семнадцать сімнадцять","восемнадцать вісімнадцять","девятнадцать дев'ятнадцять","двадцать двадцять")) for word in row.split()}
_AMOUNT=r"(?:\d{1,4}|"+"|".join(_COUNTS)+")"
_COUNT=re.compile(r"\b("+_AMOUNT+r")\b(?=\s+(?:(?:разн|красив|хорош|нов|лучш|якісн|різн)\w*\s+){0,2}"+_MEDIA+r"\b|\s+(?:шт(?:ук\w*)?|штук\w*)\b)|\b"+_MEDIA+r"\s*(?:[—:-]\s*|в количестве\s+|по\s+)?("+_AMOUNT+r")\s*(?=$|[,!.]|в чат|у чат)",re.I)

def _quantity(text):
    cleaned=text.casefold().replace("’","'")
    match=_COUNT.search(cleaned)
    if not match:return None,cleaned
    i=1 if match[1] else 2
    value=match[i]
    return (_COUNTS[value] if value in _COUNTS else int(value)),cleaned[:match.start(i)]+" "+cleaned[match.end(i):]

def quantity(text):return _quantity(text)[0]

def subject(text):
    if not isinstance(text,str) or len(text)>300:return None
    _,t=_quantity(text.strip().rstrip('?!.,'))
    t=re.sub(r'^(?:(?:астра|astra)[,!: ]+)?(?:(?:можешь|можеш|нужно|треба|хочу|прошу|мне надо|мені треба)\s+)?(?:найти|подобрать|знайти|підшукати|підібрати)\b','найди',t,flags=re.I)
    t=re.sub(r"\b(?:картинок|снимок|снимков|знімок|знімків|зображень)\b","фото",t)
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
    t=re.sub(r'^(?:(?:на тему|для|с видом на|с|з|про|о|из|и|та|красив\w*|хорош\w*|лучш\w*)\s+)+','',' '.join(t.strip(' ,.:—-').split()),flags=re.I)
    t=re.sub(r'\s+(?:и|та)\s*$','',t).strip(" .,-")
    if not web.public_topic(t) or len(t)>100 or re.search(r'телефон|адрес|мои|парол|секрет|токен|[^\w ,’\'-]',t,re.I):return ''
    return re.sub(r'\b(?:праги|прага|прагу|праге|празі)\b','Prague',t,flags=re.I)

def fetch(host,path,limit,seconds=4):
    conn=http.client.HTTPSConnection(host,timeout=seconds)
    conn._create_connection=web._connect
    try:
        conn.request("GET",path,headers={"User-Agent":"AstraOS/1.1.1 (https://github.com/Nikolay123d/astra-os)"})
        with conn.getresponse() as r:
            if r.status!=200:raise ValueError("HTTP")
            b=r.read(limit+1)
            if len(b)>limit:raise ValueError("size")
            return b
    finally:conn.close()

def _thumb(item,cancel):
    if cancel.is_set():return
    if "id" in item:
        key=item['id']
        if not re.fullmatch(r'[a-f0-9-]{36}',key) or item.get("mature") is not False:return
        if item['license'] not in ('cc0','by','by-sa') or not re.fullmatch(r'[1-4]\.0',item['license_version']):return
        label=web.plain(item.get('title'))[:95] or 'Openverse'
        by=web.plain(item.get("creator"))
        if not by or len(by)>150 or re.search(r'@|://|[<>]|\d{8}',by+label):return
        href="https://openverse.org/image/"+key
        data=fetch('api.openverse.org','/v1/images/'+key+'/thumb/',1600000)
        return scaled(data,label,href,by,'CC '+item['license'].upper()+' '+item['license_version'])
    info=item['imageinfo'][0]
    meta=info['extmetadata']
    def field(name):return web.plain(meta.get(name,{}).get('value',''))
    license_name=field("LicenseShortName")
    if not re.fullmatch(r'CC (?:BY(?:-SA)? [1-4]\.0|0)|CC0(?: 1\.0)?|Public domain',license_name,re.I):return
    author=field("Artist")
    if not author or len(author)>180 or any(k in author for k in ['@','://','<','>']):return
    u=urlsplit(info['thumburl'])
    if u.scheme!='https' or u.netloc!='upload.wikimedia.org' or not re.fullmatch(r'/wikipedia/commons/thumb/[\w./%~(),!+&$@\'-]+\.(?:jpg|jpeg|png)',u.path,re.I):return
    if '..' in u.path or u.query or u.fragment:return
    href=info['descriptionurl']
    if not web.safe_url(href) or not href.startswith("https://commons.wikimedia.org/wiki/File:"):return
    from PIL import Image
    if cancel.is_set():return
    b=fetch("upload.wikimedia.org",u.path,1_600_000)
    return scaled(b,item['title'].removeprefix('File:')[:95],href,author,license_name)

def scaled(b,title,href,author,license_name):
    from PIL import Image
    with Image.open(io.BytesIO(b),formats=['JPEG','PNG']) as im:
        if im.width*im.height>2500000 or min(im.size)<80:return
        im.thumbnail((480,340))
        stream=io.BytesIO()
        im.convert("RGB").save(stream,'JPEG',quality=84)
    body=stream.getvalue()
    return dict(title=title,url=href,by=author,license=license_name),body

def folder(home):
    p=Path(home)/'Commons117'
    if p.resolve()!=p.absolute():raise ValueError()
    return p

def search(home,q,cancel,count=3):
    if not q or not web.public_topic(q) or cancel.is_set() or not 1<=count<=20:return []
    size=min(40,max(7,count*2+1))
    params=dict(action='query',generator='search',gsrsearch=q,gsrnamespace=6,gsrlimit=max(10,size),prop='imageinfo',
                iiprop='url|extmetadata',iiextmetadatafilter='Artist|LicenseShortName',iiurlwidth=500,format='json')
    try:
        try:
            order=json.loads(fetch('api.openverse.org','/v1/images/?'+urlencode(dict(q=q,page_size=size,license='cc0,by,by-sa',mature='false')),650000))['results'][:size]
        except Exception:order=[]
        if len(order)<count and not cancel.is_set():
            try:
                rows=json.loads(fetch('commons.wikimedia.org','/w/api.php?'+urlencode(params),700000))['query']['pages']
                order.extend(sorted(rows.values(),key=lambda x:x.get('index',99)))
            except Exception:pass
        cache=folder(home);cache.mkdir(exist_ok=True)
        for f in sorted(cache.glob('*.jpg'),key=lambda f:f.stat().st_mtime,reverse=True)[57:]:
            if re.fullmatch('[a-f0-9]{64}.jpg',f.name) and not f.is_symlink():f.unlink()
    except Exception:return []
    results=[]
    pool=ThreadPoolExecutor(3)
    jobs={pool.submit(_thumb,r,cancel):i for i,r in enumerate(order)}
    try:
        for fut in as_completed(jobs,timeout=8+min(count,12)):
            if cancel.is_set():return []
            try:
                pair=fut.result()
                if not pair:continue
                meta,body=pair
                key=hashlib.sha256(body).hexdigest()
                if any(m['id']==key for _,m in results):continue
                path=cache/(key+'.jpg')
                if not path.exists():
                    with path.open('xb') as f:f.write(body)
                results.append((jobs[fut],dict(meta,id=key)))
                if len(results)>=count:break
            except Exception:continue
    except TimeoutError:pass
    finally:pool.shutdown(wait=False,cancel_futures=True)
    return [m for _,m in sorted(results)]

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
