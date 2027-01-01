"""Local wake + one utterance at a time. Never persist audio. No hooks or startup."""
import ctypes as c
import json, os, re, threading, time, subprocess, select, math, hashlib
from pathlib import Path
from array import array
from operator import mul
from contextlib import closing

ROOT=Path(__file__).resolve().parent
RATE=16000
FRAME=1600  # 50 ms, mono PCM16
NAME=r"(?:астра|astra|астро|остра|астру|а стра|ас тра|аст ра|астры|(?:а стая|астрея)(?= (?:найди|открой|покажи|включи|посмотри|перейди) ))"
HI=r"(?:(?:ну|эй|да|а) )?привет"
WAKE=re.compile(r"^"+HI+r" ?"+NAME+r"(?= |$)")
# Use the grammar to confirm an acoustic near miss only. Never accept names
# or commands invented by this small vocabulary. Preserve the free ASR tail.
NEAR=re.compile(r"(?:(?:ну|эй|да|а) )?(?:привет|привед|ривет|привит|при вет) "
                r"(?:астра|астру|астре|астрая|астраа|астро|остро|астр|астра и|аста|аса|аст ар|астора|астрою|"
                r"астор|астара|астрал|а стро|а стра|а ст ре|аст ра|а строю|а сто|ас тра|а стая|стая|стра|остра|острою|астрея)"
                r"(?: (?P<tail>.+))?")
GRAMMAR=json.dumps(["привет астра","привет","привет настя","привет андрей","привет саша",
    "привет алиса","привет ира","привет ассистент","привет мастер","привет кастро",
    "привет астрахань","привет завтра","привет всем","привет астронавт","привет друзья",
    "привет алекс","привет как дела","астра","здравствуйте","костя","дима","алло","[unk]"],ensure_ascii=False).encode("utf8")
OTHER=re.compile(r"привет (?:настя|андрей|саша|алиса|ира|ассистент|мастер|кастро|астрахань|завтра|всем|астронавт|друзья|алекс|как дела|костя|дима)(?: |$)")
PATROL=re.compile(r"^(?:(?:астра|astra) )?(?:(?:перейди|переходи|вернись|возвращайся|уходи|уйди|включи|начни) )?(?:в |на )?(?:режим )?(?:(?P<hunt>охот[аыу])|патрулировани[ея]|патрул[ья]|дежурство|ожидани[ея])$")
OFF=re.compile(r"^(?:(?:астра|astra) )?(?:выключи|отключи|закрой) (?:микрофон|голосовой (?:режим|чат))$")
LESSON=r"(?:останови|остановить|выключи|заверши|закрой|прекрати|прерви|пропусти) (?:обучени[ея]|рассказ|тур|инструкцию)"
STOP=re.compile(r"^(?:(?:астра|astra) )?(?:стоп|хватит|замолчи|остановись|останови ответ|прекрати|"+LESSON+r")$")
NOISE=re.compile(r"э+|м+|мы|ма|а+|ну|такш|эм")
def threshold(value):
    return max(0,min(100,value)) if type(value) is int else 0

def consented(cfg):
    # Older profiles had only the explicit "listen for wake word at startup"
    # checkbox. Choosing a device or running a one-minute test is not consent.
    return cfg.get("consent",cfg.get("auto")) is True

def control_tag(text):
    if OFF.fullmatch(text):return "off"
    if re.search(LESSON,text):return "tour"
    return "stop" if text.endswith("стоп") else "quiet"

def clean(text):
    return " ".join(re.sub(r"[!?,.;:—–…«»„“”]+"," ",text.casefold().replace("ё","е")).split())

def decide(mode,text):
    if mode=="off":return "off",""
    text=clean(text)
    wake=WAKE.match(text)
    if mode=="patrol" and not wake:return mode,""
    if wake:text=text[wake.end():].strip()
    if PATROL.fullmatch(text) or text in ("спасибо астра","спасибо astra","астра спасибо","заверши разговор"):
        return "patrol",""
    if OFF.fullmatch(text):return "off",""
    if STOP.fullmatch(text):return "talk","стоп"
    if all(NOISE.fullmatch(word) for word in text.split()):text=""
    return "talk",text

class MicCaps(c.Structure):
    _fields_=[("manufacturer",c.c_ushort),("product",c.c_ushort),("version",c.c_uint),
              ("name",c.c_wchar*32),("formats",c.c_uint),("channels",c.c_ushort),("reserved",c.c_ushort)]

def devices():
    rows=[dict(id="default",label="Системный микрофон",index=-1)]
    if os.name!="nt":return rows
    winmm=c.windll.winmm
    count={}
    for i in range(winmm.waveInGetNumDevs()):
        caps=MicCaps()
        if winmm.waveInGetDevCapsW(i,c.byref(caps),c.sizeof(caps)):continue
        fingerprint=f"{caps.manufacturer}/{caps.product}/{caps.name}"
        token=hashlib.sha256(fingerprint.encode()).hexdigest()[:16]
        count[token]=count.get(token,0)+1
        suffix=f" ({count[token]})" if count[token]>1 else ""
        rows.append(dict(id=token+"-"+str(count[token]),label=caps.name+suffix,index=i))
    return rows

class Wave(c.Structure):
    _pack_=1
    _fields_=[("tag",c.c_ushort),("channels",c.c_ushort),("rate",c.c_uint),("bps",c.c_uint),("align",c.c_ushort),("bits",c.c_ushort),("extra",c.c_ushort)]
class Header(c.Structure):
    _fields_=[("data",c.c_void_p),("size",c.c_uint),("used",c.c_uint),("user",c.c_size_t),("flags",c.c_uint),("loops",c.c_uint),("next",c.c_void_p),("reserved",c.c_size_t)]
def frames(stop,device="default"):
    if os.name!="nt":
        with subprocess.Popen(["parec","--raw","--format=s16le","--channels=1","--rate=16000","--latency-msec=90"],stdout=subprocess.PIPE,bufsize=0) as proc:
            try:
                while not stop.is_set():
                    if select.select([proc.stdout],[],[],.15)[0]:
                        data=proc.stdout.read(3200)
                        if not data:raise OSError()
                        yield data
            finally:proc.terminate()
        return
    index=next((d["index"] for d in devices() if d["id"]==device),None)
    if index is None:raise OSError("Device unavailable")
    lib=c.windll.winmm
    handle=c.c_void_p()
    def check(code):
        if code:raise OSError(code)
    fmt=Wave(1,1,16000,32000,2,16,0)
    check(lib.waveInOpen(c.byref(handle),index,c.byref(fmt),0,0,0))
    buffers=[c.create_string_buffer(FRAME) for _ in range(48)]
    queue=[]
    try:
        for buf in buffers:
            h=Header(c.addressof(buf),len(buf))
            check(lib.waveInPrepareHeader(handle,c.byref(h),c.sizeof(h)))
            queue.append(h)
            check(lib.waveInAddBuffer(handle,c.byref(h),c.sizeof(h)))
        check(lib.waveInStart(handle))
        received=time.monotonic()
        while not stop.is_set():
            h=queue[0]
            if not h.flags&1:
                if time.monotonic()-received>2.5:raise OSError("Audio input stalled")
                stop.wait(.012)
                continue
            received=time.monotonic()
            data=c.string_at(h.data,h.used)
            h.used=0
            check(lib.waveInAddBuffer(handle,c.byref(h),c.sizeof(h)))
            queue.append(queue.pop(0))
            yield data
    finally:
        lib.waveInReset(handle)
        for h in queue:lib.waveInUnprepareHeader(handle,c.byref(h),c.sizeof(h))
        lib.waveInClose(handle)

class Decoder:
    """Continuous Vosk with bounded adaptive gain and silence endpointing.
    Silence always reaches Vosk internally, including consonants before onset.
    """
    def __init__(self,l,recheck=True):
        self.listener=l
        self.recheck=recheck
        self.lib=l.lib
        self.keyword=None
        self.rec=l.lib.vosk_recognizer_new(l.model,RATE)
        if not self.rec:raise RuntimeError("decoder")
        self.level=0
        self.noise=18.
        self.gain=1.
        self.reset()
    def close(self):
        if self.keyword:self.lib.vosk_recognizer_free(self.keyword);self.keyword=None
        if self.rec:self.lib.vosk_recognizer_free(self.rec);self.rec=None
    def reset(self):
        self.lib.vosk_recognizer_reset(self.rec)
        self.greeting=[]
        self.frames=[]
        self.clear_audio()
        self.live=False
        self.silence=self.elapsed=0.
        self.hit=""
        self.floor=[]
    def clear_audio(self):
        self.segment=[]
        self.voiced_seconds=0.
        self.audio_epoch=None
        self.parts=[]
        self.spoken=0.

    def keyphrase(self,frames,*,split=False,strict=False):
        # A second recognizer shares the same acoustic model. Lazy allocation,
        # no second continuous stream and at most 4.5 seconds per check.
        if not frames or self.listener.speaking:return False
        try:
            if not self.keyword:
                make=self.lib.vosk_recognizer_new_grm
                make.restype=c.c_void_p
                make.argtypes=[c.c_void_p,c.c_float,c.c_char_p]
                words=self.lib.vosk_recognizer_set_words
                words.restype=None;words.argtypes=[c.c_void_p,c.c_int]
                self.keyword=make(self.listener.model,RATE,GRAMMAR)
                if not self.keyword:return False
                words(self.keyword,1)
            self.lib.vosk_recognizer_reset(self.keyword)
            raw=b"".join(frames[:90])
            if self.lib.vosk_recognizer_accept_waveform(self.keyword,raw,len(raw))<0:return False
            result=json.loads(self.lib.vosk_recognizer_final_result(self.keyword))
            found=result.get("result") or []
            if split:
                # This result is still subject to the live greeting deadline in _hear.
                return bool(found and found[0]["word"]=="астра" and
                            found[0].get("conf",0)>=.87 and found[0]["end"]-found[0]["start"]>=.24)
            if [x.get("word") for x in found[:2]]!=["привет","астра"]:return False
            return (min(x.get("conf",0) for x in found[:2])>=(.92 if strict else .80) and
                    found[1]["end"]-found[1]["start"]>=.20 and
                    found[1]["end"]-found[0]["start"]>=.46 and
                    found[1]["start"]-found[0]["end"]<1.75)
        except (AttributeError,KeyError,ValueError,TypeError,OSError):return False
    def confirm(self,text):
        frames,self.frames=self.frames,[]
        # A near miss is not a wake word. Re-decode locally at lower gain,
        # only for a greeting immediately followed by navigation. The second
        # pass must hear the same command with a supported form of Astra.
        greeting,self.greeting=self.greeting,[]
        if not frames or self.listener.mode!="patrol":return text
        phrase=clean(text)
        if re.fullmatch(HI,phrase):
            self.greeting=frames[:46]
        if WAKE.match(phrase):return text
        if self.listener.prefix_until and not re.fullmatch(HI,phrase):
            part=NEAR.fullmatch("привет "+phrase)
            alt=re.fullmatch(r"(?:австрия|австра|а строя|а сто|остров|остро)(?: (?P<tail>.+))?",phrase)
            if (part or alt) and not re.match(NAME+r"(?= |$)",phrase):
                # Give the grammar the acoustic greeting, even when Vosk cut
                # at a pause. Only _hear can authorize a still-current split.
                if (greeting and self.keyphrase(greeting+frames)) or self.keyphrase(frames,split=True):
                    return ("астра "+((part or alt)["tail"] or "")).strip()
        near=NEAR.fullmatch(phrase)
        if near and self.keyphrase(frames):
            return ("привет астра "+(near["tail"] or "")).strip()
        # Free dictation can omit a soft name or substitute a different word.
        # A second acoustic pass must independently find BOTH words. Recover
        # activation only, never execute a guessed command or an uncertain tail.
        if (not near and not OTHER.match(phrase) and
            re.fullmatch(r"привет(?: [а-я]{1,14}){0,2}",phrase) and
            self.keyphrase(frames,strict=True)):
            return "привет астра"
        m=re.fullmatch(r"привет (?:[а-я]{0,2}астр[аоы]|стая) ((?:открой|найди|покажи|перейди) .+)",phrase)
        if not m:return text
        expected="привет астра "+m[1]
        try:
            with closing(Decoder(self.listener,False)) as other:
                for chunk in frames+[b"\0"*FRAME]*16:
                    heard=other.feed(array("h",(round(n*.03) for n in array("h",chunk))).tobytes())
                    if heard:
                        matched=clean(heard)==expected
                        if clean(text).startswith("привет стая "):
                            matched=decide("patrol",heard)==("talk",expected.removeprefix("привет астра "))
                        return expected if matched else text
        except (RuntimeError,ValueError,OSError):pass
        return text
    def feed(self,data,priority=False):
        if not data:return ""
        if self.recheck and self.listener.asr and self.listener.asr.engine!="vosk" and not self.listener.speaking and not priority:
            epoch=self.listener.asr.epoch
            if self.audio_epoch!=epoch:
                self.clear_audio()
                self.audio_epoch=epoch
            if not self.live:del self.segment[:-10]
            if len(self.segment)<350:self.segment.append(data)
        else:self.clear_audio()
        if self.greeting and (self.listener.mode!="patrol" or self.listener.prefix_until<time.monotonic()):
            self.greeting=[]
        if self.recheck and self.listener.mode=="patrol":
            # Keep the greeting even for a long command. Drop idle pre-roll
            # instead of overwriting the first words with the command's end.
            if not self.live and len(self.frames)>7:del self.frames[:-7]
            if len(self.frames)<220:self.frames.append(data)
        else:self.frames.clear()
        pcm=array("h",data)
        dt=len(pcm)/RATE
        rms=math.sqrt(sum(map(mul,pcm,pcm))/len(pcm))
        peak=max(abs(min(pcm)),max(pcm))
        self.level=round(min(100,100*math.log1p(rms/8)/math.log1p(4200/8)))
        # A desk fan already running at activation used to be classed as speech
        # indefinitely. Track a stable low-energy floor even during an utterance.
        self.floor.append(rms)
        if len(self.floor)>6:self.floor.pop(0)
        if len(self.floor)==6 and max(self.floor)<1800 and max(self.floor)<1.19*min(self.floor):
            self.noise=sum(self.floor)/len(self.floor)
        limit=self.listener.threshold
        following=self.listener.mode=="patrol" and self.listener.prefix_until>time.monotonic()
        voice=self.level>=limit if limit else rms>max(9 if following else 12,self.noise*(1.60 if following else 2.15))
        if not voice:self.noise+=min(1,dt*1.3)*(min(1800,rms)-self.noise)
        else:
            self.live=True
            if self.segment:self.voiced_seconds+=dt
            self.gain+=(min(18,2200/rms)-self.gain)*min(1,dt*10)
        if self.live:self.spoken+=dt
        self.elapsed+=dt
        self.silence=0 if voice else self.silence+dt
        gain=min(self.gain,30500/max(1,peak))
        if abs(gain-1)>.05 and peak:
            data=array("h",(round(n*gain) for n in pcm)).tobytes()
        accepted=self.lib.vosk_recognizer_accept_waveform(self.rec,data,len(data))
        if accepted<0:raise RuntimeError("decoder")
        if self.segment and self.listener.asr.engine=="giga":
            # Vosk sometimes splits a single sentence on a short hesitation.
            # Its endpoints are hints only. Give GigaAM the intact, original
            # audio including up to 500 ms before onset and the last syllable.
            if accepted:
                part=json.loads(self.lib.vosk_recognizer_result(self.rec)).get("text","")
                if part and self.live:self.parts.append(part)
            if self.live and (self.silence>=(.95 if self.listener.mode=="patrol" else .8) or self.spoken>=16):
                last=json.loads(self.lib.vosk_recognizer_final_result(self.rec)).get("text","")
                hint=self.confirm(" ".join(self.parts+[last]).strip())
                result=self.listener.refine(hint,self.segment,self.voiced_seconds)
                greeting=self.greeting
                self.reset()
                self.greeting=greeting
                return result
            if not self.live and self.elapsed>=8:self.reset()
            return ""
        if accepted:
            text=json.loads(self.lib.vosk_recognizer_result(self.rec)).get("text","")
            self.elapsed=self.silence=0.
            heard=self.live
            self.live=False
            self.hit=""
            if not heard:
                self.clear_audio()
                self.frames.clear()
                return ""
            finished,voiced=self.segment,self.voiced_seconds
            self.clear_audio()
            return self.listener.refine(self.confirm(text),finished,voiced)
        if priority and self.live and self.elapsed>.18:
            partial=clean(json.loads(self.lib.vosk_recognizer_partial_result(self.rec)).get("partial",""))
            if STOP.fullmatch(partial) or OFF.fullmatch(partial):
                if partial==self.hit:
                    self.reset()
                    return partial
                self.hit=partial
            else:self.hit=""
        if self.live and (self.silence>=(1.1 if self.listener.mode=="patrol" else .72) or self.elapsed>=16):
            text=self.confirm(json.loads(self.lib.vosk_recognizer_final_result(self.rec)).get("text",""))
            text=self.listener.refine(text,self.segment,self.voiced_seconds)
            saved=self.greeting
            self.reset()
            self.greeting=saved
            return text
        if not self.live and self.elapsed>=8:self.reset()
        return ""

class Listener:
    def __init__(self):
        self.lock=threading.RLock()
        self.asr=None
        self.alternate=None
        self.queued=None
        self.transcribing=False
        self.serial114=0
        self.process=None
        self.mode="off"
        self.model=None
        self.message=""
        self.pending=""
        self.muted=False
        self.stop=threading.Event()
        self.until=self.prefix_until=self.previous_at=0.
        self.state="off"
        self.device="default"
        self.previous=""
        self.desktop=""
        self.sequence=0
        self.choice_sequence=0
        self.last=time.monotonic()
        self.threshold=0
        self.tour=False
        self.trial=False
        self.clarifying=False
        self.level=self.generation=self.failures=0
        self.speaking=self.processing=self.vad=self.woken=self.echo=self.expired=False
    def load(self):
        if self.model:return
        folder=ROOT/"speech-libs"/"vosk"
        if os.name=="nt":
            with os.add_dll_directory(str(folder)):lib=c.CDLL(str(folder/"libvosk.dll"))
        else:lib=c.CDLL(str(folder/"libvosk.so"))
        ptr=c.c_void_p
        for n,r,a in [("model_new",ptr,[c.c_char_p]),("recognizer_new",ptr,[ptr,c.c_float]),
            ("recognizer_free",None,[ptr]),("recognizer_accept_waveform",c.c_int,[ptr,c.c_char_p,c.c_int]),
            ("recognizer_result",c.c_char_p,[ptr]),("recognizer_partial_result",c.c_char_p,[ptr]),
            ("recognizer_final_result",c.c_char_p,[ptr]),("recognizer_reset",None,[ptr]),("set_log_level",None,[c.c_int])]:
            fn=getattr(lib,"vosk_"+n);fn.restype=r;fn.argtypes=a
        lib.vosk_set_log_level(-1)
        self.lib=lib
        self.model=lib.vosk_model_new(str(ROOT/"vosk-model-small-ru-0.22").encode())
        if not self.model:raise OSError()
    def refine(self,raw,frames,voiced=0.):
        # Vosk remains the wake and interrupt path. In conversation GigaAM
        # transcribes an entire utterance, even when Vosk did not decode it.
        if not frames or not self.asr or self.asr.engine=="vosk":return raw
        text=clean(raw)
        now=time.monotonic()
        with self.lock:
            if self.mode=="off" or self.tour or self.speaking or self.processing or self.muted:return raw
            waiting=self.mode=="patrol"
            giga=self.asr.engine=="giga"
            split=waiting and self.prefix_until>now
            hint=("привет "+text if split and not WAKE.match(text) else text)
            wake=WAKE.match(hint)
            immediate=STOP.fullmatch(text) or OFF.fullmatch(text) or PATROL.fullmatch(text)
            if immediate or (wake and (not giga or not hint[wake.end():].strip())):
                self.serial114+=1
                self.queued=None
                return raw
            if not giga and not waiting and re.fullmatch(
                r"(?:астра )?(?:(?:открой|запусти) (?:браузер|хром|оперу|новую вкладку)|"
                r"останови обучение|обнови страницу|вернись в чат|закрой вкладку|"
                r"поставь на паузу|сделай погромче|на весь экран|выключи звук|верни звук)",text):
                self.serial114+=1
                return raw
            if waiting:
                if OTHER.match(hint) or re.fullmatch(HI,text):return raw
                if not giga and split:return raw
                # No continuous background dictation. Recheck a missed greeting
                # or a sustained speech segment that produced no Vosk words.
                if hint and not re.match(r"^(?:(?:ну|а|эй|да) )?(?:прив[еи]т|привед|ривет|при вет|приве|прывет)\b",hint):return raw
            # Only for a visible clarification. Keep the normal gate on all
            # other audio and require GigaAM's own Silero speech check.
            short=not text and voiced<.35
            if short and not (self.clarifying and giga and not waiting and not self.trial and voiced>=.14):return raw
            if len(frames)<7 or (not text and waiting and not giga):return raw
            state=(self.generation,self.mode,self.asr.epoch,self.serial114)
            job=(state,b"".join(frames),hint,split,giga,short)
            if self.transcribing:
                # A cold CPU start can outlast the next phrase. Keep at most
                # one follow-up, and never run an unverified Vosk guess.
                if self.queued is None:self.queued=job
                return ""
            self.transcribing=True
            self.alternate=threading.Thread(target=self._decode_jobs,args=(job,),daemon=True)
            self.alternate.start()
        return ""

    def _decode_jobs(self,job):
        try:
            while job:
                state,pcm,hint,split,giga,short=job
                waiting=state[1]=="patrol"
                try:
                    line=clean(self.asr.transcribe(pcm,"ru" if waiting else None))
                    failed=getattr(self.asr,"last_decode_failed",False)
                except Exception:
                    line="";failed=True
                with self.lock:
                    current=(self.generation,self.mode,self.asr.epoch,self.serial114)
                    valid=(current==state and not self.stop.is_set() and not self.muted and
                           not self.pending and not self.speaking and not self.processing and
                           not self.tour and time.monotonic()-self.last<=18)
                    if valid:
                        if not giga or failed:
                            # A failed engine is distinct from a Silero rejection.
                            result=hint if failed else (line or hint)
                            if waiting and not failed:
                                result="привет астра" if re.match(HI+r" (?:астра|астру|астро|аста|острая|остра|astra)(?= |$)",line) else ""
                        else:
                            result=self._giga_result(line,hint,waiting,split)
                        if short and (not self.clarifying or result not in ("да","нет","так","ні")):result=""
                        if result:self._hear(result,time.monotonic())
                    job,self.queued=self.queued,None
                    if not valid or self.pending or self.mode!=state[1]:job=None
                    if job is None:
                        self.transcribing=False
                        return
        finally:
            with self.lock:
                if self.alternate is threading.current_thread():
                    self.transcribing=False
                    self.queued=None

    @staticmethod
    def _giga_result(line,hint,waiting,split):
        if not line:return ""
        if split and not WAKE.match(line):line="привет "+line
        if OTHER.match(line):return "" if waiting else line
        if WAKE.match(hint):
            # GigaAM occasionally spells the name «Аста». Only tolerate such
            # variants when Vosk has already verified the activation phrase.
            greeting=re.match(HI+r" (?:астра|astra|аста|астро|острая|остра|астре|астру)(?= |$)",line)
            if greeting:return ("привет астра "+line[greeting.end():].strip()).strip()
            if waiting:return "привет астра"
        if waiting and not re.match(HI+r" (?:астра|астру|остра|astra)(?= |$)",line):return ""
        return line

    def _hear(self,raw,now):
        text=clean(raw)
        if not text or self.muted or self.mode=="off":return
        # A clipped pause sometimes joins the name and the stop instruction.
        if re.fullmatch(r"(?:астр[ао]|astra) ?стопп?",text):text="астра стоп"
        if (self.processing or self.speaking or self.tour) and text in ("астра столб","астра стопп"):text="астра стоп"
        # Vosk sometimes drops the leading consonant in the single word "стоп".
        if self.tour and text in ("топ","астра топ"):text="стоп"
        if self.tour:
            if OFF.fullmatch(text):mode,phrase="off",""
            elif STOP.fullmatch(text):mode,phrase=self.mode,"стоп"
            elif self.trial and not self.speaking:mode,phrase=None,""
            else:return
        else:
            mode,phrase=None,""
        if self.mode=="patrol":
            if now<self.prefix_until and not WAKE.match(text):text="привет "+text
            self.prefix_until=0
            if re.fullmatch(HI,text):
                # The second Vosk endpoint includes command audio plus trailing silence.
                self.prefix_until=now+4.5
                return
        prev=self.mode
        if mode is None:mode,phrase=decide(prev,text)
        wake=WAKE.match(text)
        # Ignore the trailing syllables of an early partial stop.
        if self.previous=="стоп" and now-self.previous_at<1.15 and mode==prev and not wake:return
        if self.speaking:
            # During assistant speech accept only a dedicated cancellation.
            if (prev!="talk" and not self.tour) or (phrase!="стоп" and mode!="off"):return
            if self.echo is True or (self.echo and control_tag(text) in self.echo):return
        if phrase and phrase==self.previous and now-self.previous_at<1.15:return
        if phrase:self.previous,self.previous_at=phrase,now
        self.mode=mode
        self.pending=phrase
        # A greeting is an event, not just the first patrol -> talk edge.
        # Keep a pending greeting until a poll acknowledges it, including
        # when Vosk emits an empty/noise segment before the next UI tick.
        self.woken=mode=="talk" and (bool(wake) or self.woken)
        if mode=="patrol" and (prev=="talk" or wake):
            transition=PATROL.fullmatch(text[wake.end():].strip() if wake else text)
            self.desktop="hunt" if transition and transition["hunt"] else "patrol"
        if mode=="off":self.stop.set()

    def _capture(self,stop):
        source=frames(stop,self.device)
        with closing(source):
            # Open the device before model initialization, retaining the first syllables.
            data=next(source)
            if stop.is_set():return
            self.load()
            with closing(Decoder(self)) as recognizer:
                current=None
                preroll=[]
                while not stop.is_set():
                    with self.lock:
                        now=time.monotonic()
                        if now-self.last>18:
                            self.expired=True
                            return
                        self.message=""
                        self.state="ready"
                        self.failures=0
                        paused=self.muted or bool(self.pending) or (self.mode=="patrol" and self.speaking and not self.tour)
                        # Do not discard the greeting's initial consonants in the
                        # 240 ms echo guard after playback. Never buffer muted
                        # or assistant speech, or carry audio across sessions.
                        guard=not paused and not self.speaking and now<self.until
                        token=(self.generation,paused,getattr(self.asr,"epoch",0))
                        priority=self.processing or self.speaking or self.tour
                    if token!=current:
                        recognizer.reset()
                        preroll.clear()
                        current=token
                    if guard:
                        preroll.append(data)
                        del preroll[:-5]
                    elif not paused:
                        for head in preroll:recognizer.feed(head,priority)
                        preroll.clear()
                        text=recognizer.feed(data,priority)
                        with self.lock:
                            if not stop.is_set() and token[0]==self.generation and token[2]==getattr(self.asr,"epoch",0) and not self.muted:
                                self.level=recognizer.level
                                self.vad=recognizer.live and recognizer.silence<.25
                                self._hear(text,time.monotonic())
                    if not stop.is_set():data=next(source)

    def listen(self,stop):
        try:
            while not stop.is_set():
                try:
                    self._capture(stop)
                    break
                except (OSError,StopIteration):
                    with self.lock:
                        self.state="error"
                        self.level=0
                        self.failures+=1
                        if self.failures>3 or time.monotonic()-self.last>18:
                            self.message="Микрофон недоступен. Проверь подключение и разрешения Windows, затем выбери устройство."
                            break
                        self.message="Переподключаю микрофон…"
                    if stop.wait(.45*self.failures):break
                except Exception:
                    with self.lock:
                        self.state="error"
                        self.message="Не удалось запустить распознавание. Проверь компоненты голосового ввода."
                    break
        finally:
            with self.lock:
                if stop is self.stop:
                    self.mode="off"
                    self.level=0
                    self.pending=""
                    if stop.is_set():
                        self.message=""
                        self.state="off"

    def status(self):
        if self.state=="error":return "ERROR"
        if self.mode=="off":return "DISABLED"
        if self.state!="ready" or self.muted:return "IDLE"
        if self.speaking:return "SPEAKING"
        if self.processing:return "PROCESSING"
        return "LISTENING_FOR_WAKE_WORD" if self.mode=="patrol" else "LISTENING_FOR_COMMAND"

    def request(self,a,client):
        action=a.get("mode","poll")
        if action=="devices":
            return dict(devices=[dict(id=d["id"],label=d["label"]) for d in devices()])
        if action in ("configure","permission"):
            device=a.get("device","default")
            if action=="configure" and a.get("auto") is True and device not in [d["id"] for d in devices()]:
                return dict(error="Выбранный микрофон недоступен. Выбери другой.")
            if not isinstance(device,str) or not re.fullmatch(r"default|[0-9a-f]{16}-[0-9]+",device):
                return dict(error="Не удалось определить устройство.")
            if action=="permission" and (type(a.get("allow")) is not bool or a.get("confirmed") is not True):
                return dict(error="Подтверди выбор для микрофона.")
            with client.lock:
                seq=a.get("seq")
                if type(seq) is int:
                    if seq<=self.choice_sequence:return dict(error="Настройки микрофона уже изменились.")
                    self.choice_sequence=seq
                old=client.settings.get("wake")
                revoke=action=="permission" and not a["allow"]
                if action=="permission":
                    saved=dict(old or {},consent=a["allow"])
                    if revoke:
                        saved["auto"]=False
                        self.control("off")
                        if type(seq) is int:self.sequence=max(seq,self.sequence)
                else:
                    auto=a.get("auto") is True
                    saved=dict(device=device,auto=auto,threshold=threshold(a.get("threshold")),configured=True,
                               consent=auto or consented(old or {}))
                client.settings["wake"]=saved
                try:client.save()
                except Exception:
                    if revoke:
                        return dict(wake=saved,error="Микрофон выключен. Не удалось сохранить отзыв доступа. Повтори перед выходом.")
                    if old is None:client.settings.pop("wake",None)
                    else:client.settings["wake"]=old
                    return dict(error="Не удалось сохранить выбор микрофона.")
            return dict(wake=saved)
        if action not in ("poll","off","patrol","talk"):
            return dict(mode="off",error="Неизвестный режим микрофона.")
        cfg=client.settings.get("wake",{})
        if action in ("patrol","talk"):
            approved=a.get("approved") is True
            auto=action=="patrol" and consented(cfg) and cfg.get("auto") is True and a.get("auto") is True
            if cfg.get("consent") is False and not a.get("trial") is True:approved=False
            if not approved and not auto:return dict(mode="off",error="Подключи микрофон в настройках.")
            if self.asr and hasattr(self.asr,"warmup"):self.asr.warmup()
        echo=a.get("echo")
        return self.control(action,bool(a.get("muted")),speaking=bool(a.get("speaking")),
                            clarifying=a.get("clarifying") is True,
                            processing=bool(a.get("processing")),echo=echo if isinstance(echo,list) else bool(echo),
                            tour=a.get("tour") is True,trial=a.get("trial") is True,limit=threshold(a.get("threshold",cfg.get("threshold"))),
                            device=a.get("device") if a.get("approved") is True else cfg.get("device"),seq=a.get("seq"))

    def control(self,action,muted=False,*,speaking=False,processing=False,echo=False,device=None,seq=None,tour=False,trial=False,limit=0,clarifying=False):
        with self.lock:
            if isinstance(seq,int):
                if seq<=self.sequence:return dict(mode=self.mode,state=self.status())
                self.sequence=seq
            self.last=time.monotonic()
            if self.muted!=muted or self.speaking!=speaking or self.tour!=tour or self.trial!=trial or self.threshold!=limit:
                self.generation+=1
                self.prefix_until=0
                self.level=0
                if self.speaking and not speaking:self.until=self.last+.24
                if muted or self.tour!=tour or self.trial!=trial:
                    self.pending=self.desktop=""
                    self.woken=False
            self.trial=trial
            self.clarifying=clarifying
            self.tour,self.threshold=tour,limit
            self.muted,self.processing,self.speaking,self.echo=muted,processing,speaking,echo
            if action=="off":
                self.stop.set()
                self.queued=None
                self.serial114+=1
                self.mode="off"
                self.pending=self.message=self.desktop=""
                self.state="off"
                self.level=0
                self.expired=False
                self.woken=False
            elif action in ("patrol","talk"):
                if self.process and self.process.is_alive() and self.stop.is_set():
                    return dict(mode="off",state="IDLE",retry=True,info="Отключаю микрофон…")
                # Patrol and hunt differ only in desktop motion. Toggling
                # them must not reset a live decoder midway through a word.
                reuse=(action==self.mode=="patrol" and self.process and self.process.is_alive() and not self.expired)
                if not reuse:
                    self.mode=action
                    self.generation+=1
                    self.pending=self.previous=self.desktop=""
                    self.woken=self.expired=False
                    self.until=self.prefix_until=0.
                if not self.process or not self.process.is_alive():
                    self.state="loading"
                    self.device=device or "default"
                    self.message="Подключаю микрофон…"
                    self.stop=threading.Event()
                    self.failures=0
                    self.process=threading.Thread(target=self.listen,args=(self.stop,),daemon=True)
                    self.process.start()
            phrase,self.pending=self.pending,""
            woken,self.woken=self.woken,False
            desktop,self.desktop=self.desktop,""
            return dict(mode=self.mode,state=self.status(),phrase=phrase,woken=woken,info=self.message,desktop=desktop,
                        engine={"giga":"GigaAM","vosk":"Vosk"}.get(getattr(self.asr,"engine","vosk"),"Whisper"),
                        transcribing=self.transcribing and self.mode!="off" and not self.speaking,
                        level=self.level,vad=self.vad and self.level>0,sampleRate=RATE,expired=self.expired,threshold=self.threshold)
