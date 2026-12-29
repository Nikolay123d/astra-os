// Execute the actual cloud restore branch and settings controls with isolated events.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const out=path.resolve(__dirname,'../out/win116'),read=n=>fs.readFileSync(path.resolve(__dirname,'../web',n),'utf8');
const app=read('app.js'),shell=read('shell112.js');
function block(src,a,b){let i=src.indexOf(a),j=src.indexOf(b,i);assert.ok(i>=0&&j>i,a);return src.slice(i,j)}
const restore=block(app,'const saved=order.filter(p=>config.states[p]===','\n }\n if(!active&&!config.savedModel');
async function startup(ok,change=false){
 const steps=[],ui={gate:{hidden:true},active:{},modelChoice112:{},modelDialog:{}};
 const ctx={config:{mode:'cloud',states:{groq:'Сохранён'}},order:['groq'],working:false,connecting:false,browserBusy111:false,pendingKeys:new Set(),
    $:id=>ui[id],notice(){},commandsOnly:async()=>{ctx.config={...ctx.config,mode:'commands'};steps.push('commands')},
    test:async n=>{steps.push('test'); if(change)ctx.config={mode:'local'};else ctx.config.states[n]=ok?'OK':'Нет ответа'},
    rpc:async op=>{steps.push(op);return {mode:'cloud'}},updateActive116:()=>steps.push('provider')};
 await vm.runInNewContext('(async()=>{'+restore+'})()',ctx);
 assert.deepEqual(steps,ok&&!change?['commands','test','enter','provider']:['commands','test']);
 assert.equal(ctx.config.mode,change?'local':ok?'cloud':'commands');
 return steps;
}
async function calibration(){
 const elements={},el=id=>elements[id]??={click(){},value:'0'},log=[],cfg=[];
 let now=1;
 const ctx={performance:{now:()=>now},$:el,awake:{device:"dev",threshold:0},testing:false,startingTest:false,feedback:s=>log.push(s),txt(){},endTest:async()=>log.push('stop'),astraWake:{configure:async a=>{cfg.push(a);return {ok:true}}}};
 vm.runInNewContext(block(shell,' const floor=$("floor116")',' async function endTest()'),ctx);
 el('device112').value='dev';el('cal116').onclick();
 for(let i=0;i<13;i++){ctx.calibrate({testing:true,level:12,mode:'patrol'});now+=200}
 for(let phrase of ['Привет, Астра','Открой браузер','Новая вкладка'])ctx.calibrate({testing:true,mode:'talk',phrase});
 await Promise.resolve();
 assert.ok(log.at(-1).includes("19%"));assert.ok(log.includes('stop'));assert.equal(cfg.length,0);
 el('floor116').value='19';await el('floor116').onchange();
 assert.equal(cfg[0].threshold,19);assert.equal(cfg[0].device,'dev');
 return {events:'synthetic, no microphone or action execution',noise:12,recommendation:19,manualSave:true};
}
(async()=>{
 const result={description:'JS control flow with simulated provider state, no live API',ok:await startup(true),offline:await startup(false),userSwitched:await startup(true,true)};
 fs.writeFileSync(path.join(out,'startup116.json'),JSON.stringify(result));
 fs.writeFileSync(path.join(out,'calibration116.json'),JSON.stringify(await calibration()));
 console.log('Passed background restore and manual noise calibration');
})().catch(e=>{console.error(e);process.exitCode=1});

