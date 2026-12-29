// node tests114/test_asr_ui.js — actual panel code, simulated host and DOM, no microphone or network.
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const src=fs.readFileSync(path.join(__dirname,'../web/aurora.js'),'utf8');
const ids={},calls=[],timers=new Map();
let number=0,reply,delay=null;
function node(tag,textContent,onclick){
 return {tag,textContent,onclick,children:[],classList:{toggle(){}},
  set id(v){ids[v]=this},setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]},
  add(option){if(!this.value)this.value=option.value},
  append(...nodes){this.children.push(...nodes)},replaceWith(){},
  showModal(){this.open=true},close(){this.open=false;this.onclose()}
 };
}
ids.test112=node('button','Начать тест');
const host={node,$:id=>ids[id],document:{body:node('body','')},Option:class{constructor(label,value){this.value=value}},
 setTimeout:fn=>{timers.set(++number,fn);return number},clearTimeout:id=>timers.delete(id),
 rpc(op,data){assert.equal(op,'asr114');calls.push({...data});return delay||reply}
};
const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function poll(){
 assert.equal(timers.size,1);
 const [id,fn]=timers.entries().next().value;timers.delete(id);await fn();
}
(async()=>{
 const start=src.indexOf('(function recognition114()');assert.ok(start>0);
 vm.runInNewContext(src.slice(start,src.indexOf('\n})();',start)+6),host);
 const base=ids['asr-base'],small=ids['asr-small'],vosk=ids['asr-vosk'],lang=ids.asrLang114;
 const idle={engine:'vosk',installed:['vosk'],busy:false,language:'ru',downloading:'',done:0,total:0};
 assert.equal(calls.length,0);
 reply=idle;ids.asr114.onclick();await tick();
 assert.deepEqual(calls,[{action:'status'}]);assert.ok(vosk.disabled);assert.equal(base.textContent,'Скачать');
 lang.value='uk';lang.onchange();await poll();assert.equal(lang.value,'uk');
 assert.equal(calls.length,2);assert.equal(calls[1].action,'status');
 reply={...idle,busy:true,downloading:'base',total:100,done:22};
 base.onclick();base.onclick();await tick();assert.equal(calls.length,3);
 assert.deepEqual(calls.at(-1),{action:'download',engine:'base',language:'uk'});
 assert.equal(lang.value,'uk');
 assert.ok(small.disabled);assert.ok(!ids.asrCancel114.hidden);assert.match(ids.asrStatus114.textContent,/22%/);
 reply=idle;await ids.asrCancel114.onclick();assert.equal(calls.at(-1).action,'cancel');assert.ok(ids.asrCancel114.hidden);
 reply={...idle,error:'Нет места'};small.onclick();await tick();
 assert.equal(ids.asrDialog114.children.find(n=>n.role==='alert').textContent,'Нет места');
 reply={...idle,busy:true,downloading:'small'};small.onclick();await tick();
 reply={...idle,installed:['vosk','small'],engine:'small'};await poll();assert.ok(small.disabled);
 lang.value='en';lang.onchange();assert.equal(small.textContent,'Сменить язык');
 reply={...reply,language:'en'};small.onclick();await tick();
 assert.deepEqual(calls.at(-1),{action:'select',engine:'small',language:'en'});
 reply={...reply,engine:'vosk',language:'ru'};vosk.onclick();await tick();
 assert.deepEqual(calls.at(-1),{action:'select',engine:'vosk',language:'ru'});
 assert.equal(small.textContent,'Выбрать');
 lang.value='uk';lang.onchange();
 reply={...idle,engine:'giga',installed:['vosk','small','giga']};
 ids['asr-giga'].onclick();await tick();
 assert.deepEqual(calls.at(-1),{action:'download',engine:'giga',language:'ru'});
 assert.ok(ids['asr-giga'].disabled);
 let finish;delay=new Promise(resolve=>{finish=resolve});const pending=poll();
 ids.asrDialog114.close();finish(idle);await pending;assert.equal(timers.size,0);
 console.log('ASR panel OK: status only, no implicit downloads, language, progress, cancel, errors, auto-select, switch, close');
})().catch(err=>{console.error(err);process.exitCode=1});
