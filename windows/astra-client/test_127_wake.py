"""Offline wake lifecycle. One persistent capture and Vosk decoder, no audio device."""
import sys,time,threading,unittest,json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from test_compare114 import audio
import listener as l

def forbid(*args):
    raise AssertionError("This test must never open the microphone")

l.frames=forbid
class Wake(unittest.TestCase):
    def listener(self,mode="patrol"):
        t=l.Listener()
        t.state="ready"
        t.mode=mode
        return t
    def test_wake_repeated_with_pause(self):
        t=self.listener()
        for i,v in enumerate(["Привет Астра", "привет, Астра!", "Привет Остра", "привет астру", "«Привет, Астра»", "приветастра"]):
            t._hear(v,4*i)
            t._hear("м",4*i+.1)
            event=t.control("poll")
            self.assertEqual((event["woken"],event["mode"],event["phrase"]),(True,"talk",""))
            self.assertFalse(t.control("poll")["woken"])
            t.control("poll",speaking=True)
            t._hear("Привет, Астра",4*i+.3)
            self.assertFalse(t.control("poll")["woken"])
            self.assertLessEqual(t.until-t.last,.241)
        t._hear("Привет, астру, открой браузер",32)
        r=t.control("poll")
        self.assertTrue(r["woken"])
        self.assertEqual(r["phrase"],"открой браузер")
    def test_split_pause_and_switch(self):
        t=self.listener()
        t._hear("привет",0)
        t._hear("астру, покажи мне время",3)
        r=t.control("poll")
        self.assertEqual((r["phrase"],r["woken"]),("покажи мне время",True))
        for i,v in enumerate(["Астра, перейди в режим патруля","Переходи на охоту","Спасибо, Астра","Включи режим охоты"]):
            t._hear(v,5+i*4)
            r=t.control("poll")
            self.assertEqual((r["mode"],r["desktop"],r["woken"]),("patrol",["patrol","hunt"][i%2],False))
            self.assertFalse(t.control("poll")["desktop"])
            t._hear("привет астра",7+i*4)
            self.assertTrue(t.control("poll")["woken"])
        t._hear("Выключи микрофон",40)
        self.assertEqual(t.control("poll")["mode"],"off")
        self.assertTrue(t.stop.is_set())
    def test_change_only_movement_during_split(self):
        t=self.listener()
        t.process=SimpleNamespace(is_alive=lambda:True)
        t._hear("привет",1)
        old=t.generation
        t.control("patrol")
        self.assertEqual(t.generation,old)
        t._hear("астра",3)
        self.assertTrue(t.control("poll")["woken"])
    def test_after_speech_preroll_excludes_muted_and_playing_audio(self):
        t=self.listener()
        clock=[1.]
        received=[]
        class Decode:
            live=False
            level=0
            def __init__(self,l):pass
            def reset(self):pass
            def close(self):pass
            def feed(self,data,priority):
                received.append(data[0])
                return ""
        def replay(stop,device):
            for i in range(13):
                clock[0]+=0.05
                t.control("poll",muted=i<2,speaking=2<=i<5)
                yield bytes([i])*l.FRAME
            stop.set()
            yield bytes(l.FRAME)
        with patch.object(l,"Decoder",Decode),patch.object(l,"time",SimpleNamespace(monotonic=lambda:clock[0])),patch.object(l,"frames",replay),patch.object(t,"load"):
            t._capture(t.stop)
        self.assertEqual(received,list(range(5,13)))
    def test_consent_expiration_and_negative(self):
        t=l.Listener()
        for cfg in ({},{"consent":False,"auto":True},{"consent":True,"auto":False}):
            r=t.request(dict(mode="patrol",auto=True),SimpleNamespace(settings={"wake":cfg}))
            self.assertIn("error",r)
            self.assertIsNone(t.process)
        t=self.listener()
        t._hear("привет",2);t._hear("астра",7)
        for i,word in enumerate(["Привет!", "астра", "привет астрахань", "привет завтра","ну","эх","привет андрей","привет астронавт","привет кастро","привет аструп","открой браузер","патруль","режим охоты"]):
            t._hear(word,20+i*6)
            r=t.control("poll")
            self.assertEqual((r["woken"],r["phrase"],r["mode"]),(False,"","patrol"),word)
        t.control("poll",muted=True)
        t._hear("Привет, Астра",24)
        self.assertFalse(t.control("poll")["woken"])
    def test_audio(self):
        if "--audio" not in FLAGS:self.skipTest("Pass --audio for bundled Vosk playback")
        root=next((x for x in [HERE,HERE/"out/win1227/release",HERE/"out/win1226/release",HERE/"out/win1225/release"] if (x/"speech-libs/vosk/libvosk.dll").is_file()),None)
        self.assertIsNotNone(root,"Vosk runtime needed")
        t=self.listener()
        inputs=[0,3,0,3,0,3,9,0,9,1]
        rows=[]
        clock=[100.]
        capture=[]
        def replay(stop,device):
            capture.append(1)
            for i,n in enumerate(inputs):
                _,pcm,_=audio("irina-%d.wav"%n)
                gap=[1.55,2.4,1.9][i%3]
                raw=pcm+bytes(round(gap*32000))
                heard=[]
                for pos in range(0,len(raw),l.FRAME):
                    yield raw[pos:pos+l.FRAME].ljust(l.FRAME,b"\0")
                    clock[0]+=.05
                    e=t.control("poll")
                    if e["woken"] or e["desktop"] or e["phrase"]:
                        heard.append((e["mode"],e["phrase"],e["woken"]))
                rows.append(dict(file=n,pause=gap,events=heard))
            stop.set()
            yield bytes(l.FRAME)
        start=time.monotonic()
        with patch.object(l,"ROOT",root),patch.object(l,"frames",replay),patch.object(l,"time",SimpleNamespace(monotonic=lambda:clock[0])):
            t.last=clock[0]
            t._capture(t.stop)
        print(json.dumps(dict(microphone=False,source="Microsoft Irina fixtures, mono PCM16 16 kHz",streams=len(capture),seconds=round(time.monotonic()-start,3),rows=rows),ensure_ascii=False),flush=True)
        self.assertEqual(capture,[1]);self.assertEqual(len(rows),len(inputs))
        for row in rows:
            expected={0:("talk","",True),3:("talk","",True),9:("patrol","",False),1:("talk","открой браузер",True)}
            self.assertEqual(row["events"],[expected[row["file"]]])
if __name__=="__main__":
    FLAGS=set(sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])
