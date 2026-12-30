"use strict";
// Actual client startup guard, wake dispatch, parser, browser route and speech.
// No microphone or speakers. The broker and page below are deterministic stubs.
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path"),assert=require("node:assert/strict");
const stage=process.argv.includes("--stage"),root=path.join(__dirname,stage?"out/win1221/release/web":"web");
const read=name=>fs.readFileSync(path.join(root,name+".js"),"utf8"),app=read("app");
const slice=(a,b)=>{const i=app.indexOf(a),j=app.indexOf(b,i);assert(i>=0&&j>i,a);return app.slice(i,j)};
const tick=()=>new Promise(r=>setImmediate(r));
function fixture({woken=true,text="открой браузер",voice=true,full=true,manual=false,fail=false}={}){
 const calls=[],els=new Map(),noop=()=>{};
 const widget=()=>({dataset:{},hidden:true,open:false,addEventListener:noop,append:noop,setAttribute:noop,
  querySelectorAll:()=>[],classList:{toggle:noop}});
 const $=id=>{if(!els.has(id))els.set(id,widget());return els.get(id)};
 let captured=false;
 const c={document:{createElement:widget,body:{append:noop},querySelector:()=>null,getElementById:()=>null},
  CustomEvent:class{},dispatchEvent:noop,queueMicrotask,setTimeout,clearTimeout,performance,$,txt:noop,loading119:noop,
  active:false,working:false,stopping:false,testing:false,talking:false,listening:"patrol",connecting:false,web:false,full,
  config:{wake:{auto:false,consent:true},speech:{rate:1.16,enabled:voice,speaker:"kseniya",installed:true}},
  mood:noop,post:noop,notice:noop,work:noop,react:noop,voiceEpoch:0,player:null,
  Clarify117:{resolve:t=>t,info:()=>false},browserBusy111:false,last111:"",lastTime111:0,epoch111:0,lastTask113:null,
  adapter111:widget(),target111:"webview",adapters111:{webview:"test"},browserState111:noop,Shell112:{open:noop},
  Audio:class{play(){return Promise.resolve()}pause(){this.onpause?.()}},
  rpc:(op,r)=>{
   calls.push([op,r?.line||r?.action]);
   if(op==="listen"){
    const phrase=captured?"":text;captured=true;
    return Promise.resolve({mode:"talk",phrase,woken:woken&&!!phrase});
   }
   if(op==="warm-voice118")return new Promise(()=>{});
   if(op==="browser111")return Promise.resolve({state:fail?"FAILED":"VERIFIED",message:fail?"Недоступно.":"Готово."});
   if(op==="voice")return Promise.resolve({wav:"test"});
   if(op==="cancel-voice121")return Promise.resolve({stopped:false});
   throw Error(op);
  }};
 c.window=c;
 $("draft").value="draft";$("voice").checked=voice;$("resume").hidden=!manual;
 $("send").requestSubmit=()=>$("send").onsubmit({preventDefault:noop});
 vm.createContext(c);
 vm.runInContext(read("intent111")+"\n"+read("speech")+"\n"+read("wake"),c);
 vm.runInContext(slice("let warmed118=","function notice(")+slice("function routeBrowser111(","function local(")+
  slice('$("stop").onclick=',"function modal("),c);
 return {c,calls,$,hear:async()=>{c.active=true;await c.astraWake.listen("poll");await tick();assert.equal($("draft").value,"draft")}};
}
(async()=>{
 assert(app.indexOf("warmVoice118(true)")>app.indexOf("await window.AstraAccess118.ensure(config)"));
 const boot=fixture();
 boot.c.warmVoice118(true);boot.c.warmVoice118(true);await tick();
 assert.deepEqual(boot.calls,[["warm-voice118",undefined]]);
 const muted=fixture({voice:false});muted.c.warmVoice118(true);await tick();assert.equal(muted.calls.length,0);
 const spoken=f=>f.calls.filter(([op])=>op==="voice").map(x=>x[1]);
 const actions=f=>f.calls.filter(([op])=>op==="browser111").map(x=>x[1]);
 for(const [text,action,phrase] of [["открой браузер","open","Привет, открываю браузер."],["открой новую вкладку","new","Привет, открываю вкладку."],["следующая вкладка","next","Привет, переключаю вкладку."]]){
  const f=fixture({text});await f.hear();assert.deepEqual(actions(f),[action]);assert.deepEqual(spoken(f),[phrase]);
  assert(f.calls.findIndex(x=>x[0]==="browser111")<f.calls.findIndex(x=>x[0]==="voice"));
  assert(f.c.astraWake.replying());f.c.silent();assert(!f.c.astraWake.replying());
 }
 await muted.hear();assert.deepEqual(actions(muted),["open"]);assert.deepEqual(spoken(muted),[]);
 for(const options of [{full:false},{manual:true}]){
  const f=fixture(options);await f.hear();assert.deepEqual(actions(f),[]);assert(!spoken(f).some(s=>s.startsWith("Привет")));
 }
 const normal=fixture({woken:false});await normal.hear();assert.deepEqual(spoken(normal),["Готово."]);
 const failed=fixture({fail:true});await failed.hear();assert.equal(spoken(failed).at(-1),"Недоступно.");
 console.log(JSON.stringify({ok:true,stage,microphone:false,playback:false,realBrowser:false,cases:["warm_concurrent_once","warm_disabled","open","new","next","mute","denied","manual","no_wake","failure"]}));
})().catch(error=>{console.error(error);process.exitCode=1});
