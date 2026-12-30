"use strict";
// Render production cards and submit recovery through the production onsubmit.
// Only native RPC, voice and the DOM are isolated. No profile or network.
const vm=require("node:vm"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(__dirname,process.argv.includes("--stage")?"out/win1221/release/web":"web");
const read=name=>fs.readFileSync(path.join(web,name+".js"),"utf8");
const slice=(s,a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i);assert(i>=0&&j>i);return s.slice(i,j)};
const node=(tag,text,click)=>({children:[],text:text||"",append(...xs){this.children.push(...xs)},remove(){},setAttribute(){},tag,click,classList:{add(){},remove(){}}});
const el={},$=id=>el[id]??=node("test",""),flat=n=>[n,...n.children.flatMap(flat)],all=n=>flat(n).map(x=>x.text).join(" ");
const noop=()=>{},sent=[];
const ctx={node,$,document:{createTextNode:t=>node("text",t)},working:false,talking:false,stopping:false,connecting:false,active:true,full:false,browserBusy111:false,startupJobs119:new Map(),config:{mode:"local"},deferredMood:"",sessions:[{id:"one",messages:[]}],sid:"one",AstraVoice:{},Clarify117:{resolve:t=>t,info:()=>true},work:noop,silent:noop,react:noop,mood:noop,notice:noop,warmVoice118:noop,message:noop,render:noop,rpc:async (op,d)=>{assert.equal(op,"chat");sent.push(d);return {}}};
ctx.window=ctx;$("draft").value="my draft";$("gate").hidden=true;$("profileDialog").open=false;$("modelDialog").open=false;
vm.createContext(ctx);
vm.runInContext(slice(read("aurora")," function inline("," function level(")+"\nwindow.Aurora113={format,language1221,takeRecovery1221,stage122};",ctx);
vm.runInContext(slice(read("app"),'$("send").onsubmit=',"function modal("),ctx);
let turn;
$("send").requestSubmit=()=>turn=$("send").onsubmit({preventDefault:noop});
function render(m){const el=node("section","");ctx.sessions[0].messages=[m];ctx.Aurora113.format(el,m);return el}
const expected={
 ru:["Сохранить","Выполнено · 3/3","Страница получена","ИИ может ошибаться","Следующая глава","Создать черновик без источников","Поиск недоступен","Экспорт недоступен"],
 uk:["Зберегти","Виконано · 3/3","Сторінку отримано","ШІ може помилятися","Наступний розділ","Створити чернетку без джерел","Пошук недоступний","Експорт недоступний"],
 en:["Save","Completed · 3/3","Page fetched","AI can make mistakes","Write the next chapter","Draft without sources","Search unavailable","Export unavailable"]
};
(async()=>{
 for(const [lang,[save,done,fetched,warning,next,draft,search,unavailable]] of Object.entries(expected)){
   const entry={id:"S1",status:"fetched",url:"https://example.org/article#section",title:"[нет данных]",tier:"tier_2_web",note:"[нет данных]"};
   const m={role:"assistant",documentLanguage:lang,document:{done:3,planned:3},text:"Body",file:{suggested:"demo.md",size:1024,format:"md",sha256:"f".repeat(64),name:"demo.md"},explanation:"Preview summary",toolStatus:{search:"verified",export:"saved"},sources:[entry],sourceManifest:{version:3,id:"a".repeat(16),entries:[entry],sections:[{section:"Без прямого посилання в тексті",source:"S1"}]},draft:"b".repeat(32),remaining:1,resumable:true};
   const finished=render(m),body=all(finished);
   for(const cls of ["file117","source120","explain1221","docWarning122"])assert.equal(flat(finished).filter(n=>n.className===cls).length,1,cls);
   for(const label of [done,save,warning,fetched,entry.url,"Preview summary"])assert(body.includes(label),label+" "+body);
   for(const label of [next,draft,"[нет данных]","Без прямого посилання","→ [1]"])assert(!body.includes(label),body);
   const p={...m,document:{done:1,planned:3},sourceManifest:{...m.sourceManifest,entries:[]},sources:[],file:null,failedDocument:true,toolStatus:{search:"unavailable",export:"unavailable"}};
   const failure=all(render({...p,resumable:false}));
   assert(failure.includes(search)&&failure.includes(unavailable)&&!failure.includes(next),failure);
   assert(!all(render({...p,draft:"invalid"})).includes(next));
   assert(!all(render({...p,sourceManifest:{id:"invalid",entries:[]}})).includes(next));
   const retry={ru:"Повторить экспорт",uk:"Повторити експорт",en:"Retry export"}[lang];
   const failedSave={...p,document:{done:3,planned:3},remaining:0};
   assert.equal(ctx.Aurora113.language1221(retry),lang);
   assert(!body.includes(retry)&&!all(render({...failedSave,resumable:false})).includes(retry));
   assert(!all(render(failedSave)).includes(next));
   const failedAgain={...failedSave,sourceManifest:{...failedSave.sourceManifest,id:"d".repeat(16)}};
   for(const [msg,label] of [[p,next],[{...p,draftOffer:true,draft:null,resumable:false},draft],[failedSave,retry],[failedAgain,retry]]){
     const root=render(msg),b=flat(root).find(n=>n.text===label);
     assert(b,all(root));
     const before=sent.length;
     b.click({isTrusted:false});assert.equal(sent.length,before);
     ctx.sessions[0].messages.push({});b.click({isTrusted:true});assert.equal(sent.length,before);
     ctx.sessions[0].messages.pop();
     b.click({isTrusted:true});await turn;
     assert.equal($("draft").value,"my draft");
     assert.equal(sent.length,before+1);
     const rpc=sent.at(-1);
     assert.equal(rpc.manifest_id,msg.sourceManifest.id);assert.equal(rpc.text,label);
     assert.equal(rpc.doc_id,label===draft?undefined:m.draft);
     await $("send").requestSubmit();
     const plain=sent.at(-1);
     assert.equal(plain.text,"my draft");assert(!("manifest_id" in plain||"doc_id" in plain));
   }
   console.log(lang,"single message, provenance, localized recovery, stale and invalid IDs, one-shot RPC OK");
 }
})().catch(err=>{console.error(err);process.exitCode=1});
