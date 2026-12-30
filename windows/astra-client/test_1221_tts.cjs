'use strict';
// Exercise the real chat finish path. Audio and the native bridge are in memory.
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const stage=process.argv.includes("--stage");
const read=name=>fs.readFileSync(path.join(__dirname,stage?"out/win1221/release/web":"web",name+".js"),"utf8");
const app=read("app"),slice=(start,end)=>app.slice(app.indexOf(start),app.indexOf(end,app.indexOf(start)));
const el={}, $=id=>el[id]??={checked:true,hidden:true,append(){},remove(){}};
const events=[],frames=[],audio=[],sapi=[];
let finish,release;
const noop=()=>{},tick=()=>new Promise(r=>setTimeout(r,6));
const c={$,window:null,startupJobs119:new Map(),config:{speech:{speaker:"kseniya",rate:1.16}},active:true,working:false,
 sid:"s",sessions:[],voiceEpoch:0,player:null,talking:false,stopping:false,connecting:false,
 browserBusy111:false,deferredMood:"",Clarify117:{resolve:t=>t,info:()=>true},
 mood:noop,notice:noop,message:noop,work:noop,warmVoice118:noop,txt:noop,
 render:()=>events.push(c.sessions[0].messages.at(-1).file?"file":"text"),
 post:s=>{if(s.startsWith("speak ")&&s.slice(6))sapi.push(s.slice(6))},
 rpc:(op,args)=>{
   if(op==="chat")return new Promise(r=>finish=r);
   events.push(op);
   if(op==="voice"&&c.hold)return new Promise(r=>release=()=>r({wav:args.line}));
   return Promise.resolve(op==="voice"?{wav:args.line}:{});
 },
 Audio:class{
   constructor(url){this.line=url.split("base64,")[1];audio.push(this)}
   play(){events.push("play");return Promise.resolve()}
   pause(){this.paused=true;this.onpause?.()}
   end(){this.ended=true;this.onended?.()}
 },
 requestAnimationFrame:cb=>frames.push(cb),
 node:()=>({remove(){},textContent:""}),setTimeout,clearTimeout};
c.window=c;
vm.createContext(c);
vm.runInContext(read("speech")+"\nthis.v=AstraVoice;",c);
vm.runInContext(slice("function silent(){","function notice(")+slice('$("stop").onclick=',"function modal("),c);
async function paint(){while(frames.length)frames.shift()();await tick()}
async function check(){
 const text="# Документ готов.\n**Сведения** [Отчёт](https://example.org/a?q=1#2).\n| Имя | Стоимость |\n|---|---|\n| Данные | 999 |\n```js\nSECRET\n```\nНа улице -5 °C.\nwww.example.org/item";
 const lines=c.v.parts(text).map(x=>x.text).join(" ");
 assert(!/https?|example|[|*#_]|SECRET|Данные|Стоимость|999/u.test(lines),lines);
 assert(lines.includes("Сведения")&&lines.includes("Отчёт")&&lines.includes("минус пять градусов"),lines);
 const blocks=c.v.parts("продолжение ".repeat(1200));
 assert(blocks.length>30&&blocks[0].text.length<=84&&blocks.every(x=>x.text.length<=170));
 $("draft").value="Сделай отчёт";
 const turn=$("send").onsubmit({preventDefault:noop});
 finish({session:{id:"s",messages:[{text,file:{name:"test.txt"},speech:"Файл готов. Проверьте важные ответы. Содержимое можно открыть в чате. Ещё одно предложение."}]}});
 await turn;
 assert.deepEqual(events,["file"]); assert.equal(c.working,false);
 await paint();assert.deepEqual(events,["file","voice","play","voice"]);
 $("stop").onclick();await tick();assert(audio[0].paused&&!c.talking);
 const deferred=c.say("Этот фрагмент не должен звучать."); c.silent(); await paint();await deferred;
 assert.equal(audio.length,1);
 c.hold=true;const pending=c.say("Жду ответа."); await paint(); c.silent();
 assert.equal(events.at(-1),"cancel-voice121"); release();await pending;assert.equal(audio.length,1);
 c.hold=false;c.config.speech.speaker="windows";
 const windows=c.say(text);await paint();assert.equal(sapi.length,1);assert(!/example|SECRET|999/u.test(sapi[0]));
 c.silent();await windows;
 c.config.speech.speaker="kseniya";
 const stream=c.v.live119();
 stream.feed("Смотрите [сайт](https://example.org/"+"q".repeat(220),false);
 await paint(); assert.equal(audio.length,1);
 stream.feed(").\n```py\nSECRET.\n",false);await paint();
 assert.equal(audio.length,2);assert.equal(audio.at(-1).line,"Смотрите сайт.");
 stream.feed("```\nТеперь всё готово.",false);audio.at(-1).end();await tick();
 assert.equal(audio.at(-1).line,"Теперь всё готово.");
 stream.abort();
 console.log(JSON.stringify({ok:true,stage,realAudio:false,cases:["render_first","single_prefetch","stop_before_frame","stop_pending","stop_playback","windows","short_first","speech_clean","split_link","split_code"]}));
}
check().catch(e=>{console.error(e);process.exitCode=1});
