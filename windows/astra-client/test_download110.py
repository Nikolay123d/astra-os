from weights import *
import threading
folder=Path("out/win110/qa-models")
pause=threading.Event()
p=folder/(FILE+".part")
old=p.stat().st_size if p.exists() else 0
last=old
def status(**r):
    global last
    if "state" in r or r.get("done",0)-last>100000000:
        print(r,flush=True)
        last=r.get("done",last)
    if old==0 and r.get("done",0)>3000000 and r.get("speed"):pause.set()
if not old and not (folder/FILE).exists():
    assert not download(folder,pause,status) and p.stat().st_size>0
    print("Paused at",p.stat().st_size,flush=True)
old=-1
pause.clear()
file=download(folder,pause,status)
print("Resumed, verified",file,digest(file))
