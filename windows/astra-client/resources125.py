"""Per-profile circuit breakers. Never accept a key, prompt, response body or URL as a diagnostic."""
from contextvars import ContextVar
from pathlib import Path
import json
import threading
import time
import re
import secrets
import expert_api as api
from astra_memory import atomic

_ACTIVE=ContextVar("resource125",default=None)
_LOCK=threading.RLock()
LAYERS=("llm","search","images")
STATES=("active","quota_exhausted","rate_limited","invalid_key","disabled")
REASONS=(*STATES,"timeout","network","rejected","ok","empty","blocked","cooldown","no_safe_results","cancelled",
         "scope_missing","cf_access","dns","tls","certificate","refused","interrupted","response","format","forbidden","not_found",
         "service","proxy","anonymous","shared","redirect","http","missing")
NAMES=dict(groq="Groq",groq_light="Groq 20B",gemini="Gemini",nvidia="NVIDIA",openrouter="OpenRouter",
           openrouter_free="OpenRouter Free",cohere="Cohere",zai="Z.AI",cerebras="Cerebras",local="Локальная модель",
           cf_image="Cloudflare",stability_image="Stability AI",hf_image="Hugging Face",horde_image="AI Horde",horde_anon_image="AI Horde без регистрации",
           pollinations_image="Pollinations",
           tavily="Tavily",brave="Brave Search",exa="Exa Search",serper="Serper",bing="Bing",duckduckgo="DuckDuckGo",mwmbl="Mwmbl",wikipedia="Wikipedia",
           openalex="OpenAlex",crossref="Crossref",local_cache="Локальный кэш",openalex_record="OpenAlex",crossref_record="Crossref")
LABELS={"llm":"Модели","search":"Поиск","images":"Картинки"}
FAIL={"quota_exhausted":"квота исчерпана","rate_limited":"ограничение частоты","invalid_key":"ключ не принят",
      "disabled":"отключён","timeout":"таймаут","network":"нет ответа","rejected":"результат не принят",
      "cf_access":"проверь Account ID и доступ Workers AI","scope_missing":"нет права Make calls to Inference Providers","dns":"ошибка DNS","tls":"ошибка TLS",
      "certificate":"сертификат TLS не подтверждён","refused":"соединение отклонено","interrupted":"связь прервана",
      "response":"ответ не подтверждён","format":"формат ключа","forbidden":"отказано в доступе",
      "not_found":"данные не найдены","service":"сервис недоступен","proxy":"прокси требует входа",
      "anonymous":"анонимный ключ","shared":"общий ключ","redirect":"перенаправление запрещено",
      "http":"ошибка HTTP","missing":"ключ не задан"}

def current():return _ACTIVE.get()

class ResourceCascadeManager:
    def __init__(self,home,clock=time.time):
        self.home=Path(home).absolute()
        self.path=self.home/"resources125.dpapi"
        self.clock=clock
        self.events=[]
        self.orders={k:[] for k in LAYERS}
        self.paused={}
        self.lock=threading.RLock()
        self.token=None
        self.closed=False
        self.skip_search=False
    def begin(self):
        self.token=_ACTIVE.set(self)
        return self
    def end(self):
        with self.lock:
            self.closed=True
            if self.token is not None:_ACTIVE.reset(self.token)
            self.token=None
    def _load(self):
        p=self.path
        if p.resolve()!=p or p.is_symlink():raise ValueError("Invalid resource state")
        if not p.exists():return {}
        if p.stat().st_nlink!=1 or p.stat().st_size>100000:raise ValueError("Invalid resource state")
        data=json.loads(api.protect(p.read_bytes(),True))
        if not isinstance(data,dict):raise ValueError("Invalid resource state")
        return data
    def _write(self,data):
        atomic(self.path,api.protect(json.dumps(data).encode()))
    def configure(self,layer,slots):
        if layer not in LAYERS:raise ValueError()
        self.orders[layer]=list(dict.fromkeys(s for s in slots if s in NAMES))
        self.paused[layer]={s:v for s in self.orders[layer] if (v:=self.status(layer,s))!="active"}
    def status(self,layer,slot):
        if layer not in LAYERS or slot not in NAMES:return "disabled"
        with _LOCK:
            rows=self._load().get(layer,{})
            if layer=="llm" and any(v.get("status")=="invalid_key" and api.credential(n)==api.credential(slot) for n,v in rows.items()):
                return "invalid_key"
            row=rows.get(slot,{})
            if row.get("until") and row["until"]<=self.clock():return "active"
            return row.get("status","active")
    def available(self,layer,slot):return self.status(layer,slot)=="active"
    def image_reason(self,slot):
        with _LOCK:
            row=self._load().get("images",{}).get(slot,{})
            reason=row.get("reason")
            return reason if row.get("status")=="disabled" and reason in REASONS else ""
    def exhausted(self,layer):
        slots=self.orders[layer]
        return bool(slots and all(not self.available(layer,s) for s in slots))
    def reset(self,layer,slot):
        with _LOCK:
            data=self._load()
            if data.get(layer,{}).pop(slot,None):self._write(data)
    def record(self,layer,slot,code=200,reason="",retry_after=None):
        if slot not in NAMES or layer not in LAYERS:return "disabled"
        code=int(code) if str(code).isdigit() and len(str(code))<=3 else 0
        reason=reason if reason in REASONS else ""
        if layer=="images" and reason in ("scope_missing","cf_access","format","anonymous","shared","missing"):state="disabled"
        elif layer=="images" and reason=="forbidden":state="active"
        elif reason in STATES[1:]:state=reason
        elif code==402:state="quota_exhausted"
        elif code==429:state="rate_limited"
        elif code in (401,403) and slot in ("tavily","brave","exa","serper","cf_image","stability_image","hf_image","horde_image","pollinations_image") or code==401 and layer=="llm":state="invalid_key"
        else:state="active"
        why=reason if state=="disabled" and reason else state if state!="active" else reason or ("ok" if 200<=code<300 else "network")
        with self.lock,_LOCK:
            if self.closed:return state
            if state!="active":
                period={"quota_exhausted":86400,"rate_limited":60}.get(state)
                if period and retry_after is not None:
                    try:period=max(1,min(2678400 if state=='quota_exhausted' else 604800,int(retry_after)))
                    except (ValueError,TypeError,OverflowError):pass
                data=self._load()
                data.setdefault(layer,{})[slot]=dict(status=state,until=int(self.clock()+period) if period else 0)
                if layer=="images" and state=="disabled":data[layer][slot]["reason"]=why
                self._write(data)
            elif why=="ok":self.reset(layer,slot)
            event=dict(layer=layer,slot=slot,name=NAMES[slot],status=state,reason=why,code=code)
            if not self.events or self.events[-1]!=event:self.events.append(event)
            return state
    def report(self):
        lines=[]
        history=[]
        for layer in LAYERS:
            sent=[e for e in self.events if e["layer"]==layer]
            held=[dict(layer=layer,slot=s,name=NAMES[s],status=v,reason=v,code=0,skipped=True)
                  for s,v in self.paused.get(layer,{}).items() if not any(x["slot"]==s for x in sent)]
            subset=(held if sent or self.exhausted(layer) and not self.events else [])+sent
            history.extend(subset)
            for i,event in enumerate(subset):
                why=event["reason"]
                if why not in FAIL or why in ("network","timeout","rejected") and layer=="search":continue
                ok=next((x for x in subset[i+1:] if x["reason"]=="ok"),None)
                if ok and ok["slot"]==event["slot"] and why=="rejected":continue
                msg=LABELS[layer]+" · "+event["name"]+" — "+FAIL[why]
                if ok:msg+=" → "+ok["name"]
                if msg not in lines:lines.append(msg)
        return dict(version=1,events=history[-96:],order=self.orders,summary="\n".join(lines[:10]))

def request(layer,reason="unconfigured",completed=False):
    return dict(id=secrets.token_hex(8),layer=layer,active=True,reason=reason,
                completed=completed,allowSkip=layer!="llm")
