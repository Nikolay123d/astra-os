"""Opt-in local live test. No transcripts, audio, commands or profile access."""
from pathlib import Path
import tkinter as tk,sys,json,time,os,hashlib
root=Path(__file__).resolve().parents[1]/"out/win113"
sys.path.insert(0,str(root/"release"))
import listener
clock=time.monotonic
source=hashlib.sha256((root/"release/listener.py").read_bytes()).hexdigest()
if source!=hashlib.sha256((root.parents[1]/"listener.py").read_bytes()).hexdigest():
    raise RuntimeError("Stage the current listener first")
report=root/("mic-trial-"+time.strftime("%Y%m%d-%H%M%S")+".json")

# Keep only counters for capture starvation, clipping and classifier stages.
stats={}
class Meter(listener.Listener):
    def _hear(self,raw,now):
        stats["frames"]=stats.get("frames",0)+1
        if raw:
            stats["words"]=stats.get("words",0)+1
            if "привет" in raw:stats["hi"]=stats.get("hi",0)+1
            if listener.clean(raw)=="привет":stats["hiOnly"]=stats.get("hiOnly",0)+1
            if "астр" in raw:stats["name"]=stats.get("name",0)+1
        return super()._hear(raw,now)
l=Meter()
t=tk.Tk();t.title("ASTRA OS    •    Проверка микрофона");t.geometry('630x370+135+90')
t.attributes("-topmost", True)
bg='#041632'; mint='#54ffdf';t.configure(bg=bg)
def label(text,size,color='white',weight='normal'):
 v=tk.Label(t,text=text,fg=color,bg=bg,font=('Segoe UI',size,weight),wraplength=596,justify="center");v.pack(pady=5);return v
label("✦   ASTRA OS     /     ЖИВОЙ МИКРОФОН",12,mint)
counter=label('Проверка 20 активаций',18)
main=label('Нажми «Начать», когда будешь готов',20,mint,'bold')
bar=tk.Canvas(t,bg="#16385b",width=516,height=6,highlightthickness=0);bar.pack(pady=8)
info=label("В каждой попытке скажи «Привет, Астра» один раз. После сигнала жди следующего номера. Звук и текст не сохраняются.",13)
row=tk.Frame(t,bg=bg);row.pack(pady=12)
results=[];start=peak=ready=next_at=0;running=False;deadline=clock()+240
def save(status):
 f=report
 f.write_text(json.dumps(dict(source=source,status=status,device='Windows default 16kHz mono',trials=results,count=len(results),success=sum(x['detected'] for x in results)),indent=2),"utf8")
def close():
 l.control('off');save("complete" if len(results)==20 else "cancelled");t.destroy()
t.protocol("WM_DELETE_WINDOW",close);t.bind('<Escape>',lambda e:close())
def begin():
 global running,deadline
 btn.pack_forget();running=True;deadline=clock()+240;l.control('patrol');main.config(text='Загружаю местное распознавание…',fg='#b8d2ff');save("loading")
btn=tk.Button(row,text='Начать',command=begin,font=('Segoe UI',14,'bold'),bg=mint,fg=bg,padx=22);btn.pack(side='left',padx=12)
stop=tk.Button(row,text='Закрыть',command=close,font=('Segoe UI',14),bg='#203e63',fg='white',padx=20);stop.pack(side='left',padx=12)
def poll():
 global start,ready,peak,running,next_at
 now=clock()
 if now>deadline:close();return
 if running:
    r=l.control("poll",muted=bool(ready and not start and now<next_at))
    if r['mode']=='off':
        main.config(text='Не удалось включить микрофон',fg='orange');running=False;save("error")
    elif start or r["state"]=="LISTENING_FOR_WAKE_WORD" or r['mode']=='talk':
        if not ready:
            ready=now;next_at=now+1.6;main.config(text="Приготовься…");info.config(text='Говори обычным голосом на зелёный сигнал.')
        if now>=next_at and not start:
            stats.clear();l.control("patrol");start=now;peak=0
            counter.config(text=f"Попытка  {len(results)+1} / 20     •     Успешно  {sum(x['detected'] for x in results)}")
            main.config(text='Скажи «Привет, Астра»',fg=mint)
            info.config(text='Один раз, спокойным голосом, в своём темпе. Не повышай голос. После 10-й попытки попробуй отодвинуться чуть дальше.')
        elif start:
            peak=max(peak,r["level"]);bar.delete('all');bar.create_rectangle(0,0,min(516,6*r['level']),6,fill=mint)
            detected=r["mode"]=="talk"
            if detected or now-start>=5.6:
                results.append(dict(index=len(results)+1,detected=bool(detected),window_s=round(now-start,3),peak=peak,stats=dict(stats)))
                save("running");start=0;next_at=now+1.4;l.control("patrol",muted=True)
                main.config(text='Услышала ✓' if detected else 'Не распознано',fg='#d6c6ff' if detected else '#ffc383')
                info.config(text='Пауза. Подожди следующего номера.')
                if len(results)==20:
                    running=False;l.control("off");save("complete");counter.config(text="Проверка завершена")
                    main.config(text=f"Распознано  {sum(x['detected'] for x in results)} из 20",fg=mint);info.config(text="Микрофон теста отключён.");t.after(12000,close)
        elif now<next_at and len(results)>0:l.control("poll",muted=True)
 t.after(85,poll)
t.after(85,poll);t.mainloop()
