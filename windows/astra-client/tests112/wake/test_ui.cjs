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
 const events=[],posts=[];
 let mode="off",phrase="",configured;
 const d={document:{createElement:()=>$("wakeWizard"),body:{append(){}},querySelector:()=>null},$,
   CustomEvent:class{constructor(type,{detail}){this.type=type;this.detail=detail}},
   dispatchEvent:e=>events.push(e),setTimeout,clearTimeout,
   AstraTour:{active:false,offered:0,stops:0,offer(){this.offered++},stop(){this.active=false;this.stops++}},
   Option:class{constructor(label,value){this.value=value}},
   active:true,working:false,connecting:false,talking:false,listening:"off",config:{wake},queueMicrotask,
   confirm:()=>false,post:s=>posts.push(s),txt:(n,v)=>$(n).textContent=v,mood:()=>{},silent:()=>{},
   local:t=>d.routeBrowser111(t),routeBrowser111:t=>{route.push(t);return true},rpc:async(_,q)=>{
     lines.push(q);
     if(q.mode==="devices")return {devices:[{label:"Default",id:"default"}]};
     if(q.mode==="configure"){configured=q;return {wake:{auto:q.auto,device:q.device,threshold:q.threshold,configured:true}}}
     if(q.mode!=="poll")mode=q.mode;
     if(phrase&&!q.tour)mode="talk";
     const text=phrase;phrase="";
     return {mode,phrase:text,woken:!!text};
   }};
 d.window=d;
 vm.runInNewContext(fs.readFileSync(require("path").join(process.argv[2]||".","web","wake.js"),"utf8"),d);
 return {d,$,lines,events,posts,route,cmd,emit:async(s)=>{phrase=s;await d.astraWake.listen("poll")}};
}
(async()=>{
 const tick=()=>new Promise(r=>setImmediate(r));
 const {d,$,lines,events,posts,route,emit,cmd}=harness();
 await tick();
 assert.equal(d.AstraTour.offered,1);
 assert(!$("wakeWizard").open);
 assert.equal(lines.length,0);
 await $("patrol").onclick();
 assert.equal(lines.length,0);
 assert.equal(posts.length,0);
 await d.astraWake.open();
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
 const panel=revoked.d.astraWake;
 let state=await panel.settings();
 assert(!state.enabled&&state.devices.length===1&&state.threshold===0);
 assert((await panel.test({device:"default",threshold:33})).ok);
 await revoked.emit("открой браузер");
 assert.equal(revoked.route.length,0);
 assert.equal(revoked.events.at(-1).detail.testing,true);
 assert.equal(revoked.events.at(-1).detail.phrase,"открой браузер");
 assert.equal(revoked.lines.at(-1).threshold,33);
 await panel.endTest();
 assert.equal(revoked.d.listening,"off");
 assert.equal(revoked.events.at(-1).detail.testing,false);
 assert((await panel.configure({threshold:31,auto:true,enabled:true})).ok);
 assert.equal(revoked.d.listening,"patrol");
 assert.equal((await panel.settings()).threshold,31);
 revoked.d.AstraTour.active=true;
 revoked.d.talking=true;
 panel.speech("Можно остановить обучение.");
 await tick();
 assert(revoked.lines.at(-1).tour);
 assert.deepEqual([...revoked.lines.at(-1).echo],["tour"]);
 await revoked.emit("стоп");
 assert.equal(revoked.d.AstraTour.stops,1);
 assert.equal(revoked.route.length,0);
 revoked.d.talking=false;
 await revoked.$("patrol").onclick();
 assert.equal(revoked.posts.at(-1),"minimize");
 assert((await panel.configure({auto:false,enabled:false})).ok);
 assert(!revoked.d.config.wake.auto&&revoked.d.listening==="off");
 console.log("Tour stop, input test, manual threshold, permission, patrol and on/off verified.");
 console.log("Wizard, no test execution, autostart, revocation, interrupt and routing while connecting/working verified with DOM double.");
})().catch(err=>{console.error(err);process.exitCode=1});
