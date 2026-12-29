"""Runtime observations, never grants. Snapshot per chat window, never used for authorization."""
from contextvars import ContextVar
from difflib import SequenceMatcher
import re,time,threading,json

keys=("browser_open","browser_active_tab","window_close","screen_capture","local_apps","web_search")
labels=("открывать браузер","читать вкладку по запросу","закрывать просмотр фото",
        "читать экран по команде","запускать программы из каталога","искать в сети")
sessions={}
lock=threading.Lock()
context=ContextVar("capabilities",default=None)
def observe(window,packed):
    if not re.fullmatch("[0-9a-f]{32}",window) or not re.fullmatch("[01]{6}",packed):return
    with lock:
        if len(sessions)>64:sessions.pop(next(iter(sessions)))
        sessions[window]=(time.monotonic(),packed)
def current(window="",mode="local"):
    with lock:ts,bits=sessions.get(window,(0,"000000"))
    if time.monotonic()-ts>90:bits="000000"
    active=dict(zip(keys,[b=="1" for b in bits]))
    active["web_search"]=active["web_search"] and mode=="web"
    return active
def prompt():
    caps=context.get() or current()
    return "\ncapabilities="+json.dumps(caps,separators=(",",":"))+". Это инструменты приложения. Не утверждай, что действие выполнено."
def status(window,mode):
    caps=current(window,mode)
    actions=[label for k,label in zip(keys,labels) if caps[k]]
    return ("Сейчас могу "+", ".join(actions)+"." if actions else "Сейчас доступна переписка. Открой настольный чат для управления.")+(
        " Сеть проверяю при запросе." if caps["web_search"] else " Поиск выключен." if mode=="local" else "")
def asked(line):
    return bool(re.fullmatch(r"(?:(?:астра|скажи|а|ну|мне|пожалуйста|ты|вообще|реально) )*(?:что (?:ты )?(?:(?:реально|еще|сейчас|вообще|прямо сейчас) )*(?:умеешь|можешь)(?: делать)?(?: прямо сейчас| сейчас)?|какие (?:у тебя|твои) (?:возможности|навыки)|у тебя есть (?:интернет|доступ к интернету)|заполучи доступ к интернету)",norm(line)))
def norm(text):
    return " ".join(re.findall(r"\w+",text.casefold().replace("ё","е")))[:800]
def repeats(text,previous):
    a=norm(text)
    if not a:return False
    return any(SequenceMatcher(None,a,norm(b),autojunk=False).ratio()>.80 for b in previous[:2])
def guarded(text,previous,window,mode):
    if not repeats(text,previous):return text
    for option in (status(window,mode),"Повторяюсь. Давай начнём с конкретного действия. Что открыть или проверить?",
                   "Сбросила повтор. Уточни, какой результат тебе нужен."):
        if not repeats(option,previous):return option
    return "Уточни запрос, пожалуйста."
