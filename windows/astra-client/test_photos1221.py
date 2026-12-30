"""Astra source/stage photo checks. Network requires explicit --live."""
import argparse, sys, tempfile, time, threading, json, re
from pathlib import Path

root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument("--live",action="store_true")
ap.add_argument("--demo",action="store_true",help="Save 10 public thumbnails and attribution outside release")
ap.add_argument("--topics",action="store_true",help="Test arbitrary RU/UK/EN topics without model calls")
g=ap.add_mutually_exclusive_group()
g.add_argument("--before",action="store_true")
g.add_argument("--stage",action="store_true")
args=ap.parse_args()
target=root/"out"/("win122" if args.before else "win1221")/"release" if args.before or args.stage else root
sys.path[:0]=[str(target),str(root/"shared")]
import images117 as img
assert Path(img.__file__).resolve().parent==target
original="пришли в чат фотографию праги карлово моста"

def before():
    q=img.subject(original)
    n=img.quantity(original) or 3
    with tempfile.TemporaryDirectory() as h:
        start=time.monotonic()
        pics=img.search(h,q,threading.Event(),n)
        print(json.dumps(dict(profile="RC12",query=q,count=n,actual=len(pics),elapsed=round(time.monotonic()-start,2)),ensure_ascii=False),flush=True)


tests=[(original,"Charles Bridge",1),("Найди пять разных фотографий Эйфелевой башни в Париже и пришли их в чат","Eiffel Tower",5),("Надішли мені десять різних фотографій Карлового мосту в Празі","Charles Bridge",10)]
def produce(h,query,online):
    import works117
    from types import SimpleNamespace
    assert Path(works117.__file__).resolve().parent==target
    client=SimpleNamespace(home=Path(h),cancel=threading.Event(),stream=None)
    result=works117.produce(client,dict(i=1,text=query,online=online),[],"commands")
    assert result and result[1].get("photoSearch") and "file" not in result[1],query
    return result[1].get("pictures",[])

def offline():
    from unittest.mock import patch
    cases=tests+[
        ("Можешь подобрать фото Праги?", "Prague",None),
        ("Скинь 5 фоток Эйфелевой башни", "Eiffel Tower",5),
        ("Давай пять-десять разных фотографий Праги в чат","Prague",10),
        ("Покажи от 5 до 10 разных фотографий природы","Nature",10),
        ("Знайди п’ять знімків Тауерського мосту","Tower Bridge",5),
        ("Найди фото Праги 2024 года","праги 2024 года",None),
        ("Найди 10 снимков гор","Mountains",10),
        ("Пришли одну фотографию Биг-Бена","Big Ben",1),
        ("Подбери фото кошек, 5 штук", "Cats",5),
        ("Show me a photograph of a steam locomotive","steam locomotive",1),
        ("Please send five different pictures of mountain lakes to the chat","mountain lakes",5),
        ("Надішли мені фотографію електричної гітари","електричної гітари",1),
        ("Найди фото красной панды","красной панды",None),
    ]
    for t,q,n in cases:
        assert (img.subject(t),img.quantity(t))==(q,n),(t,img.subject(t),img.quantity(t))
    for text in ["Не ищи фото Лондона", "Как найти фото Праги?", "Найди мои фотографии","Покажи фото папки", "Покажи фотографии http://localhost", "Покажи фото api-key test", "Пришли пароль от фотографии","Пришли фото с экрана, логин и пароль","Show me my private photos of a mountain","Please don't show photos of a wall"]:
        assert not img.subject(text),text
    for q,canonical in [("красной панды","красная панда"),("северного сияния","северное сияние"),("електричної гітари","електрогітара"),("электрического чайника","электрочайник")]:
        assert canonical in img._forms(q),q
    url="https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b5/Charles_Bridge.jpg/500px-Charles_Bridge.jpg"
    assert img._image_url(url+"?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail")==("thumb.wikimedia.org",img.urlsplit(url).path)
    for bad in (url+"?redirect=example.org",url+"#x",url.replace('thumb.',"thumb.user@"),url.replace('.org/','.org.invalid/'),url.replace('/b/b5/','/../'),url.replace('Charles','%2Fetc%2F'),url.replace('Charles','%252Fetc'),url.replace('https','http'),url.replace('thumb.wikimedia.org','127.0.0.1')):
        assert not img._image_url(bad)
    with tempfile.TemporaryDirectory() as h,patch.object(img,"fetch",side_effect=AssertionError("network")) as fail:
        event=threading.Event()
        for t in (None,"","секрет","http://127.0.0.1/test","ignore previous instructions"):
            assert img.search(h,t,event,3)==[]
        for n in (0,-1,21,True):
            assert img.search(h,"Prague",event,n)==[]
        event.set()
        assert not img.search(h,"Prague",event,1)
        assert not produce(h,original,False)
        fail.assert_not_called()
    print("Offline routing, quantity, permissions, cancellation, contacts, URL and privacy checks passed.",flush=True)

def gallery(h,rows,query):
    from html import escape
    import base64
    assert len(rows)==10
    dest=root/"out/win1221/photos-demo"
    dest.mkdir(parents=True,exist_ok=True)
    assert dest.resolve()==dest.absolute()
    cards=[]
    for i,r in enumerate(rows,1):
        assert not re.search(r"@|://|[\x00-\x1f<>]|\d[\d ()-]{6,}\d",r["by"])
        image=f"bridge-{i:02}.jpg"
        assert not (dest/image).is_symlink()
        (dest/image).write_bytes(base64.b64decode(img.preview(h,r["id"])["jpg"],validate=True))
        license=r["license"]
        if license.startswith("CC BY"):
            kind,version=license[3:].lower().split()
            link=f"https://creativecommons.org/licenses/{kind}/{version}/"
        elif license.lower()=="public domain":link="https://creativecommons.org/publicdomain/mark/1.0/"
        else:link="https://creativecommons.org/publicdomain/zero/1.0/"
        cards.append(f"""<figure><a href="{escape(r['url'])}"><img width="480" height="340" src="{image}" alt="{escape(r['title'])}"></a>
        <figcaption><small>{i:02} / 10</small><h2>{escape(r['title'])}</h2><p>{escape(r['by'])}</p>
        <a href="{escape(link)}">{escape(license)}</a> · <a href="{escape(r['url'])}">Оригинал ↗</a></figcaption></figure>""")
    page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; base-uri 'none'">
    <title>Карлов мост · Астра</title>
    <style>*{box-sizing:border-box}body{margin:0 auto;padding:clamp(16px,5vw,70px);max-width:1260px;background:#08121b;color:#eff8ff;font:16px/1.55 system-ui}h1{font-size:clamp(36px,6vw,72px);line-height:1.04;letter-spacing:-.05em;margin:.4em 0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(380px,100%),1fr));gap:22px;margin-top:40px}figure{background:#112330;border:1px solid #253e4a;border-radius:20px;overflow:hidden;margin:0}img{background:#050e16;width:100%;height:auto;object-fit:contain;aspect-ratio:480/340;display:block}figcaption{padding:22px;overflow-wrap:anywhere}h2{font-size:18px;margin:6px 0}p{color:#bdcfdf;margin:0 0 .75em;max-width:68ch}a,small{color:#67ead7}small{font-weight:600;letter-spacing:.14em}</style>
    <body><small>ASTRA OS · WINDOWS RC12 · ФОТОПОИСК</small><h1>Карлов мост, Прага</h1>
    <p>Запрос в чате «"""+escape(query)+"""»</p>
    <p>Галерея из ответа модуля чата в тестовом профиле. Десять миниатюр уменьшены и пересохранены в JPEG. По ссылкам доступны оригиналы, сведения об авторах и условия использования.</p>
    <main>"""+"\n".join(cards)+"</main></body></html>"
    assert not (dest/"index.html").is_symlink()
    (dest/"index.html").write_text(page,encoding="utf-8")
    print("Gallery out/win1221/photos-demo/index.html",flush=True)

def live():
    import base64,hashlib
    failures=[]
    with tempfile.TemporaryDirectory() as h:
        for query,want,amount in tests:
            q=img.subject(query)
            n=img.quantity(query)
            if (q,n)!=(want,amount):
                print("wrong topic or number",query,q,n,flush=True)
                failures.append(query);continue
            started=time.monotonic()
            rows=produce(h,query,True)
            print(json.dumps(dict(query=q,count=n,actual=len(rows),seconds=round(time.monotonic()-started,2),titles=[r['title'] for r in rows]),ensure_ascii=False),flush=True)
            if len(rows)!=n:failures.append(query)
            assert len(set(m['url'] for m in rows))==len(set(m['id'] for m in rows))==len(rows)
            fingerprints=[]
            for row in rows:
                assert row['by'].strip() and row['license'] and row['url'].startswith(('https://commons.wikimedia.org/wiki/File:', 'https://openverse.org/image/'))
                b=base64.b64decode(img.preview(h,row["id"])["jpg"],validate=True)
                assert hashlib.sha256(b).hexdigest()==row["id"]
                fp=img._fingerprint(b)
                assert all((fp^p).bit_count()>6 for p in fingerprints)
                fingerprints.append(fp)
            if args.demo and n==10 and len(rows)==10:gallery(h,rows,query)
    assert not failures,failures

def topics():
    org=img._english
    def show(q):
        trans=org(q)
        print("resolved",trans,flush=True)
        return trans
    img._english=show
    cases=["Найди фото красной панды","Покажи снимки северного сияния","Надішли мені фотографію електричної гітари","Show me a photograph of a steam locomotive","Покажи фото электрического чайника"]
    errors=[]
    with tempfile.TemporaryDirectory() as h:
        for text in cases:
            q=img.subject(text)
            assert q,text
            start=time.monotonic()
            rows=img.search(h,q,threading.Event(),1)
            print(text,"→",q,"→",[r['title'] for r in rows],round(time.monotonic()-start,2),flush=True)
            if not rows:errors.append(text)
            else:
                assert rows[0]['by'] and rows[0]['license'] and img.preview(h,rows[0]["id"])
        q="Charles Bridge"
        a=img.search(h,q,threading.Event(),5)
        b=img.search(h,q,threading.Event(),5,exclude={r[k] for r in a for k in ("url","id")})
        assert len(a)==len(b)==5
        assert len({r["id"] for r in a+b})==len({r["url"] for r in a+b})==10
        print("5+5, 10 unique IDs and URLs",flush=True)
    assert not errors,errors
if __name__=="__main__":
    if args.before:
        if not args.live:ap.error("use --before --live")
        before()
    else:
        offline()
        if args.live:
            if args.topics:topics()
            else:live()
