"use strict";
const fs=require("fs"),assert=require("assert/strict"),vm=require("vm"),path=require("path");
const api=require("./web/intent111.js");
const cases={
 open:["Открой браузер","Открой, браузер","Привет, Астра, открой браузер","Астра, открой Chrome","Запусти хром","Открой Opera","Открой Google Chrome","Включи Оперу","Открой встроенный браузер","Покажи браузер","Открой, пожалуйста, браузер"],
 new:["Перейди на новую вкладку","Открой новую вкладку","Создай новую вкладку","Добавь новую вкладку","Новая вкладка","Перейди к новой вкладке"],
 next:["Перейди на следующую вкладку","Покажи следующую вкладку","Следующая вкладка","Переключись на другую вкладку"],
 prev:["Вернись на предыдущую вкладку","Покажи предыдущую вкладку","Предыдущая вкладка","Перейди на прошлую вкладку"],
 close:["Закрой вкладку","Закрой текущую вкладку","Закрой эту вкладку"],
 refresh:["Обнови страницу","Перезагрузи страницу","Обнови текущую вкладку","Обнови","Перегрузи сайт"],
 back:["Вернись назад","Назад","Перейди назад","Перейди на предыдущую страницу"],
 forward:["Перейди вперёд","Вперед","Шаг вперёд"],
 video:["Вернись к видео","Переключись на вкладку с видео","Вернись к фильму"],
 search:["Найди фильм ужасов","Найди комедию на вечер","Найди погоду в Праге","Найди информацию о шахматах","Поищи в интернете новости","Найди в браузере Африка","Найди мне расписание поездов","Загугли словарь","В Опере найди кота","Найди этот фильм в Chrome","Отыщи интересный фильм"],
 find:["Найди на странице слово «Скачать»","Поищи на странице кино","Найди на этой странице фразу Город в огне"],
 result:["Открой первый результат","Открой второй результат","Выбери третий результат"],
 resultNew:["Открой результат в новой вкладке","Открой первый результат поиска в новой вкладке"],
 click:["Нажми кнопку «Поиск»","Нажми фильтр 2016","Кликни на кнопку Поиск"],
 color:["Нажми синюю кнопку","Кликни на красную кнопку","Нажми на зеленую кнопку","Нажми жёлтую кнопку"],
 focus:["Найди поле поиска","Покажи поисковую строку","Выбери строку поиска"],
 type:["Введи текст «сериалы»","Напечатай в поле Добрый день","Введи в поле поиска шахматы"],
 down:["Прокрути страницу вниз","Листай вниз","Пролистай страницу немного вниз"],
 up:["Прокрути немного вверх","Листай вверх","Прокрути страницу вверх"],
 top:["Перейди в начало страницы","Вернись к началу страницы","Прокрути наверх"],
 bottom:["Перейди в конец страницы","Прокрути до конца страницы","Опустись в конец страницы"],
 play:["Включи видео","Продолжи воспроизведение","Продолжи","Запусти ролик","Возобнови воспроизведение"],
 pause:["Поставь на паузу","Останови видео","Приостанови воспроизведение","Пауза"],
 volume:["Сделай громкость 70 процентов","Громкость 40%","Установи звук на 23 процента"],
 louder:["Сделай немного громче","Чуть громче","Погромче"],
 softer:["Сделай чуть тише","Тише"],
 mute:["Выключи звук","Заглуши звук","Отключи звук видео"],
 unmute:["Верни звук","Включи звук","Восстанови звук видео"],
 fullscreen:["Разверни на весь экран","Открой видео на полный экран","Включи полноэкранный режим"],
 exitfull:["Выйди из полноэкранного режима","Отключи полноэкранный режим"],
 "open search":["Привет, Астра, открой браузер и найди фильм ужасов","Открой браузер и найди комедию","Открой Оперу и поищи шахматы"],
 "new search":["Открой новую вкладку и пропиши фильмы ужасов","Открой новую вкладку и напиши погода в Праге"]
};
let failures=0;
const standard=Object.entries(cases).flatMap(([k,examples])=>examples.map(text=>[text,k]));
const ambiguous=["Найди","Открой","Переключись","Введи","Напиши","Прокрути","Перейди","Нажми","Закрой","Выбери","Нажми кнопку","Открой вкладку","Перейди на вкладку","Громкость","Сделай громкость","Найди на странице","Покажи вкладку","Запусти поиск","Введи текст","Сделай громкость 200 процентов"];
const negative=["Не открывай браузер","Не надо включать видео","Не закрывай вкладку","Не нажимай кнопку Поиск","Не запускай Chrome","Никогда не открывай Оперу","Не вводи пароль","Не переключай вкладку","Не продолжай","Не прокручивай страницу","Введи пароль 111","Запусти powershell","Введи секрет","Открой file:///abc","Нажми кнопку подтвердить","Открой javascript:alert(1)","Нажми кнопку оплатить","Не переходи к видео","Нажми кнопку купить","Нажми кнопку «Удалить»"];
for(const [text,expected] of standard){
 let plan=api.parse(text);
 if(plan?.steps?.map(x=>x.action).join(" ")!==expected){console.log("wrong",text,plan);failures++}
}
for(const text of ambiguous)if(api.parse(text)?.state!=="NEEDS_CLARIFICATION"){console.log("ambiguous",text,api.parse(text));failures++}
for(const text of negative)if(!["UNSUPPORTED","CANCELLED"].includes(api.parse(text)?.state)){console.log("unsafe",text,api.parse(text));failures++}
assert.equal(api.parse("Введи текст «Открой окно и закрой вкладку»").steps.length,1);
const app=fs.readFileSync(path.join(__dirname,"web/app.js"),"utf8");
let clock=0;
const ctx={window:{AstraIntent:api},performance:{now:()=>clock},document:{},active:true,full:true,web:false,working:true,connecting:true,listening:"off",post(){},react(){},notice(){},node:()=>({style:{},dataset:{}}),innerHeight:900};
const els={};
ctx.browser=on=>ctx.web=on;
ctx.window.Shell112={open(view,live){assert.strictEqual(view,"browser");assert(live);ctx.web=true;}};
ctx.$=id=>els[id]??={hidden:true,insertAdjacentElement(){},append(){}};
vm.createContext(ctx);
vm.runInContext(app.slice(app.indexOf("const adapters111"),app.indexOf("function local(")),ctx);
let actions=[],models=0;
ctx.rpc=async(op,data)=>{if(op==="chat")models++;actions.push(data.action);return {state:"VERIFIED",message:"test"}};
(async()=>{
 for(const model of ["none","Llama-3.2-1B","Qwen3-1.7B","Qwen3-8B","error","loading"]){
   ctx.config={model};actions=[];
   for(const [text] of standard.slice(0,30)){clock+=1000;assert(ctx.routeBrowser111(text));await new Promise(r=>setImmediate(r));}
   assert.equal(actions.length,30);
   assert(ctx.routeBrowser111(standard[29][0]));assert.equal(actions.length,30);
 }
 ctx.full=false;ctx.routeBrowser111("Открой браузер");assert.equal(actions.length,30);
 assert.equal(els.adapter111,undefined);
 console.log(JSON.stringify({standard:standard.length,ambiguous:ambiguous.length,negative:negative.length,simulatedSequences:6,length:30,llmCalls:models,failures}));
 assert.equal(failures,0);
})()
