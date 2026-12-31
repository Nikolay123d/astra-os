"use strict";
// RC12.2. Run the chat RPC, WebView event handler, Aurora cards and speech
// queue together. Native audio, reply transport, timers and DOM are isolated.
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path"),assert=require("node:assert/strict");
const stage=process.argv.includes("--stage"),root=path.join(__dirname,stage?"out/win1223/release/web":"web");
const read=name=>fs.readFileSync(path.join(root,name+".js"),"utf8"),app=read("app");
const slice=(s,start,end)=>{const a=s.indexOf(start),b=s.indexOf(end,a);assert(a>=0&&b>a);return s.slice(a,b)};
const node=(tag,text,click)=>({children:[],text:text||"",textContent:"",hidden:true,checked:true,append(...xs){this.children.push(...xs)},remove(){},setAttribute(){},tag,click,classList:{add(){},remove(){}}});
const el={},$=id=>el[id]??=node("test",""),flat=n=>[n,...n.children.flatMap(flat)],all=n=>flat(n).map(x=>x.text).join(" ");
const noop=()=>{},frames=[],events=[],requests=[],audio=[];
let host,now=0;
const ctx={node,$,document:{createTextNode:t=>node("text",t)},working:false,talking:false,stopping:false,connecting:false,active:true,
 browserBusy111:false,startupJobs119:new Map(),config:{mode:"local",speech:{speaker:"kseniya",rate:1.04,installed:true,enabled:true}},
 deferredMood:"",sessions:[],sid:"one",Clarify117:{resolve:t=>t,info:()=>true},work:noop,react:noop,mood:noop,notice:noop,message:noop,
 render:()=>events.push("render"),txt:(k,v)=>{if(v==="Готовлю озвучку")events.push("preparing")},
 performance:{now:()=>now},setInterval:noop,clearInterval:noop,clearTimeout,setTimeout,pending:new Map(),number:0,
 voiceEpoch:0,player:null,requestAnimationFrame:f=>frames.push(f),host:{addEventListener:(name,f)=>host=f},
 post:value=>{
  if(!value.startsWith("rpc "))return;
  const r=JSON.parse(value.slice(4));events.push(r.op);requests.push(r);
  if(r.op==="voice")queueMicrotask(()=>host({data:"reply "+JSON.stringify({i:r.i,wav:"test"})}));
 },
 Audio:class{play(){events.push("playing");audio.push(this);return Promise.resolve()}pause(){this.onpause?.()}},
};
ctx.window=ctx;
vm.createContext(ctx);
vm.runInContext(read("speech"),ctx);
vm.runInContext(slice(read("aurora")," function inline("," function level(")+"\nwindow.Aurora113={format,language1221,takeRecovery1221,stage122,level(){}};",ctx);
vm.runInContext(slice(app,"function rpc(","const frame=")+slice(app,"let warmed118=","function notice(")+slice(app,'host.addEventListener("message"',' if(tag==="model-picked"')+"});"+slice(app,'$("send").onsubmit=',"function modal("),ctx);
const render=m=>{const el=node("root");ctx.Aurora113.format(el,{text:"Answer",role:"assistant",...m});return all(el)};
const languages={
  ru:["Поиск недоступен","без проверки по источникам","Из кэша","Озвучить","Проверяю текст и структуру","Ответ модели"],
  uk:["Пошук недоступний","без перевірки за джерелами","Із кешу","Озвучити","Звіряю текст і структуру","Відповідь моделі"],
  en:["Search unavailable","not verified against sources","From cache","Read aloud","Reviewing the text and structure","Model answer"]
};
const fallback={id:"a".repeat(16),version:3,search_used:false,mode:"search_unavailable_llm_fallback",reason:"timeout",entries:[]};
for(const [lang,[failed,note,cached,speak,review,model]] of Object.entries(languages)){
 const base={documentLanguage:lang,toolStatus:{search:"unavailable",export:"unused"},document:{done:0,planned:1}};
 const denied=render({...base,noSpeech:true,failedDocument:true});
 assert(denied.includes(failed)&&!denied.includes("0/1")&&!denied.includes(speak),denied);
 const result=render({...base,sourceManifest:fallback});
 for(const value of [failed,note,speak,model])assert(result.includes(value),result);
 assert(!/0\/1|timeout|search_unavailable_llm_fallback|Поиск не использовался|Пошук не використовувався|Search not used/.test(result));
 const item={url:"https://example.org/article#2",status:"cached",fetched_at:"2024-01-02T00:00:00Z",excerpt:"Text extract",id:"S1"};
 const sourceManifest={id:fallback.id,version:3,checkedAt:"2025-01-02T00:00:00Z",cache_hit:true,search_used:false,entries:[item]};
 const saved=render({documentLanguage:lang,toolStatus:{search:"cached"},sourceManifest,sources:[{url:item.url,verified:true}]});
 for(const value of [cached,item.url,"2025","2024",item.excerpt])assert(saved.includes(value),saved);
 assert(!/Поиск выполнен|Пошук виконано|Search completed|Page fetched|Страница получена|Сторінку отримано/.test(saved));
 const missing=render({documentLanguage:lang,toolStatus:{search:"cached"},sourceManifest:{...sourceManifest,checkedAt:null}});
 assert(!/1970|Invalid Date/.test(missing));
 assert(ctx.Aurora113.stage122(lang,"review").startsWith(review));
}
const tick=()=>new Promise(resolve=>setTimeout(resolve,5));
async function paint(){while(frames.length)frames.shift()();await tick()}
function begin(){
 events.length=requests.length=0;$("draft").value="Write a report";
 const done=$("send").onsubmit({preventDefault:noop});
 assert.deepEqual(events,["chat"]);
 const i=requests[0].i;
 const send=msg=>host({data:"reply "+JSON.stringify({i,...msg})});
 return {send,finish:async reply=>{
   await send(reply.error?reply:{session:{id:"one",messages:[{role:"assistant",...reply}]}});
   await done;await paint();
   assert($("job122").hidden);
 }};
}
(async()=>{
 for(const phase of [{document119:"model"},{searching:true}]){
   for(const failure of [{noSpeech:true,text:"unavailable"},{failedDocument:true,text:"failure"},{text:"  "},{error:"timeout"}]){
     const {send,finish}=begin();
     await send(phase);await send({delta:"A draft to review."});await paint();
     await send({document119:"review",documentLanguage:"uk"});await paint();
     assert($("job122").textContent.startsWith("Звіряю"));
     await finish(failure);
     assert.deepEqual(events,["chat","render"]);
   }
   const {send,finish}=begin();
   await send(phase);await send({delta:"A draft to review."});await paint();
   assert.deepEqual(events,["chat"]);
   await finish({text:"Reviewed answer.",sourceManifest:fallback});
   assert.deepEqual(events,["chat","render","voice","preparing","playing"]);
   assert.equal(requests[1].line,"Reviewed answer.");
   audio.at(-1).onended();await tick();
 }
 const {send,finish}=begin();
 await send({delta:"Ordinary response."});await paint();
 assert.deepEqual(events,["chat","voice","preparing","playing"]);
 await finish({text:"Ordinary response."});
 assert.equal(requests.length,2);
 audio.at(-1).onended();await tick();
 assert(!ctx.pending.size);
 console.log(JSON.stringify({ok:true,stage,languages:Object.keys(languages),silent:8,reviewed:2,stream:1,realAudio:false,network:false}));
})().catch(err=>{console.error(err);process.exitCode=1});
