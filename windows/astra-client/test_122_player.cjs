// UI contract: the next action needs a verified previous step. No host/network.
const assert=require("node:assert/strict"),fs=require("fs"),path=require("path"),vm=require("vm");
const input=fs.readFileSync(path.join(__dirname,"web","app.js"),"utf8");
const source=input.slice(input.indexOf('function routeBrowser111('),input.indexOf('function local(text,skill='));
const AstraIntent=require("./web/intent111.js");
const title="включи лютый фильм ужасов на youtube и сделай на полный экран";
async function run(text,returns,{full=true,resumed=true,target="webview"}={}){
 const calls=[],status=[],events=[],ui={resume:{hidden:resumed},stop:{}};
 const ctx={window:{AstraIntent,Shell112:{open(){}}},$:(key)=>ui[key],
  epoch111:0,browserBusy111:false,last111:"",lastTime111:0,active:true,full,
  adapters111:{webview:"WebView2",opera:"Opera"},target111:target,adapter111:{dataset:{}},
  working:false,talking:false,listening:"talk",react(){},web:false,
  browserState111:(s,t)=>status.push([s,t]),notice(){},say(){},
  performance,post(){},astraWake:{accepted:a=>events.push(a)},
  rpc:async(op,p)=>{assert.equal(op,"browser111");calls.push(p);return returns.shift()}};
 vm.runInNewContext(source,ctx);
 assert.equal(ctx.routeBrowser111(text),true);
 await new Promise(resolve=>setImmediate(resolve));
 return {actions:calls.map(c=>c.action),status,events,calls}
}
const ok={state:"VERIFIED",message:"ok"};
function player(){
 let v={readyState:4,currentTime:1,paused:true,ended:false,currentSrc:"one",srcObject:null,
   getClientRects:()=>[1],getBoundingClientRect:()=>({left:1,right:70,top:2,bottom:62}),
   closest:()=>null,contains(el){return this===el},play(){this.paused=false;return Promise.resolve()},
   requestFullscreen(){doc.fullscreenElement=this;return Promise.resolve()}};
 const doc={visibilityState:"visible",fullscreenElement:null,querySelector:()=>null,
   querySelectorAll:s=>s==="video,audio"?[v]:[],elementFromPoint:()=>v};
 const location=new URL("https://player.example.org/title");
 const ctx={document:doc,location,innerWidth:100,innerHeight:100,getComputedStyle:()=>({visibility:"visible",opacity:"1"})};
 const dom=vm.runInNewContext(fs.readFileSync(path.join(__dirname,"web/intent_dom.js"),"utf8"),ctx);
 const call=(action,arg="")=>dom({action,arg}).state;
 const start=()=>{assert.equal(call("play","runA"),"VERIFIED");v.currentTime++;assert.equal(call("checkplay",1),"VERIFIED")};
 return {v,doc,call,start,location,replace(){v={...v}}};
}
(async()=>{
 const done=await run(title,[ok,ok]);
 assert.deepEqual(done.actions,["playYouTube","fullscreen"]);
 assert.equal(done.calls[1].arg,"afterPlay121");
 assert.deepEqual(done.events,["playYouTube"]);
 assert.equal(done.calls[0].arg,"лютый фильм ужасов");
 assert.match(done.status.at(-1)[1],/весь экран/);
 for(const state of ["FAILED","PERMISSION_REQUIRED","NEEDS_CLARIFICATION","CANCELLED"]){
   const part=await run(title,[{state,message:"Видео не загружено."}]);
   assert.deepEqual(part.actions,["playYouTube"]);
   assert.deepEqual(part.status.at(-1),[state,"Видео не загружено."]);
 }
 const noFull=await run(title,[ok,{state:"FAILED",message:"Нет прав."}]);
 assert.match(noFull.status.at(-1)[1],/Воспроизведение подтвердила. Нет прав/);
 for(const opts of [{full:false},{resumed:false}]){
   const denied=await run(title,[],opts);
   assert.deepEqual(denied.actions,[]);
   assert.deepEqual(denied.events,[]);
   assert.equal(denied.status.at(-1)[0],"PERMISSION_REQUIRED");
 }
 const ext=await run("включи вот это 10 отличных фильмов ужасов",[ok],{target:"opera"});
 assert.deepEqual(ext.actions,["playTitle"]);
 assert.equal(ext.calls[0].browser,"opera");
 assert.deepEqual((await run("включи фильм на весь экран",[ok,ok])).actions,["play","fullscreen"]);
 const standalone=await run("разверни на полный экран",[ok]);
 assert.deepEqual(standalone.actions,["fullscreen"]);
 assert.equal(standalone.calls[0].arg,"");
 const plain=player();
 assert.equal(plain.call("fullscreen"),"VERIFIED");
 assert.equal(plain.call("checkfull"),"VERIFIED");
 assert.equal(plain.v.paused,true);
 const bad=player();
 assert.equal(bad.call("fullscreen"),"VERIFIED");
 bad.replace();
 assert.equal(bad.call("checkfull"),"NEEDS_CLARIFICATION");
 const linked=player();linked.start();
 assert.equal(linked.call("fullscreen","runA"),"VERIFIED");
 assert.equal(linked.call("checkfull","runA"),"VERIFIED");
 for(const change of [p=>p.replace(),p=>p.location.pathname="/other",p=>p.v.currentSrc="two",p=>p.v.paused=true,p=>p.v.ended=true,p=>p.doc.visibilityState="hidden"]){
   const before=player();before.start();change(before);
   assert.notEqual(before.call("fullscreen","runA"),"VERIFIED");
   assert.equal(before.doc.fullscreenElement,null);
   const after=player();after.start();
   assert.equal(after.call("fullscreen","runA"),"VERIFIED");
   change(after);
   assert.notEqual(after.call("checkfull","runA"),"VERIFIED");
 }
 const mismatch=player();mismatch.start();
 assert.equal(mismatch.call("fullscreen","runB"),"NEEDS_CLARIFICATION");
 console.log("11 playback routes and 16 DOM playback checks passed in JS VM.");
})().catch(err=>{console.error(err);process.exitCode=1;});
