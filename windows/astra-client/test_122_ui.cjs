"use strict";
// Exercise the actual Aurora response renderer without a profile or network.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const read=name=>fs.readFileSync(__dirname+"/web/"+name,"utf8");
const app=read("app.js"),js=read("aurora.js");
const node=(tag,text,click)=>({tag,text,click,children:[],append(...args){this.children.push(...args)},setAttribute(k,v){this[k]=v}});
let copied="",spoken="",opened="";
const ctx={node,$:id=>({}),document:{createTextNode:t=>node("text",t)},working:false,talking:false,
  say:t=>spoken=t,go:url=>opened=url,navigator:{clipboard:{writeText:async t=>{copied=t}}},notice(){}};
vm.runInNewContext(js.slice(js.indexOf(" function inline("),js.indexOf(" function level(")),ctx);
const flat=n=>[n,...n.children.flatMap(flat)],allText=n=>flat(n).map(k=>k.text||"").join("");
const render=m=>{const el=node("root");ctx.format(el,{role:"assistant",...m});return el};
const s={title:"A #1",note:"Материалы к разделу «A»",url:"https://example.org/a#one",status:"verified"};
const t={title:"B",url:"https://example.org/a#two",status:"unverified"};
const body="## Обзор #1\nХеш # сохранён [1].";
const txt=body+"\n\n## Источники\n"+s.title+" — "+s.note+"\n"+s.url+"\n"+t.title+"\n"+t.url+"\n\nДополнение подготовлено моделью A.";
const data={text:txt,sources:[s,t,{...s,note:"Другой раздел"}],toolStatus:{search:"verified",export:"partial"},sourceManifest:{version:2,id:"demo",private:"invisible"}};
const raw=JSON.stringify(data),tree=render(data),nodes=flat(tree),sources=nodes.filter(n=>n.className==="source120");
assert.equal(JSON.stringify(data),raw);
assert.equal(sources.length,2);
assert.equal(allText(tree).split("Источники").length,2);
assert(allText(tree).includes("Обзор #1Хеш # сохранён [1]."));
assert(allText(tree).includes("Дополнение подготовлено моделью A."));
assert(!allText(tree).includes(s.url));
assert(allText(tree).includes("Манифест источников · demo · v2"));
assert(!allText(tree).includes("invisible"));
assert(allText(sources[0]).includes("Проверено")&&allText(sources[0]).includes("Другой раздел"));
assert(allText(sources[1]).includes("Не проверено"));
for(const [i,target] of [[0,s],[1,t]]){
 sources[i].click({isTrusted:true});assert.equal(opened,target.url);
}
nodes.find(n=>n.text==="Копировать").click();assert.equal(copied,txt);
nodes.find(n=>n.text==="Озвучить").click();assert.equal(spoken,ctx.visibleAnswer120(txt,data.sources));
for(const heading of ["## Источники","**Источники**","Источники:","### Список источников","**Sources:**","#### Джерела","References"]){
 const appendix="\n"+heading+"\n1. ["+s.title+"]("+s.url+")";
 assert.equal(ctx.visibleAnswer120(body+appendix,[s]),body);
 assert.equal(ctx.visibleAnswer120(body+appendix,[]),body+appendix);
}
for(const tail of ["## Источники\n"+s.url+"\n## Выводы\nРаздел сохранён.","## Источники\nhttps://example.org/a#three","## Источники\nНе удалось проверить материалы.","\x60\x60\x60\n## Источники\n"+s.url+"\n\x60\x60\x60"]){
 assert.equal(ctx.visibleAnswer120(tail,[s]),tail);
}
for(const [key,text] of [["verified","Поиск · проверено"],["unverified","Поиск · без подтверждения"],["unavailable","Поиск недоступен"],["disabled","Поиск отключён"],["unused","Поиск не использовался"]]){
 assert(allText(render({text:"-",toolStatus:{search:key}})).includes(text));
}
for(const [key,text] of [["saved","Файл сохранён"],["partial","Частичный экспорт"],["unavailable","Экспорт недоступен"],["unused","Экспорт не запрашивался"]]){
 assert(allText(render({text:"-",toolStatus:{export:key},file:key==="saved"?{format:"md",size:128,name:"example.md"}:null})).includes(text));
}
assert(!allText(render({text:"-",toolStatus:{export:"saved"}})).includes("Файл сохранён"));
const item={version:2,id:"test",entries:[{id:"S1",url:s.url,tier:"tier_2_web",excerpt:"Только фактический фрагмент"}],sections:[{section:"Резюме",source:"S1"}]};
const article=allText(render({text:"Пример [1]",sources:[s],sourceManifest:item}));
for(const expected of ["Как исследовала и откуда взяла","Неофициальный источник","Резюме → [1]","Только фактический фрагмент"])assert(article.includes(expected),expected);
const video=render({text:"Видео",videos:[s],sources:[s,t]});
assert.equal(flat(video).filter(n=>n.title===s.url).length,1);
assert.equal(flat(video).filter(n=>n.title===t.url).length,1);
const user=render({text:txt,sources:[s],role:"user"});
assert.equal(user.children.length,0);assert.equal(user.textContent,txt);
const html=render({text:"<script>alert(1)</script>",sources:[{url:t.url,title:"<img onerror=alert()>"}]});
assert(!flat(html).some(n=>["img","script"].includes(n.tag)));
for(const header of ["| A | B |\n|:---|---:|","A | B\n:---|---:"]){
 const table=render({text:header+"\n| #3 | p\\|q |\n| **B** | \x60x|y\x60 |\nC#"});
 assert.equal(flat(table).filter(n=>n.tag==="th"&&n.scope==="col").length,2);
 assert.equal(flat(table).filter(n=>n.tag==="td").length,4);
 assert(allText(table).includes("#3p|qBx|yC#"));
}
assert.equal(flat(render({text:"Текст | идёт дальше"})).filter(n=>n.tag==="table").length,0);
assert(app.includes("window.Aurora113.format("));
console.log("PASS actual Aurora JS renderer, 7 headings, 9 statuses, fragment links, deduplication, clipboard, speech, disclosure, escaped text, video, table variants.");
