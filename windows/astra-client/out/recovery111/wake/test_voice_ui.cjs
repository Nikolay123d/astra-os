// Input controller test with an isolated DOM double, no devices, no network, no LLM.
const vm=require("vm"),assert=require("assert").strict,fs=require("fs");
function harness(wake){
 const els=new Map(),route=[],cmd=[],lines=[];
 function widget(){
   return {dataset:{},hidden:true,open:false,addEventListener(){},showModal(){this.open=true},close(){this.open=false},
   setAttribute(){},replaceChildren(...args){this.length=args.length;this.value=args[0]?.value},querySelectorAll(){return[]},
   classList:{toggle(){}},click(){cmd.push("stop")}};
 }
 const $=name=>{if(!els.has(name))els.set(name,widget());return els.get(name)};
 let mode="off",phrase="",configured;
 const d={document:{createElement:()=>$("wakeWizard"),body:{append(){}},querySelector:()=>null},$,
   Option:class{constructor(label,value){this.value=value}},
   active:true,working:false,connecting:false,talking:false,listening:"off",config:{wake},queueMicrotask,
   confirm:()=>false,post:s=>{},txt:(n,v)=>$(n).textContent=v,mood:()=>{},silent:()=>{},
   routeBrowser111:t=>{route.push(t);return true},rpc:async(_,q)=>{
     lines.push(q);
     if(q.mode==="devices")return {devices:[{label:"Default",id:"default"}]};
     if(q.mode==="configure"){configured=q;return {wake:{auto:q.auto,configured:true}}}
     if(q.mode!=="poll")mode=q.mode;
     if(phrase)mode="talk";
     const text=phrase;phrase="";
     return {mode,phrase:text,woken:!!text};
   }};
 vm.runInNewContext(fs.readFileSync("web/wake.js","utf8"),d);
 return {d,$,lines,route,cmd,emit:async(s)=>{phrase=s;await d.astraWake.listen("poll")}};
}
(async()=>{
 const tick=()=>new Promise(r=>setImmediate(r));
 const {d,$,lines,route,emit,cmd}=harness();
 await tick();
 assert($("wakeWizard").open);
 assert.deepEqual(lines.map(l=>l.mode),["devices"]);
 await $("wakeConnect").onclick();
 await emit("открой браузер");
 assert.equal(route.length,0);
 assert.match($("wakeHeard").textContent,/открой браузер/);
 $("wakeAuto").checked=true;
 await $("wakeSave").onclick();
 assert(!$("wakeWizard").open&&d.config.wake.auto&&d.listening==="patrol");
 d.working=true;
 await emit("открой браузер");
 await emit("стоп");
 assert.deepEqual(cmd,["stop"]);
 d.working=false;d.connecting=true;$("modelDialog").open=true;
 await emit("найди комедию");
 assert.deepEqual(route,["открой браузер","найди комедию"]);
 const saved=harness({auto:true,configured:true});
 const revoked=harness({auto:false,configured:true});
 await tick();
 assert.equal(saved.d.listening,"patrol");
 assert.equal(revoked.d.listening,"off");
 console.log("Wizard, no test execution, autostart, revocation, interrupt and routing while connecting/working verified with DOM double.");
})().catch(err=>{console.error(err);process.exitCode=1});
