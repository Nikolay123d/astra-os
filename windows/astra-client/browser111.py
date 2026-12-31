"""Installed Chrome/Opera, separate Astra profiles, private inherited CDP pipes.
No network listener, arbitrary script, shell command or debugging of existing profiles.
"""
import atexit
import json
import msvcrt
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import time
from urllib.parse import urlsplit, parse_qs, quote_plus

DOM=(Path(__file__).parent/"web/intent_dom.js").read_text("utf8")
ACTIONS=set("open new next prev tab ordinal close refresh back forward video search searchNew navigate site siteNew find result resultNew link click color focus type typeSearch top bottom up down play pause volume louder softer mute unmute fullscreen exitfull".split())
ACTIONS.update(("playTitle","playYouTube"))
SITES={"Gemini":"https://gemini.google.com/","YouTube":"https://www.youtube.com/",
       "Chess.com":"https://www.chess.com/","ChatGPT":"https://chatgpt.com/","GitHub":"https://github.com/"}

def same_site(url, expected):
    a,b=urlsplit(url),urlsplit(expected)
    return a.scheme==b.scheme and a.netloc.casefold()==b.netloc.casefold()

def tab_matches(tabs,query):
    if not query.strip():return []
    def norm(text):return " ".join(text.casefold().replace("ё","е").split())
    if query in SITES:
        host=[r for r in tabs if same_site(r["url"],SITES[query])]
        if host:return host
    title=norm(query)
    exact=[r for r in tabs if norm(r["title"])==title]
    return exact or [r for r in tabs if title in norm(r["title"])]
clients={}
registry=threading.RLock()
operation=threading.Lock()

class Stop(Exception):
    def __init__(self,message,state="FAILED"):
        self.state=state
        super().__init__(message)

def revoke():
    with registry:
        for c in clients.values():c.close()
        clients.clear()

atexit.register(revoke)

def executable(name):
    for base in ("LOCALAPPDATA","ProgramFiles","ProgramFiles(x86)"):
        root=os.environ.get(base)
        if not root:continue
        rel="Google/Chrome/Application/chrome.exe" if name=="chrome" else ("Programs/Opera/opera.exe" if base=="LOCALAPPDATA" else "Opera/opera.exe")
        binary=Path(root)/rel
        if binary.is_file():return binary
    raise Stop("Не нашла установленный "+("Chrome" if name=="chrome" else "Opera")+".","UNSUPPORTED")

def safe_url(url):
    from ipaddress import ip_address
    u=urlsplit(url)
    if not u.hostname or u.scheme not in ("http","https") or u.username or u.password or "\\" in url or any(ord(x)<32 for x in url):return False
    if "." not in u.hostname or u.hostname.endswith((".local",".internal",".localhost")):return False
    try:return ip_address(u.hostname).is_global
    except ValueError:return not re.fullmatch(r"[0-9.]+",u.hostname)

def search_url(query):
    return "https://www.google.com/search?q="+quote_plus(query)

def watch121(url):
    p=urlsplit(url)
    if p.scheme!="https" or p.netloc!="www.youtube.com" or p.path!="/watch":return ""
    values=parse_qs(p.query,keep_blank_values=True).get("v",[])
    return values[0] if len(values)==1 and re.fullmatch(r"[a-zA-Z0-9_-]{11}",values[0]) else ""

def destination121(current,target):
    a,b=urlsplit(current),urlsplit(target)
    if not same_site(current,target) or a.path.rstrip("/")!=b.path.rstrip("/"):return False
    if b.netloc=="www.youtube.com":
        if b.path=="/watch":return bool(watch121(target) and watch121(target)==watch121(current))
        if b.path=="/results":
            query=lambda p:parse_qs(p.query,keep_blank_values=True).get("search_query",[])
            return len(query(b))==1 and bool(query(b)[0]) and query(a)==query(b)
    return a.query==b.query

def receive(fd,out):
    saved=b""
    try:
        while True:
            data=os.read(fd,65536)
            if not data:break
            saved+=data
            if len(saved)>4*1024*1024:break
            while b"\0" in saved:
                msg,saved=saved.split(b"\0",1)
                item=json.loads(msg)
                if "id" in item:out.put(item)
    except (OSError,ValueError):pass
    finally:
        out.put(None)
        os.close(fd)

class Browser:
    def __init__(self,home,name):
        exe=executable(name)
        profile=Path(home)/("browser-"+name)
        if profile.is_symlink() or profile.is_junction():raise Stop("Нужен отдельный локальный профиль.")
        profile.mkdir(exist_ok=True)
        self.seq=0
        self.owned=[]
        self.allow_startup_tab=name=="chrome"
        self.first=self.allow_startup_tab
        self.sessions={}
        self.video=""
        self.played121=None
        self.answers=queue.Queue()
        self.closed=False
        r,self.send=os.pipe()
        recv,w=os.pipe()
        try:
            for fd in (r,w):os.set_inheritable(fd,True)
            handles=[msvcrt.get_osfhandle(fd) for fd in (r,w)]
            st=subprocess.STARTUPINFO()
            st.lpAttributeList={"handle_list":handles}
            args=[str(exe),"--user-data-dir="+str(profile),"--no-first-run","--no-default-browser-check",
                  "--remote-debugging-pipe","--remote-debugging-io-pipes="+",".join(map(str,handles)),"about:blank"]
            # Keep the active page responsive when Astra covers the isolated
            # window. Hidden tabs still fail visibility and hit testing.
            args[-1:-1]=["--disable-features=CalculateNativeWinOcclusion",
                         "--disable-backgrounding-occluded-windows"]
            self.p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                  startupinfo=st,creationflags=subprocess.CREATE_NO_WINDOW)
        except Exception:
            os.close(self.send)
            os.close(recv)
            raise
        finally:
            os.close(r)
            os.close(w)
        threading.Thread(target=receive,args=(recv,self.answers),daemon=True).start()

    def close(self):
        if not self.closed:
            self.closed=True
            try:os.close(self.send)
            except OSError:pass

    def rpc(self,method,session="",**params):
        self.seq+=1
        req={"id":self.seq,"method":method,"params":params}
        if session:req["sessionId"]=session
        with registry:
            if self.closed:raise Stop("Управление остановлено.","CANCELLED")
            os.write(self.send,json.dumps(req).encode()+b"\0")
        while True:
            item=self.answers.get(timeout=max(.01,self.deadline-time.monotonic()))
            if item is None:raise EOFError
            if item["id"]==self.seq:break
        if "error" in item:raise Stop("Браузер отклонил действие. Проверь вкладку.")
        return item["result"]

    def tabs(self):
        data={r["targetId"]:r for r in self.rpc("Target.getTargets")["targetInfos"] if r["type"]=="page" and
            r["url"].startswith(("http://","https://","about:blank")) and not r.get("subtype")}
        # This pipe belongs exclusively to the browser started with Astra's
        # own separate user-data-dir. Include user-created pages in that window,
        # never pages from a personal profile or private browser UI targets.
        # Opera exposes startup pages that report about:blank before their
        # private start UI takes over. Never adopt any of those as Astra tabs.
        if not self.allow_startup_tab:
            # An Opera link may create a child tab. Only follow a direct
            # opener from our own pages, never Opera's unowned startup UI.
            self.owned=[key for key in self.owned if key in data]
            parents=set(self.owned)
            for key,row in data.items():
                parent=row.get("openerId")
                if key not in parents and parent in parents and row["url"]!="about:blank" and (
                        row.get("browserContextId")==data[parent].get("browserContextId")):
                    self.owned.append(key)
            return [data[key] for key in self.owned]
        self.owned=[key for key in self.owned if key in data]
        for key,row in data.items():
            if key not in self.owned and (self.first or self.owned) and (row["url"]!="about:blank" or (self.first and not self.owned)):
                self.owned.append(key)
        return [data[key] for key in self.owned]

    def attach(self,target):
        if target not in self.sessions:
            self.sessions[target]=self.rpc("Target.attachToTarget",targetId=target,flatten=True)["sessionId"]
        return self.sessions[target]

    def evaluate(self,sid,action,arg=""):
        frame=self.rpc("Page.getFrameTree",sid)["frameTree"]["frame"]["id"]
        world=self.rpc("Page.createIsolatedWorld",sid,frameId=frame,worldName="AstraAction")["executionContextId"]
        call=DOM+"("+json.dumps(dict(action=action,arg=arg))+")"
        data=self.rpc("Runtime.evaluate",sid,expression=call,contextId=world,returnByValue=True,userGesture=action in ("play","fullscreen"))
        result=data.get("result",{}).get("value")
        if not isinstance(result,dict):raise Stop("Страница изменилась или недоступна.")
        if result.get("state")!="VERIFIED":raise Stop(result["message"],result["state"])
        return result

    def page121(self,sid):
        frame=self.rpc("Page.getFrameTree",sid)["frameTree"]["frame"]
        if frame.get("unreachableUrl"):raise Stop("Страница недоступна. Проверь интернет.")
        return frame["url"]

    def go121(self,sid,target):
        if not safe_url(target) or len(target)>4096:raise Stop("Ссылка недоступна для автоматического перехода.","PERMISSION_REQUIRED")
        prev=self.page121(sid)
        if not destination121(prev,target) or urlsplit(prev).fragment!=urlsplit(target).fragment:
            response=self.rpc("Page.navigate",sid,url=target)
            if response.get("errorText"):raise Stop("Не удалось загрузить страницу. Проверь интернет.")
        for delay in (0,.09,.16,.3,.45,.6,.7,.8,.9,1,1):
            if delay:time.sleep(delay)
            current=self.page121(sid)
            if current==prev and not destination121(current,target):continue
            info=self.evaluate(sid,"inspect")
            if not info["ready"]:continue
            if not info["active"]:raise Stop("Выбранная вкладка скрыта.","NEEDS_CLARIFICATION")
            if not destination121(current,target):
                if urlsplit(current).hostname in ("consent.youtube.com","consent.google.com"):
                    raise Stop("YouTube запрашивает выбор по cookie. Выбери вариант на странице, затем повтори просьбу.","NEEDS_CLARIFICATION")
                raise Stop("Адрес изменился при переходе. Проверь открытую страницу вручную.","NEEDS_CLARIFICATION")
            return
        raise Stop("Страница загружается слишком долго. Не подтверждаю переход.")

    def wait_player121(self,sid,action,arg=""):
        address=self.page121(sid)
        for delay in (0,.15,.3,.55,.75,.9):
            if delay:time.sleep(delay)
            if self.page121(sid)!=address:raise Stop("Адрес вкладки изменился. Остановилась до запуска.")
            try:return self.evaluate(sid,action,arg)
            except Stop as e:
                # The selector has not found a target yet. No click has been sent.
                if e.state!="NOT_READY":raise
                if delay==.9:raise Stop(str(e))

    def play121(self,sid,action,arg):
        if action!="play":
            if not arg.strip():raise Stop("Назови видео.","NEEDS_CLARIFICATION")
            youtube=action=="playYouTube"
            if youtube:self.go121(sid,"https://www.youtube.com/results?search_query="+quote_plus(arg))
            before=self.page121(sid)
            match=self.wait_player121(sid,action,arg)
            if self.page121(sid)!=before:raise Stop("Страница изменилась. Выбор видео отменён.")
            if "link" in match:
                target=match["link"]
                if not watch121(target) and (youtube or not same_site(target,before)):
                    raise Stop("Ссылка ведёт на другой сайт. Открой её явно и попроси включить видео на странице.","NEEDS_CLARIFICATION")
                self.go121(sid,target)
            elif youtube:raise Stop("Не нашла прямую ссылку на выбранное видео YouTube.")
            elif match.get("player") is not True:
                self.click(sid,action,arg,match)
                if not same_site(self.page121(sid),before):raise Stop("Кнопка открыла другой сайт. Проверь страницу вручную.","NEEDS_CLARIFICATION")
        current=self.page121(sid)
        if not safe_url(current):raise Stop("Открой страницу с видео и повтори просьбу.")
        token=os.urandom(16).hex()
        result=self.wait_player121(sid,"play",token)
        for delay in (.25,.3,.4,.55,.75,.95):
            time.sleep(delay)
            if self.page121(sid)!=current:raise Stop("Страница изменилась. Воспроизведение не подтверждено.")
            try:
                message=self.evaluate(sid,"checkplay",result["time"])["message"]
                if self.page121(sid)!=current:raise Stop("Страница изменилась во время воспроизведения.","NEEDS_CLARIFICATION")
                self.played121=sid,current,token
                return message
            except Stop as e:
                if e.state!="FAILED" or delay==.95:raise

    def named_target(self,sid,action,arg):
        # A dynamically populated result may not exist at DOMContentLoaded.
        # Only retry a pure lookup. Never retry a click, an ambiguous match,
        # a denied action or a coordinate after a navigation or reload.
        def document():
            frame=self.rpc("Page.getFrameTree",sid)["frameTree"]["frame"]
            if frame.get("unreachableUrl"):raise Stop("Страница недоступна. Проверь интернет.")
            return frame["id"],frame["loaderId"],frame["url"]
        original=document()
        def current():
            if document()!=original:raise Stop("Страница изменилась во время поиска. Нажатие отменено.")
        for delay in (0,.12,.24,.4,.6):
            if delay:
                time.sleep(delay)
                current()
                if not self.evaluate(sid,"inspect")["active"]:
                    raise Stop("Вкладка скрыта. Открой её в отдельном окне Астры.","NEEDS_CLARIFICATION")
            try:point=self.evaluate(sid,action,arg)
            except Stop as e:
                if e.state!="NOT_READY":raise
                if delay==.6:
                    raise Stop("Не нашла доступный элемент на текущей странице в отдельном окне Астры. Уточни надпись или вкладку.")
                continue
            current()
            return point

    def click(self,sid,action,arg,selected=None):
        frame=lambda:self.rpc("Page.getFrameTree",sid)["frameTree"]["frame"]
        before=frame()["url"]
        point=selected if selected is not None else self.named_target(sid,action,arg)
        if before!=frame()["url"]:raise Stop("Страница изменилась до нажатия.")
        if "link" in point:
            if destination121(before,point["link"]) and urlsplit(before).fragment==urlsplit(point["link"]).fragment:
                raise Stop("Эта ссылка уже открыта. Нового перехода не произошло.")
            self.go121(sid,point["link"])
            return "Открыла выбранную ссылку и проверила адрес."
        def pointer(kind,buttons=0):
            self.rpc("Input.dispatchMouseEvent",sid,type=kind,x=point["x"],y=point["y"],
                     button="none" if kind=="mouseMoved" else "left",buttons=buttons,
                     clickCount=0 if kind=="mouseMoved" else 1)
        pointer("mouseMoved")
        self.evaluate(sid,"pointerCheck")
        pointer("mousePressed",1)
        pointer("mouseReleased")
        for delay in (.06,.12,.24,.4,.6):
            time.sleep(delay)
            current=frame()
            if current["url"]!=before:
                if current.get("unreachableUrl") or not safe_url(current["url"]):break
                if not same_site(current["url"],before):raise Stop("Кнопка открыла другой сайт. Проверь страницу вручную.","NEEDS_CLARIFICATION")
                state=self.evaluate(sid,"inspect")
                if self.page121(sid)==current["url"] and state["ready"] and state["active"]:return "После нажатия открылась другая страница."
                continue
            try:result=self.evaluate(sid,"pointerOutcome","last" if delay==.6 else "")
            except Stop as e:
                # The document can change between the URL read and DOM lookup.
                if e.state!="FAILED" or frame()["url"]==before:raise
                continue
            if frame()["url"]!=before:continue
            if result["confirmed"]:return result["message"]
        end=frame()["url"]
        if safe_url(end) and not same_site(end,before):
            raise Stop("Кнопка открыла другой сайт. Проверь страницу вручную.","NEEDS_CLARIFICATION")
        raise Stop("Не удалось подтвердить результат нажатия. Не повторяю.")

    def visible(self,tabs):
        seen=[]
        for t in tabs:
            sid=self.attach(t["targetId"])
            visibility=self.rpc("Runtime.evaluate",sid,expression="document.visibilityState",returnByValue=True)
            if visibility["result"].get("value")=="visible":seen.append(t)
        if len(seen)==1:return seen[0]
        if len(seen)>1:raise Stop("Вижу несколько окон. Сверни лишние окна браузера Астры.","NEEDS_CLARIFICATION")
        raise Stop("Покажи нужную вкладку в отдельном окне Астры. Личные вкладки мне недоступны.","NEEDS_CLARIFICATION")

    def activate(self,tid,creating=False):
        self.rpc("Target.activateTarget",targetId=tid)
        sid=self.attach(tid)
        for i in range(45 if creating else 16):
            visibility=self.rpc("Runtime.evaluate",sid,expression="document.visibilityState",returnByValue=True)
            if visibility["result"].get("value")=="visible":return
            if creating and i in (8,20) and not self.allow_startup_tab and tid in self.owned:
                # The isolated Opera first-run UI can steal activation once.
                # Only request focus for this freshly created tab, never for a
                # foreign target, and always verify visibility before acting.
                self.rpc("Target.activateTarget",targetId=tid)
                self.rpc("Page.bringToFront",sid)
            time.sleep(.06)
        raise Stop("Не удалось подтвердить переключение вкладки.")

    def create(self):
        before=len(self.tabs())
        tid=self.rpc("Target.createTarget",url="about:blank")["targetId"]
        self.owned.append(tid)
        self.activate(tid,creating=True)
        if len(self.tabs())!=before+1:raise Stop("Не подтвердила новую вкладку.")
        return tid

    def run(self,action,arg):
        prior,self.played121=self.played121,None
        self.deadline=time.monotonic()+(35 if self.seq==0 else 26 if action in ("playTitle","playYouTube") else 13)
        tabs=self.tabs()
        first,self.first=self.first,False
        # Startup already opens about:blank. Do not accumulate phantom tabs.
        blank=first and len(tabs)==1 and tabs[0]["url"]=="about:blank"
        destination=None
        if action in ("site","siteNew"):
            destination=SITES.get(arg)
            if not destination:raise Stop("Незнакомый сайт.","UNSUPPORTED")
            choices=[r for r in tabs if same_site(r["url"],destination)] if action=="site" else []
            if len(choices)>1:raise Stop("Открыто несколько вкладок сайта. Уточни номер.","NEEDS_CLARIFICATION")
            if choices:
                tid=choices[0]["targetId"]
                self.activate(tid)
                self.evaluate(self.attach(tid),"inspect")
                if not any(r["targetId"]==tid and same_site(r["url"],destination) for r in self.tabs()):
                    raise Stop("Вкладка успела измениться.")
                return "Перешла на вкладку "+arg+"."
            tid=tabs[0]["targetId"] if blank else self.create()
            action,arg="navigate",destination
        elif action in ("new","open","searchNew") or (action in ("navigate","search","playYouTube") and not tabs):
            if action=="open" and tabs:
                current=tabs[0] if len(tabs)==1 else self.visible(tabs)
                self.activate(current["targetId"])
                return "Открыла выделенное окно браузера."
            tid=tabs[0]["targetId"] if blank else self.create()
            if action in ("new","open"):return "Открыла вкладку в выделенном окне."
        else:
            if not tabs:raise Stop("Открой вкладку в выделенном окне Астры.")
            t=self.visible(tabs)
            tid=t["targetId"]
            if action in ("next","prev","video","tab","ordinal"):
                if action=="video":
                    dest=self.video
                    if not dest or not any(r["targetId"]==dest for r in tabs):raise Stop("Не нашла вкладку с видео.")
                elif action=="ordinal":
                    if not re.fullmatch(r"[0-9]{1,2}",arg) or not 1<=int(arg)<=len(tabs):
                        raise Stop("Такой вкладки нет. Уточни номер.","NEEDS_CLARIFICATION")
                    dest=tabs[int(arg)-1]["targetId"]
                elif action=="tab":
                    matches=[r["targetId"] for r in tab_matches(tabs,arg)]
                    if not matches:raise Stop("Не нашла вкладку в окне Астры. Назови сайт или номер вкладки.","NEEDS_CLARIFICATION")
                    if len(matches)!=1:raise Stop("Нашла несколько вкладок. Уточни номер.","NEEDS_CLARIFICATION")
                    dest=matches[0]
                else:
                    if len(tabs)<2:raise Stop("Здесь одна вкладка.")
                    dest=tabs[(tabs.index(t)+(1 if action=="next" else -1))%len(tabs)]["targetId"]
                self.activate(dest)
                return "Выбрала вкладку и проверила её активность."
            if action=="close":
                if len(tabs)<2:raise Stop("Последнюю вкладку оставляю открытой.")
                self.rpc("Target.closeTarget",targetId=tid)
                for _ in range(20):
                    remaining=self.tabs()
                    if len(remaining)==len(tabs)-1 and not any(r["targetId"]==tid for r in remaining):return "Закрыла вкладку."
                    time.sleep(.08)
                raise Stop("Не удалось подтвердить закрытие.")
        sid=self.attach(tid)
        try:
            if action=="resultNew":
                url=self.evaluate(sid,action,arg)["link"]
                if not safe_url(url):raise Stop("Ссылка недоступна.")
                tid=self.create()
                sid=self.attach(tid)
                action,arg="navigate",url
            if action in ("click","color"):return self.click(sid,action,arg)
            if action in ("playTitle","playYouTube","play"):
                message=self.play121(sid,action,arg)
                self.video=tid
                return message
            if action in ("navigate","search","searchNew","result","link","refresh","back","forward"):
                target=""
                if action=="link":target=self.named_target(sid,action,arg)["link"]
                elif action=="result":target=self.evaluate(sid,action,arg)["link"]
                elif action=="navigate":target=arg
                elif action.startswith("search"):target=search_url(arg)
                before=self.rpc("Page.getFrameTree",sid)["frameTree"]["frame"]
                if target:
                    if not safe_url(target):raise Stop("Разрешены только общедоступные адреса HTTP и HTTPS.")
                    reply=self.rpc("Page.navigate",sid,url=target)
                    if reply.get("errorText"):raise Stop("Не удалось загрузить страницу. Проверь интернет.")
                elif action=="refresh":self.rpc("Page.reload",sid)
                else:
                    hist=self.rpc("Page.getNavigationHistory",sid)
                    idx=hist["currentIndex"]+(1 if action=="forward" else -1)
                    if idx<0 or idx>=len(hist["entries"]):raise Stop("В этом направлении нет страниц.")
                    entry=hist["entries"][idx]
                    self.rpc("Page.navigateToHistoryEntry",sid,entryId=entry["id"])
                for _ in range(60):
                    time.sleep(.1)
                    frame=self.rpc("Page.getFrameTree",sid)["frameTree"]["frame"]
                    if frame.get("unreachableUrl"):raise Stop("Страница недоступна. Проверь соединение.")
                    if before.get("loaderId")==frame.get("loaderId") and before["url"]==frame["url"]:continue
                    info=self.evaluate(sid,"inspect")
                    if action.startswith("search") and parse_qs(urlsplit(frame["url"]).query).get("q")!=[arg]:
                        if info["ready"] and urlsplit(frame["url"]).hostname=="consent.google.com":
                            raise Stop("Поисковик спрашивает о cookie. Выбери вариант вручную или назови кнопку.","NEEDS_CLARIFICATION")
                        continue
                    if info["ready"]:
                        if action=="link" and (not info["active"] or not same_site(frame["url"],target)):
                            raise Stop("Ссылка открыла другой сайт. Проверь страницу вручную.","PERMISSION_REQUIRED")
                        if destination and (not info["active"] or not same_site(frame["url"],destination)):
                            raise Stop("Сайт перенаправил на другую страницу. Проверь её вручную.","PERMISSION_REQUIRED")
                        return "Отправила запрос в поиск." if action.startswith("search") else "Проверила переход на страницу."
                raise Stop("Не получила подтверждение загрузки.")
            before_full=self.page121(sid) if action in ("fullscreen","exitfull") else ""
            if action=="fullscreen" and arg:
                if arg!="afterPlay121" or not prior or prior[:2]!=(sid,before_full):
                    raise Stop("Вкладка с запущенным видео изменилась. Не разворачиваю другой плеер.","NEEDS_CLARIFICATION")
                arg=prior[2]
            result=self.evaluate(sid,action,arg)
            if action in ("fullscreen","exitfull"):
                time.sleep(.55)
                if self.page121(sid)!=before_full:raise Stop("Вкладка изменилась. Режим экрана не подтверждён.","NEEDS_CLARIFICATION")
                result=self.evaluate(sid,{"fullscreen":"checkfull","exitfull":"checkexit"}[action],arg if action=="fullscreen" else "")
                if self.page121(sid)!=before_full:raise Stop("Страница изменилась. Режим экрана не подтверждён.","NEEDS_CLARIFICATION")
            if action in ("pause","fullscreen","volume","mute","unmute","louder","softer","exitfull"):self.video=tid
            return result["message"]
        finally:
            if self.closed:raise Stop("Управление остановлено.","CANCELLED")

def action(home,a):
    name,op,arg=a.get("browser"),a.get("action"),a.get("arg","")
    if name not in ("chrome","opera") or op not in ACTIONS or not isinstance(arg,str) or len(arg)>240:
        return dict(state="UNSUPPORTED",message="Недоступная команда браузера.")
    if op in ("site","siteNew") and arg not in SITES:
        return dict(state="UNSUPPORTED",message="Незнакомый сайт.")
    if not operation.acquire(False):return dict(state="FAILED",message="Ещё выполняю предыдущее действие.")
    try:
        with registry:
            if name not in clients:
                if op not in ("open","new","search","searchNew","navigate","site","siteNew","playYouTube"):
                    raise Stop("Сначала открой "+("Opera" if name=="opera" else "Chrome")+" через Астру. Кнопки доступны только в её отдельном окне.")
                clients[name]=Browser(home,name)
            engine=clients[name]
        text=engine.run(op,arg)
        return dict(state="VERIFIED",message=text)
    except Stop as e:
        with registry:
            connected=name in clients and not clients[name].closed and clients[name].p.poll() is None
        return dict(state=e.state,message=str(e),connected119=connected)
    except queue.Empty:
        return dict(state="FAILED",message="Браузер ещё не ответил. Проверь окно. Команду не повторяю.")
    except (EOFError,OSError,ValueError,KeyError):
        with registry:
            if name in clients:clients.pop(name).close()
        return dict(state="FAILED",message="Соединение с браузером прервано. Открой его заново через Астру.")
    finally:operation.release()
