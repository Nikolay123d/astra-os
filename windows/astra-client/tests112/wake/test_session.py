"""State transitions with no input driver or LLM, deterministic session checks."""
import json, threading, time, sys
from pathlib import Path
if len(sys.argv)>1:sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import listener

class Profile:
    settings={}
    lock=threading.RLock()
    def save(self):pass
c=Profile()
d=listener.Listener()
def no_input(*args):
    raise AssertionError("This test must never open the microphone")
listener.frames=no_input
listener.devices=lambda:[dict(id="default",label="Default")]
def req(mode,**kwargs):
    return d.request(dict(mode=mode, **kwargs),c)
def test():
    assert req("patrol",auto=True).get("error")
    assert req("talk").get("error")
    assert req("poll")["state"]=="DISABLED" and d.process is None
    assert req("configure",auto=True,device="unavailable").get("error")
    assert req("configure",auto=True,device="default")["wake"]["configured"]
    assert req("off",seq=3)["mode"]=="off"
    assert req("patrol",auto=True,seq=2)["mode"]=="off" and d.process is None
    ready=threading.Event()
    calls=[]
    def capture(stop):
        calls.append(1)
        if len(calls)==1:raise OSError()
        with d.lock:d.state="ready";d.message=""
        ready.set()
        stop.wait(3)
    d._capture=capture
    assert req("patrol",auto=True,seq=4)["state"]=="IDLE"
    assert ready.wait(2) and len(calls)==2
    assert req("poll")["state"]=="LISTENING_FOR_WAKE_WORD"
    d._hear("Привет, Астра, открой браузер",1)
    reply=req("poll")
    assert reply["state"]=="LISTENING_FOR_COMMAND" and reply["phrase"]=="открой браузер"
    assert req("poll",processing=True)["state"]=="PROCESSING"
    d._hear("Астра, стоп",4)
    assert req("poll")["phrase"]=="стоп"
    assert req("poll",speaking=True,echo=True)["state"]=="SPEAKING"
    d._hear("Замолчи.",6)
    assert not req("poll",speaking=True)["phrase"]
    d._hear("Замолчи.",8)
    assert req("poll")["phrase"]=="стоп"
    d._hear("Спасибо, Астра",9)
    assert req("poll")["mode"]=="patrol"
    d._hear("Открой браузер",9.6)
    assert not req("poll")["phrase"]
    assert req("off")["state"]=="DISABLED"
    d.process.join(1)
    assert not d.process.is_alive()
    assert not req("configure",auto=False,device="default")["wake"]["auto"]
    assert req("patrol",auto=True).get("error")
    d.state="error"
    assert req("poll")["state"]=="ERROR"
if __name__=="__main__":
    test()
    print("Consent / revoke, stale messages, seven states, stop, echo, injected input failure + recovery verified. No physical input.")
