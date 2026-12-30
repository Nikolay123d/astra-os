"use strict";
// Actual queue lifecycle and response renderer. All time, native IPC, and inputs are synthetic.
const vm=require("node:vm"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const stage=process.argv.includes("--stage"),root=path.join(__dirname,stage?"out/win122/release/web":"web");
const read=name=>fs.readFileSync(path.join(root,name+".js"),"utf8"),app=read("app"),renderer=read("aurora");
const slice=(s,start,end)=>{const a=s.indexOf(start),b=s.indexOf(end,a);assert(a>=0&&b>a);return s.slice(a,b)};
const node=(tag,text,click)=>({children:[],text:text||"",append(...xs){this.children.push(...xs)},setAttribute(k,v){this[k]=v},tag,click,classList:{add(){},remove(){}}});
const el={},$=key=>el[key]??=node("test",""),flat=n=>[n,...n.children.flatMap(flat)],all=n=>flat(n).map(x=>x.text).join(" ");
let now=5000,host,interval,id=0,timeout;
const c={node,$,document:{createTextNode:t=>node("text",t)},working:false,talking:false,stopping:false,performance:{now:()=>now},
 pending:new Map(),number:0,post:()=>{},setInterval:f=>(interval=f,++id),clearInterval:()=>{interval=undefined},
 setTimeout:f=>(timeout=f,1),clearTimeout:()=>{},host:{addEventListener:(type,fn)=>host=fn}};
c.window=c;
vm.createContext(c);
vm.runInContext(slice(renderer," function inline("," function level(")+"\nthis.Aurora113={stage122};",c);
vm.runInContext(slice(app,"function rpc(","const frame=")+slice(app,'host.addEventListener("message"',' if(tag==="model-picked"')+"});",c);
const render=m=>{const el=node("root");c.format(el,{text:"Text",role:"assistant",...m});return el};
const entries=["fetched","unverified","unavailable"].map((status,i)=>({url:"https://example.org/page#"+i,title:"Heading "+i,status,id:"S"+(i+1),tier:"tier_2_web",fetched_at:"2026-04-04T00:00:00Z",excerpt:"excerpt"+i}));
const names={
 ru:["Сохранить","Выполнено · 2/3","Страница получена","Не проверено","Недоступно","Неофициальный источник","ИИ может ошибаться","Поиск недоступен"],
 uk:["Зберегти","Виконано · 2/3","Сторінку отримано","Не перевірено","Недоступно","Неофіційне джерело","ШІ може помилятися","Пошук недоступний"],
 en:["Save","Completed · 2/3","Page fetched","Unverified","Unavailable","Unofficial source","AI can make mistakes","Search unavailable"]
};
for(const [lang,labels] of Object.entries(names)){
 const data={documentLanguage:lang,language:"ru",document:{done:2,planned:3},sourceManifest:{version:2,id:"t",entries},
   toolStatus:{search:"fetched",export:"partial"},file:{suggested:"test.txt",size:5},
   sources:[entries[0],{...entries[0],note:"note"}]};
 const n=render(data),s=all(n);
 for(const label of labels.slice(0,-1))assert(s.includes(label),label+" "+s);
 assert.equal(flat(n).filter(x=>x.className==="source120").length,3);
 assert(s.includes("excerpt0")&&!s.includes("excerpt1")&&!s.includes("excerpt2"));
 const failed=all(render({...data,file:null,sourceManifest:{version:2,entries:[]},sources:[],toolStatus:{search:"unavailable",export:"unavailable"}}));
 assert(failed.includes(labels.at(-1))&&!/Поиск не использовался|Пошук не використовувався|Search not used/.test(failed));
}
assert(!all(render({document:{done:8,planned:1}})).includes("8/1"));
assert(all(render({document:{done:0,planned:5}})).includes("0/5"));
const anchored=render({documentLanguage:"en",toolStatus:{search:"verified"},sources:[{...entries[0],url:"https://example.org/page#section7",status:"verified"}],sourceManifest:{version:3,entries:[{...entries[0],url:"https://example.org/page"}]}});
const rows=flat(anchored).filter(x=>x.className==="source120");
assert.equal(rows.length,1);assert(rows[0].title.endsWith("#section7"));
assert(all(anchored).includes("Search completed")&&all(anchored).includes("Page fetched"));
assert(all(render({documentLanguage:"uk",pictures:[],toolStatus:{search:"unavailable"}})).includes("Пошук недоступний"));
(async()=>{
 $("latency").textContent="Earlier · 70 s";
 const turn=c.rpc("chat",{},()=>{}),feed=msg=>host({data:"reply "+JSON.stringify({i:1,...msg})});
 assert.equal($("latency").textContent,"00:00");
 now+=9500;interval();assert.equal($("latency").textContent,"00:09");
 await feed({document119:"review",documentLanguage:"uk",document:{done:1,planned:3}});
 assert($("job122").textContent.includes("Звіряю")&&$("job122").textContent.includes("1/3"));
 await feed({delta:"Text"});assert.equal($("job122").textContent,"Пишу відповідь…");
 await feed({document119:"review",documentLanguage:"en",done:2,planned:3});
 assert($("job122").textContent.includes("Reviewing")&&$("job122").textContent.includes("2/3"));
 now+=61000;interval();assert.equal($("latency").textContent,"01:10");
 c.stopping=true;interval();assert($("job122").textContent.startsWith("Stopping"));c.stopping=false;
 await feed({session:{}});await turn;
 assert(!interval&&$("job122").hidden&&!$("latency").textContent);
 await feed({delta:"Late"});assert($("job122").hidden);
 const slow=c.rpc("chat",{});timeout();assert((await slow).error);
 assert(!interval&&$("job122").hidden&&!$("latency").textContent);
 console.log(JSON.stringify({ok:true,stage,languages:Object.keys(names),states:3,counts:true,timeout:true,late:true,staleTime:false}));
})().catch(err=>{console.error(err);process.exitCode=1});
