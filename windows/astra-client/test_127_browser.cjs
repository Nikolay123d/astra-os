// Exercise the real chat action loop. WebView2 itself is tested in test_127_browser.py.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict"),path=require("node:path");
const dir=path.join(__dirname,"web"),intent=require(path.join(dir,"intent111.js"));
const info=require(path.join(dir,"clarify117.js")).info;
const source=fs.readFileSync(path.join(dir,"app.js"),"utf8");
const code=source.slice(source.indexOf("function routeBrowser111("),source.indexOf("function routeWindow125("));
const route="Открой встроенный браузер, найди фильмы ужасов, прокрути ниже, открой ссылку «Тёмная ночь», нажми Play и включи полный экран";
const chain=["open","search","down","link","play","fullscreen"];
const parse=text=>intent.parse(text)?.steps?.map(step=>step.action);
for(const text of [route,"Открой браузер → фильмы ужасов → прокрутка → ссылка «Тёмная ночь» → Play → fullscreen"]){
  assert.equal(info(text),false);
  assert.deepEqual(parse(text),chain);
}
for(const text of ["открой результат «Тёмная ночь»","открой ссылку с названием Тёмная ночь","відкрий посилання «Тёмная ночь»"]){
  assert.deepEqual(parse(text),["link"],text);
  assert.equal(intent.parse(text).steps[0].arg,"Тёмная ночь");
}
for(const text of ["нажми Play","нажми воспроизвести","натисни Play","запусти плеер"])
  assert.deepEqual(parse(text),["play"],text);
for(const text of ["Прокрути до плеера","пролистай страницу до плеера","знайди плеєр"])
  assert.equal(intent.parse(text)?.steps?.[0]?.arg,"player",text);
assert.deepEqual(parse("Найди плеер и включи фильм на весь экран"),["down","play","fullscreen"]);
for(const text of ["фильмы ужасов?","Не ищи фильмы ужасов","Не нажимай Play","Напиши документ про фильмы ужасов",
                  "Как включить полный экран?","Открой ссылку «мой пароль»","Найди фильм и введи пароль"])
  assert.ok(!intent.parse(text,{browserOpen:true})?.steps,text);

async function run(text,{web=false,full=true,manual=false,fail=-1}={}){
  const calls=[],status=[],ui={resume:{hidden:!manual},stop:{}};
  const ctx={window:{AstraIntent:intent,Shell112:{open(){}}},routeWindow125:()=>false,$:key=>ui[key],
    epoch111:0,browserBusy111:false,last111:"",lastTime111:0,active:true,full,
    adapters111:{webview:"WebView2",opera:"Opera"},target111:"opera",adapter111:{dataset:{}},
    working:false,talking:false,listening:"talk",react(){},web,
    browserState111:(s,t)=>status.push([s,t]),notice(){},say(){},performance,post(){},
    rpc:async(op,p)=>{assert.equal(op,"browser111");calls.push(p);
      return calls.length===fail?{state:"PERMISSION_REQUIRED",message:"Нужен ручной вход."}:{state:"VERIFIED",message:"ОК"}}};
  vm.runInNewContext(code,ctx);
  const routed=ctx.routeBrowser111(text);
  await new Promise(resolve=>setImmediate(resolve));
  return {routed,calls,status};
}
(async()=>{
  const good=await run(route);
  assert.deepEqual(good.calls.map(c=>c.action),chain);
  assert.ok(good.calls.every(c=>c.browser==="webview"));
  assert.equal(good.calls[1].arg,"фильмы ужасов");
  assert.equal(good.calls[5].arg,"afterPlay121");
  assert.equal(good.status.at(-1)[0],"VERIFIED");
  for(let n=1;n<=6;n++){
    const r=await run(route,{fail:n});
    assert.equal(r.calls.length,n);
    assert.equal(r.status.at(-1)[0],"PERMISSION_REQUIRED");
  }
  for(const opts of [{full:false},{manual:true}])assert.equal((await run(route,opts)).calls.length,0);
  assert.equal((await run("фильмы ужасов")).routed,false);
  const bare=await run("фильмы ужасов",{web:true});
  assert.equal(bare.calls[0].action,"search");
  assert.equal(bare.calls[0].browser,"webview");
  console.log("RC12.7 routes, permissions, browser context, six failure positions and media token verified in JS VM.");
})().catch(err=>{console.error(err);process.exitCode=1});
