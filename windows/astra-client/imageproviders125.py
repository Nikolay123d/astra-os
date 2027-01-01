"""BYOK image adapters. No job retries, redirects, file I/O or credential logs.

Free allowances are account-level, not a guarantee of zero cost on a paid account.
https://developers.cloudflare.com/workers-ai/platform/pricing/
https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/
https://huggingface.co/docs/inference-providers/en/pricing
https://huggingface.co/docs/inference-providers/en/hub-api
https://fal.ai/models/fal-ai/flux/schnell/api
https://kb.stability.ai/knowledge-base/where-can-i-find-my-api-key
https://platform.stability.ai/docs/api-reference/
https://aihorde.net/register
https://aihorde.net/api/
https://gen.pollinations.ai/docs/tag/image
https://gen.pollinations.ai/docs/tag/account
"""
import base64
import http.client
import io
import json
import math
import re
import secrets
import socket
import ssl
import threading
import time


PROVIDERS={
    "horde_anon_image":dict(name="AI Horde без регистрации",model="stable_diffusion",
        url="https://aihorde.net/terms/",account=False,anonymous=True,
        quota="Бесплатно без ключа. Низкий приоритет, срок не гарантирован. Задания публичные. Описание и результат могут увидеть другие люди. Не добавляй личные данные."),
    "cf_image":dict(name="Cloudflare Workers AI",model="@cf/black-forest-labs/flux-1-schnell",
        url="https://dash.cloudflare.com/profile/api-tokens",account=True,
        quota="Workers Free · 10 000 Neurons в сутки на аккаунт. Кабинет Cloudflare → API Tokens → Workers AI. Выбери нужный аккаунт и право Workers AI Read или Write. Шаблон Edit Cloudflare Workers не даёт доступ к ИИ. Скопируй Account ID со страницы аккаунта, не Zone ID. Проверка не расходует генерации."),
    "hf_image":dict(name="Hugging Face · fal.ai",model="black-forest-labs/FLUX.1-schnell",
        url="https://huggingface.co/settings/tokens/new?tokenType=fineGrained&ownUserPermissions=inference.serverless.write",account=False,
        quota="Нужен токен hf_ с правом Make calls to Inference Providers. На Free нет ежемесячных кредитов. Проверь баланс и тариф перед генерацией."),
    "stability_image":dict(name="Stability AI",model="Stable Image Core",
        url="https://platform.stability.ai/account/keys",account=False,
        quota="25 стартовых кредитов для нового аккаунта. Ежедневного пополнения нет."),
    "pollinations_image":dict(name="Pollinations · FLUX",model="black-forest-labs/flux.1-schnell",
        url="https://enter.pollinations.ai/keys",account=False,
        quota="Кредиты заданий Quests, без гарантии пополнения. Создай ключ sk_ только для Quest credits и FLUX.1 Schnell, разреши account:usage. Не давай account:keys. При наличии платного остатка Астра пропустит генерацию."),
    "horde_image":dict(name="AI Horde",model="stable_diffusion",
        url="https://aihorde.net/register",account=False,
        quota="Вставь личный API-ключ после регистрации, без имени пользователя. Бесплатная очередь без гарантии срока. Описание получит доброволец. Не включай личные данные."),
}


class TryNext(ValueError):
    """Only for failures where the generation was definitely not performed."""


_CF="api.cloudflare.com"
_CF_VERIFY="/client/v4/user/tokens/verify"
_CF_MODEL=PROVIDERS["cf_image"]["model"]
_HF="huggingface.co"
_POLLINATIONS="gen.pollinations.ai"
_SCOPE="Make calls to Inference Providers"

class CheckMessage(str):
    """Preserve the two-value check() interface. Only local diagnostic codes."""
    def __new__(cls,message,reason,code=0,retry_after=None):
        obj=super().__new__(cls,message)
        obj.reason=reason
        obj.http=code
        obj.retry_after=retry_after
        return obj

def _failure(reason,message,code=0):
    err=TryNext(("HTTP %d · "%code if code else "")+message)
    err.reason=reason
    err.http=code
    return err


_LIMIT=12*1024*1024
_INVALID="Не удалось проверить ответ сервиса. Не повторяю запрос автоматически."
_BLOCKED="Фильтр безопасности или ограничение сервиса. Автоповтор отключён."
_STOP="Генерация остановлена. Уже переданное задание могло использовать квоту."
_UNKNOWN="Нет подтверждения результата. Задание могло использовать квоту, повтор отключён."
_HORDE="aihorde.net"
_SUBMIT="/api/v2/generate/async"
_STATUS="/api/v2/generate/status/"
_FIND="/api/v2/find_user"
_HEARTBEAT="/api/v2/status/heartbeat"
_ANON_SLOT="horde_anon_image"
_QUEUE_LIMIT=18
_QUEUE_MAX=1800
_POLL=3

def _queue_window(start,end,now,estimate):
    """Reuse the accepted job. Never extend beyond 30 min or trust bad ETAs."""
    if type(estimate) is not int or estimate<=0:return end,_POLL
    expiry=min(start+_QUEUE_MAX,now+estimate+90)
    return max(end,expiry),max(_POLL,min(15,estimate//25))
_PROBE_BUDGET=40
_PROBE_FIRST=26
_TLS_LOCK=threading.Lock()
_TLS_CONTEXT=None
_TLS_FACTORY=None

def _probe_tls(end):
    """Share one default, verified SSLContext across credential probes.
    Importing Windows roots can dominate first startup on a loaded machine."""
    global _TLS_CONTEXT,_TLS_FACTORY
    with _TLS_LOCK:
        if time.monotonic()>=end:raise TimeoutError()
        if _TLS_CONTEXT is None or _TLS_FACTORY is not ssl.create_default_context:
            factory=ssl.create_default_context
            _TLS_CONTEXT=factory()
            _TLS_FACTORY=factory
        return _TLS_CONTEXT


def _credentials(slot,key,account,volunteer_consent=False):
    if not isinstance(slot,str) or slot not in PROVIDERS:
        raise ValueError("Неизвестный сервис изображений.")
    if slot==_ANON_SLOT:
        if volunteer_consent is not True:raise _failure("consent","Подтверди передачу публичных заданий AI Horde добровольцам.")
        if key!="" or account!="":raise _failure("format","Для AI Horde без регистрации оставь ключ и аккаунт пустыми.")
        return
    if not isinstance(key,str) or not key.strip():
        raise _failure("missing","Вставь API-ключ в поле выбранного сервиса.")
    if slot=="pollinations_image":
        if not re.fullmatch(r"sk_[a-zA-Z0-9_-]{12,240}",key):
            raise _failure("format","Для Pollinations вставь секретный ключ sk_ с доступом account:usage.")
        return
    if key.startswith(("sk_","pk_")):raise _failure("format","Проверь выбранного поставщика.")
    if key.startswith(("cfut_","cfat_")) and slot!="cf_image":
        raise _failure("format","Вставь токен Cloudflare только в поле Workers AI.")
    if slot=="cf_image":
        if not isinstance(account,str) or not re.fullmatch(r"[a-fA-F0-9]{32}",account):
            raise _failure("format","Account ID состоит из 32 символов 0–9 и a–f. Скопируй его со страницы аккаунта Cloudflare. Проверь порядок полей.")
        if re.fullmatch(r"[a-fA-F0-9]{32}",key) or key.lower().startswith(("bearer ","authorization:","api-key:")):
            raise _failure("format","Во второе поле вставь API Token без Bearer. Account ID указывается в первом поле.")
        if key.startswith(("cfut_","cfat_")) and not re.fullmatch(r"cf[ua]t_[A-Za-z0-9_-]{40,100}",key):
            raise _failure("format","Токен Cloudflare неполный или содержит пробелы. Скопируй секрет целиком, не маску из таблицы.")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{20,128}",key) or key.startswith(("hf_","sk-","gsk_","AIza","nvapi-","tvly-","BSA","csk-","github_pat_","ghp_","cfk_")):
            raise _failure("format","Нужен API Token Cloudflare без кавычек, не Global API Key или ключ другой платформы.")
        return
    if slot in ("hf_image","horde_image") and key.lower().startswith(("bearer ","authorization:","apikey:","api-key:")):
        raise _failure("format","Вставь только значение ключа, без Bearer, названия заголовка или кавычек.")
    if slot=="horde_image":
        if not key.strip("0"):
            raise _failure("anonymous","Анонимный ключ AI Horde не подходит. Нужен личный API-ключ зарегистрированного аккаунта.")
        if key.startswith(("sk-","hf_","gsk_","AIza","nvapi-","tvly-","github_pat_","ghp_","csk-")):
            raise _failure("format","Этот ключ относится к другому сервису. Вставь личный API-ключ AI Horde.")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{10,100}",key):
            raise _failure("format","AI Horde · проверь формат. Вставь личный API-ключ без пробелов, имени и номера пользователя.")
        return
    if slot=="hf_image":
        if not re.fullmatch(r"hf_[a-zA-Z0-9_-]{9,509}",key):
            raise _failure("format","Hugging Face · вставь целый токен с префиксом hf_ без пробелов и кавычек. Ключ fal.ai сюда не подходит.")
        return
    if not isinstance(key,str) or not re.fullmatch(r"[a-zA-Z0-9._~+/=-]{12,512}",key):
        raise TryNext("Проверь формат ключа.")
    if slot=="stability_image" and (not key.startswith("sk-") or key.startswith(("sk-or-","sk-proj-","sk-ant-"))):
        raise TryNext("Этот ключ не подходит выбранному сервису.")


def _auth_only(host,raw):
    """Only unambiguous authentication errors permit another provider."""
    if len(raw)>8192 or re.search(rb"filter|safety|nsfw|moderation|content.policy|unsafe|sensitive|inappropriate|prohibited",raw,re.I):
        return False
    try:
        detail=json.loads(raw)
        if host=="api.cloudflare.com":
            errors=detail["errors"]
            return (detail["success"] is False and len(errors)==1 and
                    errors[0]["code"]==10000 and errors[0]["message"].casefold().strip()=="authentication error")
        if host=="router.huggingface.co":
            error=detail["error"].casefold().strip()
            return (error in ("invalid token","invalid access token","unauthorized","invalid credentials") or
                    error.startswith("this authentication method does not have sufficient permissions to call inference providers"))
    except Exception:
        pass
    return False


def _cf_failure(status,stage,raw=b"",ray=""):
    """Never echo an arbitrary server response. Keep only allowlisted diagnostic data."""
    labels={"token":"Проверка токена","catalog":"Каталог Workers AI","run":"Генерация Workers AI"}
    hint="Проверь доступ к API Cloudflare."
    reason="http"
    codes=[]
    descriptions=[]
    allowed={"authentication error","invalid api token","invalid access token","unauthorized",
             "invalid api key","permission denied","forbidden","access denied","invalid request headers",
             "invalid format for authorization header","not authorized","authorization error"}
    try:
        payload=json.loads(raw) if raw and len(raw)<=8192 else {}
    except (ValueError,RecursionError):
        payload={}
    errors=payload.get("errors") if isinstance(payload,dict) else []
    for row in errors[:3] if isinstance(errors,list) else []:
        if not isinstance(row,dict):continue
        n=row.get("code")
        if type(n) is int and 0<=n<=99999999:codes.append(n)
        msg=row.get("message")
        if isinstance(msg,str) and msg.casefold().strip(". ") in allowed:descriptions.append(msg.strip())
    if status in (401,403) and stage=="token":
        reason="invalid_key" if status==401 or 1000 in codes else "forbidden"
        hint="Токен не подтверждён. Проверь, что секрет не заменён, срок и ограничения IP."
    elif status in (401,403,404) and stage!="token":
        reason="cf_access"
        hint=("Сверь Account ID, выбранный аккаунт и право Workers AI Read или Write. "
              "Workers Scripts и Workers Routes не дают доступ к моделям.")
    elif status==429:
        reason="rate_limited"
        hint="Ограничение частоты. Повтори позже."
    elif status==402:
        reason="quota_exhausted"
        hint="Проверь остаток бесплатной квоты Workers AI."
    elif 300<=status<400:
        reason="redirect"
        hint="Перенаправление отклонено. Токен другому серверу не передан."
    elif status==200:reason="response"
    ray=ray if isinstance(ray,str) and re.fullmatch(r"(?i)[0-9a-f]{12,24}(?:-[a-z]{3})?",ray) else ""
    detail=[labels[stage]]+["CF "+str(n) for n in codes]+descriptions+[hint]
    if ray:detail.append("cf-ray "+ray)
    err=_failure(reason," · ".join(detail),status)
    err.cf=dict(stage=stage,codes=codes,messages=descriptions,ray=ray,status=status)
    return err

def _cf_check(key,account):
    def fetch(path,stage):
        raw=_request(_CF,path,key,timeout=12)
        try:data=json.loads(raw)
        except (ValueError,RecursionError):data=None
        if not isinstance(data,dict) or data.get("success") is not True:
            raise _cf_failure(200,stage,raw)
        return data.get("result")
    confirmed=False
    if key.startswith("cfut_"):
        token=fetch(_CF_VERIFY,"token")
        if not isinstance(token,dict) or token.get("status")!="active":
            raise _failure("invalid_key","Cloudflare не подтвердил активный статус токена.",200)
        confirmed=True
    try:
        rows=fetch("/client/v4/accounts/"+account+"/ai/models/search?search="+_CF_MODEL.rsplit("/",1)[1],"catalog")
    except TryNext as exc:
        if confirmed:
            exc.args=("Токен активен. "+str(exc),)
            if hasattr(exc,"cf"):exc.cf["token_active"]=True
        raise
    if not isinstance(rows,list):raise _failure("response","Неизвестный формат каталога Workers AI.",200)
    if not any(isinstance(m,dict) and m.get("name")==_CF_MODEL for m in rows):
        raise _failure("not_found","Доступ к каталогу есть, но модель FLUX.1 Schnell не найдена.",200)
    return True,CheckMessage("HTTP 200 · Каталог Workers AI и модель FLUX.1 Schnell доступны. Генерация не запускалась.","catalog_ok",200)

def _probe_http(host,code):
    # Identity probes are GET only. A 404 from find_user may mean an unknown
    # user, while 403 does not by itself prove an invalid key or missing scope.
    horde=host==_HORDE
    if code==401:
        return _failure("invalid_key",("AI Horde не принял ключ. Вставь действующий личный API-ключ." if horde else
                        "Hugging Face не принял токен. Проверь, что токен hf_ скопирован полностью и не отозван."),code)
    if code==403:
        return _failure("forbidden",("Доступ к проверке AI Horde запрещён. Проверь доступ к аккаунту и сети." if horde else
                        "Доступ к проверке Hugging Face запрещён. Проверь доступ к аккаунту и право "+_SCOPE+". По этому ответу права токена определить нельзя."),code)
    if code==404 and horde:
        return _failure("not_found","AI Horde не нашёл пользователя или адрес проверки. Сверь личный ключ в кабинете.",code)
    if code in (404,410):return _failure("not_found","Адрес проверки токена недоступен. Ключ не проверен.",code)
    if code==402:return _failure("quota_exhausted","Сервис запросил оплату. Проверь тариф и остаток кредитов.",code)
    if code==429:return _failure("rate_limited","Слишком много запросов. Повтори проверку позже.",code)
    if code==407:return _failure("proxy","Прокси требует входа. Проверь сетевые настройки Windows.",code)
    if code in (408,504):return _failure("timeout","Истекло время проверки. Повтори позже.",code)
    if 300<=code<400:return _failure("redirect","Перенаправление заблокировано. Ключ по другому адресу не отправлялся.",code)
    if 500<=code<600:return _failure("service","Сервис временно недоступен. Проверь соединение и повтори позже.",code)
    return _failure("http","Сервис отклонил проверку. Проверь формат API-ключа и доступ к сети.",code)


def _network_error(reason,phase):
    # A Python HTTPSConnection does not enforce browser CORS. Never treat a
    # VPN, proxy or filtering as diagnosed solely from a transport exception.
    detail={
        "dns":"DNS не нашёл адрес сервиса.",
        "tls":"Не удалось установить защищённое соединение TLS.",
        "certificate":"Не удалось проверить сертификат TLS. Проверь дату и время Windows.",
        "timeout":"Истекло время ожидания ответа.",
        "refused":"Сервис отклонил соединение.",
        "interrupted":"Соединение прервано.",
        "response":"Сервис вернул неполный ответ."
    }.get(reason,"Не удалось связаться с сервисом.")
    return _failure(reason,detail+" Этап — "+phase+". HTTP-код не получен. Проверь доступ к сети, прокси и VPN. Проверка идёт напрямую из приложения, CORS браузера не применяется.")


def _http_error(code,checking):
    if code==401 or (code==403 and checking):
        return TryNext("HTTP %s · нет доступа. Проверь ключ и права."%code)
    if code==403:
        # Stability also reports moderation refusals with 403.
        return ValueError("HTTP 403 · "+_BLOCKED)
    if code==402:return TryNext("HTTP 402 · недостаточно кредитов.")
    if code==429:return TryNext("HTTP 429 · исчерпана квота или достигнут лимит частоты.")
    if code in (404,410):return TryNext("HTTP %s · модель или адрес API недоступны."%code)
    if code in (400,413,422):return ValueError("HTTP %s · сервис отклонил запрос. Проверь описание."%code)
    return ValueError("HTTP %s · "%code+(_INVALID if checking else _UNKNOWN))


def _request(host,path,key,cancel=None,body=None,content_type="application/json",accept="application/json",
             *,delete=False,timeout=None):
    # One extra attempt only for the read-only identity and health endpoints. Never
    # resubmit a job, retry an HTTP refusal or interfere with status polling.
    if not delete and body is None and (host,path) in ((_HF,"/api/whoami-v2"),(_HORDE,_FIND),(_HORDE,_HEARTBEAT)):
        end=time.monotonic()+(_PROBE_BUDGET if timeout is None else min(timeout,_PROBE_BUDGET))
        for attempt in range(2):
            budget=min(_PROBE_BUDGET-_PROBE_FIRST if attempt else _PROBE_FIRST,max(.01,end-time.monotonic()))
            try:
                return _request_once(host,path,key,cancel,timeout=budget,alternate=bool(attempt))
            except TryNext as exc:
                reason=getattr(exc,"reason","")
                if (attempt or time.monotonic()>=end or (cancel and cancel.is_set())
                        or getattr(exc,"http",0) or not (reason=="timeout" or (
                        getattr(exc,"before_send",False) and reason in ("dns","network","refused","interrupted")))):
                    raise
    return _request_once(host,path,key,cancel,body,content_type,accept,delete=delete,timeout=timeout)


def _probe_socket(address,end,cancelled,stage,alternate):
    """Keep normal DNS order but don't spend the whole probe budget on a dead IP.

    Only the TCP dialer is replaced. HTTPSConnection still negotiates TLS,
    sends SNI and validates the certificate for the original hostname.
    """
    stage("DNS")
    addresses=list(dict.fromkeys(socket.getaddrinfo(*address,type=socket.SOCK_STREAM)))
    if not addresses:raise socket.gaierror()
    # DNS may list a long run of non-routable IPv6 answers before the first
    # reachable IPv4 address. Try the other family before a second address.
    first=addresses[0][0]
    primary=[a for a in addresses if a[0]==first]
    other=[a for a in addresses if a[0]!=first]
    dual=bool(other)
    if dual:
        if alternate:primary,other=other,primary
        addresses=[group[i] for i in range(max(len(primary),len(other)))
                   for group in (primary,other) if i<len(group)]
    elif alternate:addresses=addresses[1:]+addresses[:1]
    for i,(family,kind,proto,_,addr) in enumerate(addresses):
        stage("TCP")
        remaining=end-time.monotonic()
        if cancelled() or remaining<=0:raise TimeoutError()
        sock=socket.socket(family,kind,proto)
        try:
            trial=.8 if dual and i==0 else 3.
            sock.settimeout(min(trial,remaining) if i+1<len(addresses) else remaining)
            sock.connect(addr)
            stage("согласование TLS")
            remaining=end-time.monotonic()
            if cancelled() or remaining<=0:raise TimeoutError()
            sock.settimeout(remaining)
            return sock
        except OSError:
            sock.close()
            if i+1==len(addresses):raise


def _request_once(host,path,key,cancel=None,body=None,content_type="application/json",accept="application/json",
                  *,delete=False,timeout=None,alternate=False):
    """No proxies, URL parameters containing prompts, or cross-host redirects."""
    horde=host==_HORDE
    submit=horde and path==_SUBMIT
    checking=body is None and (not horde or path in (_FIND,_HEARTBEAT))
    if delete and not (horde and path.startswith(_STATUS)):raise ValueError(_INVALID)
    small=checking or (horde and not path.startswith(_STATUS))
    limit=1024**2 if small else _LIMIT*4//3+65536
    if timeout is None:timeout=8 if small else 60
    end=time.monotonic()+timeout
    ticket=threading.Lock()
    done=threading.Event()
    aborted=threading.Event()
    sent=False
    probe=checking and host in (_HF,_HORDE,_CF)
    failure="network"
    phase="подготовка TLS"
    status=0
    result=[]

    def cancelled():
        return aborted.is_set() or (cancel is not None and cancel.is_set())

    def stage(label):
        nonlocal phase
        phase=label

    def run():
        nonlocal sent,failure,status,phase
        conn=None
        try:
            if cancelled():return
            ctx=_probe_tls(end) if probe or host==_CF else ssl.create_default_context()
            if cancelled() or time.monotonic()>=end:return
            phase="соединение"
            budget=max(.1,end-time.monotonic()) if probe else min(6,timeout)
            conn=http.client.HTTPSConnection(host,timeout=budget,context=ctx)
            if (probe or host==_CF) and getattr(conn,"_create_connection",None) is socket.create_connection:
                conn._create_connection=lambda address,*_: _probe_socket(address,end,cancelled,stage,alternate)
            conn.connect()
            headers={"Accept":accept,"Accept-Encoding":"identity","User-Agent":"AstraOS/1.1.1"}
            if checking:headers["Cache-Control"]="no-store"
            if horde:
                headers["Client-Agent"]="AstraOS:1.1.1:github.com/Nikolay123d/astra-os"
                if submit or path==_FIND:headers["apikey"]=key
            else:headers["Authorization"]="Bearer "+key
            if body is not None:headers["Content-Type"]=content_type
            with ticket:
                # Do not let a delayed DNS/TLS connection submit after cancellation
                # or a timeout on which the caller may already be switching slots.
                if cancelled() or time.monotonic()>=end:return
                conn.sock.settimeout(max(.1,end-time.monotonic()))
                sent=True
                phase="ожидание HTTP-ответа"
            conn.request("DELETE" if delete else "GET" if body is None else "POST",path,body=body,headers=headers)
            response=conn.getresponse()
            status=response.status
            if response.getheader("finish-reason","").upper() in {"CONTENT_FILTERED","FILTERED","SAFETY"}:
                result.append(ValueError(_BLOCKED))
                return
            if response.status!=200 and not (submit and response.status==202):
                denied=response.read(8193) if host==_CF or (not checking and response.status==403) else b""
                auth=bool(denied) and _auth_only(host,denied)
                if host==_CF and (checking or auth or status in (401,402,429)):
                    step="token" if path==_CF_VERIFY else "catalog" if checking else "run"
                    error=_cf_failure(status,step,denied,response.getheader("cf-ray",""))
                else:
                    error=_probe_http(host,response.status) if probe else _http_error(response.status,checking or auth)
                if horde and path==_HEARTBEAT and response.status in (401,402,403,404):
                    error=_failure("service","Публичный статус AI Horde недоступен. Проверь доступ к сервису.",response.status)
                if auth and host=="router.huggingface.co" and b"does not have sufficient permissions" in denied.lower():
                    error=_failure("scope_missing","Hugging Face · проверь право "+_SCOPE+".",403)
                if response.status in (402,429):
                    seconds=response.getheader("Retry-After","")
                    if isinstance(seconds,str) and seconds.isdigit() and len(seconds)<8:error.retry_after=int(seconds)
                    if response.status==429:
                        payload=denied if host==_CF else response.read(4096)
                        if re.search(rb"insufficient_quota|quota_exceeded|out of credits|insufficient credits|exceeded your monthly",payload,re.I):
                            error.reason="quota_exhausted"
                            if probe:error.args=("HTTP 429 · исчерпана квота. Проверь баланс и дату обновления кредитов.",)
                result.append(error)
                return
            n=response.getheader("Content-Length")
            if n is not None and (not n.isdecimal() or int(n)>limit):
                result.append(_failure("response","Некорректный размер ответа при проверке ключа.",status) if probe else ValueError(_INVALID))
                return
            data=bytearray()
            # Once submitted, collect the job UUID even if Stop was pressed so
            # we can cancel the queued job. This POST has an 8-second deadline.
            while (submit or not cancelled()) and time.monotonic()<end:
                chunk=response.read1(min(65536,limit+1-len(data)))
                if not chunk:
                    if n is None or len(data)==int(n):result.append(bytes(data))
                    return
                data.extend(chunk)
                if len(data)>limit:
                    result.append(_failure("response","Слишком большой ответ при проверке ключа.",status) if probe else ValueError(_INVALID))
                    return
        except socket.gaierror:
            failure="dns"
        except ssl.SSLCertVerificationError:
            failure="certificate"
        except ssl.SSLError:
            failure="tls"
        except TimeoutError:
            failure="timeout"
        except ConnectionRefusedError:
            failure="refused"
        except (ConnectionResetError,ConnectionAbortedError,http.client.RemoteDisconnected):
            failure="interrupted"
        except http.client.HTTPException:
            failure="response"
        except Exception:
            # No exception text or server data is forwarded.
            failure="response" if sent else "network"
        finally:
            try:
                if conn is not None:conn.close()
            except (OSError,http.client.HTTPException):
                if not result:failure="interrupted"
            finally:done.set()

    if cancelled():raise ValueError(_STOP)
    threading.Thread(target=run,daemon=True,name="AstraImageTransport").start()
    connect_end=min(end,time.monotonic()+6)
    while not done.wait(.1):
        if (cancelled() and not (submit and sent)) or time.monotonic()>=end:break
        if not sent and not checking and time.monotonic()>=connect_end:
            # Atomically disarm a stalled handshake before allowing fallback.
            with ticket:
                if not sent:
                    aborted.set()
                    failure="timeout"
                    break
    with ticket:
        stopped=cancelled()
        aborted.set()
        issued=sent
    if stopped and not (submit and result and isinstance(result[0],bytes)):raise ValueError(_STOP)
    if probe and not result:
        if status:
            if status!=200:
                if host==_CF:raise _cf_failure(status,"token" if path==_CF_VERIFY else "catalog")
                raise _probe_http(host,status)
            raise _failure("response","Проверка прервалась до получения полного ответа. Повтори позже.",status)
        err=_network_error("timeout" if time.monotonic()>=end else failure,phase)
        err.before_send=not issued
        raise err
    if not issued:
        err=_failure("timeout" if failure=="timeout" or time.monotonic()>=end else "network",
                     "Соединение с сервисом не установлено. Запрос не отправлен.")
        err.before_send=True
        raise err
    if not result:raise ValueError("Сервис не подтвердил проверку ключа." if checking else _UNKNOWN)
    if isinstance(result[0],ValueError):raise result[0]
    return result[0]


def _horde_user(key,cancel=None):
    # Anonymous jobs are always shared, regardless of the requested shared flag.
    raw=_request(_HORDE,_FIND,key,cancel)
    try:
        user=json.loads(raw)
        name,uid=user["username"],str(user["id"])
        if not isinstance(name,str):raise ValueError()
        if user.get("anonymous") or uid=="0":
            raise _failure("anonymous","AI Horde сообщил об анонимном аккаунте. Нужен личный ключ.",200)
        if re.search(r" \(Shared Key(?:: |[)])",name):
            raise _failure("shared","AI Horde распознал общий ключ. Для этого режима нужен личный ключ аккаунта.",200)
        if re.fullmatch(r"[1-9][0-9]{0,18}",uid) and name.endswith("#"+uid) and name.rsplit("#",1)[0].strip():
            return
    except TryNext:raise
    except (ValueError,TypeError,KeyError):pass
    raise _failure("response","AI Horde не подтвердил данные личного аккаунта. Задание не отправлено.",200)


def _hf_user(key):
    """Verify identity only. Fine-grained user permissions are distinct from
    permissions for an organization or a repo. This client bills no org."""
    raw=_request(_HF,"/api/whoami-v2",key)
    try:
        user=json.loads(raw)
        if not (isinstance(user,dict) and isinstance(user.get("name"),str) and user["name"].strip()
                and type(user.get("id")) in (str,int) and user["id"]):raise ValueError()
    except (ValueError,TypeError):
        raise _failure("response","Ответ Hugging Face не подтвердил аккаунт. Ключ не сохранён.",200) from None
    auth=user.get("auth")
    token=auth.get("accessToken") if isinstance(auth,dict) else None
    rights=token.get("fineGrained") if isinstance(token,dict) else None
    if isinstance(rights,dict):
        scoped=rights.get("scoped")
        known=isinstance(scoped,list) or isinstance(rights.get("global"),list)
        permissions=[]
        for field in ("global","ownUserPermissions"):
            group=rights.get(field)
            if isinstance(group,list):
                permissions.extend(group)
                known=known or field=="ownUserPermissions"
        for row in scoped if isinstance(scoped,list) else []:
            if not isinstance(row,dict):continue
            owner=row.get("entity")
            if not isinstance(owner,dict) or owner.get("type")!="user":continue
            if owner.get("id") and owner["id"]!=user["id"]:continue
            if owner.get("name") and owner["name"]!=user["name"]:continue
            if isinstance(row.get("permissions"),list):permissions.extend(row["permissions"])
        if "inference.serverless.write" in permissions:
            return CheckMessage("HTTP 200 · Hugging Face подтвердил токен и право "+_SCOPE+". Генерацию и баланс не проверяла.","scope_ok",200)
        if known:
            raise _failure("scope_missing","Токен действителен, но для личного аккаунта нет права "+_SCOPE+". Создай fine-grained токен с этим правом.",200)
    # Older tokens and incomplete scope metadata cannot establish inference
    # availability. Do not start a billable generation just to test a token.
    return CheckMessage("HTTP 200 · Токен Hugging Face действителен. Право "+_SCOPE+" не подтверждено. Проверь его в кабинете. Генерацию и баланс не проверяла.","scope_unknown",200)


def _horde_picture(response):
    try:
        if response["done"] is not True or response.get("faulted") or len(response["generations"])!=1:
            raise ValueError()
        item=response["generations"][0]
        if item.get("censored") is not False or item.get("state","ok")!="ok":
            raise PermissionError()
        for marker in item.get("gen_metadata") or []:
            if re.search("censor|nsfw|csam|filter|unsafe",str(marker),re.I):raise PermissionError()
        return base64.b64decode(item["img"],validate=True)
    except PermissionError:raise ValueError(_BLOCKED) from None
    except Exception:raise ValueError(_INVALID) from None


class QueueExpired(ValueError):
    """An accepted job must not be sent to a different provider."""

def _horde(key,prompt,cancel,anonymous=False,on_queue=None):
    start=time.monotonic()
    end=start+_QUEUE_LIMIT
    interval=_POLL
    if not anonymous:_horde_user(key,cancel)
    payload=dict(prompt=prompt,models=[PROVIDERS["horde_image"]["model"]],
                 params=dict(n=1,width=512,height=512,steps=20),trusted_workers=True,
                 nsfw=False,censor_nsfw=True,replacement_filter=True,shared=anonymous,r2=False)
    # Public anonymous identifier documented by AI Horde. Send only to the
    # fixed submission endpoint, never persist or expose as a personal key.
    raw=_request(_HORDE,_SUBMIT,"0000000000" if anonymous else key,cancel,json.dumps(payload,ensure_ascii=False).encode("utf8"),timeout=max(.1,min(10,end-time.monotonic())))
    try:
        job=json.loads(raw)["id"]
        if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",job):raise ValueError()
    except Exception:raise ValueError(_UNKNOWN) from None

    def remaining():
        if cancel is not None and cancel.is_set():raise ValueError(_STOP)
        left=end-time.monotonic()
        if left<=0:raise QueueExpired("AI Horde не успел завершить задание. Повтор отключён.")
        return left

    def poll(path):
        try:
            data=_request(_HORDE,path+job,key,cancel,timeout=min(12,remaining()))
        except TryNext:
            # An accepted job must never be resubmitted or cascaded, even on 429.
            remaining()
            raise ValueError(_UNKNOWN) from None
        except ValueError as exc:
            # A status GET can hit the remaining deadline mid-flight. Distinguish
            # that timeout from an unconfirmed POST without resubmitting the job.
            if str(exc)==_UNKNOWN:remaining()
            raise
        try:
            obj=json.loads(data)
            if type(obj["done"]) is not bool:raise ValueError()
            return obj
        except Exception:raise ValueError(_INVALID) from None

    complete=False
    try:
        while True:
            next_check=time.monotonic()+interval
            while True:
                left=remaining()
                delay=next_check-time.monotonic()
                if delay<=0:break
                time.sleep(min(.1,left,delay))
            status=poll("/api/v2/generate/check/")
            if status.get("faulted"):
                raise ValueError("AI Horde сообщил о сбое задания. Повтор отключён.")
            if status["done"]:break
            # A long ETA is information, never permission to extend this request.
            _,interval=_queue_window(start,end,time.monotonic(),status.get("wait_time"))
            interval=min(interval,4)
            if on_queue:
                # The payload is untrusted. Send only bounded integers to the UI.
                values={k:v for k in ("queue_position","wait_time")
                        if type(v:=status.get(k)) is int and 0<=v<=1000000}
                if values:on_queue(values)
        complete=True
        return _horde_picture(poll(_STATUS))
    finally:
        if not complete:
            # Best effort only. Never fetch a remote URL, never repeat the POST.
            try:_request(_HORDE,_STATUS+job,key,delete=True,timeout=3)
            except Exception:pass


def _quest_balance(key,cancel=None):
    """Check again immediately before POST. Never assume a total is free credit."""
    try:
        data=json.loads(_request(_POLLINATIONS,"/account/balance",key,cancel,timeout=4))
        account=data.get("accountBalance") or {}
        visible,available,paid=data["balance"],account["tier"],account["paid"]
        if not all(type(v) in (float,int) and math.isfinite(v) and v>=0 for v in (visible,available,paid)):
            raise ValueError()
    except TryNext:raise
    except (ValueError,TypeError,AttributeError,KeyError,OverflowError,OSError):
        raise _failure("network","Не удалось отделить бесплатные кредиты. Проверь право account:usage.") from None
    if paid:
        raise _failure("disabled","На счёте есть платный остаток. Генерация отключена.")
    if not min(visible,available):
        raise _failure("quota_exhausted","Бесплатных кредитов Quest нет.")


def check(slot,key,account="",*,volunteer_consent=False):
    """Check identity/catalog/balance without starting a generation."""
    try:
        _credentials(slot,key,account,volunteer_consent)
        if slot==_ANON_SLOT:
            raw=_request(_HORDE,_HEARTBEAT,"")
            try:state=json.loads(raw)
            except ValueError:state=None
            if not isinstance(state,dict) or state.get("message")!="OK":
                raise _failure("service","AI Horde не подтвердил готовность сервиса. Попробуй позже.",200)
            return True,CheckMessage("HTTP 200 · AI Horde отвечает. Генерация не запускалась, место в очереди не гарантировано.","heartbeat_ok",200)
        if slot=="horde_image":
            _horde_user(key)
            return True,CheckMessage("HTTP 200 · Личный ключ AI Horde подтверждён. Генерация не запускалась.","identity_ok",200)
        if slot=="cf_image":return _cf_check(key,account)
        if slot=="pollinations_image":
            _quest_balance(key)
            return True,CheckMessage("HTTP 200 · Кредиты Quest доступны. Запуск модели не проверялся.","balance_ok",200)
        elif slot=="hf_image":
            return True,_hf_user(key)
        else:
            credits=json.loads(_request("api.stability.ai","/v1/user/balance",key))["credits"]
            if type(credits) in (float,int) and math.isfinite(credits) and credits>=0:
                return True,("Баланс доступен. Генерация не проверялась." if credits else "Ключ действителен, кредитов нет.")
    except TryNext as exc:
        if slot=="cf_image":
            message=CheckMessage(str(exc),getattr(exc,"reason","network"),getattr(exc,"http",0),getattr(exc,"retry_after",None))
            if hasattr(exc,"cf"):message.cf=exc.cf
            return False,message
        if slot in ("hf_image","horde_image",_ANON_SLOT):
            if not hasattr(exc,"http"):return False,CheckMessage("Проверка ключа прервалась. Проверь доступ к сети.","network")
            return False,CheckMessage(str(exc),exc.reason,exc.http,getattr(exc,"retry_after",None))
        return False,str(exc)
    except (ValueError,OSError,KeyError,TypeError,AttributeError,RuntimeError):
        return False,CheckMessage("Ответ сервиса не удалось подтвердить. Генерация не запускалась.","response")
    return False,"Проверить ключ не удалось. Генерация не запускалась."


def _multipart(prompt):
    boundary="Astra"+secrets.token_hex(18)
    data="".join('--'+boundary+'\r\nContent-Disposition: form-data; name="'+name+'"\r\n\r\n'+value+'\r\n'
                 for name,value in (("prompt",prompt),("output_format","png")))+"--"+boundary+"--\r\n"
    return data.encode("utf8"),"multipart/form-data; boundary="+boundary


def _pixels(data):
    if not data or len(data)>_LIMIT:raise ValueError(_INVALID)
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data),formats=["JPEG","PNG","WEBP"]) as img:
            if max(img.size)>4096 or img.width*img.height>12_000_000 or getattr(img,"is_animated",False):
                raise ValueError()
            img.verify()
        with Image.open(io.BytesIO(data),formats=["JPEG","PNG","WEBP"]) as img:
            img.load()
    except Exception:raise ValueError(_INVALID) from None
    return data


def generate(slot,key,prompt,cancel,account="",*,volunteer_consent=False,on_queue=None):
    """Submit exactly one prompt. Only TryNext permits automatic fallback."""
    _credentials(slot,key,account,volunteer_consent)
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2048 or len(prompt)>2048 or re.search(r"[\x00\ud800-\udfff]",prompt):
        raise ValueError("Введи описание изображения до 2048 символов.")
    from documents117 import secret_rule
    if secret_rule(prompt) or (key and key in prompt) or (isinstance(account,str) and account and account in prompt):
        raise ValueError("Убери конфиденциальные данные из описания.")
    if cancel is not None and cancel.is_set():raise ValueError(_STOP)
    if slot in ("horde_image",_ANON_SLOT):
        data=_horde(key,prompt,cancel,slot==_ANON_SLOT,on_queue)
    elif slot=="pollinations_image":
        _quest_balance(key,cancel)
        body=json.dumps(dict(model=PROVIDERS[slot]["model"],prompt=prompt,n=1,
                             size="1024x1024",response_format="b64_json"),ensure_ascii=False).encode("utf-8")
        raw=_request(_POLLINATIONS,"/v1/images/generations",key,cancel,body)
        try:
            entries=json.loads(raw)["data"]
            if not isinstance(entries,list) or len(entries)!=1:raise ValueError()
            data=base64.b64decode(entries[0]["b64_json"],validate=True)
        except (ValueError,KeyError,TypeError,IndexError):raise ValueError(_INVALID) from None
    elif slot=="stability_image":
        payload,mime=_multipart(prompt)
        data=_request("api.stability.ai","/v2beta/stable-image/generate/core",key,cancel,payload,mime,"image/*")
    else:
        if slot=="cf_image":
            host="api.cloudflare.com"
            path="/client/v4/accounts/"+account+"/ai/run/"+_CF_MODEL
            payload=dict(prompt=prompt,steps=4)
        else:
            host="router.huggingface.co"
            path="/fal-ai/fal-ai/flux/schnell"
            payload=dict(prompt=prompt,num_images=1,output_format="jpeg",enable_safety_checker=True,sync_mode=True)
        raw=_request(host,path,key,cancel,json.dumps(payload,ensure_ascii=False).encode("utf8"))
        try:
            obj=json.loads(raw)
            if slot=="cf_image":
                if obj.get("success") is not True:raise ValueError()
                encoded=obj["result"]["image"]
            else:
                flags=obj["has_nsfw_concepts"]
                if type(flags) is not list or len(flags)!=1 or flags[0] is not False or len(obj["images"])!=1:
                    raise PermissionError()
                prefix,encoded=obj["images"][0]["url"].split(",",1)
                # Never retrieve a URL supplied by model output or a remote host.
                if prefix not in ("data:image/jpeg;base64","data:image/png;base64","data:image/webp;base64"):
                    raise ValueError()
            data=base64.b64decode(encoded,validate=True)
        except PermissionError:raise ValueError(_BLOCKED) from None
        except Exception:raise ValueError(_INVALID) from None
    if cancel is not None and cancel.is_set():raise ValueError(_STOP)
    return _pixels(data)
