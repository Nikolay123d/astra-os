"""Speech checks with in-memory mocks only. No microphone, output device or model."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent
STAGE="--stage" in sys.argv
SOURCE=ROOT/"out/win122/release" if STAGE else ROOT
spec=importlib.util.spec_from_file_location("voice122_test",SOURCE/"voice.py")
voice=importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
JS=r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const script=fs.readFileSync(process.argv[2],'utf8');
const lines=[],waiting=[],controls={voice:{checked:true},stop:{}};
const noop=()=>{};
const ctx={window:null,working:true,talking:false,player:null,browserBusy111:false,
  config:{speech:{speaker:'kseniya',rate:1.16}},$:i=>controls[i],
  work:noop,mood:noop,notice:noop,txt:noop,silent:noop,post:noop,
  rpc(op,p){
    if(op!=='voice')return Promise.resolve({});
    lines.push(p.line);
    return new Promise(resolve=>waiting.push(()=>resolve({wav:'fixture'})));
  },
  Audio:class{
    play(){return Promise.resolve()}
    pause(){this.onpause?.()}
    end(){this.ended=true;this.onended?.()}
  }};
ctx.window=ctx;
vm.runInNewContext(script+'\nthis.api=AstraVoice;',ctx);
const tick=()=>new Promise(r=>setImmediate(r));
const speak=s=>ctx.api.parts(s).map(x=>x.text).join(' ');
(async()=>{
  const text=speak('# Тема\n[Текст][1] [S1] ![Пример](https://site.test/a_(b))\n[1]: https://example.com/\nЦена | Вид\n--- | ---\nЗакрыто | Строка\n~~~js\nкод\n  ~~~\nВывод.');
  assert.equal(text,'Тема Текст Пример Вывод.');
  assert.equal(speak('Сайт docs.example.org/a, ftp://example.com/b mailto:u@example.com www.site.com. Далее.'),'Сайт Далее.');
  assert.equal(speak('Заголовок | Строка\n---|---\nПример | Цена'),'');
  assert.equal(speak('Резюме.\n~~~js\nкод\n' + String.fromCharCode(96).repeat(3)+'\nскрыто'),'Резюме.');
  const stream=ctx.api.live119();
  let src='';
  function delta(t){src+=t;stream.feed(t)}
  delta('Первое предложение. [Описание](https://example.');
  await tick();
  assert.deepEqual(lines,['Первое предложение.']);
  delta('org/secret)\nФото | Цена\n--|--\nДанные | Строка\n~~~js\nтекст.\n  ~');
  delta('~~\nФинал.');
  assert.equal(stream.finish(src),true);
  assert.deepEqual(lines,['Первое предложение.']);
  for(let i=0;i<5;i++){
    if(waiting.length)waiting.shift()();
    await tick();
    if(ctx.player)ctx.player.end();
    await tick();
  }
  assert.deepEqual(lines,['Первое предложение.','Описание','Финал.']);
  assert.equal(ctx.talking,false);
  const retry=ctx.api.live119();
  retry.feed('Новая фраза.');
  await tick();
  assert.equal(lines.at(-1),'Новая фраза.');
  retry.abort();
  waiting.shift()();
  await tick();
  assert.equal(ctx.talking,false);
  assert.equal(ctx.player,null);
  console.log(JSON.stringify({scenarios:7,physicalAudio:false}));
})().catch(err=>{console.error(err);process.exitCode=1});
"""

def run():
    assert all(voice._spoken122(t)==t for t in voice.QUICK+voice.GUIDE+voice.PROMPTS)
    for line,expected in [
        ("Телефон | Модель\n--- | ---\nПример | Номер",""),
        ("Сведения [S1] [1] [подробно](https://example.com/(test))","Сведения подробно"),
        ("## Заголовок\n[Тема][ref]\n[ref]: https://example.com","Заголовок Тема"),
        ("Сайт www.site.test docs.example.com/page ftp://example.com/hidden mailto:test@example.com","Сайт"),
        ("Начало.\n~~~txt\nНе озвучивать.\n ~~~\nКонец.","Начало. Конец."),
        ("Начало.\n~~~python\nНе озвучивать.","Начало."),
    ]:
        assert voice._spoken122(line)==expected,(line,voice._spoken122(line))
    key=voice._key("Пример","kseniya",1.16)
    assert key!=voice._key("Пример","xenia",1.16) and key!=voice._key("Пример","kseniya",1.08)
    with patch.object(voice.time,"monotonic",return_value=0):
        voice._remember(key,"first")
        voice._remember(key,"second")
        assert voice._cache_size==6 and voice._lookup(key)=="second"
    with patch.object(voice.time,"monotonic",return_value=181):
        voice._remember(b"other","new")
        assert voice._lookup(key) is None and voice._cache_size==3
        for i in range(40):voice._remember(i,"next")
        assert len(voice._cache)==32 and voice._cache_size==128
    voice.close()
    assert not voice._cache and not voice._cache_size
    result=json.loads(subprocess.check_output(["node","-",str(SOURCE/"web/speech.js")],input=JS.encode("utf8")))
    print(json.dumps(dict(stage=STAGE,ok=True,microphone=False,playback=False,js=result,
          sha256={s:hashlib.sha256((SOURCE/s).read_bytes()).hexdigest() for s in ("voice.py","web/speech.js")})))
if __name__=="__main__":run()
