"""Local diagrams and bounded raster adapters. No document text in cloud requests."""
from pathlib import Path
import io
import os
import queue
import re
import threading
import time

def kind(text):
    if re.search(r"(?i)\b(?:схем[ау]|диаграмм[ау]|схему|діаграму|diagram|flowchart)\b",text):return "diagram"
    if re.search(r"(?i)\b(?:карточк[ау]|картку|card|инфографик[ау])\b",text):return "card"
    return "raster"

def local(topic,prompt,style):
    from PIL import Image,ImageDraw,ImageFont
    fonts=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    def font(px,bold=False):
        for file in (fonts/("segoeuib.ttf" if bold else "segoeui.ttf"),
                     Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
            if file.is_file():return ImageFont.truetype(str(file),px)
        raise OSError("No Unicode font")
    image=Image.new("RGB",(1200,675),"#04132e")
    d=ImageDraw.Draw(image)
    for y in range(675):
        d.line((0,y,1200,y),fill=(5+y//65,20+y//34,48+y//18))
    d.rounded_rectangle((34,34,1166,641),radius=34,outline="#298591",width=2)
    d.text((83,68),"✦   ASTRA OS",fill="#5dffe0",font=font(25,True))
    def fit(value,x,y,w,max_lines,px,color,bold=False):
        for size in range(px,15,-2):
            face=font(size,bold)
            lines=[""]
            for word in value.split():
                item=(lines[-1]+" "+word).strip()
                if d.textlength(item,font=face)>w:lines.append(word)
                else:lines[-1]=item
            if len(lines)<=max_lines and all(d.textlength(line,font=face)<=w for line in lines):
                d.multiline_text((x,y),"\n".join(lines),font=face,fill=color,spacing=7)
                return
        raise ValueError("Text does not fit on the card")
    fit(topic,82,136,1020,3,44,"#f1f8ff",True)
    items=[s.strip() for s in re.split(r"\s*(?:→|->|;|\n)\s*",prompt) if s.strip()]
    if style=="diagram" and len(items)>=2:
        if len(items)>5:raise ValueError("Too many diagram items")
        step=1056//len(items)
        for i,label in enumerate(items):
            left=76+i*step
            color=("#63fce5","#88cfff","#c1a0ff")[i%3]
            d.rounded_rectangle((left,350,left+step-36,553),radius=20,fill="#0b2346",outline=color,width=3)
            d.text((left+16,367),f"{i+1:02d}",font=font(23,True),fill=color)
            fit(label,left+16,416,step-70,4,26,"#f8fbff")
            if i:
                d.line((left-30,450,left-8,450),fill=color,width=3)
                d.polygon([(left-14,444),(left-5,450),(left-14,456)],fill=color)
    else:
        d.line((85,335,1110,335),fill="#55e4d7",width=2)
        fit(prompt,84,375,1010,5,34,"#abddff")
    return image

class Cancel:
    def __init__(self,parent,deadline):
        self.parent,self.deadline=parent,deadline
        self.stop=threading.Event()
    def is_set(self):
        return self.stop.is_set() or time.monotonic()>=self.deadline or bool(self.parent and self.parent.is_set())
    def wait(self,n):
        end=min(time.monotonic()+n,self.deadline)
        while not self.is_set() and (left:=end-time.monotonic())>0:
            self.stop.wait(min(.1,left))
        return self.is_set()

def bounded(adapter,cancel,timeout):
    """Stop waiting on a provider even when its socket or DNS is stalled."""
    deadline=time.monotonic()+max(.05,min(25,timeout))
    token=Cancel(cancel,deadline)
    box=queue.Queue(1)
    def worker():
        try:box.put((True,adapter(token)))
        except Exception as exc:box.put((False,exc))
    threading.Thread(target=worker,daemon=True,name="AstraVisual").start()
    while not token.is_set():
        try:ok,item=box.get(timeout=min(.1,max(.001,deadline-time.monotonic())))
        except queue.Empty:continue
        if token.is_set():break
        if ok:return item
        raise item
    token.stop.set()
    if cancel and cancel.is_set():raise InterruptedError("cancelled")
    raise TimeoutError("visual deadline")

def code(exc):
    import socket
    if isinstance(exc,InterruptedError):return "CANCELLED"
    if isinstance(exc,TimeoutError) or type(exc).__name__=="QueueExpired":return "TIMEOUT"
    if isinstance(exc,socket.gaierror) or getattr(exc,"reason","")=="dns_error":return "DNS_ERROR"
    status=getattr(exc,"http",0) or getattr(exc,"code",0)
    if type(status) is int and 400<=status<=599:return f"HTTP_{status}"
    return "PROVIDER_ERROR"

def generate(request,home,*,adapter=None,provider="none",cancel=None):
    """Adapters return image bytes. Only this caller may commit a verified artifact."""
    from PIL import Image
    import services125 as svc
    start=time.monotonic()
    def outcome(status,reason,artifact=None):
        return dict(status=status,artifact_path=artifact["name"] if artifact else None,
                    provider=provider,diagnostic_code=reason,elapsed_ms=round(1000*(time.monotonic()-start)))
    style=request["kind"]
    topic=request["topic"].strip()
    prompt=request["prompt"].strip()
    formats=[f for f in request["formats"] if f in ("png","webp")]
    if not topic or not prompt or not formats or style not in ("card","diagram","raster"):
        return outcome("error","INVALID_VISUAL")
    if cancel and cancel.is_set():return outcome("skipped","CANCELLED")
    try:
        if style=="raster":
            if adapter is None:return outcome("skipped","NO_KEY")
            data=bounded(adapter,cancel,request["timeout_sec"])
        else:
            provider="Pillow"
            image=local(topic,prompt,style)
            buffer=io.BytesIO()
            image.save(buffer,format="PNG")
            data=buffer.getvalue()
        if cancel and cancel.is_set():return outcome("skipped","CANCELLED")
        artifact=svc._save(home,data,formats[0])
        return outcome("ok","OK",artifact)
    except (OSError,ValueError,TypeError,RuntimeError) as exc:
        return outcome("error",code(exc))
