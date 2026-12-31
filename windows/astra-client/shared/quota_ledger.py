"""Per-profile model budget. Only numeric telemetry, no prompts or key identifiers."""
import email.utils
import json
import math
import queue
import re
import threading
import time

def duration(value, now):
    s=str(value).strip().lower()
    try:
        if re.fullmatch(r"\d+(?:\.\d+)?",s):
            n=float(s)
            if n>1e12:n/=1000
            return max(0,n-now if n>1e9 else n)
        if re.fullmatch(r"(?:\d+(?:\.\d+)?(?:ms|[dhms]))+",s):
            return sum(float(n)*{"ms":.001,"s":1,"m":60,"h":3600,"d":86400}[u]
                       for n,u in re.findall(r"(\d+(?:\.\d+)?)(ms|[dhms])",s))
        return max(0,email.utils.parsedate_to_datetime(s).timestamp()-now)
    except (ValueError,TypeError,OverflowError,AttributeError):return None

def headers(stats, source):
    now=time.time()
    for name,value in (source or {}).items():
        name=name.lower()
        if re.fullmatch(r"x-ratelimit-(?:remaining|limit)-(?:requests|tokens)",name):
            if re.fullmatch(r"\d{1,14}",str(value)):stats[name]=int(value)
        if name in ("retry-after","x-ratelimit-reset","x-ratelimit-reset-requests","x-ratelimit-reset-tokens"):
            seconds=duration(value,now)
            if seconds is not None and math.isfinite(seconds) and seconds<=366*86400:
                stats[name]=math.ceil(now+seconds)

class Ledger:
    def __init__(self,profile,lock):
        self.profile,self.lock=profile,lock
        self.path=profile.root.parent/"quota-ledger.json"
        profile.guard(self.path)
        self.data=json.loads(self.path.read_bytes()) if self.path.exists() else {"rows":{}}
        self.rows=self.data["rows"]
        self.jobs=queue.Queue(10)
        self.active=set()
        self.worker=None

    def save(self):
        from astra_memory import atomic
        self.profile.guard(self.path)
        atomic(self.path,json.dumps(self.data,allow_nan=False).encode())

    @property
    def quiet(self):return self.data.get("quiet",False)

    def set_quiet(self,enabled):
        with self.lock:
            self.data["quiet"]=enabled
            self.save()

    def enqueue(self,tag,job):
        with self.lock:
            if self.quiet or tag in self.active or self.jobs.full():return False
            self.active.add(tag)
            self.jobs.put_nowait((tag,job))
            if not self.worker or not self.worker.is_alive():
                self.worker=threading.Thread(target=self.work,daemon=True,name="astra-background")
                self.worker.start()
            return True

    def work(self):
        while True:
            tag,job=self.jobs.get()
            try:
                if not self.quiet:job()
            except Exception:
                with self.lock:self.data["background_error"]=int(time.time())
            finally:
                with self.lock:self.active.discard(tag)
                self.jobs.task_done()

    def rotate(self,names):
        with self.lock:
            for n in names:
                row=self.rows.get(n,{})
                if row.get("until",0)<=time.time() or row.get("http")!=429 and not row.get("empty"):
                    self.rows[n]={k:row[k] for k in ("day","calls") if k in row}
            self.save()

    def verified_replacement125(self,names):
        """Discard the old credential's refusal only after testing its replacement."""
        with self.lock:
            for n in names:
                row=self.rows.get(n,{})
                self.rows[n]={k:row[k] for k in ("day","calls") if k in row}
            self.save()

    def blocked(self,n):
        with self.lock:
            row=self.rows.get(n,{})
            return bool(row.get("denied") or row.get("until",0)>time.time() or self.budget_reset(row))

    def budget_reset(self,row):
        cap=self.data.get("daily",0)
        now=time.time()
        if cap and row.get("day")==time.strftime("%Y-%m-%d",time.gmtime(now)) and row.get("calls",0)>=cap:
            return (int(now)//86400+1)*86400
        return 0

    def set_daily(self,value):
        if type(value)!=int or not 0<=value<=100000:raise ValueError("budget")
        with self.lock:
            self.data["daily"]=value
            self.save()

    def record(self,n,stats,error=""):
        now=time.time()
        with self.lock:
            old=self.rows.get(n,{})
            day=time.strftime("%Y-%m-%d",time.gmtime(now))
            code=stats.get("http")
            if not code:
                m=re.search(r"\b([45]\d\d)\b",error)
                code=int(m[1]) if m else 429 if "лимит" in error.lower() else None
            row={"at":int(now),"day":day,"calls":1+(old.get("calls",0) if old.get("day")==day else 0),
                 "http":code,"ok":not error and code in (None,200)}
            resets=[]
            for unit in ("requests","tokens"):
                left=stats.get("x-ratelimit-remaining-"+unit)
                reset=stats.get("x-ratelimit-reset-"+unit) or stats.get("x-ratelimit-reset")
                row[unit]=left
                row[unit+"_limit"]=stats.get("x-ratelimit-limit-"+unit)
                row[unit+"_reset"]=reset
                if left==0:
                    row["empty"]=True
                    if reset and reset>now:resets.append(reset)
            reason=stats.get("resource_reason")
            if reason in ("quota_exhausted","rate_limited"):
                retry=stats.get("retry-after",0)
                if retry>now:resets.append(retry)
                if not resets:
                    resets=[v for k,v in stats.items() if k.startswith("x-ratelimit-reset") and v>now]
                row["until"]=max(resets or [now+(86400 if reason=="quota_exhausted" else 60)])
            elif reason=="invalid_key" or code in (401,402,403,404):row["denied"]=True
            elif code==429 or row.get("empty") or error:
                retry=stats.get("retry-after",0)
                if not resets and code==429 and not retry:
                    resets=[v for k,v in stats.items() if k.startswith("x-ratelimit-reset") and v>now]
                if retry>now:resets.append(retry)
                row["until"]=max(resets or [now+(120 if code==429 or row.get("empty") else 30)])
            self.rows[n]=row
            self.save()

    def report(self,labels,keys,checking):
        now=time.time()
        result=[]
        with self.lock:
            for n,label in labels.items():
                r=dict(self.rows.get(n,{}))
                if self.budget_reset(r):
                    r["budget"]=True
                    r["until"]=max(self.budget_reset(r),r.get("until",0))
                for u in ("requests","tokens"):
                    if r.get(u+"_reset") and r[u+"_reset"]<=now:r[u]=None
                if r.get("day")!=time.strftime("%Y-%m-%d",time.gmtime(now)):r["calls"]=0
                state=keys[n]
                if state=="READY":
                    state=("NO_ACCESS" if r.get("denied") else "COOLDOWN" if self.blocked(n) else
                           "PROBING" if n in checking else "OK" if r.get("ok") and not r.get("until") else "UNTESTED")
                result.append(dict(r,slot=n,label=label,state=state))
            return dict(rows=result,quiet=self.quiet,now=int(now),jobs=len(self.active),daily=self.data.get("daily",0))
