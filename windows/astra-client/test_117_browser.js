"use strict";
const api=require("./web/intent111.js");
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const cases=[
 ["Вкладку новую открой в опере","new","","opera"],
 ["В опере, новую вкладку открой","new","","opera"],
 ["Привіт, Астра, у Хромі відкрий нову вкладку","new","","chrome"],
 ["У браузері Opera відкрий нову вкладку","new","","opera"],
 ["Опере, вкладку новую открой","new","","opera"],
 ["Вкладку нову створи в Опері","new","","opera"],
 ["Астра, браузер открой","open","","webview"],
 ["Відкрий вбудований браузер","open","","webview"],
 ["Браузер Opera открой","open","","opera"],
 ["В опере открой вкладку новую","new","","opera"],
 ["Перемкни на вкладку другу","ordinal","2"],
 ["Перемкнися на попередню вкладку","prev"],
 ["У вбудованому браузері вибери другу вкладку","ordinal","2","webview"],
 ["Переключись на вкладку предыдущую","prev"],
 ["На следующую вкладку переключись в хроме","next","","chrome"],
 ["Вкладку номер два открой","ordinal","2"],
 ["У Хромі перейди на п'яту вкладку","ordinal","5","chrome"],
 ["В Опері відкрий вкладку з Джеміні","site","Gemini","opera"],
 ["Перемкни на вкладку з Джеміні в Опері","tab","Gemini","opera"],
 ["Открой вкладку в опере с ютубом","site","YouTube","opera"],
 ["Перемкни на вкладку з шахами","tab","Chess.com"],
 ["У новій вкладці знайди фільми жахів на вечір","searchNew","фільми жахів на вечір"],
 ["Фильмы ужасов на вечер найди в Опере","search","Фильмы ужасов на вечер","opera"],
 ["Найди фильмы ужасов 2016 года в Хроме","search","фильмы ужасов 2016 года","chrome"],
 ["В адресной строке напиши фильмы ужасов в Опере","search","фильмы ужасов","opera"],
 ["Введи в адресний рядок example.org і натисни Enter","navigate","https://example.org"],
 ["Напиши в адресной строке example.com/A7","navigate","https://example.com/A7"],
 ["Перейди по адресу https://example.com/a","navigate","https://example.com/a"],
 ["Перейди на вкладку номер два","ordinal","2"],
 ["Найди поле поиска в Опере","focus","","opera"],
 ["У полі пошуку напиши Київ","typeSearch","Київ"],
 ["Введи в поле поиска шахматы","typeSearch","шахматы"],
 ["Кнопку с названием Поиск нажми","click","Поиск"],
 ["Натисни на кнопку з написом «Пошук»","click","Пошук"],
 ["Натисни «Пошук»","click","Пошук"],
 ["Відкрий у новій вкладці фільми жахів","searchNew","фільми жахів"],
 ["Натисни на зелену кнопку","color","green"],
 ["Нажми кнопку красную","color","red"],
 ["Клікни фільтр 2016","click","2016"],
 ["Відео постав на паузу","pause"],
 ["На паузу поставь видео","pause"],
 ["Вистав гучність на 70 відсотків","volume","70"],
 ["Громкость видео семьдесят процентов","volume","70"],
 ["Гучність на п'ятдесят відсотків","volume","50"],
 ["Сделай чуть громче","louder"],["Трохи тихіше","softer"],
 ["Увімкни звук","unmute"],["Звук вимкни","mute"],
 ["Введи текст «Открой Chrome и нажми кнопку»","type","Открой Chrome и нажми кнопку"],
 ["Вкладку новую открой в Опере и найди фильмы ужасов","new search","","opera"],
 ["Відкрий Оперу і створи нову вкладку та знайди фільми жахів","open new search","","opera"]
];
// Same parser output is fed to the standalone native WebView2 smoke, one action per utterance.
const fixture=[
 ["Відкрий браузер","open"],["Відкрий example.com","navigate","https://example.com"],
 ["Вкладку новую открой","new"],["Перемкнись на попередню вкладку","prev"],
 ["Перейди на вкладку номер два","ordinal","2"],["Закрий поточну вкладку","close"],
 ["Онови сторінку","refresh"],["Знайди поле пошуку","focus"],
 ["Введи у поле пошуку «Фільми жахів»","typeSearch","Фільми жахів"],
 ["Кнопку з назвою Пошук натисни","click","Пошук"],["Натисни синю кнопку","color","blue"],
 ["Клікни на кнопку Два","click","Два","","NEEDS_CLARIFICATION"],
 ["Натисни кнопку Немає","click","Немає","","FAILED"],
 ["Прогорни сторінку вниз","down"],["Прокрути сторінку трохи вгору","up","small"],
 ["Прокрути до кінця сторінки","bottom"],["Повернись на початок сторінки","top"],
 ["Постав відео на паузу","pause"],["Продовж відтворення","play"],
 ["Гучність сімдесят відсотків","volume","70"],["Трохи гучніше","louder"],
 ["Зроби тихіше","softer"],["Вимкни звук","mute"],["Поверни звук","unmute"],
 ["Найди фильмы ужасов","search","фильмы ужасов"],["Знайди нові фільми у новій вкладці","searchNew","нові фільми"],
 ["Відкрий перший результат пошуку","result","1"],["Вернись назад","back"],["Крок вперед","forward"]
];
const unclear=["Открой брау...","Пириключи вклдку","В Опере найди кнопку Поиск","В опере открой вкладку в хроме","Відкрий вкладку номер 15","Сделай громкость 105 процентов","Натисни кнопку","Введи в адресную строку","Перемкнись на вкладку"];
const deny=["Не відкривай браузер","В опере не закрывай вкладку","Не натискай кнопку","Вимкни звук і не відкривай нову вкладку","Натисни кнопку Купити","Відкрий file:///tmp","Введи в адресную строку http://127.0.0.1","Введи у поле пошуку одноразовий код","Натисни кнопку Відправити","Кнопку «Видалити» натисни","Введи в адресную строку javascript:alert(1)","Не открывай вкладку и нажми кнопку Поиск"];
const other=["Найди информацию о Праге с источниками","Найди картинки Праги и пришли в чат","Знайди інформацію про Прагу з джерелами","Как работает браузер?","Открой шахматы","Продолжи партию"];
const rpcAction=step=>step.action==="type"&&step.searchField?"typeSearch":step.action;
let failures=[];
for(const [text,actions,arg,browser] of [...cases,...fixture]){
 const r=api.parse(text),s=r?.steps?.[0];
 if(r?.steps?.map(rpcAction).join(" ")!==actions||arg&&s?.arg!==arg||browser&&s?.browser!==browser)failures.push({text,r});
}
for(const t of unclear)if(api.parse(t)?.state!=="NEEDS_CLARIFICATION")failures.push({text:t,r:api.parse(t)});
for(const t of deny)if(!["UNSUPPORTED","CANCELLED"].includes(api.parse(t)?.state))failures.push({text:t,r:api.parse(t)});
for(const t of other)if(api.parse(t)!==null)failures.push({text:t,r:api.parse(t)});
if(failures.length){console.error(JSON.stringify(failures));process.exit(1)}
if(process.argv.includes("--fixture")){
 console.log(JSON.stringify(fixture.map(([text,,,browser,state])=>{const s=api.parse(text).steps[0];return [rpcAction(s),s.arg||"",state||"VERIFIED"]})));
}else{
 const app=fs.readFileSync(__dirname+"/web/app.js","utf8");
 let postings=[],clock=0,reply="VERIFIED";
 const controls={},ctx={window:{AstraIntent:api,Shell112:{open(){}}},performance:{now:()=>clock+=1000},active:true,full:true,web:false,working:true,connecting:true,listening:"off",post(){},react(){},notice(){},node:()=>({style:{},dataset:{}}),$:id=>controls[id]??={hidden:true,insertAdjacentElement(){},append(){},click(){}},browser(){},async rpc(op,data){assert.equal(op,"browser111");postings.push(data);return {state:reply,message:"test"}}};
 vm.createContext(ctx);
 vm.runInContext(app.slice(app.indexOf("const adapters111"),app.indexOf("function local(")),ctx);
 (async()=>{
  for(const [text,actions] of [...cases,...fixture]){
   postings=[];assert(ctx.routeBrowser111(text));await new Promise(r=>setImmediate(r));
   assert.equal(postings.map(x=>x.action).join(" "),actions,text);
  }
  postings=[];for(const t of [...unclear,...deny])assert(ctx.routeBrowser111(t));
  ctx.full=false;ctx.routeBrowser111(cases[0][0]);ctx.full=true;ctx.$("resume").hidden=false;ctx.routeBrowser111(cases[0][0]);ctx.$("resume").hidden=true;
  assert.equal(postings.length,0);
  for(const state of ["FAILED","HANDOFF_TO_USER","NEEDS_CLARIFICATION","PERMISSION_REQUIRED"]){
   reply=state;postings=[];ctx.routeBrowser111(cases.at(-1)[0]);await new Promise(r=>setImmediate(r));assert.equal(postings.length,1);
  }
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
    postings=[];ctx.$("draft").value=t;
    await ctx.$("send").onsubmit({preventDefault(){}});
    await new Promise(r=>setImmediate(r));
    return postings.map(x=>x.action).join(" ");
  }
  for(const [text,actions] of [...cases,...fixture])assert.equal(await submit(text),actions,text);
  for(const [uncertain,answer,result] of [["Открой брау...","Нет",""],["Пириключи вклдку","Да","next"]]){
    assert.equal(await submit(uncertain),"");
    assert.equal(await submit(answer),result);
  }
  console.log({commands:cases.length+fixture.length,ambiguous:unclear.length,denied:deny.length,other:other.length,earlyStop:4,formSubmissions:cases.length+fixture.length+4,cloudCalls:0});
 })().catch(e=>{console.error(e);process.exitCode=1});
}
