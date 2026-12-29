"use strict";
// Voice input owns its lifecycle independently of API, generation and desktop access.
globalThis.astraWake=(()=>{
 const wizard=document.createElement("dialog");
 wizard.id="wakeWizard";
 wizard.setAttribute("aria-labelledby","wakeTitle");
 wizard.innerHTML='<div class="wakeIntro"><div class="wakeMark" aria-hidden="true"><svg viewBox="0 0 32 32"><rect x="11" y="3" width="10" height="17" rx="5"/><path d="M6 14a10 10 0 0 0 20 0M16 24v5M11 29h10"/></svg></div><div><small>ГОЛОСОВОЕ УПРАВЛЕНИЕ</small><h2 id="wakeTitle">Давай познакомимся</h2></div></div>'+
 '<p>Я могу откликаться на фразу «Привет, Астра» и помогать тебе голосом.</p>'+
 '<div class="wakeCard"><label for="wakeInput">Устройство ввода</label><select id="wakeInput"></select>'+
 '<div class="wakeTrack"><meter id="wakeLevel" min="0" max="100" value="0" aria-label="Уровень микрофона"></meter><small id="wakeFormat">Микрофон выключен</small></div>'+
 '<small id="wakeHint">Подключи микрофон и скажи «Привет, Астра, открой браузер». Это проверка распознавания. Команда не запустится.</small>'+
 '<p id="wakeHeard" role="status"></p><div class="wakeButtons"><button id="wakeConnect" class="primary">Подключить микрофон</button><button id="wakeSample">Проверить голос</button></div></div>'+
 '<label class="wakeChoice"><input type="checkbox" id="wakeAuto"><span>Включать ожидание «Привет, Астра» при каждом запуске</span></label>'+
 '<p class="fine">В режиме охоты я патрулирую рабочий стол. После приветствия слушаю команды до слов «Спасибо, Астра». Полностью отключить ввод можно словами «Выключи микрофон» или кнопкой в чате.</p>'+
 '<p class="fine">Звук распознаётся на ПК. В облачном или гибридном режиме текст вопросов может передаваться выбранному API. Управление компьютером включается отдельно.</p>'+
 '<div class="wakeButtons"><button id="wakeLater" class="link">Настроить позже</button><button id="wakeSave" class="accent">Сохранить</button></div>';
 document.body.append(wizard);
 const device=$("wakeInput"),auto=$("wakeAuto"),connect=$("wakeConnect");
 let first=true,asked=false,testing=false,opening=false,remember={},echo=[];
 let trial=null,trialTimer,trialEpoch=0;
 const touring=()=>!!globalThis.AstraTour?.active;
 const threshold=value=>Math.min(100,Math.max(0,Math.round(Number(value)||0)));
 let generation=0,pollBusy=false,changing=false,saving=false,desired="off",sequence=Date.now()*1024;
 const label={DISABLED:"Микрофон выключен",IDLE:"Микрофон на паузе",LISTENING_FOR_WAKE_WORD:"Жду «Привет, Астра»",LISTENING_FOR_COMMAND:"Слушаю команды",PROCESSING:"Работаю · можно сказать «Стоп»",SPEAKING:"Говорю",ERROR:"Проверь микрофон"};
 function blocked(){
   return !$("gate").hidden||!$("resume").hidden||$("profileDialog").open;
 }
 function status(r){
   const state=r.state||"DISABLED";
   const message=r.error||(r.transcribing?"Распознаю речь · "+r.engine:r.info||label[state]);
   globalThis.dispatchEvent(new CustomEvent("astra-mic",{detail:{
     state,mode:listening,level:r.level||0,vad:!!r.vad,sampleRate:r.sampleRate||0,
     woken:!!r.woken,phrase:r.phrase||"",info:r.transcribing?message:r.info||"",error:r.error||"",testing,engine:r.engine||"",
     threshold:r.threshold??threshold((trial||remember).threshold)
   }}));
   $("ears").dataset.state=state;
   if($("ears").textContent!==message)txt("ears",message);
   $("mute").hidden=listening==="off";
   $("mic").title=listening==="off"?"Начать разговор":"Отключить микрофон";
   $("mic").classList.toggle("accent",listening!=="off");
   if(!wizard.open)return;
   $("wakeLevel").value=r.level||0;
   txt("wakeFormat",r.info||r.error||(listening!=="off"&&r.sampleRate?(r.vad?"Речь · ":"")+r.sampleRate/1000+" кГц · "+(r.level||0)+"%":message));
   connect.textContent=listening!=="off"?"Отключить микрофон":"Подключить микрофон";
   device.disabled=listening!=="off";
   if(r.woken||r.phrase)txt("wakeHeard","Услышала «"+[r.woken?"Привет, Астра":"",r.phrase].filter(Boolean).join(", ")+"»");
 }
 function interrupt(){
   if(touring()){
     globalThis.AstraTour.stop();
     silent();
     return;
   }
   silent();
   if(typeof browserBusy111!=="undefined"&&browserBusy111)routeBrowser111("Стоп");
   if(working)$("stop").click();
   const chess=Array.from($("inside").querySelectorAll("button")).find(el=>el.textContent==="Стоп · Esc");
   if($("modal").open&&chess&&!chess.disabled)chess.click();
   globalThis.astraCore?.cancel?.();
 }
 async function listen(mode,automatic=false,keepWindow=false){
   const poll=mode==="poll";
   if(poll&&(pollBusy||changing||listening==="off"))return;
   if(!poll&&mode!=="off"&&!automatic&&!asked){
     if(!confirm("Подключить микрофон? Звук распознаётся на компьютере. В облачном или гибридном режиме текст команд может отправляться модели. Автоматический запуск включается отдельно."))return;
     asked=true;
   }
   if(!poll){generation++;changing=true;desired=mode;pollBusy=false}
   else pollBusy=true;
   const epoch=generation,previous=listening;
   let r;
   try{
     for(let attempt=0;attempt<5;attempt++){
       const tour=touring();
       r=await rpc("listen",{mode,approved:!automatic&&asked,auto:automatic,
          device:trial?.device||(testing?device.value:remember.device)||"default",
          threshold:threshold((trial||remember).threshold),tour,trial:testing,
          muted:!testing&&!tour&&(blocked()||wizard.open),speaking:talking,processing:working,echo,seq:++sequence});
       if(epoch!==generation)return;
       if(!r.retry||poll)break;
       await new Promise(resolve=>setTimeout(resolve,200));
       if(epoch!==generation)return;
     }
   }finally{
     if(epoch===generation){if(poll)pollBusy=false;else changing=false}
   }
   if(r.expired&&asked&&desired!=="off"&&!blocked())return listen(desired);
   if(poll&&r.error&&!r.mode){
     status({...r,state:"ERROR"});
     return;
   }
   listening=r.mode||"off";
   if(listening==="off"){asked=false;desired="off"}
   else desired=listening;
   status(r);
   if(epoch!==generation||wizard.open||testing)return r;
   if(previous!==listening){
     if(!working&&!talking)mood(listening==="talk"?"listening":"idle");
     post("desk-mode "+(listening==="talk"?"talk":"patrol"));
   }
   if(r.phrase==="стоп"||poll&&previous==="talk"&&listening!=="talk"&&!r.error)interrupt();
   if(touring())return r;
   if(listening==="patrol"&&!automatic&&!keepWindow&&(previous!=="patrol"||mode==="patrol"))post("minimize");
   if(r.woken&&!r.phrase&&active&&!blocked()&&!talking&&!working&&listening==="talk"){
     const name=window.astraDisplayName?.();const line=name?"Привет, "+name+"! Я слушаю.":"Привет! Я слушаю.";
     notice(line);say(line);return;
   }
   if(!r.phrase||r.phrase==="стоп"||!active||blocked()||talking||listening!=="talk")return r;
   if(window.Aurora113?.route(r.phrase)||typeof routeBrowser111==="function"&&routeBrowser111(r.phrase))return;
   if(working||connecting||$("modelDialog").open){
     if(!local(r.phrase))notice("Сначала завершу ответ. Чтобы прервать его, скажи «Астра, стоп».");
     return;
   }
   const draft=$("draft").value;
   $("draft").value=r.phrase;
   $("send").requestSubmit();
   $("draft").value=draft;
 }
 async function settings(){
   const r=await rpc("listen",{mode:"devices"});
   const saved=config?.wake||remember;
   return {devices:r.devices||[],device:saved.device||"default",threshold:threshold(saved.threshold),
     auto:saved.auto===true,configured:!!saved.configured,mode:listening,enabled:listening!=="off"&&!testing,
     testing,error:r.error};
 }
 async function endTest(){
   const id=++trialEpoch;
   clearTimeout(trialTimer);
   if(trial){
     const restore=trial.restore&&listening!=="off";
     trial=null;
     await listen("off");
     if(id!==trialEpoch&&trial)return;
     testing=false;
     status({state:"DISABLED"});
     if(restore&&id===trialEpoch&&config?.wake?.auto===true&&listening==="off")await listen("patrol",true,true);
   }
 }
 async function test(options={}){
   if(wizard.open||changing)return {ok:false,error:"Заверши текущую проверку микрофона."};
   clearTimeout(trialTimer);
   const id=++trialEpoch;
   const restore=options.restore===true&&listening==="patrol"&&config?.wake?.auto===true;
   if(listening!=="off")await listen("off");
   if(id!==trialEpoch)return {ok:false};
   trial={device:options.device||remember.device||"default",threshold:threshold(options.threshold??remember.threshold),restore};
   testing=asked=true;
   const r=await listen("patrol",false,true);
   if(id!==trialEpoch)return {ok:false};
   if(!r||r.mode==="off"){
     await endTest();
     return {ok:false,error:r?.error||r?.info||"Не удалось подключить микрофон."};
   }
   trialTimer=setTimeout(endTest,60000);
   return {ok:true};
 }
 async function configure(options={}){
   if(wizard.open||changing)return {ok:false,error:"Подожди завершения переключения микрофона."};
   const saved=config?.wake||remember;
   const newDevice=options.device||saved.device||"default";
   if(trial)await endTest();
   const requested=options.enabled===true?"patrol":options.enabled===false?"off":listening;
   if(requested==="off"&&listening!=="off")await listen("off");
   const r=await rpc("listen",{mode:"configure",device:newDevice,threshold:threshold(options.threshold??saved.threshold),
     auto:options.auto===undefined?saved.auto===true:options.auto===true});
   if(!r.wake)return {ok:false,error:r.error||"Не удалось сохранить выбор микрофона."};
   remember=r.wake;
   if(config)config.wake=remember;
   if(listening!=="off"&&newDevice!==saved.device)await listen("off");
   if(requested!=="off"&&requested!==listening){
     asked=true;
     const started=await listen(requested,false,true);
     if(listening==="off")return {ok:false,error:started?.error||started?.info||"Не удалось включить микрофон."};
   }
   return {ok:true};
 }
 async function open(){
   if(opening||wizard.open||document.querySelector("dialog[open]"))return;
   opening=true;
   try{
     if(trial)await endTest();
     if(listening!=="off")await listen("off");
     testing=false;
     auto.checked=remember.auto===true;
     txt("wakeHeard","");txt("wakeLater",remember.configured?"Отмена":"Настроить позже");
     wizard.showModal();
     connect.disabled=true;
     status({});
     const r=await rpc("listen",{mode:"devices"});
     if(!wizard.open)return;
     device.replaceChildren(...(r.devices||[]).map(d=>new Option(d.label,d.id)));
     if(remember.device){
       device.value=remember.device;
       if(device.selectedIndex<0){
         device.add(new Option("Выбранный микрофон недоступен",remember.device));
         device.value=remember.device;txt("wakeHeard","Выбери доступный микрофон.");
       }
     }
     connect.disabled=!device.length;
   }finally{opening=false}
 }
 connect.onclick=async()=>{
   if(changing||saving)return;
   connect.disabled=true;
   if(listening==="off"){
     testing=asked=true;txt("wakeHeard","Скажи «Привет, Астра, открой браузер».");
     await listen("patrol");
   }else{await listen("off");testing=false}
   connect.disabled=false;
 };
 $("wakeSample").onclick=async()=>{
   const voice=$("voice"),wasChecked=voice.checked;
   voice.checked=true;
   try{await say("Привет! Я Астра.")}finally{voice.checked=wasChecked}
 };
 async function finish(later){
   if(saving||changing)return;
   saving=true;
   const listenNow=!later&&(auto.checked||listening!=="off");
   try{
     if(listening!=="off")await listen("off");
     testing=false;
     if(!later||!remember.configured){
       const r=await rpc("listen",{mode:"configure",device:later?"default":device.value||"default",auto:!later&&auto.checked,threshold:threshold(remember.threshold)});
       if(!r.wake){txt("wakeHeard",r.error||"Не удалось сохранить выбор.");return}
       config.wake=remember=r.wake;
     }
     wizard.close();
     if(listenNow){asked=true;await listen("patrol",auto.checked,true)}
   }finally{saving=false}
 }
 $("wakeSave").onclick=()=>finish(false);
 $("wakeLater").onclick=()=>finish(true);
 wizard.oncancel=e=>{e.preventDefault();finish(true)};
 $("voiceSettings")?.addEventListener("click",open);
 if($("patrol"))$("patrol").onclick=()=>listen("patrol");
 function ready(){
   if(!first||!active)return;
   first=false;
   remember=config.wake||{};
   globalThis.AstraTour?.offer?.();
   if(remember.auto===true){asked=true;listen("patrol",true)}
 }
 function speech(s){
   // Suppress only the controls being quoted by Astra, not all interruption commands.
   echo=[];
   if(/стоп/iu.test(s))echo.push("stop");
   if(/замолчи|хватит|остановись|останови ответ|прекрати/iu.test(s))echo.push("quiet");
   if(/(?:выключи|отключи|закрой) (?:микрофон|голосовой)/iu.test(s))echo.push("off");
   if(/(?:останови(?:ть)?|выключи|заверши|закрой|прекрати|прерви|пропусти) (?:обучени|рассказ|тур|инструкц)/iu.test(s))echo.push("tour");
   if(listening!=="off")queueMicrotask(()=>listen("poll"));
 }
 queueMicrotask(ready);
 return {listen,ready,speech,open,settings,configure,test,endTest};
})();
