/* Closed set of low-risk repairs. A match is a question, never a permission. */
(function(root){
"use strict";
const norm=s=>s.normalize("NFKC").toLowerCase().replace(/ё/g,"е").replace(/[.!?…]+$/,"").trim()
 .replace(/^(?:(?:привет|привіт|астра|astra|ну|пожалуйста|давай|будь ласка)[ ,!]+)+/u,"").trim();
const words={
 open:"открой открыть открить запусти включи відкрий відкрити",browser:"браузер браузера браузері browser",
 opera:"оперу опера опере опері opera",chrome:"хром chrome хроме хромі",
 tab:"вкладку вкладку вкладка вкладке вкладці вкладки",fresh:"новую новая новой нова нову",
 next:"следующую следующая другую другая соседнюю следующей іншу наступну наступна",
 prev:"предыдущую предыдущая прошлую попередню попередня минулу",swap:"перейди переключи переключись перемкни перемкнись перемкнися",
 weather:"погода погоды погоду погоди погоде",forecast:"прогноз",tomorrow:"завтра",today:"сегодня сьогодні",
 prague:"прага прагу праге праги празі praha prague",pause:"пауза паузу",put:"поставь постав",loud:"погромче громче голосніше",soft:"тише потише тихіше",make:"сделай зроби"
};
function distance(a,b){
 let prev=Array.from({length:b.length+1},(_,i)=>i),back;
 for(let i=1;i<=a.length;i++){
  const row=[i];
  for(let j=1;j<=b.length;j++){
   row[j]=Math.min(row[j-1]+1,prev[j]+1,prev[j-1]+Number(a[i-1]!==b[j-1]));
   if(i>1&&j>1&&a[i-1]===b[j-2]&&a[i-2]===b[j-1])row[j]=Math.min(row[j],back[j-2]+1);
  }
  back=prev;prev=row;
 }
 return prev[b.length];
}
const lex=Object.entries(words).flatMap(([k,s])=>s.split(" ").map(w=>[k,w]));
function match(t){
 if(t.length<3||t.length>18)return;
 let low=3,found;
 for(const [k,w] of lex){
  if(w===t)return {k,exact:true};
  if(t.length<4||t[0]!==w[0])continue;
  const d=w.startsWith(t)&&t.length>=4?1:Math.abs(t.length-w.length)>2?3:distance(t,w);
  if(d>(t.length>=7?2:1))continue;
  if(d<low){low=d;found=k}else if(d===low&&found!==k)found=null;
 }
 return found?{k:found}:null;
}
// Recover one damaged noun only after an exact command word. The match
// is allowed to create a pending question, never a tool call by itself.
function damagedNoun(verb,token){
 const expected=verb==="open"?"browser":verb==="swap"?"tab":null;
 if(!expected||token.length<4||!/^[а-яіїєґ]+$/u.test(token))return;
 const vowel=c=>/[аеёиоуыэюяіїє]/u.test(c);
 for(const w of words[expected].split(" ")){
   const gap=w.length-token.length;
   if(gap<1||gap>4)continue;
   // A cut-off word may end with a substituted vowel. Retain every other
   // heard letter. A compressed middle must keep both two-letter edges.
   const cut=w.startsWith(token.slice(0,-1))&&vowel(token.at(-1))&&vowel(w[token.length-1]);
   const middle=token.length>=5&&gap<=2&&w.startsWith(token.slice(0,2))&&
       w.endsWith(token.slice(-2))&&distance(token,w)<=gap+1;
   if(cut||middle)return {k:expected};
 }
}
// Noisy dictation can end in a real request. Never execute a recovered
// substring directly. Confirm one bounded label on the same browser target.
function clickSuggestion(text){
 if(text.length>230||/[\r\n]/u.test(text))return;
 const t=norm(text).replace(/\s+/g," ");
 const m=t.match(/^(?:(.{1,118}?)[, ]+(?:а |и |але |і )?(?:астра[, ]+|можешь |можеш |пожалуйста |будь ласка ))?(?:ты |ти )?(?:можешь |можеш )?(?:сейчас |зараз )?(?:нажать|нажми|кликнуть|кликни|натисни|натиснути) (.+)$/u);
 if(!m||/(?:^|[ ,])(?:не|нет|ні|без|отмена|скасуй|как|як|почему|чому|нельзя|расскажи|объясни|сказал\w*|говорит|нажми|кликни|открой|натисни)(?:[ ,]|$)/u.test(m[1]||""))return;
 if(/(?:парол|покуп|куки|cookie|оплат|подтвер|прими|принять|прийня|удали|отправ|зарегистр|перевед|скачай|соглас|подпис|войти|купить|разреш|доступ|введи|платіж|видали|секрет|[0-9]{5,})/u.test(t))return;
 let label=m[2].replace(/^(?:(?:э[-э]*|эм|ну|пожалуйста|будь ласка)[ ,]+)+/u,"")
   .replace(/^(?:(?:на |по )?(?:кнопку|кнопке|ссылку|посилання) (?:с названием |с текстом |с надписью )?|на )/u,"")
   .replace(/[, ]+(?:на |по )?(?:кнопку|кнопке|ссылку|посилання)$/u,"")
   .replace(/[, ]+на (?:сайте |странице |сторінці )?(?:кинопоиске|кінопошуку|ютубе|youtube|экране|странице|сторінці)$/u,"")
   .replace(/^[«"“]|[»"”]$/gu,"").trim();
 if(!m[1]&&!/^(?:(?:ты |ти )?(?:можешь |можеш )?(?:сейчас |зараз )?(?:нажать|кликнуть|натиснути)|(?:нажми|кликни|натисни) (?:э[-э]* |эм ))/u.test(t)&&!/(?:на |по )?кнопк[уе]$/u.test(t)&&!/(?:на кинопоиске|на ютубе|на youtube)$/u.test(t))return;
 if(!/^[\p{L}0-9][\p{L}0-9 '\u2019-]{0,62}$/u.test(label)||label.split(" ").length>8||
    /(?:^| )(?:нажми|кликни|открой|найди|натисни|браузере|опере|хроме|приложении|окне|кнопку|не|нет|эту|ту|туда|там|это|потом|затем|да|и зат[еэ]м)(?: |$)/u.test(label))return;
 return "Нажми кнопку «"+label+"»";
}
function suggest(text,last="",ready=false){
 const repaired=clickSuggestion(text);
 if(repaired)return repaired;
 const q=norm(text);
 if(!q||q.length>96||/[^a-zа-яіїєґ ,]/u.test(q))return;
 if(/^(?:про|прог|прогн|пого|погод|пагод)$/u.test(q)){
  if(/погод|прогноз|градус/i.test(last)||q.length>3)return "Прогноз погоды";
  return "";
 }
 const ts=q.split(/[ ,]+/).filter(t=>!/^(?:пожалуйста|на|для|во?|у|в|до|к|мне|мені|сейчас|будь|ласка)$/u.test(t));
 if(ts.length>7||!ts.length)return;
 // A common dictation substitution, ambiguous outside an explicit forecast.
 const items=ts.map(t=>t==="прого"&&(/погод|прогноз/u.test(q)||/город|погод|прогноз/i.test(last))?{k:"prague"}:match(t));
 if(!ready&&items.length===2&&items[0]?.exact&&!items[1])items[1]=damagedNoun(items[0].k,ts[1]);
 if(items.some(x=>!x))return;
 const k=new Set(items.map(x=>x.k)),has=x=>k.has(x);
 if(k.size!==items.length||has("chrome")&&has("opera"))return;
 const only=s=>[...k].every(x=>s.split(" ").includes(x));
 if(only("weather forecast prague today tomorrow")&&!(has("tomorrow")&&has("today"))&&
    (has("weather")||has("forecast")||has("prague")&&/город|погод|прогноз/i.test(last))){
  if(items.every(x=>x.exact))return;
  return "Прогноз погоды"+(has("tomorrow")?" на завтра":has("today")?" на сегодня":"")+(has("prague")?" в Праге":"");
 }
 if(ready&&(items.every(x=>x.exact)||/(?:^| )(?:друга|другу|другій)(?: |$)/u.test(q)))return;
 if(only("open browser opera chrome")&&has("open")&&k.size>1)
  return has("opera")?"Открой Оперу":has("chrome")?"Открой Chrome":"Открой браузер";
 if(only("tab open next prev fresh swap opera chrome")&&has("tab")){
  const dir=["fresh","next","prev"].filter(has);
  if(dir.length>1||!dir.length&&!has("swap"))return;
  const dest=has("opera")?" в Опере":has("chrome")?" в Chrome":"";
  return (has("fresh")?"Открой новую вкладку":has("prev")?"Перейди на предыдущую вкладку":"Перейди на следующую вкладку")+dest;
 }
 if(only("pause put")&&has("pause"))return "Поставь на паузу";
 if(only("make loud")&&has("loud"))return "Сделай погромче";
 if(only("make soft")&&has("soft"))return "Сделай потише";
}
function info(text){
 const t=norm(text);
 // Let local() handle the user's private gallery. A subject such as
 // «фотографии Праги» is a separate request for images, not the gallery.
 if(/^(?:открой|покажи|выведи)(?: мне)?(?: на экран)?(?: свои| свои личные| твои| свой| твой)? (?:фото|фотографии|фотки|альбом|фотоальбом)(?: астры| на экране| на экран)?$/u.test(t))return false;
 // Resolve ambiguous "напиши" before the generic browser type command.
 // Terms in an explicit field or address-bar payload are literal data.
 if(/^(?:напиши|пропиши|введи|впиши|набери|напечатай|пиши|надрукуй|вставь|встав) (?:[ву]|на) (?:адресн(?:ой строке|ую строку|ому рядку|ий рядок)|поле(?: поиска| пошуку)?|полі пошуку|поисковую строку|строку поиска|рядок пошуку|пошуковий рядок|поисковике|поисковую систему|новой вкладке|текущей вкладке|открытой вкладке|новій вкладці|поточній вкладці|відкритій вкладці)(?: |$)/u.test(t))return false;
 if(/^(?:напиши|пропиши|введи|впиши|набери|напечатай|надрукуй) .+ (?:[ву]|на) (?:адресн(?:ой строке|ую строку|ому рядку|ий рядок)|новой вкладке|новій вкладці)$/u.test(t))return false;
 if(/^(?:найди|поищи|подбери|посоветуй|собери|покажи|пришли|отправь|выведи|порекомендуй|проанализируй|знайди|пошукай|підбери|порадь|покажи|надішли|відправ) /u.test(t)&&
    /(?:^|[\s,])(?:[ву] (?:этот |наш |цей )?чат(?:е|і)?|сюда|сюди|прямо здесь|прямо тут)(?:$|[\s,.!?])/u.test(t))return true;
 if(/^(?:сделай|зроби|создай|створи) (?:новую |нову )?вкладку(?: |$)/u.test(t))return false;
 if(/^(?:напиши|напишіть|подготовь|підготуй|подготовить|составь|склади|создай|створи|сформируй|собери|збери|сохрани|збережи|сделай|зроби|не (?:создавай|створюй|сохраняй|зберігай)) /u.test(t)&&
    /(?:^|[\s,«"])(?:(?:отчет|доклад|файл|реферат|документ|обзор|анализ|текст|эссе|есе|стать[юя]|памятк[ау]|заметк[ау]|резюме|инструкци[яю]|звіт|доповідь|статт[яю]|огляд|аналіз|інструкці[яю])(?:[ауеиіыо]?|ов|ом|ами)(?=$|[\s,.:!?»"])|без файла|без файлу|в чат(?:е)?(?: |$))|\.(?:md|txt|docx|pdf)(?:$|[\s,.:!?»"\x60])/u.test(t))return true;
 if(/^(?:кликни|клікни|перейди по ссылке|перейди за посиланням|пролистай страницу|прокрути страницу|переключись на вкладку|перемкнись на вкладку) /iu.test(t))return false;
 // A heading may contain words such as "документ" or "погода". The final
 // imperative addresses that heading, it is not a request for a report.
 if(/^(?:(?:ты |ти )?(?:видишь|бачиш)|на (?:этой |цій )?(?:странице|сторінці|экране|екрані)) .+ (?:открой|відкрий|нажми|кликни|натисни|включи|увімкни) /u.test(t))return false;
 if(/^(?:увімкни|ввімкни|воспроизведи|проиграй|відтвори|поставь) (?:вот это|это|це|фильм|видео|фільм|відео|ролик|на (?:youtube|ютубе|ютубі)) /u.test(t))return false;
 if(/^(?:в |у |открой |відкрий |перейди |набери |напиши в |пропиши |введи |покажи в |выведи |нажми |натисни ).*(?:браузер|опер[аеуі]|хром|вкладк|строк|рядк|кнопк|пол[ея])|(?:в|у) (?:новой |новій )?(?:вкладке|вкладці|опере|опері|браузере|браузері|chrome|хроме)|^(?:открой|запусти|включи|відкрий|нажми|натисни|переключи|введи) /iu.test(t))return false;
 return /(?:документ|текстовик|текстов[иы].? файл|[.]?docx|\btxt\b|диссертац|дисертац|реферат|черновик|чернетк|главу|розділ|изображени|фотограф|картинк|світлин|зображенн|фото\b|фото(?: |$)|погод|прогноз|сколько градусов|температура в|будет ли дождь|градусів|парасоля|источник|джерел|исследуй|досліди|найди (?:мне )?информац|знайди інформац|расскажи|порівняй|сравни|что такое|що таке|как работает|розкажи|почему |чому |объясни|поясни|проверь в интернете|в интернете и объясни)/iu.test(t);
}
const yes=/^(?:да|так|давай|подтверждаю|так да|да верно|верно|ага|yes)$/u;
const no=/^(?:нет|ні|не надо|не нужно|не треба|отмена|отмени|скасуй|стоп|stop|no)$/u;
function make(clock){
 let pending=null;
 return {clear(){pending=null},check(q,scope,last,ready){
   const old=pending;pending=null;
   if(old&&no.test(norm(q)))return {cancel:true};
   if(old&&yes.test(norm(q)))return !/[?？]/u.test(q)&&old.scope===scope&&clock()<old.until?{text:old.command}:{cancel:true};
   const command=suggest(q,last,ready);
   if(command===undefined)return {text:q};
   if(!command)return {repeat:true};
   pending={command,scope,until:clock()+30000};return {ask:command};
 }};
}
if(typeof module!=="undefined"){module.exports={make,info,suggest};return}
const state=make(()=>performance.now());
let bar,timer;
function clear(){
 state.clear();clearTimeout(timer);bar?.remove();bar=null;
}
function resolve(t){
 const last=sessions.find(s=>s.id===sid)?.messages?.at(-1)?.text?.slice(0,160)||"";
 const x=state.check(t,[sid,target111,full,$("resume").hidden,epoch111].join("|"),last,!!window.AstraIntent?.parse(t)?.steps);
 clearTimeout(timer);bar?.remove();bar=null;
 if(x.text)return x.text;
 const line=x.ask?.startsWith("Нажми кнопку «")?"Нажать "+x.ask.slice("Нажми кнопку ".length)+" в "+({webview:"браузере Астры",opera:"Opera",chrome:"Chrome"}[target111]||"выбранном браузере")+"? Скажите «да» или «нет».":x.ask?"Вы имели в виду «"+x.ask+"»? Скажите «да» или «нет».":x.repeat?"Фраза оборвалась. Повторите вопрос целиком.":"Действие отменено.";
 if(talking)silent();
 notice(line);
 if(x.ask){
  bar=node("div","");bar.id="clarify117";bar.setAttribute("role","status");
  bar.append(node("span",line));
  for(const a of ["Да","Нет"])bar.append(node("button",a,e=>{
    if(!e.isTrusted||!bar||!active||working)return;
    const draft=$("draft").value;$("draft").value=a;$("send").requestSubmit();$("draft").value=draft;
  }));
  document.body.append(bar);timer=setTimeout(()=>{clear();if($("notice").textContent===line)notice("")},30000);
 }
 if($("voice").checked&&!working)say(line);
 return "";
}
window.addEventListener("keydown",e=>{if(e.key==="Escape"&&bar){clear();silent();notice("Действие отменено.")}});
root.Clarify117={resolve,info,clear};
})(globalThis);
