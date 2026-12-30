"use strict";
const api=require("./web/intent111.js"),assert=require("node:assert/strict");
const cases=[
 ["Открой браузер","open"],["Открой адрес https://example.com","navigate"],
 ["Прокрути вкладку ниже","down"],["Пролистай страницу немного ниже","down"],
 ["Нажми принять все","click"],["Нажми на кнопку «принять всё»","click"],
 ["Нажми на кнопку «Все видео»","click"],
 ["Нажми кнопку Меню","click"],["Нажми кнопку В фокусе","click","FAILED"],
 ["Нажми на чёрную кнопку","color","PERMISSION_REQUIRED"],
 ["Нажми Принять все","click","PERMISSION_REQUIRED"],
 ["Нажми на кнопку Воспроизвести","click"],["Поставь на паузу","pause"],
 ["Включи плеер","play"],["Выключи звук","mute"],["Поставь громкость 70 процентов","volume"],
 ["Сделай новую вкладку","new"],["Перейди на предыдущую вкладку","prev"],
 ["Следующая вкладка","next"],["Закрой вкладку","close"],
 ["В открытой вкладке найди фильм ужасов","search"],
 ["Нажми на кнопку Проверка","click","PERMISSION_REQUIRED"]
];
const raw=[];
for(const [text,actions,expected="VERIFIED"] of cases){
 const p=api.parse(text);
 assert.equal(p?.state,"RECOGNIZED",text);
 assert.equal(p.steps.map(s=>s.action).join(" "),actions,text);
 for(const step of p.steps)raw.push({raw:text,action:step.action,arg:step.arg||"",expected});
}
if(process.argv.includes("--fixture"))console.log(JSON.stringify(raw));
else{
 const fs=require("node:fs"),vm=require("node:vm");
 let opened=[];
 const app=fs.readFileSync(__dirname+"/web/app.js","utf8");
 let postings=[],clock=0,reply="VERIFIED";
 const controls={},ctx={window:{AstraIntent:api,Shell112:{open(...args){opened.push(args)}}},performance:{now:()=>clock+=1000},active:true,full:true,web:false,working:true,connecting:true,listening:"off",post(){},react(){},notice(){},node:()=>({style:{},dataset:{}}),$:id=>controls[id]??={hidden:true,insertAdjacentElement(){},append(){},click(){}},browser(){},async rpc(op,data){assert.equal(op,"browser111");postings.push(data);return {state:reply,message:"test"}}};
 vm.createContext(ctx);
 vm.runInContext(app.slice(app.indexOf("const adapters111"),app.indexOf("function local(")),ctx);
 (async()=>{

  // Use the real submit and confirmation functions with a fake DOM and a
  // recording RPC boundary. The native WebView run exercises the other end.
  Object.assign(ctx,{sid:"t",sessions:[],working:false,connecting:false,talking:false,
    document:{body:{append(){}}},setTimeout(){},clearTimeout(){},silent(){},
    node:()=>({remove(){},append(){},setAttribute(){}})});
  ctx.window.addEventListener=()=>{};
  vm.runInContext(fs.readFileSync(__dirname+"/web/clarify117.js","utf8"),ctx);
  assert(ctx.Clarify117);
  vm.runInContext(app.slice(app.indexOf('$("send").onsubmit='),app.indexOf("function modal(")),ctx);
  reply="VERIFIED";
  async function submit(t){
    opened=[];postings=[];ctx.$("draft").value=t;
    await ctx.$("send").onsubmit({preventDefault(){}});
    await new Promise(r=>setImmediate(r));
    return postings.map(x=>x.action).join(" ");
  }

  const aurora=fs.readFileSync(__dirname+"/web/aurora.js","utf8");
  const native=fs.readFileSync(__dirname+"/web/native112.js","utf8");
  vm.runInContext(native.slice(0,native.indexOf(' if($("apps"))'))+"})();",ctx);
  const startRoute=aurora.indexOf(" function route(t){"),endRoute=aurora.indexOf(" return {format,",startRoute);
  assert(startRoute>=0&&endRoute>startRoute,"Aurora route boundaries changed");
  vm.runInContext("window.Aurora113=(()=>{"+aurora.slice(startRoute,endRoute)+"return {route}})();",ctx);
  const variants=[
    ["Привет, Астра, открой браузер","open","","webview"],
    ["Відкрий нову вкладку в браузері Opera","new","","opera"],
    ["Вкладку новую открой в Опере","new","","opera"],
    ["В опере найди десять фотографий Праги","search","десять фотографий Праги","opera"],
    ["Принять всё","click","Принять все"],["Нажми прямо на принять все","click","Принять все"],
    ["Опусти немного страницу","down","small"],["Подними немного страницу","up","small"],
    ["Прокрути вкладку немного ниже","down","small"],["Прокрути эту вкладку выше","up",""],
    ["Прокрути модальное окно ниже","down",""],["Пролистай немного вкладку вниз","down","small"],
    ["В активной вкладке нажми принять все","click","Принять все"],
    ["Открой фильм ужасов в открытой вкладке","search","фильм ужасов"],
    ["Найди фильм в открытой вкладке","search","фильм"],
    ["В открытой вкладке напиши фильм ужасов","search","фильм ужасов"],
    ["У відкритій вкладці знайди фільм жахів","search","фільм жахів"],
    ["В браузере нажми принять все","click","Принять все"],["Прими все","click","Принять все"],
    ["Натисни на чорну кнопку","color","black"],["Нажми на черном фоне кнопку Принять все","color","black|Принять все"],
    ["Нажми на чёрную кнопку на странице","color","black"],["Кликни по кнопке Картинки","click","Картинки"],
    ["Нажми на кнопку на чёрном фоне с надписью Смотреть","color","black|Смотреть"],
    ["Вкладку новую сделай","new",""],["Открой вкладку в браузере и напиши фильм ужасов","new search","фильм ужасов"],
    ["Открой вкладку Новости и напиши фильм ужасов","tab search","фильм ужасов"],
    ["Натисни на посилання Каталог","link","Каталог"],["Открой в браузере ссылку Каталог","link","Каталог"],
    ["Открой вкладку под названием Новости","tab","Новости"],["Перейди на предыдущую","prev",""],
    ["Пролистай страницу немного ниже","down","small"],["Листай чуть выше","up","small"],
    ["Открой вкладку в опере и напиши фильм ужасов","new search","фильм ужасов","opera"],
    ["В браузере Chrome перейди по ссылке Каталог","link","Каталог","chrome"],["современный триллер и открой его пожалуйста в браузере опера","search","современный триллер","opera"]
  ];
  for(const [text,actions] of cases){
    assert.equal(await submit(text),actions,text);
    assert.equal(opened.length,postings.length);
    assert(opened.every(pair=>pair[0]==="browser"&&pair[1]===true));
  }
  for(const [text,actions,value,browser] of variants){
    assert.equal(await submit(text),actions,text);
    assert.equal(postings.at(-1).arg,value,text);
    if(browser)assert(postings.every(c=>c.browser===browser),text);
  }
  const blocked=["пора пиши фильм ужасов в открытое вкладке боги арены","Не прокручивай вкладку ниже","Не нажимай принять все","Не натискай кнопку","Не делай новую вкладку","Не листай вниз","Нажми кнопку Купить","Открой ссылку javascript:alert(1)","Открой ссылку file:///tmp","Нажми кнопку","Открой ссылку","Не нажимай","В Chrome не нажимай кнопку","Нажми принять все но не сейчас","Не переходи по ссылке Каталог"];
  for(const text of blocked){
    assert.equal(await submit(text),"",text);
  }
  const questions=["Как нажать кнопку Принять все?","Подскажи как сделать новую вкладку","Объясни что значит нажми на кнопку","Как мне открыть новую вкладку?","Скажи, как нажать кнопку?","Можно ли нажать на кнопку?","Як перейти на попередню вкладку?","Как в Opera сделать новую вкладку?"];
  for(const text of questions)assert.equal(api.parse(text),null,text);
  assert.equal(api.parse("Открой ссылку").state,"NEEDS_CLARIFICATION");
  assert.equal(api.parse("Открой вторую ссылку").steps[0].arg,"2");
  ctx.full=false;assert.equal(await submit("Нажми принять все"),"");ctx.full=true;
  ctx.$("resume").hidden=false;assert.equal(await submit("Нажми принять все"),"");ctx.$("resume").hidden=true;
  reply="FAILED";assert.equal(await submit("Сделай новую вкладку и напиши фильм ужасов"),"new");
  const noAction=["Принять все?","Нажми принять все?","Могу ли я принять всё?","Зачем принимать всё?","Принять все или нет?","Как отказаться от всех cookie?","Нужно ли нажимать принять все?"];
  for(const t of noAction)assert(!api.parse(t)?.steps,t);
  const declines=["Принять все принять все","Не принимай все","Не нажимай принять все","Нажми принять все и нажми принять все","Не опускай страницу"];
  for(const t of declines)assert.equal(await submit(t),"",t);
  // Voice dispatch uses the same form. Test the actual spoken string supplied
  // to say(), including a repeated partial command, without recording audio.
  const spoken=[];
  ctx.listening="talk";ctx.say=line=>spoken.push(line);
  ctx.rpc=async(op,data)=>{
    assert.equal(op,"browser111");postings.push(data);
    return {state:"VERIFIED",message:"Нажала и проверила изменение кнопки."};
  };
  assert.equal(await submit("Принять всё"),"click");
  assert.equal(spoken.at(-1),"Нажала и проверила изменение кнопки.");
  assert.equal(api.parse(spoken.at(-1)),null);
  assert.equal(await submit("Нажми принять всё принять всё"),"");
  assert.match(spoken.at(-1),/повторяется/);
  assert(!api.parse(spoken.at(-1))?.steps);
  console.log({fixture:raw.length,variants:variants.length,blocked:blocked.length+2+declines.length,questions:questions.length+noAction.length,earlyStop:1,spoken:spoken.length,cloud:0});
 })().catch(e=>{console.error(e);process.exitCode=1});
}
