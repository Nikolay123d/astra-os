"use strict";
// Isolated production JS routing, including the native speech polling path.
// RPC is a recording boundary. No access to microphone, UI, network or profile.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const read=name=>fs.readFileSync(require("node:path").join(__dirname,"web",name+".js"),"utf8");
const app=read("app"),wake=read("wake"),noise="это на фоне музыка играет а можешь сейчас нажать э-э подборку ужасов на кинопоиске на кнопку";
function between(s,start,end){
 const a=s.indexOf(start),b=s.indexOf(end,a+start.length);
 assert(a>=0&&b>a,"Production boundaries changed near "+start);
 return s.slice(a,b);
}
const code=[read("intent111"),read("clarify117"),between(app,"function resetBrowser111(","function local(text"),
 between(app,'function local(text','const p=text.toLowerCase()')+'return false;}',
 between(app,'$("send").onsubmit=','working=true;stopping=false;deferredMood="";silent();work(true);')+'fallback(text);};',
 between(wake,"async function listen(mode,automatic","async function settings()")].join("\n");
function fixture(){
 const calls=[],notices=[],fallbacks=[],events={},ids={},microphone=[];
 const noop=()=>{},never=()=>false;
 const node=(type,textContent="",click=noop)=>({type,textContent,click,children:[],dataset:{},hidden:true,style:{},value:"",
  append(child){this.children.push(child);if(child.id)ids[child.id]=child},setAttribute:noop,remove(){if(this.id)delete ids[this.id]}});
 const $=id=>ids[id]??=node(id);
 let submit,clock=100,timeouts=new Map(),seq=0;
 const ctx={console,$,node,document:{body:node("body"),getElementById:id=>ids[id]},addEventListener:(k,fn)=>events[k]=fn,
  startupJobs119:new Set(),config:{mode:"commands"},sessions:[],sid:"a",active:true,full:true,working:false,connecting:false,
  browserBusy111:false,epoch111:0,target111:"webview",last111:"",lastTime111:0,lastTask113:null,adapter111:$("adapter"),barStatus111:$("bar"),web:false,
  adapters111:{webview:"Astra",opera:"Opera",chrome:"Chrome"},listening:"talk",talking:false,Shell112:{open:noop},
  performance:{now:()=>clock},setTimeout(fn,ms){timeouts.set(++seq,{fn,at:clock+ms});return seq},clearTimeout:id=>timeouts.delete(id),
  say:noop,silent:noop,react:noop,post:noop,browser:noop,mood:noop,notice(line){notices.push(line);$("notice").textContent=line},
  fallback(text){fallbacks.push(text)},
  revoking:false,granting:false,pollBusy:false,changing:false,testing:false,generation:0,sequence:0,desired:"talk",echo:"",
  remember:{},trial:null,one:null,blocked:never,touring:never,allowed:()=>true,threshold:noop,wizard:{open:false},status:noop,prompted121:false,
  async rpc(op,payload){
    if(op==="listen"){microphone.push(payload);return {mode:"talk",phrase:ctx.phrase}}
    assert(["browser111","native-button125"].includes(op));calls.push({op,...payload});return {state:"VERIFIED",message:"test"};
  }};
 ctx.window=ctx;
 vm.runInNewContext(code,ctx,{filename:"noise125-runtime"});
 $("send").requestSubmit=()=>{submit=$("send").onsubmit({preventDefault:noop})};
 async function send(text,voice=false){
  if(voice){ctx.phrase=text;await ctx.listen("poll")}
  else{$("draft").value=text;$("send").requestSubmit()}
  await submit;await new Promise(r=>setImmediate(r));
 }
 return {ctx,calls,notices,fallbacks,microphone,$,send,esc:()=>events.keydown({key:"Escape"}),
  bar:()=>ids.clarify117,advance(ms,runTimers=true){clock+=ms;if(runTimers)for(const [id,t] of timeouts)if(clock>=t.at){timeouts.delete(id);t.fn()}}};
}
const cases=[];
function test(name,fn){cases.push({name,fn})}
function ask(f){assert(f.bar(),"no clarification bar");assert.match(f.notices.at(-1),/Нажать «подборку ужасов» в браузере Астры/);assert.equal(f.calls.length,0);assert.equal(f.fallbacks.length,0)}
function clicked(f){assert.equal(f.calls.length,1);const c=f.calls[0];assert.equal(c.op,"browser111");assert.equal(c.action,"click");assert.equal(c.arg,"подборку ужасов");assert.equal(c.browser,"webview")}
for(const voice of [false,true]){
 const name=voice?"voice":"typed";
 test(name+" history request + exact yes + duplicate",async f=>{
  f.$("draft").value="untouched draft";await f.send(noise,voice);ask(f);
  await f.send("да",voice);clicked(f);assert(!f.bar());assert.equal(f.fallbacks.length,0);
  if(voice){assert.deepEqual(f.microphone.map(p=>p.clarifying),[false,true]);assert.equal(f.$("draft").value,"untouched draft")}
  f.advance(2100);await f.send("да",voice);clicked(f);
 });
 for(const no of ["нет","не надо","ні","да, не нажимай","нет, я сказал да","да но не сейчас","да?"]){
  test(name+" non-approval "+no,async f=>{
   await f.send(noise,voice);ask(f);await f.send(no,voice);assert(!f.bar());await f.send("да",voice);
   assert.equal(f.calls.length,0);
  });
 }
 for(const change of ["sid","target111","epoch111","full","handoff","expiry","escape"]){
  test(name+" scope "+change,async f=>{
   await f.send(noise,voice);ask(f);
   if(change==="handoff")f.$("resume").hidden=false;
   else if(change==="expiry")f.advance(30000);
   else if(change==="escape")f.esc();
   else f.ctx[change]=({sid:"b",target111:"opera",epoch111:5,full:false})[change];
   await f.send("да",voice);assert.equal(f.calls.length,0);assert(!f.bar());
  });
 }
 for(const phrase of ["не нажимай кнопку Пуск в активном окне","не нажми на кнопку Подборка","ты не можешь нажать э-э кнопку сериалы","можешь сейчас нажать кнопку оплатить","ты можешь нажать э-э кнопку отправить пароль"]){
  test(name+" reject "+phrase,async f=>{await f.send(phrase,voice);assert(!f.bar());assert.equal(f.calls.length,0)});
 }
 for(const lock of ["working","connecting"]){
  test(name+" no raw noisy clicks during "+lock,async f=>{
   f.ctx[lock]=true;await f.send("нажми э-э подборку ужасов",voice);assert.equal(f.calls.length,0);
  });
 }
 test(name+" native window",async f=>{
  await f.send("нажми кнопку Пуск в активном окне",voice);
  assert.equal(f.calls.length,1);assert.equal(f.calls[0].op,"native-button125");assert.equal(f.calls[0].label,"Пуск");
 });
 for(const lock of ["full","handoff","busy"]){
  test(name+" native lock "+lock,async f=>{
   if(lock==="full")f.ctx.full=false;
   if(lock==="handoff")f.$("resume").hidden=false;
   if(lock==="busy")f.ctx.browserBusy111=true;
   await f.send("нажми кнопку Пуск в активном окне",voice);assert.equal(f.calls.length,0);
  });
 }
}
test("confirmation buttons and retained draft",async f=>{
 await f.send(noise);ask(f);f.$("draft").value="draft";
 const yes=f.bar().children.find(el=>el.textContent==="Да");
 yes.click({isTrusted:false});ask(f);yes.click({isTrusted:true});await new Promise(r=>setImmediate(r));
 clicked(f);assert.equal(f.$("draft").value,"draft");
});
test("confirmation just before deadline",async f=>{await f.send(noise);ask(f);f.advance(29999);await f.send("да");clicked(f)});
test("event loop delayed beyond deadline",async f=>{await f.send(noise);ask(f);f.advance(30000,false);await f.send("да");assert.equal(f.calls.length,0)});
test("voice in model dialog",async f=>{f.$("modelDialog").open=true;await f.send("нажми э-э подборку ужасов",true);assert.equal(f.calls.length,0)});
test("voice then manual rejection",async f=>{await f.send(noise,true);ask(f);await f.send("нет");await f.send("да",true);assert.equal(f.calls.length,0)});
test("typed then voice approval",async f=>{await f.send(noise);ask(f);await f.send("да",true);clicked(f)});
(async()=>{
 let failed=0;
 for(const {name,fn} of cases)try{await fn(fixture())}catch(e){if(++failed<=8)console.error("FAIL",name,e.stack.split("\n").slice(0,6).join("\n"))}
 console.log("Noise and confirmation",cases.length-failed+"/"+cases.length,"passed. Isolated JS + synthetic listen results + recorded RPC.");
 process.exitCode=failed?1:0;
})().catch(err=>{console.error(err);process.exitCode=1});
