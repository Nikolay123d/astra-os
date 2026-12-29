"""Public lookup tests in a disposable, offline-model-free Windows profile."""
import json,sys,tempfile,time,threading
from pathlib import Path
C=Path(__file__).resolve().parent
O=C/"out/win116"
R=O/"release"
sys.path.insert(0,str(R))
import research113 as r,client
assert Path(r.__file__).parent==R
tests=[]
def verify(test,passed,**details):
    row=dict(test=test,status="PASS" if passed else "FAIL",**details)
    print(row,flush=True)
    tests.append(row)
    (O/"research116.json").write_text(json.dumps(tests,ensure_ascii=False,indent=2),"utf8")

cancel=threading.Event()
for s in ('в Праге погода','погода Прага','Чехія, Прагапрогноз погоды','Прага прогноз погоды','Погода у Празі'):
    verify(s,r.city_name(s)=='Прага')
for s in ('погода в вправе','какая сегодня погода','прогноз на завтра'):
    verify(s,r.check(s,[],cancel)==(r.ASK_CITY,[],None))
for s in ('привет', 'Открой браузер','12 + 5'):
    verify(s,r.check(s,[],cancel) is None)
for s in ('Погода, пароль abcdef','Проверь по источникам мой адрес','Сравни счета 000123456'):
    a,refs,_=r.check(s,[],cancel)
    verify("private request blocked",not refs and "личных" in a)
verify("unsupported numerical assertion",not r.supported("Курс 20257 крон","Курс 25 крон"))
verify("nonpublic url",not r.web.safe_url("https://127.0.0.1/admin"))
if '--live' in sys.argv:
 with tempfile.TemporaryDirectory(dir=O,ignore_cleanup_errors=True) as home:
    c=client.Client(Path(home))
    c.handle(dict(op="commands"))
    def ask(text,online=True):
        t=time.perf_counter()
        data=c.chat(dict(i=len(tests),text=text,sid='test',online=online))
        msg=data.get('session',{}).get('messages',[{}])[-1]
        answer=msg.get('text','')
        urls=[x['url'] for x in msg.get('sources',[])]
        ok=bool(answer and urls and all(r.web.safe_url(x) for x in urls))
        if text=='Прага':ok=ok and 'Прага,' in answer and '°C' in answer
        if 'вечер' in text:ok=ok and 'вечер' in answer
        if text=='Какая погода завтра?':ok=answer==r.ASK_CITY and not urls
        if not online:ok=not urls and not answer and bool(data.get('error'))
        verify(text if online else "online permission disabled",ok,seconds=round(time.perf_counter()-t,2),hosts=[r.urlsplit(x).hostname for x in urls],excerpt=answer[:85])
    ask('Погода в Праге',False)
    for s in ('Какая погода завтра?','Прага','А сегодня?','Прага прогноз погоды','Какая погода в Праге на вечер?', 'Погода в Праге сейчас', 'Что такое квантовая запутанность','Курс чешской кроны к евро'):
        ask(s)
sys.exit(int(any(x['status']=='FAIL' for x in tests)))

