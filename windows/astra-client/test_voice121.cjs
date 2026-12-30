'use strict';
// Exercise the real speech queue + chat submit handler in a VM. No microphone,
// network, real speakers, model, profile or user session.
const fs = require('node:fs'),vm = require('node:vm'),path=require('node:path');
const assert = require('node:assert/strict');
const root=process.argv.includes('--stage')?'out/win121/release/web':'web';
const read=name=>fs.readFileSync(path.join(__dirname,root,name+'.js'),'utf8');
const app=read('app'),speech=read('speech');
const slice=(a,b)=>{assert(app.includes(a)&&app.indexOf(b,app.indexOf(a))>app.indexOf(a));return app.slice(app.indexOf(a),app.indexOf(b,app.indexOf(a)))};
const tick=()=>new Promise(r=>setImmediate(r));
function fixture(speaker='kseniya'){
 const el={},$=id=>el[id]??={hidden:true,append(){},remove(){},focus(){},checked:true};
 $('draft').value='Объясни явление';$('profileDialog').open=false;
 const requests=[],played=[],holds=[],audio=[],sapi=[],issues=[];
 let delta,finish;
 const noop=()=>{};
 const c={$,window:null,startupJobs119:new Map(),config:{speech:{speaker,rate:1.04}},active:true,working:false,
  sid:'s',sessions:[],voiceEpoch:0,player:null,talking:false,stopping:false,connecting:false,
  browserBusy111:false,deferredMood:'',full:false,Clarify117:{resolve:t=>t,info:()=>true},
  mood:noop,render:noop,notice:s=>issues.push(s),message:noop,work:noop,
  warmVoice118:noop,txt:noop,post:s=>{if(s.startsWith('speak '))sapi.push(s.slice(6))},
  rpc:(op,args,cb)=>{
    if(op==='chat'){delta=cb;return new Promise(r=>{finish=r})}
    if(op!=='voice')return Promise.resolve({});
    requests.push(args.line);
    if(c.hold)return new Promise(r=>holds.push(()=>r({wav:args.line})));
    return Promise.resolve({wav:args.line});
  },
  Audio:class{
    constructor(url){this.line=url.split('base64,')[1];audio.push(this)}
    play(){played.push(this.line);return Promise.resolve()}
    pause(){this.paused=true;this.onpause?.()}
    end(){this.ended=true;this.onended?.()}
  },
  node:()=>({remove(){},textContent:''}),setTimeout,clearTimeout};
 c.window=c;
 vm.createContext(c);
 vm.runInContext(speech+'\nthis.voiceAPI=AstraVoice;',c);
 vm.runInContext(slice('function silent(){','function notice(')+
  slice('$("stop").onclick=','function modal('),c);
 const turn=$('send').onsubmit({preventDefault:noop});
 return {c,$,requests,played,holds,audio,sapi,issues,delta:(t,re=false)=>delta(t,re),
   end:async text=>{finish({session:{id:'s',messages:[{role:'assistant',text}]}});await turn;await tick()}};
}
async function check(){
 const first='Это первое предложение.',second='Это вторая часть.',third='А это окончание';
 let f=fixture();
 f.delta('Это первое пред');await tick();
 assert.equal(f.requests.length,0);
 f.delta('ложение.');await tick();
 assert.deepEqual(f.played,[first]);assert.equal(f.c.working,true);
 f.delta(' '+second+' '+third);await tick();
 assert.deepEqual(f.requests,[first,second]);
 await f.end([first,second,third].join(' '));
 assert.equal(f.$('stop').hidden,false);assert.equal(f.requests.length,2);
 f.audio[0].end();await tick();assert.equal(f.requests.length,3);
 f.audio[1].end();await tick();f.audio[2].end();await tick();
 assert.deepEqual(f.played,[first,second,third]);assert.equal(f.$('stop').hidden,true);
 assert(!f.c.talking&&!f.c.working);
 f=fixture();f.c.hold=true;f.delta(first);await tick();
 f.$('stop').onclick();f.holds[0]();f.delta(second);await f.end(first);
 assert.deepEqual(f.played,[]);assert(!f.c.talking);
 f=fixture();f.delta(first+' '+second);await tick();await f.end(first+' '+second);
 f.$('stop').onclick();await tick();
 assert(f.audio[0].paused);assert.deepEqual(f.played,[first]);assert(!f.c.talking);
 f=fixture();f.delta(first);await tick();f.delta('',true);f.delta(first+' '+second);await tick();
 await f.end(first+' '+second);assert.deepEqual(f.played,[first,second]);
 f.audio.at(-1).end();await tick();
 f=fixture();f.delta(first);await tick();f.audio[0].end();await tick();await f.end(first);
 assert.deepEqual(f.played,[first]);assert(!f.c.talking);
 f=fixture();f.delta(first);await tick();f.$('voice').checked=false;f.c.silent();
 f.delta(' '+second);await f.end(first+' '+second);assert.deepEqual(f.played,[first]);
 f=fixture('windows');f.delta(first+' '+second);await tick();
 assert.deepEqual(f.sapi.filter(Boolean),[first]);
 assert(f.c.voiceAPI.playbackEvent('0'));await tick();assert.equal(f.sapi.filter(Boolean).length,1);
 f.c.voiceAPI.playbackEvent('1');f.c.voiceAPI.playbackEvent('0');await tick();
 assert.deepEqual(f.sapi.filter(Boolean),[first,second]);await f.end(first+' '+second);
 f.c.voiceAPI.playbackEvent('1');f.c.voiceAPI.playbackEvent('0');await tick();assert(!f.c.talking);
 f=fixture();f.delta('Сегодня температура +3.');await tick();assert.equal(f.played.length,0);
 f.delta('5 градуса.');await tick();assert.equal(f.played.length,1);assert(f.played[0].includes('3.5'));
 await f.end('Сегодня температура +3.5 градуса.');f.audio[0].end();await tick();
 f=fixture();await f.end(first);assert.deepEqual(f.played,[first]);f.audio[0].end();
 return {ok:true,stage:root!=='web',jsVM:true,realAudio:false,
         cases:['before_final','prefetch_one','tail_once','stop_pending','stop_playback','retry','early_end','mute','windows_queue','decimal','nonstream']};
}
check().then(result=>console.log(JSON.stringify(result))).catch(e=>{console.error(e);process.exitCode=1});
