"use strict";
window.AstraTour=(()=>{
 const lessons=[["chat","send","Напиши мне в чат","Привет, я Астра! Здесь можно написать мне или нажать на микрофон и начать разговор."],["settings","listen112","Настрой голос","Выбери микрофон и проверь звук. Включи отклик и скажи одним предложением: Привет, Астра, открой браузер."],["access","hunt","Режим охоты","В режиме охоты я патрулирую рабочий стол. Скажи: Привет, Астра, чтобы поговорить. Для возврата скажи: Переходи в режим патрулирования."],["access","access","Управление компьютером","Включи полный доступ для команд с окнами и программами. Скажи: открой Оперу. Доступ можно отозвать здесь же."],["browser","web","Мой браузер","Я работаю в отдельном браузере на этом компьютере. Возьми управление для входа в аккаунт. После входа нажми кнопку возврата управления."],["planner","plan112","Планировщик","Здесь календарь и задачи. Попробуй сказать: Напомни завтра в десять утра позвонить другу."],["models","chooseLocal112","Модель на компьютере","Выбери локальную модель. Её можно скачать или найти на компьютере. После установки для чата интернет не нужен."],["cloud","providers112","Подключи облако","Выбери сервис, зарегистрируйся на его сайте и создай ключ. Проверь бесплатную квоту и введи ключ только в настройках."],["memory","add112","Память","Здесь хранятся мои воспоминания. Добавь свои предпочтения, исправь запись или отключи память."],["tools","more112","Ещё возможности","Здесь шахматы, заметки и другие инструменты. Все команды и повторное обучение доступны в настройках. С чего начнём?"]];
 const dialog=node("dialog",""),panel=node("section","");
 dialog.id="tour112";dialog.setAttribute("aria-label","Первое знакомство");
 dialog.innerHTML='<div class="guideArt"></div><button id="skipTop" aria-label="Закрыть">'+icon112("close")+'</button><h2>Привет, я Астра!</h2><p id="slide112"></p><div id="steps112"></div><p>Показать, как начать разговор и пользоваться моими инструментами?</p><label><input id="stopByVoice" type="checkbox"> Разрешить микрофон для остановки голосом</label><div class="row"><button id="skipGuide">Пропустить</button><button id="startGuide" class="primary">Начать обучение</button></div>';
 panel.id="tourCard112";panel.hidden=true;
 panel.innerHTML='<div class="row"><strong id="tourCount"></strong><button id="tourStop">Закрыть ✕</button></div><div class="guideArt"></div><h2 id="tourTitle"></h2><p id="tourText"></p><small id="tourState"></small><progress max="10"></progress><div class="row"><button id="tourPrev" aria-label="Назад">'+icon112("chevron-left")+'</button><button id="tourPause">Пауза</button><button id="tourNext" class="primary">Далее</button></div>';
 document.body.append(dialog,panel);
 const labels=["Вместе пройдём путь от первого сообщения до своей модели.","Разговаривай со мной и включай патруль на рабочем столе.","Открывай вкладки и передавай мне управление браузером.","Загружай модели и планируй свой день."];
 let activeTour=false,slide=0,epoch=0,index=0,auto,clock,paused=false,mic=false,seen=false;
 function picture(el,i){el.querySelector(".guideArt").style.backgroundPosition=(i%2?"right":"left")+" "+(i>1?"bottom":"top")}
 function showSlide(i){
  slide=i;picture(dialog,i);txt("slide112",labels[i]);
  Array.from($("steps112").children).forEach((b,j)=>b.classList.toggle("current",i===j));
 }
 for(let i=0;i<4;i++){const b=node("button","",()=>showSlide(i));b.title=labels[i];$("steps112").append(b)}
 function offer(force=false){
  if(!window.Shell112||!active||dialog.open||activeTour||(!force&&(seen||localStorage.getItem("astra.tour.112"))))return;
  if(working||connecting){if(force)notice("Подожди завершения задачи.");return}
  seen=true;showSlide(0);$("stopByVoice").checked=false;
  dialog.showModal();
  if(!matchMedia("(prefers-reduced-motion: reduce)").matches)auto=setInterval(()=>showSlide((slide+1)%4),5000);
 }
 function dismiss(){
  clearInterval(auto);dialog.close();localStorage.setItem("astra.tour.112","seen");
 }
 function reset(){clearTimeout(clock);++epoch;silent();document.querySelector(".tourFocus")?.classList.remove("tourFocus")}
 async function step(n){
  if(!activeTour)return;
  if(n>=lessons.length)return stop();
  reset();const token=epoch;index=Math.max(n,0);paused=false;panel.hidden=false;
  const [tab,target,title,phrase]=lessons[index];
  if(tab==="access")Shell112.access();
  else if(tab==="cloud"){Shell112.open("models");$("inCloud112").click()}
  else Shell112.open(tab);
  document.querySelectorAll("#pane112>section").forEach(s=>s.scrollTop=0);
  const el=$(target);
  if(el){el.classList.add("tourFocus");el.scrollIntoView({block:"nearest"})}
  picture(panel,[0,1,1,2,2,3,3,3,0,0][index]);
  txt("tourCount","Шаг "+(index+1)+" из "+lessons.length);
  panel.querySelector("progress").value=index+1;
  txt("tourTitle",title);txt("tourText",phrase);
  txt("tourState",listening==="off"?"Для выхода нажми «Закрыть» или Esc.":"Скажи «Стоп» или «Останови обучение».");
  $("tourPrev").disabled=index===0;txt("tourPause","Пауза");txt("tourNext",index===lessons.length-1?"Готово":"Далее");
  const started=performance.now();
  if($("voice").checked)await say(phrase);
  if(epoch!==token||paused||!activeTour)return;
  const ms=Math.max(1500,phrase.length*78-(performance.now()-started));
  clock=setTimeout(()=>step(index+1),ms);
 }
 function stop(){
  if(dialog.open)dismiss();
  if(!activeTour)return;
  activeTour=false;reset();panel.hidden=true;$("chat").inert=false;
  if(mic)astraWake.listen("off");mic=false;
  Shell112.open("chat");$("draft").focus();
 }
 $("skipGuide").onclick=$("skipTop").onclick=dismiss;
 dialog.oncancel=e=>{e.preventDefault();dismiss()};
 $("startGuide").onclick=async()=>{
  dismiss();activeTour=true;$("chat").inert=true;
  const token=++epoch;
  if($("stopByVoice").checked&&listening==="off"){
    await astraWake.configure({enabled:true});mic=listening!=="off";
    if(token!==epoch){if(mic)astraWake.listen("off");mic=false;return}
  }
  step(0)
 };
 $("tourNext").onclick=()=>step(index+1);$("tourPrev").onclick=()=>step(index-1);
 $("tourStop").onclick=stop;$("tourPause").onclick=()=>{
  if(paused)return step(index);
  paused=true;clearTimeout(clock);silent();txt("tourPause","С начала шага");
 };
 document.addEventListener("keydown",e=>{if(activeTour&&e.key==="Escape"){e.preventDefault();stop()}});
 function commands(){
  const box=modal("Голосовые команды");
  for(const [caption,examples] of [
   ["Разговор",["Привет, Астра, открой браузер","Выключи микрофон","Переходи в режим патрулирования","Стоп"]],
   ["Браузер и окна · с полным доступом",["Открой Оперу","Открой новую вкладку и найди фильмы ужасов","Перейди на следующую вкладку","Астра, бери управление"]],
   ["Планировщик и память",["Напомни через пять минут про чай","Запомни, что я люблю шахматы","Покажи свои фотографии"]],
   ["Инструменты",["Открой шахматы","Открой планировщик","Покажи модели","Открой настройки","Начни обучение","Останови обучение"]]
  ]){
   box.append(node("h3",caption));
   for(const e of examples)box.append(node("p","«"+e+"»"));
  }
 }
 function handle(raw){
  const s=raw.toLowerCase().replace(/^астра[, ]+/,"").replace(/[.!? ]+$/,"");
  if(activeTour){if(/^(?:стоп|останови обучение)$/.test(s))stop();return true}
  if(/^(?:начни|включи|покажи) обучение$/.test(s)){offer(true);return true}
  if(/^(?:покажи|открой) (?:список )?команд[ы]?$/.test(s)){commands();return true}
  const dest=/^(?:открой|покажи) (планировщик|модели|настройки|инструменты|заметки|память)$/.exec(s);
  if(!dest)return false;
  Shell112.open(({планировщик:"planner",модели:"models",настройки:"settings",инструменты:"tools",заметки:"memory",память:"memory"})[dest[1]]);return true
 }
 return {get active(){return activeTour},stop,offer,commands,handle};
})();
