"use strict";
// Wizard state and RPC intent checks only. Native UI is tested separately.
// node tests113/guide.cjs (from astra-client)
const fs=require("fs"),assert=require("node:assert/strict"),vm=require("vm");
const code=fs.readFileSync("web/guide112.js","utf8");
const profile=new Map(),events={},calls=[];
function app(){
 const ids=new Map();
 class E{
   constructor(){this.dataset={};this.style={setProperty(){}};this.classList={add(){},remove(){},toggle(){}};this.open=false;this.hidden=true;this.offsetWidth=500;this.length=0;this.checked=false}
   set id(n){ids.set(n,this)}
   getBoundingClientRect(){return {x:210,width:730}}
   replaceChildren(...opts){this.length=opts.length}
   addEventListener(name,fn){this[name+"Cb"]=fn}
   setAttribute(){}
   append(){}
   querySelector(){return this.sub ||=new E()}
   insertAdjacentHTML(){}
   focus(){}
   close(){this.open=false;this.closeCb?.()}
   showModal(){this.open=true}
   async click(){if(!this.disabled)return this.onclick?.()}
 }
 const $=n=>{if(!ids.has(n))ids.set(n,new E());return ids.get(n)};
 const d={Option:E,document:{body:new E(),querySelectorAll:()=>[],addEventListener:(name,fn)=>events[name]=fn},
   $,localStorage:{getItem:k=>profile.get(k),setItem:(k,v)=>profile.set(k,v),removeItem:k=>profile.delete(k)},
   Shell112:{open:k=>calls.push("tab "+k),access:()=>calls.push("access")},node:(_,txt,cb)=>Object.assign(new E(),{onclick:cb,textContent:txt}),
   txt:(id,t)=>$(id).textContent=t,icon112:()=>"",active:true,connecting:false,working:false,talking:false,config:{},progress:{},localReady:false,
   CustomEvent:class{constructor(type,{detail}){this.type=type;this.detail=detail}},
   innerWidth:1280,addEventListener:(name,fn)=>events[name]=fn,dispatchEvent:e=>events[e.type]?.(e),
   silent:()=>{d.talking=false},say:s=>{d.talking=true;calls.push("say "+s)},
   rpc:async op=>{assert.equal(op,"models");return {models:[{compatible:true,name:"GGUF 1"}],ram:8*2**30,qwen:true}},
   showModels:()=>$("modelDialog").showModal(),showKeys:()=>{$("gate").hidden=false},startModel:()=>{calls.push("download");$("modelDialog").showModal()},
   astraWake:{settings:async()=>({devices:[{id:"default",label:"Default"}],auto:false,device:"default"}),configure:async o=>{calls.push("auto "+o.enabled);return {ok:true}},
   test:async()=>{calls.push("test");return {ok:true}},endTest:async()=>calls.push("end")}};
 d.window=d;$("voice").checked=true;
 vm.runInNewContext(code,d);return {d,$,tour:d.AstraTour};
}
(async()=>{
 const {d,$,tour}=app();
 assert.equal(d.astraInternetAllowed(),false);
 const slide=i=>{assert($("tour112").open);assert.equal($("tour112").dataset.slide,String(i))};
 const step=i=>{assert(!$("tourCard112").hidden);assert.equal($("tourCard112").dataset.step,String(i))};
 const next=()=>$("startGuide").click();
 tour.offer();slide(1);
 $("name113").value="Алекс";await next();slide(2);
 assert.equal(d.astraDisplayName(),"Алекс");assert.match($("hardware113").textContent,/GGUF 1/);
 $("internet113").checked=true;$("internet113").onchange();assert(d.astraInternetAllowed());
 await $("installed113").click();assert($("modelDialog").open);$("modelDialog").close();slide(3);
 await $("back113").click();slide(2);
 await $("cloud113").click();assert(!$("tour112").open);$("gate").hidden=true;tour.offer();slide(3);
 await $("back113").click();await $("later113").click();slide(3);
 assert(!calls.includes("download"));assert(!calls.includes("test"));assert(!calls.includes("auto true"));
 await new Promise(resolve=>setImmediate(resolve));
 await $("testMic113").click();
 events["astra-mic"]({detail:{testing:true,woken:true,phrase:"открой браузер",level:56}});
 assert.match($("guideStatus113").textContent,/открой браузер/);assert(calls.includes("end"));
 $("auto113").checked=true;await next();slide(4);assert(calls.includes("auto true"));await next();step(1);
 await $("tourNext").click();step(2);await $("tourPrev").click();step(1);
 for(let i=2;i<=5;i++){await $("tourNext").click();step(i)}
 await $("tourNext").click();assert(!tour.active);assert(!d.talking);assert(!$("chat").inert);
 assert(calls.includes("tab planner"));assert(calls.includes("tab browser"));assert(calls.includes("tab models"));
 tour.offer(true);await $("skipGuide").click();tour.offer();assert(!tour.active);
 tour.offer(true);events.keydown({key:"Escape",preventDefault(){}});assert(!tour.active);
 tour.offer(true);await next();await $("later113").click();await next();await next();step(1);
 tour.handle("Астра, останови обучение!");assert(!tour.active);assert(!d.talking);
 const restart=app();restart.tour.offer();assert(!restart.tour.active);assert.equal(restart.d.astraDisplayName(),"Алекс");
 assert(restart.d.astraInternetAllowed());restart.$("allowInternet113").checked=false;restart.$("allowInternet113").onchange();
 assert(!restart.d.astraInternetAllowed());
 console.log("Guide logic: 4 slides, 5 stages, consent and revocation, model and cloud return, mic trial, back, skip, stop, Esc and restart verified (isolated UI double).");
})().catch(err=>{console.error(err);process.exitCode=1});
