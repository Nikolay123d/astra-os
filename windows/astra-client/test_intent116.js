"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const api=require("./web/intent111.js");
const cases=[
 ["Открой браузер","open",null,"webview"],
 ["Что ты умеешь делать можешь открыть браузер","open",null,"webview"],
 ["Привет Астра, открой браузер Opera","open",null,"opera"],
 ["Новая вкладка","new"],
 ["В Хроме новая вкладка","new",null,"chrome"],
 ["В Опере перейди на вторую вкладку","ordinal","2","opera"],
 ["Открой Джемини вкладку","site","Gemini"],
 ["Открой новую вкладку Джемини","siteNew","Gemini"],
 ["Открой в браузере Opera Джемини","site","Gemini","opera"],
 ["Открой вкладку в браузере с шахматами. Чеesкоm","site","Chess.com"],
 ["Открой новую вкладку YouTube в Chrome","siteNew","YouTube","chrome"],
 ["Перейди на вкладку Jamini.","tab","Gemini"],
 ["Переключи на вкладку ДJмини","tab","Gemini"],
 ["Перейди на вкладку Jemin","tab","Gemini"],
 ["Покажи вкладку с шахматами","tab","Chess.com"],
 ["Переключись на вкладку youtube в опере","tab","YouTube","opera"],
 ["Переключи на соседнюю вкладку","next"],
 ["Открой Проверка 2 вкладку","tab","Проверка 2"],
 ["Напиши в адресной строке фильмы ужасов","search","фильмы ужасов"],
 ["Пожалуйста, напиши в адресную строку фильмы ужасов и отправь","search","фильмы ужасов"],
 ["Современный триллер и открой его пожалуйста в браузере опера","search","Современный триллер","opera"],
 ["В Опере перейди на вкладку Проверка вкладок 2 и напиши в поле Проверка Астры","tab type","Проверка вкладок 2","opera"],
 ["Э-э, открой новую вкладку и пропиши фильмы ужасов на вечер","new search"],
 ["Переключись на другую вкладку. Включи фильмы ужасов новые","next search"],
 ["Открой другую вкладку и пропиши фильм ужасов на вечер. В браузере Опера","next search",null,"opera"],
 ["Открой браузер и в новой вкладке напиши фильмы ужасов","open searchNew"],
 ["В новой вкладке напиши фильмы ужасов","searchNew","фильмы ужасов"],
 ["Напиши в поле Проверка Астры","type","Проверка Астры"]
];
const unclear=["пора пиши фильм ужасов в открытое вкладке боги арены","уткнулись фильм встроенном браузеры своем фильмы ужасов","Переключись на вкладку","Открой вкладку номер 0"];
const blocked=["Не открывай Gemini","Не переходи на вкладку Gemini","Напиши в адресной строке пароль 702111","Открой вкладку с паролем"];
for(const [phrase,actions,arg,browser] of cases){
 const result=api.parse(phrase);
 assert.equal(result?.steps?.map(v=>v.action).join(" "),actions,phrase+" "+JSON.stringify(result));
 if(arg)assert.equal(result.steps[0].arg,arg,phrase);
 if(browser)assert.equal(result.steps[0].browser,browser,phrase);
}
for(const phrase of unclear)assert.equal(api.parse(phrase)?.state,"NEEDS_CLARIFICATION",phrase);
for(const phrase of blocked)assert.ok(["CANCELLED","UNSUPPORTED"].includes(api.parse(phrase)?.state),phrase);
for(const phrase of ["Открой шахматы","Что такое браузер?","Чем Gemini отличается от ChatGPT?"])assert.equal(api.parse(phrase),null,phrase);
const app=fs.readFileSync(__dirname+"/web/app.js","utf8");
let count=0,time=0;
const controls={},ctx={window:{AstraIntent:api,Shell112:{open(){}}},performance:{now:()=>time+=1100},
 active:true,full:true,web:false,working:true,connecting:true,listening:"off",post(){},react(){},notice(){},node:()=>({style:{},dataset:{}}),
 $:id=>controls[id]??={hidden:true,insertAdjacentElement(){},append(){},click(){}},browser(){},
 async rpc(op){assert.equal(op,"browser111");count++;return {state:"VERIFIED",message:"test"}}};
vm.createContext(ctx);
vm.runInContext(app.slice(app.indexOf("const adapters111"),app.indexOf("function local(")),ctx);
(async()=>{
 for(const [text,actions] of cases){
  const prev=count;
  assert.ok(ctx.routeBrowser111(text));
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(count-prev,actions.split(" ").length,text);
 }
 const calls=count;
 for(const text of [...unclear,...blocked])assert.ok(ctx.routeBrowser111(text));
 ctx.full=false;ctx.routeBrowser111(cases[6][0]);ctx.full=true;ctx.$("resume").hidden=false;ctx.routeBrowser111(cases[6][0]);
 assert.equal(count,calls);
 console.log({commands:cases.length,clarify:unclear.length,blocked:blocked.length,browserRPC:count,cloud:0});
})().catch(err=>{console.error(err);process.exitCode=1});
