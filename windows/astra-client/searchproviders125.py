"""Brave Search BYOK. POST only, no redirects, no secrets in URLs/errors.

https://api-dashboard.search.brave.com/api-reference/web/search/post
https://api-dashboard.search.brave.com/documentation/pricing
https://api-dashboard.search.brave.com/documentation/resources/help-feedback
https://api-dashboard.search.brave.com/documentation/guides/rate-limiting
"""
import http.client
import json
import re
import ssl
import time


PROVIDERS={
    "brave":dict(name="Brave Search",kind="search",model="Web Search",account=False,
                 url="https://api-dashboard.search.brave.com/app/keys",
                 quota="Проверь месячные кредиты и тариф в кабинете. Возможна проверка карты. "
                       "Проверка ключа расходует один запрос."),
}
HOST="api.search.brave.com"
PATH="/res/v1/web/search"
URL="https://"+HOST+PATH


def request(key,topic,*,count=6):
    if (not isinstance(key,str) or not re.fullmatch(r"[a-zA-Z0-9._~-]{12,256}",key)
            or key.startswith(("tvly-","sk-","hf_","gsk_","AIza","nvapi-","csk-","github_pat_","ghp_"))):
        raise ValueError("Проверь формат ключа Brave Search.")
    if not isinstance(topic,str) or key in topic or not 1<=len(topic)<=350 or not 1<=len(topic.split())<=75:
        raise ValueError("Проверь поисковый запрос.")
    return ({"X-Subscription-Token":key,"Content-Type":"application/json","Accept":"application/json"},
            json.dumps(dict(q=topic,count=count,country="ALL",safesearch="strict",text_decorations=False)))


def _number(res,field,index=0):
    try:
        s=res.getheader(field,"").split(",")[index].strip()
        if isinstance(s,str) and s.isdecimal() and len(s)<=10:return int(s)
    except (AttributeError,IndexError,TypeError):
        pass


def limits(res):
    """Return sanitized reason and reset seconds. A monthly limit of 0 means unmetered."""
    status=res.status
    code=""
    if status in (402,422,429):
        try:
            data=res.read(8193)
            if len(data)<=8192:code=json.loads(data)["error"]["code"]
        except Exception:
            pass
    if status in (401,403) or code in ("SUBSCRIPTION_TOKEN_INVALID","SUBSCRIPTION_TOKEN_MISSING"):
        return "invalid_key",None
    if status==402 or code=="CREDIT_EXHAUSTED":return "quota_exhausted",None
    monthly=(_number(res,"X-RateLimit-Limit",1) or 0)>0 and _number(res,"X-RateLimit-Remaining",1)==0
    if code=="QUOTA_LIMITED" or (monthly and status in (200,429)):
        return "quota_exhausted",_number(res,"X-RateLimit-Reset",1)
    if status==429 or (status==200 and _number(res,"X-RateLimit-Remaining")==0):
        return "rate_limited",_number(res,"X-RateLimit-Reset") or _number(res,"Retry-After")
    return "",None


def results(text):
    raw=json.loads(text)
    if not isinstance(raw,dict) or "error" in raw or not ("web" in raw or raw.get("type")=="search"):
        raise ValueError("Некорректный ответ поиска.")
    rows=(raw.get("web") or {}).get("results",[])
    if not isinstance(rows,list):raise ValueError("Некорректный список ссылок.")
    return rows


def check(slot,key):
    """One explicit, non-personal, billable probe. No fallback or implicit retry."""
    if slot!="brave":return False,"Неизвестный сервис поиска."
    try:headers,body=request(key,"example.com",count=1)
    except ValueError:return False,"Проверь формат ключа Brave Search."
    try:
        import knowledge
        deadline=time.monotonic()+8
        conn=http.client.HTTPSConnection(HOST,context=ssl.create_default_context(),timeout=8)
        conn._create_connection=knowledge._connect
        try:
            conn.request("POST",PATH,body=body,headers=headers)
            with conn.getresponse() as res:
                reason,_=limits(res)
                if res.status!=200:
                    why={"invalid_key":"Ключ или права не приняты.","quota_exhausted":"Кредиты или квота исчерпаны.",
                         "rate_limited":"Достигнут лимит частоты."}
                    return False,"Brave Search · HTTP %d. "%res.status+why.get(reason,"Проверка не удалась.")
                if res.getheader("Content-Type","").split(";")[0].strip().lower()!="application/json":
                    return False,"Brave Search не подтвердил поиск."
                data=bytearray()
                while len(data)<=512000:
                    remaining=deadline-time.monotonic()
                    if remaining<=0:raise TimeoutError()
                    if conn.sock:conn.sock.settimeout(remaining)
                    chunk=res.read1(65536)
                    if not chunk:break
                    data.extend(chunk)
                if len(data)<=512000 and any(isinstance(row,dict) and row.get("url") for row in results(data)):
                    suffix={"quota_exhausted":" Месячная квота исчерпана.",
                            "rate_limited":" Достигнут лимит частоты."}.get(reason,"")
                    return True,"Brave Search подтвердил один тестовый поиск."+suffix
        finally:
            conn.close()
    except TimeoutError:return False,"Brave Search · таймаут. Запрос мог израсходовать квоту."
    except Exception:pass
    return False,"Brave Search не подтвердил результат. Запрос мог израсходовать квоту."
