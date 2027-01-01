"use strict";
// The native client is authoritative. Legacy clients only stored the research
// preference in WebView. Never infer desktop permission from that value.
window.AstraAccess118=(()=>{
 const key="astra.research.113";
 let profile=null,busy=false;
 const allowed=()=>profile?profile.accepted&&profile.internet:localStorage.getItem(key)==="yes";
 const ids=["internet113","allowInternet113"];
 function sync(){
   for(const id of ids){$(id).checked=allowed();$(id).disabled=busy}
   $("access").disabled=busy;
 }
 function update(data){
   if(typeof data?.pc!=="boolean"||typeof data?.internet!=="boolean"||data.accepted!==true)return false;
   profile=data;
   if(config)config.access118=data;
   try{if(data.internet)localStorage.setItem(key,"yes");else localStorage.removeItem(key)}catch{}
   sync();
   window.dispatchEvent(new CustomEvent("astra-internet",{detail:allowed()}));
   return true;
 }
 async function ensure(initial){
   const section=$("consent118"),check=$("allow118"),button=$("accept118");
   // Block the previous model-selection shortcuts while consent is pending.
   profile={accepted:false,pc:false,internet:false};
   check.checked=false;check.disabled=button.disabled=true;
   if(!update(initial.access118)){
     $("boot119").hidden=true;
     section.hidden=false;$("home").hidden=true;
     txt("status","Для первого входа подтверди доступ");
     check.disabled=false;check.focus();
     check.onchange=()=>{button.disabled=busy||!check.checked};
     await new Promise(resolve=>{
       button.onclick=async()=>{
         if(busy||button.disabled||!check.checked||section.hidden)return;
         busy=true;button.disabled=check.disabled=true;
         txt("accessMessage118","Сохраняю выбор на этом ПК…");
         try{
           const r=await rpc("access118",{action:"accept",confirmed:true});
           if(r.error||!update(r.access118)){
             txt("accessMessage118",r.error||"Не удалось сохранить доступ. Попробуй ещё раз.");return;
           }
           button.onclick=null;check.onchange=null;
           resolve();
         }finally{busy=false;if(button.onclick){check.disabled=false;button.disabled=!check.checked}}
       };
     });
   }
   section.hidden=true;$("home").hidden=!!initial.providers;
   sync();place();
 }
 async function set(name,value){
   if(!profile){
     // Compatibility for earlier stand-alone tour hosts.
     if(name!=="internet")return;
     if(value)localStorage.setItem(key,"yes");else localStorage.removeItem(key);
     sync();window.dispatchEvent(new CustomEvent("astra-internet",{detail:allowed()}));return;
   }
   if(busy||!profile.accepted||!["pc","internet"].includes(name)){sync();return}
   if(name==="pc"&&value&&!confirm("Разрешить Астре читать экран, нажимать кнопки и управлять окнами, браузерами и приложениями по твоим командам до отзыва доступа?"))return;
   busy=true;sync();
   try{
     const r=await rpc("access118",{action:"set",confirmed:true,[name]:value});
     const saved=update(r.access118);
     const problem=r.error||(!saved?"Не удалось изменить доступ. Попробуй ещё раз.":"");
     if(problem){notice(problem);if($("tour112").open)txt("guideStatus113",problem)}
   }finally{busy=false;sync()}
 }
 return {ensure,allowed,set,get ready(){return profile?.accepted===true}};
})();
window.astraInternetAllowed=window.AstraAccess118.allowed;
window.astraDisplayName=()=>localStorage.getItem("astra.display.113")||"";
window.AstraTour=(()=>{
 const speech=[
  "Привет! Я Астра. Со мной можно разговаривать, планировать дела и управлять компьютером. Напиши мне в поле внизу и нажми стрелку.",
  "Разреши доступ к микрофону и скажи: Привет, Астра, открой браузер. Во время проверки я только покажу, что услышала.",
  "Я могу переключать вкладки в Опере и Хроме, искать видео и ставить его на паузу. Входи в аккаунты самостоятельно, а потом верни мне управление.",
  "В моделях выбери файл на компьютере или подключи облачный сервис. Проверь квоты. В памяти сохрани свои предпочтения, а в настройках измени мой характер.",
  "В патруле я жду тебя в правом нижнем углу рабочего стола. В режиме охоты гуляю по экрану. В планировщике можно добавлять напоминания. С чего начнём?"
];
 const dialog=node("dialog",""),panel=node("section","");
 const icon=icon112;
 const dots=(n,i)=>'<span class="dots113" aria-hidden="true">'+Array.from({length:n},(_,j)=>'<i class="'+(j<i?"past":j===i?"now":"")+'"></i>').join("")+'</span>';
 const header=(id,label,exit)=>'<header><div id="'+id+'"></div><button id="'+exit+'" aria-label="Закрыть '+label+'">'+icon("close",23)+'</button></header>';
 const internet='<input type="checkbox" id="internet113"> Разрешаю Астре обращаться к поиску в интернете';
 const consent=node("label","");consent.className="internet113";
 consent.innerHTML=internet.replace("internet113","allowInternet113");
 $("control112").append(consent);
 dialog.id="tour112";dialog.className="glass113";dialog.setAttribute("aria-labelledby","slide112");
 dialog.innerHTML=header("steps112","знакомство","skipTop")+
 '<h2 id="slide112"></h2>'+
 '<div id="hello113"><p>Как мне к тебе обращаться?</p><input id="name113" maxlength="30" aria-label="Твоё имя" placeholder="Твоё имя" autocomplete="off" spellcheck="false"><small>Можно оставить пустым. Имя для приветствия хранится на этом ПК.</small></div>'+
 '<div id="choose113"><p id="hardware113" role="status"></p><div class="grid113">'+
 '<button id="local113">'+icon("desk")+'На этом ПК<small>Скачать Qwen3 · 1,83 ГБ</small></button>'+
 '<button id="installed113">'+icon("models")+'Выбрать установленную<small id="found113">Файл GGUF или сервер на ПК</small></button>'+
 '<button id="cloud113">'+icon("browser")+'Подключить облачный ИИ<small>Свой ключ · тариф провайдера</small></button>'+
 '<button id="later113">'+icon("forward")+'Настроить позже<small>Пока только команды</small></button></div>'+
 '<label class="internet113">'+internet+'</label>'+
 '<small>Поиск, загрузка моделей и облачный ИИ требуют сети. Поиск передаёт запрос внешним сайтам. Ключи и загрузки подключаются отдельно.</small></div>'+
 '<div id="sound113"><select id="device113" aria-label="Микрофон"></select><meter id="level113" min="0" max="100" value="0" aria-label="Уровень микрофона"></meter>'+
 '<p>Скажи «Привет, Астра, открой браузер».</p><small>Проверка включает микрофон до минуты. Звук распознаётся на ПК. Команда не выполняется.</small>'+
 '<div class="actions113"><button id="testMic113">Проверить микрофон</button><button id="trialSpeech113">Послушать голос</button></div>'+
 '<label><input id="auto113" type="checkbox"> Включать микрофон и ждать «Привет, Астра» сейчас и при запуске</label></div>'+
 '<div id="ready113"><p>За пять коротких шагов научу тебя общаться со мной, открывать страницы и планировать дела.</p><small>Вернуться к знакомству можно в настройках голоса.</small></div>'+
 '<small id="guideStatus113" role="status"></small><footer><button id="back113">'+icon("back",19)+'Назад</button><button id="skipGuide">Пропустить</button><button id="startGuide" class="primary">Далее</button></footer>';
 panel.id="tourCard112";panel.className="glass113";panel.hidden=true;
 panel.setAttribute("role","dialog");panel.setAttribute("aria-labelledby","tourTitle");
 const bars=Array.from({length:76},(_,i)=>{
   const a=2.2+Math.pow(Math.sin(i*.89),2)*Math.pow(Math.sin(i*.16),2)*18;
   return "M"+(i*5+4)+" "+(30-a)+"v"+(2*a);
 }).join("");
 const wave='<div id="wave113"><svg viewBox="0 0 384 60" aria-hidden="true"><defs><linearGradient id="waveInk113"><stop stop-color="#35fff7"/><stop offset="1" stop-color="#a674ff"/></linearGradient></defs><path stroke-width="2" stroke-linecap="round" fill="none" stroke="url(#waveInk113)" d="'+bars+'"/></svg>'+icon("mic",36)+'</div>';
 panel.innerHTML=header("tourCount","обучение","tourStop")+
 '<h2 id="tourTitle"></h2><p id="tourText"></p><div id="try113"><b>«Привет, Астра, открой браузер»</b>'+wave+
 '<button id="tourMic113" class="primary" title="Тест на одну минуту. Распознавание на ПК без выполнения команды.">Проверить микрофон</button></div>'+
 '<div class="actions113" id="walk113"></div><small id="tourState" role="status"></small><footer><button id="tourPrev">'+icon("back",19)+'Назад</button><button id="tourSkip">Пропустить</button><button id="tourNext" class="primary"></button></footer><button id="tourPause" title="Остановить или повторить озвучку" aria-label="Остановить или повторить озвучку">'+icon("speaker",17)+'</button>';
 document.body.append(dialog,panel);
 const put=(key,value,event)=>{
   if(value)localStorage.setItem(key,value);else localStorage.removeItem(key);
   window.dispatchEvent(new CustomEvent(event,{detail:event==="astra-name"?astraDisplayName():astraInternetAllowed()}));
 };
 for(const id of ["internet113","allowInternet113"]){
   $(id).checked=astraInternetAllowed();
   $(id).onchange=()=>window.AstraAccess118.set("internet",$(id).checked);
 }
 const seenKey="astra.tour.112";
 let slide=0,index=0,epoch=0,seen=false,awaiting=false,activeTour=false,trial=false,voiceSettings,paused=false;
 function placeCard(){
   const box=$("pane112").getBoundingClientRect();
   const center=box.width?box.x+box.width/2:innerWidth/2;
   for(const el of [dialog,panel]){
     const half=Math.min(el.offsetWidth/2+12,innerWidth/2);
     el.style.left=Math.max(half,Math.min(innerWidth-half,center))+"px";
   }
 }
 window.addEventListener("resize",()=>{if(dialog.open||activeTour)placeCard()});
 function reset(){
   ++epoch;silent();
   if(trial){trial=false;astraWake.endTest()}
   for(const el of document.querySelectorAll(".tourFocus"))el.classList.remove("tourFocus");
 }
 function mark(id,label,n,i){
   $(id).innerHTML=dots(n,i)+"<span>"+label+" · "+(i+1)+" из "+n+"</span>";
 }
 async function hardware(token){
   txt("hardware113","Ищу подходящие модели на этом компьютере…");
   $("local113").disabled=true;
   const r=await rpc("models");
   if(token!==epoch)return;
   const models=(r.models||[]).filter(m=>m.compatible);
   const ram=r.ram?(r.ram/1073741824).toLocaleString("ru",{maximumFractionDigits:1})+" ГБ ОЗУ. ":"";
   txt("found113",models.length?"Доступно на ПК · "+models.length:"Файл GGUF или сервер на ПК");
   txt("hardware113",ram+(r.error||(
     localReady?"Уже подключена "+config.localName:
     models.length?"Можно подключить "+models[0].name+" без скачивания.":
     r.qwen===false?"Для Qwen3 требуется 64-разрядный ПК и 4 ГБ ОЗУ. Попробуй облако.":
     r.qwen===true?"Для этого ПК подойдёт Qwen3 1.7B.":"Для Qwen3 нужно 4 ГБ ОЗУ и 2,2 ГБ на диске.")));
   $("local113").disabled=r.qwen===false||connecting||!!r.error;
   $("local113").querySelector("small").textContent=localReady?"Выбрать локальную модель":progress.state==="paused"?"Продолжить загрузку":"Скачать Qwen3 · 1,83 ГБ";
   $("cloud113").disabled=$("installed113").disabled=connecting;
 }
 async function audio(token){
   voiceSettings=null;
   const dev=$("device113");
   dev.replaceChildren(new Option("Проверяю устройства…",""));
   dev.disabled=$("auto113").disabled=$("testMic113").disabled=true;
   $("auto113").checked=false;
   const cfg=await astraWake.settings();
   if(token!==epoch)return;
   voiceSettings=cfg;
   dev.replaceChildren(...cfg.devices.map(d=>new Option(d.label,d.id)));
   if(cfg.devices.some(d=>d.id===cfg.device))dev.value=cfg.device;
   dev.disabled=$("testMic113").disabled=!dev.length;
   $("auto113").disabled=!dev.length&&!cfg.auto;
   $("auto113").checked=cfg.auto;
   if(!dev.length)txt("guideStatus113",cfg.error||"Микрофон не найден. Подключи его позже в настройках.");
 }
 function message(text){txt(activeTour?"tourState":"guideStatus113",text)}
 function micState(on){
   trial=on;
   txt("tourMic113",on?"Закончить проверку":"Проверить микрофон");
   txt("testMic113",on?"Закончить проверку":"Проверить микрофон");
   $("level113").value=0;
   $("wave113").classList.toggle("live113",on);
   $("device113").disabled=on||!$("device113").length;
   $("trialSpeech113").disabled=on;
 }
 async function finishTest(){
   if(!trial)return;
   micState(false);await astraWake.endTest();
 }
 async function tryMic(){
   silent();
   if(trial){await finishTest();return}
   const token=epoch;
   micState(true);
   message("Проверяю микрофон. Команда не запустится.");
   const result=await astraWake.test(activeTour?{restore:true}:{device:$("device113").value});
   if(epoch!==token||!trial)return;
   if(!result.ok){micState(false);message(result.error||"Не удалось начать проверку.");return}
   if(!trial)return;
   message("Слушаю. Скажи «Привет, Астра, открой браузер».");
 }
 window.addEventListener("astra-mic",({detail:d})=>{
   if(!trial)return;
   if(!d.testing)return;
   if(d.mode==="off"){message(d.error||d.info||"Микрофон выключен.");micState(false);return}
   $("level113").value=d.level;
   $("wave113").style.setProperty("--amplitude",Math.max(.15,d.level/60));
   if(d.phrase==="стоп"){stop();return}
   if(d.phrase||d.woken){
     message("Услышала «"+[d.woken?"Привет, Астра":"",d.phrase].filter(Boolean).join(", ")+"». Это тест, команду не запускаю.");
     finishTest();
   }else if(d.error||d.info)message(d.error||d.info);
 });
 $("tourMic113").onclick=$("testMic113").onclick=tryMic;
 $("trialSpeech113").onclick=()=>talking?silent():say("Я Астра. Рада тебя слышать.",true);
 function showSlide(i){
   reset();slide=i;
   dialog.dataset.slide=String(i+1);
   const titles=["Привет! Я Астра.","Где я буду работать?","Давай настроим голос.","Хочешь, я покажу, что умею?"];
   mark("steps112","Знакомство",4,i);txt("slide112",titles[i]);txt("guideStatus113","");
   ["hello113","choose113","sound113","ready113"].forEach((id,j)=>$(id).hidden=i!==j);
   $("back113").hidden=i===0;$("startGuide").hidden=i===1;
   txt("startGuide",i===3?"Начать обучение":"Далее");
   $("startGuide").disabled=false;
   if(!dialog.open)dialog.showModal();
   placeCard();
   dialog.scrollTop=0;
   if(i===1)hardware(epoch);
   if(i===2){micState(false);audio(epoch)}
   $(["name113","later113","startGuide","startGuide"][i]).focus();
 }
 function resume(){
   if(!awaiting||!active||!$("gate").hidden||$("modelDialog").open)return;
   awaiting=false;showSlide(2);
 }
 function offer(force=false){
   if(awaiting){resume();return}
   if(!window.Shell112||!active||dialog.open||activeTour||(!force&&(seen||localStorage.getItem(seenKey))))return;
   if(working||connecting){if(force)notice("Подожди завершения задачи.");return}
   seen=true;localStorage.setItem(seenKey,"seen");
   $("name113").value=astraDisplayName();
   Shell112.open("chat");
   showSlide(0);
 }
 function selectModel(action){
   if(connecting||working)return;
   reset();awaiting=true;dialog.close();action();
   resume();
 }
 $("modelDialog").addEventListener("close",resume);
 $("local113").onclick=()=>selectModel(()=>localReady?showModels():startModel());
 $("installed113").onclick=()=>selectModel(()=>showModels());
 $("cloud113").onclick=()=>selectModel(()=>showKeys());
 $("later113").onclick=()=>showSlide(2);
 $("name113").onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing){e.preventDefault();$("startGuide").click()}};
 $("back113").onclick=()=>showSlide(Math.max(0,slide-1));
 $("startGuide").onclick=async()=>{
   if(slide===0){
     const name=$("name113").value.trim().replace(/\s+/g," ");
     if(name&&!/^[\p{L}\p{M}][\p{L}\p{M}'’ .-]{0,29}$/u.test(name)){message("Для имени используй буквы, пробелы, дефис или апостроф.");return}
     put("astra.display.113",name,"astra-name");
     const title=$("empty")?.querySelector("h2");
     if(title)title.textContent=name?"Привет, "+name+"!":"Привет! Я Астра.";
     showSlide(1);return;
   }
   if(slide===2){
     const token=epoch;
     $("startGuide").disabled=true;
     await finishTest();
     if(token!==epoch)return;
     const auto=$("auto113").checked,dev=$("device113").value;
     if(voiceSettings&&(dev||voiceSettings.auto!==auto)){
       const result=await astraWake.configure({enabled:auto,auto,device:dev||"default"});
       if(token!==epoch)return;
       if(!result.ok){$("startGuide").disabled=false;message(result.error||"Проверь микрофон.");return}
     }
     showSlide(3);return;
   }
   if(slide!==3)return;
   dialog.close();activeTour=true;$("chat").inert=true;step(0);
 };
 const stages=[
  ["chat",["send"],"Чат и ввод","Напиши вопрос внизу и нажми Enter. Для новой строки нажми Shift + Enter. Команды доступны и без модели."],
  ["chat",["mic","micBadge112"],"Голосовые команды","Микрофон возле ввода принимает одну команду без приветствия. Для беседы нажми «Голосовой режим». Доступ можно отозвать в настройках голоса. Для проверки скажи"],
  ["browser",["web","browserTabs","give"],"Браузер и вкладки","Попроси меня найти видео или переключить вкладку. Доступ к управлению можно изменить в настройках. Входи сам, затем нажми «Вернуть управление Астре»."],
  ["models",["models","memory"],"Модели и память","Выбери GGUF на ПК или создай ключ на сайте сервиса и введи его в разделе «Облако». Проверь квоты в «Ещё». Характер меняется в настройках."],
  ["planner",["plan112","patrol"],"Рабочий стол и планы","Кнопка «На рабочий стол» включает патруль в правом нижнем углу. В режиме охоты я хожу по экрану. Скажи «Привет, Астра», чтобы начать разговор, или «Выключи микрофон», чтобы отключить ввод."]
 ];
 function highlight(tab,targets){
   for(const el of document.querySelectorAll(".tourFocus"))el.classList.remove("tourFocus");
   if(tab==="permissions")Shell112.access();else Shell112.open(tab);
   for(const id of targets)$(id)?.classList.add("tourFocus");
   placeCard();
 }
 function step(n){
   if(!activeTour)return;
   if(n>=stages.length){stop();return}
   reset();index=Math.max(n,0);paused=false;panel.hidden=false;panel.dataset.step=String(index+1);
   const [tab,targets,title,info]=stages[index];
   mark("tourCount","Обучение",stages.length,index);
   txt("tourTitle",title);txt("tourText",info);message("");
   $("try113").hidden=index!==1;
   micState(false);
   const walk=$("walk113");walk.replaceChildren();
   const action=(iconName,label,fn)=>{
     const btn=node("button",label,fn);btn.insertAdjacentHTML("afterbegin",icon(iconName,17));walk.append(btn);
   };
   highlight(tab,targets);
   if(index===0)action("send","Показать поле ввода",()=>{highlight(tab,["draft","submit"]);message("Поле подсвечено. Отправка станет доступна после обучения.")});
   if(index===2){
     action("browser","Вкладки",()=>{highlight(tab,["web","browserTabs"]);message("Назови вкладку или скажи «Перейди на следующую вкладку».")});
     action("lock","Доступ",()=>{highlight("permissions",["prefs112","access"]);message("Права на управление ПК включаются отдельно. Сейчас ничего не изменилось.")});
   }
   if(index===3){
     action("models","Облако",()=>{highlight(tab,["models","connect112"]);$("inCloud112").click();message("Ключ создай у провайдера и вводи только в настройках.")});
     action("memory","Память",()=>{highlight("memory",["memory","add112"]);message("Сохраняй предпочтения и удаляй ненужные записи.")});
   }
   if(index===4){
     action("desk","Патруль и охота",()=>{highlight("permissions",["standby127","hunt","prefs112"]);message("Выбери патруль, чтобы я стояла в правом нижнем углу, или охоту, чтобы я гуляла по экрану. Скажи «Привет, Астра» для разговора, затем «Перейди в режим патруля», чтобы я снова ждала приветствия.")});
     action("planner","Планы",()=>{highlight(tab,targets);message("Скажи «Напомни через пять минут про чай». Отмени напоминание в списке задач.")});
     action("chat","Команды",commands);
     message("Теперь я готова помогать тебе. С чего начнём?");
   }
   $("tourPrev").disabled=index===0;
   $("tourNext").innerHTML=(index===4?"Перейти в чат":"Далее")+icon("forward",19);
   $("tourPause").hidden=!$("voice").checked;
   $("tourPause").setAttribute("aria-pressed","false");
   panel.scrollTop=0;$("tourNext").focus();
   if($("voice").checked)say(speech[index]);
 }
 function stop(){
   if(!activeTour&&!dialog.open)return;
   activeTour=false;reset();
   if(dialog.open)dialog.close();
   if(tourCommands&&$("modal").open)$("modal").close();
   panel.hidden=true;$("chat").inert=false;Shell112.open("chat");$("draft").focus();
 }
 $("skipGuide").onclick=$("skipTop").onclick=$("tourSkip").onclick=$("tourStop").onclick=stop;
 dialog.oncancel=e=>{e.preventDefault();stop()};
 $("tourNext").onclick=()=>step(index+1);$("tourPrev").onclick=()=>step(index-1);
 $("tourPause").onclick=()=>{
   if(!paused&&talking){paused=true;silent()}
   else{paused=false;say(speech[index],true)}
   $("tourPause").setAttribute("aria-pressed",String(paused));
 };
 document.addEventListener("keydown",e=>{if((activeTour||dialog.open)&&e.key==="Escape"){e.preventDefault();stop()}},true);
 let tourCommands=false;
 function commands(){
  tourCommands=activeTour;
  const box=modal("Голосовые команды");
  for(const [caption,examples] of [
   ["Разговор",["Привет, Астра, открой браузер","Выключи микрофон","Перейди в режим патруля","Включи режим охоты","Стоп"]],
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
  if(activeTour||dialog.open){if(/^(?:стоп|останови обучение)$/.test(s))stop();return true}
  if(/^(?:начни|включи|покажи) обучение$/.test(s)){offer(true);return true}
  if(/^(?:покажи|открой) (?:список )?команд[ы]?$/.test(s)){commands();return true}
  const dest=/^(?:открой|покажи) (планировщик|модели|настройки|инструменты|заметки|память)$/.exec(s);
  if(!dest)return false;
  Shell112.open(({планировщик:"planner",модели:"models",настройки:"settings",инструменты:"tools",заметки:"memory",память:"memory"})[dest[1]]);return true
 }
 return {get active(){return activeTour||dialog.open},stop,offer,commands,handle};
})();

