"use strict";
// Isolated production label renderer. No network, WebView, profile or file writes.
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const code=fs.readFileSync(path.join(__dirname,"web/aurora.js"),"utf8");
const node=(_,text)=>({text,children:[],append(x){this.children.push(x)}});
const ctx={node};
vm.runInNewContext(code.slice(code.indexOf(" function language122("),code.indexOf(" function searchDiagnostics1224(")),ctx);
const render=(lang,toolStatus,sourceManifest={})=>{
 const el=node();
 ctx.toolInfo120(el,{toolStatus,sourceManifest,document:{done:0,planned:1}},ctx.language122(lang));
 return el.children[0].children.map(x=>x.text);
};
for(const [lang,skip,fail] of [
 ["ru","Поиск не запускался","Файл не создан"],
 ["uk","Пошук не запускався","Файл не створено"],
 ["en","Search not started","File not created"]
]){
 assert.deepEqual(render(lang,{search:"skipped",export:"not_created"}),[skip,fail]);
 assert.deepEqual(render(lang,{export:"not_created"},{search:"skipped"}),[skip,fail]);
 assert.deepEqual(render(lang,{search:"unused",export:"not_created"},{search:"skipped",mode:"search_unavailable_llm_fallback"}),[skip,fail]);
}
for(const [search,label] of Object.entries({verified:"Search completed",fetched:"Search · pages fetched",disabled:"Search disabled",unverified:"Search · unverified",unused:"Search not used",cached:"From cache",unavailable:"Search unavailable"})){
 const result=render("en",{search},{version:3,search_used:false,providers:[{http_status:429}]});
 assert(result.some(line=>line.startsWith(label)),search);
 assert(!result.includes("Search not started"));
}
for(const [state,label] of Object.entries({unused:"Export not requested",partial:"Partial export",unavailable:"Export unavailable"}))
 assert(render("en",{export:state}).includes(label));
console.log("Search skipped and file not created RU/UK/EN, legacy search and export labels OK.");
