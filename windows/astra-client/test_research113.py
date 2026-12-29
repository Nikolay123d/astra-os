"""Public lookup dry run, plus opt-in live network tests with no account."""
from pathlib import Path
import tempfile,sys,json,time,threading,os
root=Path(__file__).resolve().parent
release=root/"out/win113/release"
sys.path.insert(0,str(release))
import research113 as r
def run():
 cancel=threading.Event()
 cases=[]
 def check(test,ok,**kw):
    cases.append(dict(test=test,status="PASS" if ok else "FAIL",**kw))
    print(cases[-1],flush=True)
 for q in ["Открой браузер","Привет","12 + 5"]:
    check("skip "+q,r.check(q,[],cancel) is None)
 for q in ["Узнай в интернете мой пароль 12345","Исследуй API_KEY=abc","Сравни счета 000123456"]:
    answer,sources,evidence=r.check(q,[],cancel)
    check("reject-sensitive",not sources and "личных" in answer)
 check("fabricated amount",not r.supported("Курс 20257 крон","Курс 25 крон"))
 check("url",not r.web.safe_url("https://127.0.0.1/admin"))
 if "--live" in sys.argv:
    for label,q in [("ECB","Курс чешской кроны к евро"),("forecast","Какая погода завтра в Праге?"),("overview","Проверь по источникам что такое фотосинтез")]:
        t=time.monotonic()
        answer,refs,excerpt=r.check(q,[],cancel) or ("",[],None)
        links=r.citations(refs)
        check(label,bool(links and answer),seconds=round(time.monotonic()-t,2),sources=[x['url'] for x in links],answer=answer[:140])
 (root/"out/win113/research.json").write_text(json.dumps(cases,indent=2,ensure_ascii=False),"utf8")
 return int(any(c["status"]=="FAIL" for c in cases))
if __name__=="__main__":sys.exit(run())

