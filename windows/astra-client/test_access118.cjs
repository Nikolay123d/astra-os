"use strict";
// Exercise the actual listeners with a deterministic DOM, no native microphone.
const vm=require("node:vm"),fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const root=process.argv[2]||__dirname;
const web=file=>fs.readFileSync(path.join(root,"web",file),"utf8");
const old=fs.readFileSync(path.join(__dirname,"test_mic117.cjs"),"utf8");
const mock={require,process,__dirname,queueMicrotask,setTimeout,clearTimeout,console};
vm.runInNewContext(old.slice(0,old.indexOf("const tick="))+"\nthis.fixture=run;",mock);
const make=(wake,ok)=>{
 const h=mock.fixture(wake,ok);
 h.d.config.access118={accepted:true,pc:true,internet:true};
 const line=web("app.js").split(/\r?\n/).find(s=>s.startsWith('$("mic").onclick='));
 vm.runInNewContext(line,h.d);
 h.manual=()=>h.$("mic").onclick();
 return h;
};
const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function gate(){
 const pre=web("guide112.js").split("window.astraDisplayName=")[0];
 const data={},history=[],events=[];
 const $=n=>data[n]??={disabled:false,focus(){},hidden:false};
 const profile={accepted:false,pc:false,internet:false};
 let fail=true;
 const ctx={config:{access118:profile},$,place(){},localStorage:{getItem:()=>"yes",setItem(){},removeItem(){}},
   txt:(id,msg)=>$(id).textContent=msg,dispatchEvent:event=>events.push(event),CustomEvent:class{},
   rpc:async(op,r)=>{
     assert.equal(op,"access118");assert.equal(r.confirmed,true);
     history.push(r.action);
     if(fail)return {error:"ошибка сохранения"};
     if(r.action==="accept")return {access118:{accepted:true,pc:true,internet:true}};
     return {access118:{accepted:true,pc:r.pc??ctx.config.access118.pc,internet:r.internet??ctx.config.access118.internet}};
   }};
 ctx.window=ctx;
 vm.runInNewContext(pre,ctx);
 const api=ctx.AstraAccess118,check=$("allow118"),button=$("accept118");
 const promise=api.ensure(ctx.config);
 assert(!api.ready&&!check.checked&&button.disabled&&!api.allowed());
 await button.onclick();assert.equal(history.length,0);
 check.checked=true;check.onchange();assert(!button.disabled);
 await button.onclick();assert(!api.ready&&$("home").hidden&&!button.disabled);
 fail=false;
 await Promise.all([button.onclick(),button.onclick(),promise]);
 assert(api.ready&&api.allowed()&&!$("home").hidden&&$("consent118").hidden);
 assert.deepEqual(history,["accept","accept"]);
 await api.set("pc",false);await api.set("internet",false);
 assert(!api.allowed()&&!ctx.config.access118.pc);
 await api.ensure(ctx.config);assert(api.ready&&!api.allowed()&&$("consent118").hidden);
 assert.deepEqual(history,["accept","accept","set","set"]);
 console.log("OK initial gate, unchecked submit, save failure, double click, disabled settings, restart");
}
(async()=>{
 await gate();
 const no=make({},false);await tick();await no.manual();
 assert.equal(no.prompts(),1);assert.equal(no.calls.length,0);
 const user=make({},true);await tick();await user.manual();
 assert.equal(user.calls.map(x=>x.mode).join(","),"permission,talk");
 await user.hear("открой браузер");await tick();
 assert.equal(user.d.listening,"off");assert.equal(user.sent.join(","),"открой браузер");
 assert.equal(user.$("draft").value,"untouched");
 await user.manual();await user.manual();assert.equal(user.d.listening,"off");
 assert.equal(user.prompts(),1);
 const hunter=make({auto:true,consent:true},false);await tick();assert.equal(hunter.d.listening,"patrol");
 await hunter.manual();assert.equal(hunter.d.listening,"talk");
 await hunter.hear("пролистай страницу ниже");await tick();
 assert.equal(hunter.d.listening,"patrol");assert.equal(hunter.sent.join(","),"пролистай страницу ниже");
 await hunter.click();assert.equal(hunter.d.listening,"talk");
 await hunter.manual();await hunter.hear("следующая вкладка");await tick();
 assert.equal(hunter.d.listening,"talk");
 await hunter.manual();await hunter.$("revokeMic117").onclick();await tick();
 assert.equal(hunter.d.listening,"off");assert(!hunter.d.config.wake.consent);
 await hunter.manual();assert.equal(hunter.prompts(),1);assert.equal(hunter.d.listening,"off");
 console.log("OK manual one-shot from off, patrol and conversation, consent, cancel, revoke");
})().catch(err=>{console.error(err);process.exitCode=1});
