"""Exercise the actual listener thread using our synthetic fixtures instead of WinMM."""
from pathlib import Path
import sys,time,json,threading,hashlib
C=Path(__file__).resolve().parent
R=C/"out/win116/release"
O=C/"out/win116"
sys.path[:0]=[str(R),str(C),str(R/"speech")]
from test_compare114 import audio
import asr114,listener
from types import SimpleNamespace
assert Path(sys.executable).parent==R/"runtime"
m=asr114.Manager(O/"retest")
assert m.engine=='giga' and m.ready('giga')
l=listener.Listener()
l.asr=m
client=SimpleNamespace(settings={})
F=listener.FRAME
silent=bytes(F)
def feed(stop,device):
    for i in range(10):yield silent
    while not stop.is_set():
        if queue:
            yield queue.pop(0)
        else:
            time.sleep(.015)
            yield silent
queue=[]
listener.frames=feed
events=[]
original=m.transcribe
def traced(pcm,lang=None):
    text=original(pcm,lang)
    events.append(dict(bytes=len(pcm),text=text))
    return text
m.transcribe=traced
data={"mode":"synthetic PCM, no microphone, WinMM source replaced","listener_sha256":hashlib.sha256((R/"listener.py").read_bytes()).hexdigest(),"frames":F,"steps":[],"giga":events}
def poll(case,want,timeout):
    until=time.monotonic()+timeout
    while True:
        time.sleep(.04)
        a=l.request(dict(mode="poll"),client)
        assert a.get('state')!="ERROR",a
        if want(a) or time.monotonic()>until:break
    print(case,a,flush=True)
    data['steps'].append(dict(case=case,actual=a))
    assert want(a),case
def put(name):
    pcm=audio(name)[1]
    queue.extend([silent]*8+[pcm[k:k+F].ljust(F,b'\0') for k in range(0,len(pcm),F)]+[silent]*36)
try:
    assert l.request(dict(mode="patrol"),client).get("error") and not l.process
    assert l.request(dict(mode="patrol",approved=True),client)["mode"]=='patrol'
    poll("first frame",lambda a:a["state"]=="LISTENING_FOR_WAKE_WORD",20)
    put("irina-1.wav")
    poll("wake and command",lambda a:a.get("phrase")=="открой браузер" and a["mode"]=="talk",60)
    assert events and "браузер" in events[-1]["text"].lower()
    put("irina-5.wav")
    poll("dictation",lambda a:'андрей' in a.get("phrase",""),60)
    assert events and 'андрей' in events[-1]["text"].lower()
    before=len(events)
    put("irina-6.wav")
    poll("next command",lambda a:a.get("phrase")=="открой браузер",60)
    assert before<len(events)
    put("irina-11.wav")
    poll("voice stop",lambda a:a['mode']=='off' and a['state']=='DISABLED',10)
    data["complete"]=True
finally:
    l.request(dict(mode="off"),client)
    if l.process:l.process.join(3)
    m.close()
    (O/"pipeline.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")

