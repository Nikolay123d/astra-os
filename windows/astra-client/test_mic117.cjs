// Isolated UI flow. No WebView, external pages, native microphone or profile.
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path"),assert=require("node:assert/strict");
const web=path.join(process.argv[2]||__dirname,"web"),read=name=>fs.readFileSync(path.join(web,name),"utf8");
const js=read("shell112.js");
function section(a,b){
 const start=js.indexOf(a),end=js.indexOf(b,start);
 assert.ok(start>=0&&end>start,a);
 return js.slice(start,end);
}
const panel=section(" const revoke117="," async function settings(tab)")+section(" const talk117=",' $("commands112").onclick');
function run(saved,accept){
 const els=new Map(),events={},calls=[],sent=[];
 const widget=()=>({dataset:{},hidden:true,open:false,addEventListener(){},append(){},after(el){els.set(el.id,el)},
    setAttribute(){},querySelectorAll(){return []},classList:{toggle(){}}});
 const $=key=>{if(!els.has(key))els.set(key,widget());return els.get(key)};
 let prompts=0,mode="off",phrase="",clears=0;
 const d={document:{createElement:widget,body:{append(){}},querySelector:()=>null,getElementById:()=>null},
  CustomEvent:class{constructor(type,{detail}){this.type=type;this.detail=detail}},
  addEventListener:(k,fn)=>events[k]=fn,dispatchEvent:event=>events[event.type]?.(event),
  queueMicrotask,setTimeout,clearTimeout,$,node:widget,icon:()=>"<svg/>",txt:(id,s)=>$(id).textContent=s,
  active:true,testing:false,working:false,connecting:false,talking:false,listening:"off",config:{wake:{...saved}},
  confirm:()=>{prompts++;return accept},mood(){},post(){},notice(){},silent(){},feedback(){},
  Clarify117:{clear(){clears++},info(){return false}},
  rpc:async(op,r)=>{
    assert.equal(op,"listen");
    calls.push(r);
    if(r.mode==="permission")return {wake:{consent:r.allow,auto:false}};
    if(r.mode==="configure")return {wake:{consent:r.auto||d.config.wake.consent,auto:r.auto}};
    if(r.mode!=="poll")mode=r.mode;
    const result={mode,phrase};phrase="";
    return result;
  }};
 d.window=d;
 $("draft").value="untouched";
 $("send").requestSubmit=()=>sent.push($("draft").value);
 vm.runInNewContext(read("wake.js"),d);
 vm.runInNewContext(panel,d);
 return {d,calls,sent,$,click:()=>$("micBadge112").onclick(),prompts:()=>prompts,clears:()=>clears,
   async hear(s){phrase=s;await d.astraWake.listen("poll")}};
}
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 const a=run({},false);await tick();
 assert.equal(a.calls.length,0);
 await a.click();
 assert.equal(a.prompts(),1);assert.equal(a.calls.length,0);
 const b=run({},true);await tick();await b.click();
 assert.deepEqual(b.calls.map(r=>r.mode),["permission","talk"]);
 assert.equal(b.d.listening,"talk");
 for(const s of ["да","нет","так","ні"])await b.hear(s);
 assert.deepEqual(b.sent,["да","нет","так","ні"]);
 assert.equal(b.$("draft").value,"untouched");
 await b.hear("стоп");assert.ok(b.clears()>0);
 await b.click();assert.equal(b.d.listening,"off");assert.ok(b.clears()>1);
 await b.click();assert.equal(b.prompts(),1);
 const c=run(b.d.config.wake,false);await tick();assert.equal(c.calls.length,0);
 await c.click();assert.equal(c.prompts(),0);assert.equal(c.d.listening,"talk");
 await c.$("revokeMic117").onclick();
 assert.equal(c.d.listening,"off");assert.equal(c.d.config.wake.consent,false);
 await c.click();assert.equal(c.prompts(),1);assert.equal(c.d.listening,"off");
 const e=run({auto:true,consent:true},false);await tick();assert.equal(e.d.listening,"patrol");
 await e.click();assert.equal(e.d.listening,"talk");assert.equal(e.prompts(),0);
 await e.$("revokeMic117").onclick();
 const f=run(e.d.config.wake,false);await tick();assert.equal(f.calls.length,0);
 const g=run({auto:true,consent:false},false);await tick();assert.equal(g.calls.length,0);
 console.log("OK voice panel, ask once, stop, draft, RU+UK replies, restart and revoke");
})().catch(err=>{console.error(err);process.exitCode=1});
