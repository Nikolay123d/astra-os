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
 '<p class="fine">В патруле я жду в правом нижнем углу рабочего стола. В режиме охоты перемещаюсь по экрану. Скажи «Привет, Астра», чтобы начать разговор, «Перейди в режим патруля», чтобы вернуться, или «Выключи микрофон».</p>'+
 '<p class="fine">Звук распознаётся на ПК. В облачном или гибридном режиме текст вопросов может передаваться выбранному API. Управление компьютером включается отдельно.</p>'+
 '<div class="wakeButtons"><button id="wakeLater" class="link">Настроить позже</button><button id="wakeSave" class="accent">Сохранить</button></div>';
 document.body.append(wizard);
 const device=$("wakeInput"),auto=$("wakeAuto"),connect=$("wakeConnect");
 let first=true,testing=false,opening=false,remember={},echo=[],revoking=false,granting=false;
 let prompted121=false,reply121=null;
 function replying(){return reply121!==null&&reply121===voiceEpoch&&talking}
 // Scoped to the current wake-and-command dispatch. A typed, denied, expired
 // or ambiguous command never inherits a greeting from an earlier voice turn.
 function accepted(action){
   if(!prompted121||!active||!full||blocked()||testing||touring()||talking||working||listening!=="talk"||!$("voice").checked)return false;
   prompted121=false;
   const line=action==="open"?"Привет, открываю браузер.":
     ["new","siteNew","site"].includes(action)?"Привет, открываю вкладку.":
     ["next","prev","ordinal","tab"].includes(action)?"Привет, переключаю вкладку.":
     /^(search|find)/.test(action)?"Привет, ищу.":"Привет, выполняю.";
   const playback=say(line);
   const epoch=reply121=voiceEpoch;
   Promise.resolve(playback).finally(()=>{if(reply121===epoch)reply121=null});
   return true;
 }
 const allowed=(w=config?.wake||remember)=>w.consent===true||(w.consent===undefined&&w.auto===true);
 let trial=null,trialTimer,trialEpoch=0,permissionError="",one=null,manualTimer;
 const touring=()=>!!globalThis.AstraTour?.active;
 const threshold=value=>Math.min(100,Math.max(0,Math.round(Number(value)||0)));
 let generation=0,pollBusy=false,changing=false,saving=false,desired="off",sequence=Date.now()*1024;
 let hunting=false;
 const label={DISABLED:"Микрофон выключен",IDLE:"Микрофон на паузе",LISTENING_FOR_WAKE_WORD:"Жду «Привет, Астра»",LISTENING_FOR_COMMAND:"Слушаю команды",PROCESSING:"Работаю · можно сказать «Стоп»",SPEAKING:"Говорю",ERROR:"Проверь микрофон"};
 function blocked(){
   return !$("gate").hidden||!$("resume").hidden||$("profileDialog").open;
 }
 function status(r){
   const state=r.state||"DISABLED";
   const standby=state==="LISTENING_FOR_WAKE_WORD"&&!testing;
   const message=r.error||(r.transcribing?"Распознаю речь · "+r.engine:r.info||one&&"Слушаю одну команду"||(standby?(hunting?"Охота":"Патруль")+" · ":"")+label[state]);
   $("hunt")?.setAttribute("aria-pressed",String(standby&&hunting));
   $("patrol")?.setAttribute("aria-pressed",String(standby&&!hunting));
   globalThis.dispatchEvent(new CustomEvent("astra-mic",{detail:{
     state,mode:listening,hunting,manual:!!one,level:r.level||0,vad:!!r.vad,sampleRate:r.sampleRate||0,
     woken:!!r.woken,phrase:r.phrase||"",info:r.transcribing?message:r.info||"",error:r.error||"",testing,engine:r.engine||"",
     threshold:r.threshold??threshold((trial||remember).threshold)
   }}));
   $("ears").dataset.state=state;
   if($("ears").textContent!==message)txt("ears",message);
   $("mute").hidden=listening==="off";
   $("mic").title=one?"Отменить запись команды":"Сказать одну команду без приветствия";
   $("mic").setAttribute("aria-label",$("mic").title);
   $("mic").setAttribute("aria-pressed",String(!!one));
   $("mic").classList.toggle("accent",!!one);
   if(!wizard.open)return;
   $("wakeLevel").value=r.level||0;
   txt("wakeFormat",r.info||r.error||(listening!=="off"&&r.sampleRate?(r.vad?"Речь · ":"")+r.sampleRate/1000+" кГц · "+(r.level||0)+"%":message));
   connect.textContent=listening!=="off"?"Отключить микрофон":"Подключить микрофон";
   device.disabled=listening!=="off";
   if(r.woken||r.phrase)txt("wakeHeard","Услышала «"+[r.woken?"Привет, Астра":"",r.phrase].filter(Boolean).join(", ")+"»");
 }
 function interrupt(){
   window.Clarify117?.clear();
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
 async function permission(allow){
   const r=await rpc("listen",{mode:"permission",allow,confirmed:true,seq:++sequence});
   if(r.wake){
     remember=r.wake;
     if(config)config.wake=r.wake;
     permissionError=r.error||"";
     window.dispatchEvent(new CustomEvent("astra-mic-permission",{detail:{allowed:allowed(),error:r.error||""}}));
   }
   return {ok:!!r.wake&&!r.error&&allowed()===allow,error:r.error};
 }
 async function revoke(){
   if(revoking)return {ok:false};
   revoking=true;
   ++trialEpoch;
   clearTimeout(trialTimer);
   trial=null;testing=false;
   try{
     await listen("off");
     return await permission(false);
   }finally{revoking=false}
 }
 async function ensurePermission(){
   if(revoking||granting)return false;
   if(allowed())return true;
   if(!confirm("Разрешить Астре доступ к микрофону и запомнить выбор до отзыва в «Настройки → Голос»? Звук распознаётся на ПК. В облачном или гибридном режиме текст может отправляться модели. Автозапуск включается отдельно."))return false;
   const before=generation;
   granting=true;
   try{
     const p=await permission(true);
     if(before!==generation||revoking)return false;
     if(!p.ok)notice(p.error||"Не удалось сохранить доступ к микрофону.");
     return p.ok;
   }finally{granting=false}
 }
 function cancelManual(){
   clearTimeout(manualTimer);
   one=null;
 }
 async function finishManual(token){
   if(!token||token!==one)return;
   cancelManual();
   if(token.restore==="talk"){status({state:"LISTENING_FOR_COMMAND"});return}
   // Finishing a one-shot command is not a request to stop or forget a clarification.
   await listen(token.restore,false,true,true);
 }
 async function manual(){
   if(one)return finishManual(one);
   if(!active||blocked()||wizard.open||testing||touring()||revoking||granting)return;
   if(talking)silent();
   if(!allowed()&&!await ensurePermission())return;
   if(!active||blocked()||revoking||testing||!allowed())return;
   // A click in patrol must switch directly to command decoding, even if a
   // previous wake poll is still in flight. Drop partial audio via mode change.
   const token=one={restore:listening};
   try{
     await listen("talk",false,true,true);
     if(token!==one)return;
     if(listening!=="talk"){cancelManual();return}
     manualTimer=setTimeout(()=>finishManual(token),25000);
   }catch(error){if(one===token)cancelManual();throw error}
 }
 async function listen(mode,automatic=false,keepWindow=false,oneShot=false){
   // Roaming is an explicit desktop choice. Both desktop modes share one
   // live patrol recognizer, with identical permission and wake-word checks.
   const hunt=mode==="hunt";
   if(hunt)mode="patrol";
   const poll=mode==="poll";
   if(!poll&&!oneShot)cancelManual();
   if(mode==="off"&&!oneShot)window.Clarify117?.clear();
   else if(revoking||granting)return;
   if(poll&&(pollBusy||changing||listening==="off"))return;
   if(!poll&&mode!=="off"&&(!testing||config?.access118)){
     if(automatic&&(!allowed()||mode!=="patrol"||!config?.wake?.auto))return;
     if(!allowed()&&!await ensurePermission())return;
   }
   if(!poll){generation++;changing=true;desired=mode;pollBusy=false}
   else pollBusy=true;
   const epoch=generation,previous=listening;
   let r;
   try{
     for(let attempt=0;attempt<5;attempt++){
       const tour=touring();
       r=await rpc("listen",{mode,approved:!automatic&&(testing||allowed()),auto:automatic,
          device:trial?.device||(testing?device.value:remember.device)||"default",
          threshold:threshold((trial||remember).threshold),tour,trial:testing,
          clarifying:!!document.getElementById?.("clarify117"),
          muted:!testing&&!tour&&(blocked()||wizard.open),speaking:talking,processing:working&&!one,echo,seq:++sequence});
       if(epoch!==generation)return;
       if(!r.retry||poll)break;
       await new Promise(resolve=>setTimeout(resolve,200));
       if(epoch!==generation)return;
     }
   }finally{
     if(epoch===generation){if(poll)pollBusy=false;else changing=false}
   }
   if(r.expired&&one)return finishManual(one);
   if(r.expired&&allowed()&&desired!=="off"&&!blocked()&&!testing)return listen(hunting&&desired==="patrol"?"hunt":desired,false,true);
   if(poll&&r.error&&!r.mode){
     status({...r,state:"ERROR"});
     return;
   }
   listening=r.mode||"off";
   if(listening==="off")hunting=false;
   else if(listening==="patrol"&&!testing){
     if(r.desktop)hunting=r.desktop==="hunt";
     else if(!poll&&!oneShot)hunting=hunt;
     else if(previous==="talk"&&!oneShot)hunting=false;
   }
   if(listening!=="talk"&&one)cancelManual();
   if(listening==="off"){desired="off";if(previous!=="off"&&mode!=="off")window.Clarify117?.clear()}
   else desired=listening;
   status(r);
   if(epoch!==generation||wizard.open||testing)return r;
   if(previous!==listening){
     if(!working&&!talking)mood(listening==="talk"?"listening":"idle");
   }
   if(r.phrase==="стоп"||poll&&previous==="talk"&&listening!=="talk"&&!r.error)interrupt();
   if(one&&r.phrase==="стоп")return finishManual(one);
   if(touring())return r;
   if(listening==="patrol"&&!automatic&&!keepWindow&&(previous!=="patrol"||mode==="patrol"||r.desktop))post("minimize");
   if(r.woken&&!r.phrase&&active&&!blocked()&&!talking&&!working&&listening==="talk"){
     const name=window.astraDisplayName?.();const line=name?"Привет, "+name+"! Я слушаю.":"Привет! Я слушаю.";
     notice(line);if($("voice").checked)say("Привет! Я слушаю.");return;
   }
   if(!r.phrase||r.phrase==="стоп"||!active||blocked()||talking||listening!=="talk")return r;
   if(one)void finishManual(one);
   // Typed and spoken commands share the same clarification and permissions path.
   if(working||connecting||$("modelDialog").open){
     const cmd=window.Clarify117?window.Clarify117.resolve(r.phrase):r.phrase;
     if(!cmd)return;
     if(!window.Clarify117?.info(cmd)&&(window.Aurora113?.route(cmd)||local(cmd)))return;
     notice("Сначала завершу ответ. Чтобы прервать его, скажи «Астра, стоп».");
     return;
   }
   const draft=$("draft").value;
   $("draft").value=r.phrase;
   prompted121=!!r.woken;
   try{$("send").requestSubmit()}
   finally{prompted121=false;$("draft").value=draft}
 }
 async function settings(){
   const r=await rpc("listen",{mode:"devices"});
   const saved=config?.wake||remember;
   return {devices:r.devices||[],device:saved.device||"default",threshold:threshold(saved.threshold),
     auto:allowed(saved)&&saved.auto===true,consent:allowed(saved),configured:!!saved.configured,mode:listening,enabled:listening!=="off"&&!testing,
     testing,error:r.error,permissionError};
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
   if(wizard.open||changing||revoking||granting)return {ok:false,error:"Заверши текущую проверку микрофона."};
   clearTimeout(trialTimer);
   const id=++trialEpoch;
   const restore=options.restore===true&&listening==="patrol"&&config?.wake?.auto===true;
   if(listening!=="off")await listen("off");
   if(id!==trialEpoch)return {ok:false};
   trial={device:options.device||remember.device||"default",threshold:threshold(options.threshold??remember.threshold),restore};
   testing=true;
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
   if(wizard.open||changing||revoking||granting)return {ok:false,error:"Подожди завершения переключения микрофона."};
   const saved=config?.wake||remember;
   const newDevice=options.device||saved.device||"default";
   if(trial)await endTest();
   const requested=options.enabled===true?"patrol":options.enabled===false?"off":listening;
   if(requested==="off"&&listening!=="off")await listen("off");
   const r=await rpc("listen",{mode:"configure",seq:++sequence,device:newDevice,threshold:threshold(options.threshold??saved.threshold),
     auto:options.auto===undefined?saved.auto===true:options.auto===true});
   if(!r.wake)return {ok:false,error:r.error||"Не удалось сохранить выбор микрофона."};
   remember=r.wake;
   if(config)config.wake=remember;
   if(listening!=="off"&&newDevice!==saved.device)await listen("off");
   if(requested!=="off"&&requested!==listening){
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
     testing=true;txt("wakeHeard","Скажи «Привет, Астра, открой браузер».");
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
       const r=await rpc("listen",{mode:"configure",seq:++sequence,device:later?"default":device.value||"default",auto:!later&&auto.checked,threshold:threshold(remember.threshold)});
       if(!r.wake){txt("wakeHeard",r.error||"Не удалось сохранить выбор.");return}
       config.wake=remember=r.wake;
     }
     wizard.close();
     if(listenNow)await listen("patrol",auto.checked,true);
   }finally{saving=false}
 }
 $("wakeSave").onclick=()=>finish(false);
 $("wakeLater").onclick=()=>finish(true);
 wizard.oncancel=e=>{e.preventDefault();finish(true)};
 $("voiceSettings")?.addEventListener("click",open);
 if($("patrol")){
   $("patrol").title="Патруль · ждать «Привет, Астра» в правом нижнем углу рабочего стола";
   $("patrol").onclick=()=>listen("patrol");
 }
 if($("hunt")){
   $("hunt").title="Охота · перемещаться по рабочему столу и ждать приветствия";
   if($("hunt").before){
     const stationary=document.createElement("button");
     stationary.type="button";stationary.id="standby127";stationary.textContent="Патруль · справа внизу";
     stationary.title=$("patrol").title;
     stationary.onclick=()=>listen("patrol");
     $("hunt").textContent="Охота · ходить по экрану";
     $("hunt").before(stationary);
   }
 }
 function toggleDesktop(){
   if(!active||testing||wizard.open||changing||blocked()||one)return;
   return listen(listening==="patrol"&&!hunting?"hunt":"patrol");
 }
 function ready(){
   if(!first||!active)return;
   first=false;
   remember=config.wake||{};
   globalThis.AstraTour?.offer?.();
   if(allowed()&&remember.auto===true)listen("patrol",true);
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
 return {listen,ready,speech,open,settings,configure,test,endTest,revoke,manual,ensurePermission,accepted,replying,toggleDesktop};
})();
