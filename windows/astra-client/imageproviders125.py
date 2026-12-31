"""Stateless BYOK image adapters. No retries, redirects, file I/O or credential logs.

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
"""
import base64
import http.client
import io
import json
import math
import re
import secrets
import ssl
import threading
import time


PROVIDERS={
    "cf_image":dict(name="Cloudflare Workers AI",model="@cf/black-forest-labs/flux-1-schnell",
        url="https://dash.cloudflare.com/profile/api-tokens",account=True,
        quota="Workers Free · 10 000 Neurons в сутки на аккаунт. Нужны Account ID и токен Workers AI."),
    "hf_image":dict(name="Hugging Face · fal.ai",model="black-forest-labs/FLUX.1-schnell",
        url="https://huggingface.co/settings/tokens",account=False,
        quota="Free · $0,10 в месяц на Inference Providers. Нужен доступ Make calls to Inference Providers."),
    "stability_image":dict(name="Stability AI",model="Stable Image Core",
        url="https://platform.stability.ai/account/keys",account=False,
        quota="25 стартовых кредитов для нового аккаунта. Ежедневного пополнения нет."),
    "horde_image":dict(name="AI Horde",model="stable_diffusion",
        url="https://aihorde.net/register",account=False,
        quota="Бесплатная очередь без гарантии срока. Описание получит доброволец. Не включай личные данные."),
}


class TryNext(ValueError):
    """Only for failures where the generation was definitely not performed."""


_LIMIT=12*1024*1024
_INVALID="Не удалось проверить ответ сервиса. Не повторяю запрос автоматически."
_BLOCKED="Фильтр безопасности или ограничение сервиса. Автоповтор отключён."
_STOP="Генерация остановлена. Уже переданное задание могло использовать квоту."
_UNKNOWN="Нет подтверждения результата. Задание могло использовать квоту, повтор отключён."
_HORDE="aihorde.net"
_SUBMIT="/api/v2/generate/async"
_STATUS="/api/v2/generate/status/"
_FIND="/api/v2/find_user"
_QUEUE_LIMIT=75
_POLL=3


def _credentials(slot,key,account):
    if not isinstance(slot,str) or slot not in PROVIDERS:
        raise ValueError("Неизвестный сервис изображений.")
    if slot=="horde_image":
        if (not isinstance(key,str) or not re.fullmatch(r"[a-zA-Z0-9_-]{10,100}",key)
                or not key.strip("0") or key.startswith(("sk-","hf_","gsk_","AIza","nvapi-"))):
            raise TryNext("Нужен личный ключ зарегистрированного пользователя AI Horde.")
        return
    if not isinstance(key,str) or not re.fullmatch(r"[a-zA-Z0-9._~+/=-]{12,512}",key):
        raise TryNext("Проверь формат ключа.")
    if (slot=="hf_image")!=key.startswith("hf_") or (
            slot=="stability_image" and (not key.startswith("sk-") or key.startswith(("sk-or-","sk-proj-","sk-ant-")))) or (
            slot=="cf_image" and key.startswith(("sk-","gsk_","AIza","nvapi-"))):
        raise TryNext("Этот ключ не подходит выбранному сервису.")
    if slot=="cf_image" and not (isinstance(account,str) and re.fullmatch("[a-fA-F0-9]{32}",account)):
        raise TryNext("Нужен Cloudflare Account ID из 32 шестнадцатеричных символов.")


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
    """No proxies, URL parameters containing prompts, or cross-host redirects."""
    horde=host==_HORDE
    submit=horde and path==_SUBMIT
    checking=body is None and (not horde or path==_FIND)
    if delete and not (horde and path.startswith(_STATUS)):raise ValueError(_INVALID)
    small=checking or (horde and not path.startswith(_STATUS))
    limit=1024**2 if small else _LIMIT*4//3+65536
    if timeout is None:timeout=8 if small else 60
    end=time.monotonic()+timeout
    ticket=threading.Lock()
    done=threading.Event()
    aborted=threading.Event()
    sent=False
    result=[]

    def cancelled():
        return aborted.is_set() or (cancel is not None and cancel.is_set())

    def run():
        nonlocal sent
        conn=None
        try:
            if cancelled():return
            conn=http.client.HTTPSConnection(host,timeout=min(8,timeout),context=ssl.create_default_context())
            conn.connect()
            headers={"Accept":accept,"Accept-Encoding":"identity"}
            if horde:
                headers["Client-Agent"]="AstraOS:1.1.1:github.com/Nikolay123d/astra-os"
                if submit or checking:headers["apikey"]=key
            else:headers["Authorization"]="Bearer "+key
            if body is not None:headers["Content-Type"]=content_type
            with ticket:
                # Do not let a delayed DNS/TLS connection submit after cancellation
                # or a timeout on which the caller may already be switching slots.
                if cancelled() or time.monotonic()>=end:return
                conn.sock.settimeout(max(.1,end-time.monotonic()))
                sent=True
            conn.request("DELETE" if delete else "GET" if body is None else "POST",path,body=body,headers=headers)
            response=conn.getresponse()
            if response.getheader("finish-reason","").upper() in {"CONTENT_FILTERED","FILTERED","SAFETY"}:
                result.append(ValueError(_BLOCKED))
                return
            if response.status!=200 and not (submit and response.status==202):
                auth=not checking and response.status==403 and _auth_only(host,response.read(8193))
                error=_http_error(response.status,checking or auth)
                if response.status in (402,429):
                    seconds=response.getheader("Retry-After","")
                    if isinstance(seconds,str) and seconds.isdigit() and len(seconds)<8:error.retry_after=int(seconds)
                    if response.status==429:
                        payload=response.read(4096)
                        if re.search(rb"insufficient_quota|quota_exceeded|out of credits|insufficient credits|exceeded your monthly",payload,re.I):
                            error.reason="quota_exhausted"
                result.append(error)
                return
            n=response.getheader("Content-Length")
            if n is not None and (not n.isdecimal() or int(n)>limit):
                result.append(ValueError(_INVALID))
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
                    result.append(ValueError(_INVALID))
                    return
        except Exception:
            # Never include an HTTP body, token, SSL error or request URL in a reply.
            pass
        finally:
            try:
                if conn is not None:conn.close()
            except Exception:
                pass
            done.set()

    if cancelled():raise ValueError(_STOP)
    threading.Thread(target=run,daemon=True,name="AstraImageTransport").start()
    while not done.wait(.1):
        if (cancelled() and not (submit and sent)) or time.monotonic()>=end:break
    with ticket:
        stopped=cancelled()
        aborted.set()
        issued=sent
    if stopped and not (submit and result and isinstance(result[0],bytes)):raise ValueError(_STOP)
    if not issued:raise TryNext("Соединение с сервисом не установлено. Запрос не отправлен.")
    if not result:raise ValueError("Сервис не подтвердил проверку ключа." if checking else _UNKNOWN)
    if isinstance(result[0],ValueError):raise result[0]
    return result[0]


def _horde_user(key,cancel=None):
    # Anonymous jobs are always shared, regardless of the requested shared flag.
    raw=_request(_HORDE,_FIND,key,cancel)
    try:
        user=json.loads(raw)
        if (type(user["id"]) is int and user["id"]>0 and
                user["username"].endswith("#"+str(user["id"])) and not user.get("anonymous")):
            return
    except Exception:pass
    raise TryNext("AI Horde не подтвердил зарегистрированный аккаунт. Задание не отправлено.")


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


def _horde(key,prompt,cancel):
    end=time.monotonic()+_QUEUE_LIMIT
    _horde_user(key,cancel)
    payload=dict(prompt=prompt,models=[PROVIDERS["horde_image"]["model"]],
                 params=dict(n=1,width=512,height=512,steps=20),trusted_workers=True,
                 nsfw=False,censor_nsfw=True,replacement_filter=True,shared=False,r2=False)
    raw=_request(_HORDE,_SUBMIT,key,cancel,json.dumps(payload,ensure_ascii=False).encode("utf8"))
    try:
        job=json.loads(raw)["id"]
        if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",job):raise ValueError()
    except Exception:raise ValueError(_UNKNOWN) from None

    def remaining():
        if cancel is not None and cancel.is_set():raise ValueError(_STOP)
        left=end-time.monotonic()
        if left<=0:raise ValueError("AI Horde не успел завершить задание. Повтор отключён.")
        return left

    def poll(path):
        try:
            data=_request(_HORDE,path+job,key,cancel,timeout=min(12,remaining()))
        except TryNext:
            # An accepted job must never be resubmitted or cascaded, even on 429.
            raise ValueError(_UNKNOWN) from None
        try:
            obj=json.loads(data)
            if type(obj["done"]) is not bool:raise ValueError()
            return obj
        except Exception:raise ValueError(_INVALID) from None

    complete=False
    try:
        while True:
            next_check=time.monotonic()+_POLL
            while True:
                left=remaining()
                delay=next_check-time.monotonic()
                if delay<=0:break
                time.sleep(min(.1,left,delay))
            status=poll("/api/v2/generate/check/")
            if status.get("faulted"):
                raise ValueError("AI Horde сообщил о сбое задания. Повтор отключён.")
            if status["done"]:break
        complete=True
        return _horde_picture(poll(_STATUS))
    finally:
        if not complete:
            # Best effort only. Never fetch a remote URL, never repeat the POST.
            try:_request(_HORDE,_STATUS+job,key,delete=True,timeout=3)
            except Exception:pass


def check(slot,key,account=""):
    """Check identity/catalog/balance without starting a generation."""
    try:
        _credentials(slot,key,account)
        if slot=="horde_image":
            _horde_user(key)
            return True,"Личный ключ AI Horde подтверждён. Генерация не запускалась."
        if slot=="cf_image":
            raw=_request("api.cloudflare.com","/client/v4/accounts/"+account+"/ai/models/search?search=flux-1-schnell",key)
            data=json.loads(raw)
            if data.get("success") is True and isinstance(data.get("result"),list):
                if any(m.get("name")==PROVIDERS[slot]["model"] for m in data["result"]):
                    return True,"Каталог и модель доступны. Генерация не проверялась."
                return False,"Доступ к каталогу есть, но модель не найдена."
        elif slot=="hf_image":
            data=json.loads(_request("huggingface.co","/api/whoami-v2",key))
            if data.get("id") and data.get("name"):
                return True,"Токен действителен. Право на генерацию и остаток квоты не проверялись."
        else:
            credits=json.loads(_request("api.stability.ai","/v1/user/balance",key))["credits"]
            if type(credits) in (float,int) and math.isfinite(credits) and credits>=0:
                return True,("Баланс доступен. Генерация не проверялась." if credits else "Ключ действителен, кредитов нет.")
    except TryNext as exc:return False,str(exc)
    except Exception:pass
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


def generate(slot,key,prompt,cancel,account=""):
    """Submit exactly one prompt. Only TryNext permits automatic fallback."""
    _credentials(slot,key,account)
    if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2048 or len(prompt)>2048 or re.search(r"[\x00\ud800-\udfff]",prompt):
        raise ValueError("Введи описание изображения до 2048 символов.")
    from documents117 import secret_rule
    if secret_rule(prompt) or key in prompt or (isinstance(account,str) and account and account in prompt):
        raise ValueError("Убери конфиденциальные данные из описания.")
    if cancel is not None and cancel.is_set():raise ValueError(_STOP)
    if slot=="horde_image":
        data=_horde(key,prompt,cancel)
    elif slot=="stability_image":
        payload,mime=_multipart(prompt)
        data=_request("api.stability.ai","/v2beta/stable-image/generate/core",key,cancel,payload,mime,"image/*")
    else:
        if slot=="cf_image":
            host="api.cloudflare.com"
            path="/client/v4/accounts/"+account+"/ai/run/@cf/black-forest-labs/flux-1-schnell"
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
