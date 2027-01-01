'use strict';
const $=id=>document.getElementById(id),host=window.chrome.webview,post=x=>host.postMessage(x);
const pending=new Map(),values={},testing=new Set(),pendingKeys=new Set();
let number=0,config,order=[],selected="",sessions=[],sid="",active=false,full=false,working=false,phase="idle",talking=false,task=0,query="",web=false;
const txt=(id,s)=>$(id).textContent=s;
function node(type,text,action){
 const el=document.createElement(type);el.textContent=text;if(action)el.onclick=action;return el;
}
function rpc(op,data={},onDelta){
 const i=++number;
 return new Promise(res=>{
  const progress=op==="chat"?turn122(data.text,i):null;
  const timeout=op==="native-button125"?8500:op==="browser111"?38000:op==="test"?22000:op==="reminders-due"?10000:op==="chat"?600000:125000;
  let alarm;
  const renew=()=>{
   clearTimeout(alarm);
   alarm=setTimeout(()=>{pending.delete(i);progress?.end(true);if(op==="chat")rpc("stop");res({error:progress?.label("timeout")||"Истекло время ожидания."});},timeout);
  };
  renew();
  pending.set(i,{finish:async r=>{
    clearTimeout(alarm);
    if(progress)await progress.end(stopping||!!r.error,r);
    res(r);
  },onDelta,renew,progress});
  post("rpc "+JSON.stringify({...data,i,op}).replace(/[^\x00-\x7f]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0")));
 });
}
// The header belongs to the current request until its final RPC or timeout.
// Count total time from dispatch, including retries, never the previous turn.
function turn122(text="",owner){
 let skeleton=null;
 const clock=$("latency"),status=$("job122"),start=performance.now();
 let lang=window.Aurora113?.language1221?.(text)||"ru",step="preparing",done="",ended=false;
 const label=(key=step)=>window.Aurora113?.stage122?.(lang,key)||(key==="timeout"?"Истекло время ожидания.":"Готовлю ответ…");
 function tick(){
  if(ended)return;
  const sec=Math.max(0,Math.floor((performance.now()-start)/1000));
  const timer=[Math.floor(sec/60),sec%60].map(n=>String(n).padStart(2,"0")).join(":");
  const line=(stopping?window.Aurora113?.stage122?.(lang,"stop"):label())+done;
  if(status.textContent!==line)status.textContent=line;
  if(clock.textContent!==timer)clock.textContent=timer;
  clock.title=line+" · "+timer;
 }
 function update(msg){
  if(ended)return;
  if(["ru","uk","en"].includes(msg.documentLanguage))lang=msg.documentLanguage;
  if(typeof msg.documentTitle==="string" && msg.documentTitle){
    const header=$("title112");
    if(header)header.textContent=msg.documentTitle;
  }
  if(!skeleton&&["document","both","photo"].includes(msg.kind)&&window.Aurora113?.skeleton124){
    skeleton=window.Aurora113.skeleton124({text,kind:msg.kind,language:lang,
      onPause:paused=>rpc("generation-pause124",{owner,paused})});
    status.hidden=true;
  }
  skeleton?.update(msg);
  const next=msg.document119||(msg.searching?"sources":msg.restart&&!msg.delta?"retry":"stream");
  if(next!==step||msg.restart)done="";
  step=next;
  const count=msg.document||msg;
  if(Number.isSafeInteger(count.planned)&&count.planned>0&&Number.isSafeInteger(count.done)&&count.done>=0&&count.done<=count.planned)
    done=" · "+count.done+"/"+count.planned;
  else if(step==="compress"&&Number.isSafeInteger(msg.part)&&Number.isSafeInteger(msg.parts)&&msg.part>0&&msg.part<=msg.parts)
    done=" · "+msg.part+"/"+msg.parts;
  tick();
 }
 clock.classList.add("running122");
 status.hidden=false;tick();
 const token=setInterval(tick,500);
 return {update,label,end(immediate=false,reply=null){
   if(ended)return;
   ended=true;clearInterval(token);status.hidden=true;status.textContent="";
   clock.classList.remove("running122");clock.textContent=clock.title="";
   if(!skeleton)return;
   const last=reply?.session?.messages?.at(-1);
   if(last?.document||last?.sourceManifest)skeleton.update({document:last.document,sourceManifest:last.sourceManifest});
   return skeleton.end(immediate);
 }};
}
const frame=$("avatar").firstElementChild;
function place(){
 const box=$($("gate").hidden?"anchor":"intro").getBoundingClientRect();
 Object.assign($("avatar").style,{left:box.left+"px",top:box.top+"px",height:box.height+"px",width:box.width+"px"});
}
let pendingPlace=0;
const observeAvatar=new ResizeObserver(()=>{
 if(!pendingPlace)pendingPlace=requestAnimationFrame(()=>{pendingPlace=0;place()});
});
observeAvatar.observe($("anchor"));observeAvatar.observe($("intro"));
window.onresize=place;$("gate").onscroll=place;document.querySelector("aside").onscroll=place;
let reactionTimer,restTimer,deferredMood="";
function react(name,ms=1750){
 if(working||talking)return;
 mood(name);
 reactionTimer=setTimeout(()=>{if(!working&&!talking&&phase===name)mood(listening==="talk"?"listening":"idle")},ms);
}
function restSoon(){
 clearTimeout(restTimer);
 if(phase==="sleeping"){mood("idle");return}
 restTimer=setTimeout(()=>{
   if(active&&!working&&!talking&&phase==="idle"&&listening==="off"&&!document.hidden&&!web&&$("gate").hidden&&!document.querySelector("dialog[open]"))mood("sleeping");
 },120000);
}
for(const name of ["pointerdown","keydown","visibilitychange"])document.addEventListener(name,restSoon);
function loadScene112(){
 if(frame.getAttribute("src"))return;
 frame.onload=()=>{actor("mode "+headsetMode119);actor((talking?"speaking":working?"acting":phase)+" 0");if(working)actor("office sit")};
 frame.src=frame.dataset.src;
}
function actor(s){
 if(!frame.getAttribute("src"))return;
 frame.contentWindow.postMessage(s,location.origin)
}
let headsetMode119="off";
globalThis.addEventListener("astra-mic",e=>{
 const d=e.detail,mode=d.error||d.testing||d.state==="IDLE"?"off":d.mode==="patrol"&&d.hunting?"hunt":d.mode;
 if(mode!==headsetMode119){headsetMode119=mode;actor("mode "+mode);post("desk-mode "+mode)}
});
function mood(name){
 if((name==="thinking"||name==="speaking"||name==="working")&&!window.AstraTour?.active)loadScene112();
 clearTimeout(reactionTimer);
 phase=name==="speaking"?"talking":name==="acting"?"working":name;
 txt("phase",({idle:"На связи",thinking:"Обдумываю",talking:"Говорю",working:"Выполняю",listening:"Слушаю",happy:"Рада помочь",surprised:"Удивлена",playful:"В игривом настроении",sleeping:"Отдыхаю"})[phase]);
 if(phase==="idle")restSoon();
 $("avatar").dataset.emotion=phase;
 // Legacy desktop hosts still expect the speech and action channel names.
 name=phase==="talking"?"speaking":phase==="working"?"acting":phase;
 post("desk-state "+name+" 0");actor(name+" 0");
}
let sit;
function work(on){
 clearTimeout(sit);
 if(on){
  post("desk-work "+(++task));post("desk-badge think");actor("office alert");mood("thinking");
  sit=setTimeout(()=>actor("office sit"),480);
 }else{
  post("desk-work 0");post("desk-badge none");actor("office dismiss");mood(listening==="talk"?"listening":"idle");
  if(deferredMood&&!talking&&!working){react(deferredMood);deferredMood=""}
 }
}
let voiceEpoch=0,player=null;
const startup119=node("div","");
startup119.id="startup119";startup119.hidden=true;startup119.setAttribute("role","status");
const job122=node("div","");
job122.id="job122";job122.hidden=true;job122.setAttribute("role","status");
$("messages").before(startup119,job122);
const startupJobs119=new Map();
function loading119(task,label){
 if(label)startupJobs119.set(task,label);else startupJobs119.delete(task);
 startup119.textContent=Array.from(startupJobs119.values()).join("  ·  ");
 startup119.hidden=!startupJobs119.size;
 window.Shell112?.syncModels?.();
}
let warmed118=-Infinity,warming121=false;
function warmVoice118(startup=false){
 const voice=config?.speech;
 if((!active&&startup!==true)||warming121||!voice?.enabled||!voice.installed||["windows","unavailable"].includes(voice.speaker)||talking||performance.now()-warmed118<90000)return;
 warming121=true;
 warmed118=performance.now();
 // Background startup is independent of a user request. Announce playback only
 // once the speech queue has a real utterance, never while editing a draft.
 rpc("warm-voice118").then(r=>{if(!r.warm)warmed118=performance.now()-75000}).finally(()=>{warming121=false});
}
function silent(){
 AstraVoice.abort119?.();
 ++voiceEpoch;talking=false;
 if(player){player.pause();player=null}
 post("speak ");
 if(!working)work(false);
}
async function say(s,preview=false){
 if(!$("voice").checked&&!preview)return;
 silent();
 return AstraVoice.live119(true)?.speak(s);
}
function notice(s){txt("notice",s)}
function permission(){
 $("security").classList.toggle("full",full);
 txt("permission",full?"●　Управление ПК разрешено":"◇　Управление ПК выключено");
 txt("access",full?"Отключить":"Полный доступ");
}
function browser(on){window.Shell112.open(on?"browser":"chat",on)}
host.addEventListener("message",async e=>{
 const at=e.data.indexOf(" "),tag=e.data.slice(0,at),v=e.data.slice(at+1);
 if(tag==="reply"){
   const msg=JSON.parse(v),entry=pending.get(msg.i);
   if(!entry)return;
   if(msg.document119||msg.searching||typeof msg.delta==="string"){
     entry.renew?.();entry.progress?.update(msg);
   }
   // A document/search delta may still be rejected during review. Keep it
   // visible, but only speak the accepted final response for this RPC.
   if(msg.document119||msg.searching)entry.deferSpeech=true;
   if(typeof msg.delta==="string"){entry.onDelta?.(msg.delta,!!msg.restart,entry.deferSpeech===true);return}
   if(msg.document119||msg.searching)return;
   pending.delete(msg.i);entry.finish(msg);return;
 }
 if(tag==="model-picked"&&$("modelDialog").open){
  if(v==="1")refreshModels();
  else txt("modelStatus",v==="0"?"Выбор отменён.":v);
  return;
 }
 if(tag==="fatal"){txt("status",v);txt("boot119",v);if(active)notice(v);return}
 if(tag==="access"){full=v==="on";permission();if(full)notice("");if(!full){resetBrowser111();if(web)browser(false)}return}
 if(tag==="talking"){if(AstraVoice.playbackEvent?.(v))return;talking=v==="1";if(talking)mood("speaking");else if(!working)work(false);return}
 if(tag==="desk-patrol-click"&&active)window.astraWake?.toggleDesktop();
 if(tag==="listen-tick"&&listening!=="off")listen("poll");
 if(tag==="desk-render")window.spriteStatus=v;
 if(tag==="desk-talk"&&active)listen("talk");
 if(tag==="dictate118"){
   await window.astraWake.ensurePermission();
   post(v==="child"?"window113 dictate-child":"window113 dictate-main");return;
 }
 if(tag==="dictated"){
   mood("idle");
   if(full&&/^(?:астра[, ]+)?(?:бери|забери|верни|возьми) управление(?: астре)?[.!? ]*$/i.test(v)&&!$("resume").hidden){$("resume").click();return}
   $("draft").value=v;
   if(document.hidden&&v.trim()&&active&&!working)$("send").requestSubmit();else $("draft").focus()
 }
 if(["appstatus","error","launched","windowname"].includes(tag)){
   notice(v);if(!working&&!talking)mood("idle");
   if(tag==="appstatus")recordToolStatus(v);
   if(listening==="talk"&&!working&&!talking&&v&&v.length<280&&!/голосовой пакет/.test(v))say(v);
 }
 if(tag==="url")$("url").value=v;
 if(tag==="control"){
   $("resume").hidden=v!=="HANDOFF_TO_USER";
   $("give").hidden=!$("resume").hidden;
 }
 if(tag==="look"&&full){
  const pic=v.slice(v.indexOf(" ")+1);
  if(!pic){notice("Не удалось получить окно. Проверь, что оно видно.");return}
  const r=await rpc("vision",{frame:pic,question:query});
  notice(r.message||r.error);mood("idle");
 }
 if(full&&["state-plan","state-result","state-invalidate"].includes(tag)){
  const obj=JSON.parse(v);
  if(obj.rows)obj.elements=JSON.parse(obj.rows);
  const a=await rpc(tag,obj);
  if(tag==="state-plan"&&full)post("state-apply "+[obj.id,a.token||"",a.label||"",a.state_hash||""].join("|"));
 }
});
setInterval(()=>{if(talking){const s="speaking "+(player?.amplitude?.()??0);post("desk-state "+s);actor(s)}},90);
function keep(){
 if(selected)values[selected]={key:$("key").value};
}
function select(p){
 keep();selected=p;$("provider").value=p;
 $("key").value=values[p]?.key||"";
 txt("tip",({groq:"Groq · Free Plan. Войдите и нажмите Create API Key.",gemini:"Google AI Studio · создайте ключ в проекте Free tier без биллинга.",openrouter:"OpenRouter · создайте ключ в разделе Keys. Астра запрашивает только модели :free.",nvidia:"NVIDIA Build · выберите модель и Generate API Key. Проверьте доступность бесплатной квоты.",zai:"Z.AI · Standard API Key. GLM-4.7-Flash. Проверьте актуальные условия модели.",cerebras:"Пробный баланс после проверки способа оплаты. Проверьте срок, тариф и автопополнение. Платный ключ расходует баланс.",cohere:"Пробный ключ для тестирования. Проверьте лимиты в кабинете. Платный ключ расходует баланс."})[p]);
 for(const b of $("signups").children)b.setAttribute("aria-current",String(b.dataset.slot===p));
 txt("model",config.providers[p][1]);paint();
}
function paint(){
 const valid=order.filter(n=>config.states[n]==="OK");
 $("enter").disabled=!valid.length||!!testing.size;
 $("count").classList.toggle("ok",valid.length>0);
 txt("count",testing.size?"Проверяю ключи…":pendingKeys.size?"Ключ проверен. Нажми «"+$("enter").textContent+"» для сохранения.":valid.length?"Проверено · "+valid.length+"   /   Приоритет · "+config.providers[valid[0]][0]:"Активных ключей нет");
 $("checks").replaceChildren(...order.filter(n=>config.states[n]!=="Не задан"||n===selected).map(n=>{
  const b=node("button",config.providers[n][0]+" · "+(testing.has(n)?"Проверка…":config.states[n]),()=>select(n));
  if(config.states[n]==="OK")b.className="ok";return b;
 }));
 $("test").disabled=testing.has(selected);$("remove").disabled=testing.has(selected)||config.states[selected]==="Не задан";
 $("key").disabled=testing.has(selected);
 $("back").hidden=!active||!config.entered;
 $("returnHome").hidden=!$("back").hidden;
 $("back").disabled=$("returnHome").disabled=!!testing.size;
}
async function test(n){
 if(testing.has(n))return;
 const value=values[n]||{};testing.add(n);paint();
 let result;
 try{result=await rpc("test",{provider:n,...value})}
 catch{result={error:"Не удалось проверить ключ."}}
 finally{testing.delete(n)}
 if(result.error){config.states[n]=result.error}else{
  config.states[n]=result.status;
  config.entered=result.entered;
  if(result.status==="OK"&&value.key)pendingKeys.add(n);else pendingKeys.delete(n);
  if(result.status==="OK"){
   delete values[n];if(selected===n){$("key").value="";}
  }
 }
 paint();
}
$("provider").onchange=e=>select(e.target.value);
$("nextKey").onclick=()=>select(order.find(n=>n!==selected&&!values[n]?.key&&config.states[n]==="Не задан")||order[(order.indexOf(selected)+1)%order.length]);
$("issue").onclick=()=>post("provider "+Object.keys(config.providers).indexOf(selected));
$("priority").onclick=()=>{order=[selected,...order.filter(p=>p!==selected)];paint()};
$("test").onclick=async()=>{keep();await test(selected)};
$("remove").onclick=async()=>{
 if(!confirm("Удалить ключ "+config.providers[selected][0]+" из этого профиля?"))return;
 const r=await rpc("remove",{provider:selected});if(r.error)return txt("count",r.error);
 config=r;delete values[selected];pendingKeys.delete(selected);$("key").value="";paint();
};
function updateActive116(){
 const localOnly=config.mode==="local"||config.mode==="commands";
 $("active").replaceChildren(...(localOnly?[]:order.filter(n=>config.states[n]==="OK").map(n=>new Option(config.providers[n][0],n))));
 if(!$("active").length)$("active").add(new Option(config.mode==="commands"?"Команды":config.localName||"Локальная модель",""));
 $("active").disabled=working||connecting||localOnly;
 $("active").title=localOnly?"Для смены модели открой «Модели ИИ»":"Основной облачный провайдер";
 $("active").setAttribute("aria-label",$("active").title);
 txt("status",modeText());
 const pick=config.providers?.[$("active").value]?.[0];
 const current=config.mode==="local"?["Локально",config.localName]:
   config.mode==="hybrid"?["Гибридный режим",config.localName,pick]:
   config.mode==="cloud"?["Облако",pick]:[modeText()];
 txt("mode119","· "+current.filter(Boolean).join(" · "));
 $("aiInfo119").title="Текущий режим · "+current.filter(Boolean).join(" · ")+". Модель, которая подготовила ответ, указана под ним.";
}
function reveal(){
 if(!window.AstraAccess118.ready)return;
 $("boot119").hidden=true;
 post("access resume");
 if($("modelDialog").open)$("modelDialog").close();
 $("gate").hidden=true;$("chat").hidden=false;active=true;place();render();
 setTimeout(warmVoice118,30);
 updateActive116();
 restSoon();
 pollReminders();
 $("draft").focus();
 globalThis.astraWake?.ready();window.Shell112?.reveal();
}
function modeText(){
 if(config.mode==="commands")return "Локальные команды доступны";
 if(config.mode==="local")return "На этом ПК · "+(config.localName||"Локальная модель");
 if(config.mode==="hybrid")return "Гибридный режим · "+(config.localName||"ПК и облако");
 return config.mode==="cloud"?"Облачный режим":"Личный профиль Windows";
}
let enterHybrid=false;
async function enter(){
 if(working||connecting||testing.size)return;
 keep();
 const toTest=order.filter(n=>values[n]?.key);
 if(toTest.length){await Promise.all(toTest.map(test));if(toTest.some(n=>config.states[n]!=="OK"))return txt("count","Сбой проверки. Исправь или очисти неподходящий ключ.")}
 let r=await rpc("enter",{order});
 if(r.error){if($("setup").hidden)notice(r.error);else txt("count",r.error);return}
 pendingKeys.clear();
 if(enterHybrid){
  enterHybrid=false;
  const hybrid=await rpc("mode",{mode:"hybrid"});
  if(hybrid.error){
   const restored=await rpc("mode",{mode:"local"});
   if(restored.error){txt("count",hybrid.error);return}
   useProfile(restored);notice(hybrid.error);return;
  }
  r=hybrid;
 }
 useProfile(r);
}
$("enter").onclick=enter;
$("active").onchange=async e=>{
 if(working||connecting||["commands","local"].includes(config.mode))return;
 const n=e.target.value;enterHybrid=config.mode==="hybrid";
 order=[n,...order.filter(p=>p!==n)];await enter();
};
function showKeys(hybrid=false){
 loadScene112();
 if(working||connecting)return;
 enterHybrid=hybrid;
 if(full)post("access pause");
 if($("modelDialog").open)$("modelDialog").close();
 silent();$("chat").hidden=true;$("gate").hidden=false;$("home").hidden=true;$("setup").hidden=false;
 txt("first",hybrid?"ОБЛАЧНЫЙ РЕЗЕРВ":active?"УПРАВЛЕНИЕ КЛЮЧАМИ":"ОБЛАЧНЫЙ РЕЖИМ");
 txt("enter",hybrid?"Включить гибридный режим":active?"Включить облако":"Подключить и войти в чат");select(order[0]);$("gate").scrollTop=0;place();
}
$("keys").onclick=()=>showKeys(config.mode==="hybrid");
function clearKeys(){enterHybrid=false;for(const n of Object.keys(values))delete values[n];$("key").value=""}
$("back").onclick=()=>{clearKeys();reveal()};
$("returnHome").onclick=()=>{clearKeys();$("setup").hidden=true;$("home").hidden=false;place()};
$("chooseCloud").onclick=()=>showKeys();
function render(){
 window.Clarify117?.clear();
 const row=sessions.find(r=>r.id===sid);
 $("history").replaceChildren(...sessions.map(r=>{
   const b=node("button",r.title,()=>{if(!working){sid=r.id;render()}});b.title=r.title;if(sid===r.id)b.className="selected";return b;
 }));
 if(!sessions.length)$("history").append(node("small","Здесь появятся ваши чаты"));
 window.Shell112?.title(row);
 const area=$("messages");area.replaceChildren();txt("latency","");$("latency").title="";
 if(!row){
   const empty=node("div","");empty.id="empty";
   window.Shell112?.welcome(empty);area.append(empty);
 }
 for(const m of row?.messages||[])message(m);
 area.scrollTop=area.scrollHeight;
}
function message(m){
 const el=node("section","");el.className=m.role;
 const latestDraft118=sessions.find(r=>r.id===sid)?.messages?.at(-1);
 window.Aurora113.format(el,m.draft&&!m.documentLanguage&&(latestDraft118!==m||!m.file||m.failedDocument)?{...m,remaining:0}:m);
 if(m.model)window.Shell112?.illustrate(el,m);
 if(m.model){
   const label=m.model+(Number.isFinite(m.ms)&&m.ms>=0?" · "+(m.ms/1000).toFixed(2)+(m.documentLanguage==="en"?" s":" с"):"");
   el.append(node("small",label));
   if(!working){txt("latency",label);$("latency").title=({uk:"Остання відповідь",en:"Last reply"})[m.documentLanguage]||"Последний ответ";$("latency").title+=" · "+label}
 }
 const area=$("messages");area.append(el);area.scrollTop=area.scrollHeight;
}
$("new").onclick=()=>{if(!working){sid="";render();notice("");$("draft").focus()}};
$("access").onclick=()=>window.AstraAccess118.set("pc",!full);

$("voice").onchange=()=>{if(!$("voice").checked)silent();AstraVoice.save()};
let listening="off",polling=false,consent=false,epoch=0;
async function listen(mode){
 if(globalThis.astraWake)return globalThis.astraWake.listen(mode);
 // Old bundles without the new Windows setup wizard still use their original bridge.
 if(mode==="poll"&&(polling||listening==="off"))return;
 if(mode!=="off"&&mode!=="poll"&&!consent){
   if(!confirm("Включить микрофон? В патруле фраза «Привет, Астра» начинает разговор. Звук распознаётся на ПК. В облачном и гибридном режимах текст вопросов может передаваться выбранному API. Отключить микрофон можно кнопкой или голосом."))return;
   consent=true;
 }
 if(mode!=="poll")epoch++;
 const token=epoch;
 polling=true;
 const r=await rpc("listen",{mode,muted:talking||working||!$("gate").hidden||!$("resume").hidden||$("modelDialog").open||$("profileDialog").open||connecting});
 if(token!==epoch)return;
 polling=false;
 const old=listening;
 listening=r.mode||"off";
 if(r.error)consent=false;
 const label=r.info||r.error||({off:"Микрофон выключен",talk:"Слушаю команды",patrol:"Жду «Привет, Астра»"})[listening];
 if($("ears").textContent!==label)txt("ears",label);
 $("mute").hidden=listening==="off";
 $("mic").title=listening==="off"?"Начать разговор":"Отключить микрофон";
 $("mic").classList.toggle("accent",listening!=="off");
 if(old!==listening){
   if(!working&&!talking)mood(listening==="talk"?"listening":"idle");
   post("desk-mode "+listening);
   if(listening==="talk"&&!r.phrase&&!working&&!talking)say("Слушаю.");
 }
 if(listening==="patrol"&&(old!=="patrol"||mode==="patrol"))post("minimize");
 if(r.phrase&&listening==="talk"&&!working&&!talking&&active&&$("gate").hidden&&!$("modelDialog").open&&!$("profileDialog").open&&!connecting){
   const draft=$("draft").value;
   $("draft").value=r.phrase;$("send").requestSubmit();$("draft").value=draft;
 }
}
setInterval(()=>{if(listening!=="off")listen("poll")},190);
$("mic").onclick=()=>window.astraWake.manual();
$("hunt").onclick=()=>listen("hunt");
$("mute").onclick=()=>listen("off");
$("web").onclick=()=>routeBrowser111("Открой браузер");
$("closeweb").onclick=()=>browser(false);
$("go").onclick=()=>{const v=$("url").value;post("show "+(/^https?:\/\//i.test(v)?v:"https://www.google.com/search?q="+encodeURIComponent(v)))};
$("url").onkeydown=e=>{if(e.key==="Enter")$("go").click()};
$("resume").onclick=()=>post("resume-control");
$("give").onclick=()=>post("handoff");
$("webmic").onclick=()=>$("mic").click();
$("see").onclick=()=>{if(!full)return notice("Доступ к экрану отключён.");query="Что видно?";post("look 1 active")};
const reminderQueue=[];
let checkingReminders=false;
function displayReminder(){
 const line=reminderQueue[0]||"";
 txt("reminderText",line);$("reminder").hidden=!line;
 if(!line)return;
 react("surprised");
 if(!working&&!talking&&!web&&$("voice").checked&&$("gate").hidden&&!document.querySelector("dialog[open]"))say("Напоминаю. "+line);
}
$("reminderOk").onclick=()=>{reminderQueue.shift();displayReminder()};
async function pollReminders(){
 if(!config?.reminders||!active||!$("gate").hidden||checkingReminders||working||talking||web||document.querySelector("dialog[open]"))return;
 checkingReminders=true;
 try{
   const r=await rpc("reminders-due");
   if(!Array.isArray(r.items))return;
   const wasEmpty=!reminderQueue.length;
   for(const line of r.items)if(typeof line==="string"&&line.trim())reminderQueue.push(line.trim());
   if(wasEmpty&&reminderQueue.length)displayReminder();
 }finally{checkingReminders=false}
}
setInterval(pollReminders,15000);

// Skill arguments are data, never shell commands or another parsed intent.
const allowedSkills=Object.freeze({
 open_browser:"Открой браузер",open_application:"Открой ",window_control:"Переключись на окно ",
 search_web:"Поищи в интернете ",chess_control:"Оцени позицию в браузере",
 patrol_mode:"Режим патрулирования",conversation_mode:"Включи разговорный режим"
});
function runSkill(skill){
 const {name,argument=""}=skill;
 if(typeof name!=="string"||!Object.hasOwn(allowedSkills,name)||typeof argument!=="string")return notice("Не узнала инструмент. Уточни действие.");
 if(!active||!$("gate").hidden||document.querySelector("dialog[open]")||!$("resume").hidden)return notice("Верни управление Астре и повтори команду.");
 const controls=!["patrol_mode","conversation_mode"].includes(name);
 if(controls&&!full)return notice("Для этого действия включи «Полный доступ».");
 const param=argument.trim(),prefix=allowedSkills[name];
 if(!prefix.endsWith(" ")&&argument!=="")return notice("Уточни действие.");
 if(/[\x00-\x1f\x7f|]/.test(argument))return notice("Уточни название или запрос.");
 if(name==="open_application"&&!/^(блокнот|калькулятор|opera|chrome|edge|notepad|calculator)$/iu.test(param))return notice("Назови приложение из каталога.");
 if(name==="window_control"&&!/^[\p{L}\p{N}_ .-]{2,60}$/u.test(param))return notice("Уточни заголовок окна.");
 if(name==="search_web"&&!/^[\p{L}\p{N}_ ?!.,+-]{2,160}$/u.test(param))return notice("Уточни поисковый запрос.");
 const command=prefix+(prefix.endsWith(" ")?param:"");
 notice("");react("working",3200);
 if(!local(command,name))notice("Не получилось определить действие. Уточни команду.");
}
function recordToolStatus(line){
 // Only retain fixed labels for explicit, confirmed native results. No window titles or search terms.
 const record=[
   [/^Перешла в окно /,"window_control","Фокус окна подтверждён."],
   [/^(?:Выбрала вкладку |Открыта вкладка )/,"window_control","Выбор вкладки подтверждён."],
   [/^Появилось окно игры · /,"open_application","Подтверждено появление окна игры."],
   [/^Прокрутила страницу\.$/,"window_control","Прокрутка страницы подтверждена."]
 ].find(([pattern])=>pattern.test(line));
 if(!record||!full||!active||!$("resume").hidden)return;
 const [,name,detail]=record;
 rpc("skill-result",{name,detail});react("happy");
}
let stopping=false;
const adapters111={webview:"WebView2",chrome:"Chrome",opera:"Opera"};
// Per task only. No raw arguments, URLs, titles, document text or model output.
let lastTask113=null;
function taskContext113(){
 return {access:full,manual:!$("resume").hidden,mode:config?.mode||"commands",activeModel:$("active").value,
   connected:adapter111.dataset.state==="VERIFIED"?target111:null,
   tabCount:document.querySelectorAll("#browserView [role=tab]").length||null,
   state:lastTask113&&{...lastTask113,steps:lastTask113.steps.map(x=>({...x}))}};
}
let target111="webview",epoch111=0,browserBusy111=false,last111="",lastTime111=0;
const adapter111=node("button","WebView2 · отключён");
adapter111.id="adapter111";
adapter111.title="Встроенный WebView2 и выделенные окна Chrome и Opera. Расширение не требуется.";
adapter111.onclick=()=>{
 const details=document.createElement("dialog");
 const label=node("h3","Выбери браузер");
 details.append(label,node("p","Вкладки, поиск, история, поля и кнопки, прокрутка, видео и звук. Chrome и Opera откроются в отдельном профиле Астры. Расширение не требуется. Вход в аккаунт выполняешь ты."));
 details.style.cssText="max-width:min(500px,90vw);padding:24px;color:inherit;background:#0d202d;border:1px solid #285761;border-radius:20px";
 for(const [id,title] of Object.entries(adapters111))details.append(node("button",title,()=>{details.close();routeBrowser111("Открой "+(id==="webview"?"браузер":title))}));
 details.append(node("button","Отмена",()=>details.close()));
 details.onclose=()=>details.remove();document.body.append(details);details.showModal();
};
$("web").insertAdjacentElement("afterend",adapter111);
const barStatus111=node("button","Стоп",()=>routeBrowser111("Стоп"));
barStatus111.hidden=true;
$("bar").append(barStatus111);
function resetBrowser111(){
 epoch111++;browserBusy111=false;barStatus111.hidden=true;
 adapter111.textContent=adapters111[target111]+" · отключён";
}
function browserState111(state,line){
 adapter111.dataset.state=state;
 notice(line);
 if(web){barStatus111.hidden=false;barStatus111.textContent=browserBusy111?"Стоп":line;barStatus111.title=line;
   barStatus111.style.cssText="max-width:28vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
   barStatus111.onclick=()=>browserBusy111?routeBrowser111("Стоп"):barStatus111.hidden=true;
 }
}
function routeBrowser111(text){
 if(window.AstraIntent?.nativeButton&&routeWindow125(text))return true;
 const route=window.AstraIntent?.parse(text,{browserOpen:web===true||window.Browser112?.isDetached?.()===true});
 if(!route)return false;
 if(route.state==="CANCELLED"){
   if(lastTask113?.state==="RUNNING")lastTask113.state="CANCELLED";
   if(browserBusy111){if(globalThis.astraWake?.replying?.())silent();resetBrowser111();post("browser-cancel")}
   else if(working)$("stop").click();
   browserState111(route.state,route.message);return true;
 }
 if(!route.steps){
  browserState111(route.state,route.message);
  if(route.state==="NEEDS_CLARIFICATION"&&!working&&!talking&&listening==="talk")say(route.message);
  return true
 }
 if(!active||!full||!$("resume").hidden){const msg=$("resume").hidden?"Для управления браузером включи «Полный доступ» в настройках доступа.":"Включён ручной вход. Верни управление Астре, когда закончишь.";
  browserState111("PERMISSION_REQUIRED",msg);
  if(!working&&!talking&&listening==="talk")say(msg);
  return true}
 if(browserBusy111){notice("Ещё выполняю действие. Для отмены скажи «Стоп».");return true}
 if(route.steps.length>6){notice("Раздели команду на группы до шести действий.");return true}
 const signature=JSON.stringify(route.steps);
 if(last111===signature&&performance.now()-lastTime111<850){notice("Повторную команду пропустила.");return true}
 last111=signature;lastTime111=performance.now();
 browserBusy111=true;
 const token=++epoch111;
 const job=lastTask113={id:token,state:"RUNNING",steps:route.steps.map(x=>({action:x.action,state:"WAITING",attempts:0}))};
 adapter111.dataset.state="RECOGNIZED";
 react("working",3200);
 if(!working)$("stop").hidden=false;
 (async()=>{
   let result;
   for(const step of route.steps){
     if(!full||!$("resume").hidden||token!==epoch111)break;
     const browserId=step.browser||target111;
     const item=job.steps[route.steps.indexOf(step)];
     item.browser=browserId;item.state="RUNNING";
     const prior=job.steps[route.steps.indexOf(step)-1];
     const followPlay=step.action==="fullscreen"&&prior?.state==="VERIFIED"&&["play","playTitle","playYouTube"].includes(prior.action);
     if(followPlay&&prior.browser!==browserId){
        result={state:"NEEDS_CLARIFICATION",message:"Браузер изменился. Не разворачиваю другой плеер."};
        item.state=result.state;break;
     }
     if(browserId==="webview"){
        if(!window.Browser112?.isDetached?.())window.Shell112.open("browser",true);else post("window113 focus");
        
     }else if(web)browser(false);
     const mediaStatus={playYouTube:"Ищу видео на YouTube и проверяю воспроизведение…",playTitle:"Ищу указанное название на странице…",play:"Проверяю воспроизведение…",fullscreen:"Проверяю полноэкранный режим…"};
     browserState111("EXECUTING",mediaStatus[step.action]||(step.action.startsWith("search")?"Ищу информацию…":step.action==="open"?"Открываю браузер…":"Проверяю действие…"));
     if(item===job.steps[0]&&!working&&!talking)globalThis.astraWake?.accepted?.(step.action);
     const began=performance.now();
     // Only transient read-only lookups may repeat. Never replay a navigation or a click.
     do{
       item.attempts++;
       result=await rpc("browser111",{browser:browserId,engine119:browserId==="webview"?window.Browser112?.engine119?.():"",action:step.action==="type"&&step.searchField?"typeSearch":step.action,arg:followPlay?"afterPlay121":step.arg||""});
       if(token!==epoch111||!full||!$("resume").hidden)break;
       if(result.state!=="FAILED"||!["find","findField"].includes(step.action)||item.attempts>=2||performance.now()-began>2400)break;
       await new Promise(resolve=>setTimeout(resolve,230));
     }while(token===epoch111&&full&&$("resume").hidden);
     item.ms=Math.round(performance.now()-began);item.state=result.state||"FAILED";
     if(token!==epoch111)return;
     if(result.state!=="VERIFIED"){
        // A consent dialog can interrupt navigation. Keep the next explicit
        // click on that browser, without ever replaying the previous action.
        if(result.connected119||browserId==="webview")target111=browserId;
        if(result.error)post("browser-cancel");
        adapter111.textContent=adapters111[browserId]+" · проверь окно";
        break;
     }
     target111=browserId;
     adapter111.textContent=adapters111[target111]+" · подключён";
   }
   if(token!==epoch111)return;
   browserBusy111=false;
   if(!working)$("stop").hidden=true;
   job.state=job.steps.every(s=>s.state==="VERIFIED")?"VERIFIED":result?.state==="HANDOFF_TO_USER"?"HANDOFF_TO_USER":"STOPPED";
   let line=result?.message||result?.error||"Действие остановлено.";
   const end=job.steps.findLast?.(s=>s.state!=="WAITING")||job.steps.filter(s=>s.state!=="WAITING").pop();
   const beforeEnd=job.steps[job.steps.indexOf(end)-1];
   if(end?.action==="fullscreen"&&beforeEnd?.state==="VERIFIED"&&["play","playTitle","playYouTube"].includes(beforeEnd.action)){
     line=end.state==="VERIFIED"?"Запустила видео и развернула на весь экран.":"Воспроизведение подтвердила. "+line;
   }
   browserState111(result?.state||"FAILED",line);
   if(!working&&!talking&&listening==="talk")say(line);
   else if(!working&&listening==="talk"&&job.state!=="VERIFIED"&&globalThis.astraWake?.replying?.())say(line);
 })();
 return true;
}
function routeWindow125(text){
 const cmd=window.AstraIntent?.nativeButton?.(text);
 if(!cmd)return false;
 const inform=line=>{notice(line);if(!working&&!talking&&listening==="talk")say(line)};
 if(!cmd.nativeLabel){inform(cmd.message);return true}
 if(!active||!full||!$("resume").hidden){inform("Для управления окном нужны разрешение на управление ПК и выход из ручного входа.");return true}
 if(browserBusy111||working){inform("Дождись завершения текущего действия.");return true}
 const label=cmd.nativeLabel;
 const signature="window:"+label.toLowerCase();
 if(last111===signature&&performance.now()-lastTime111<1200){inform("Повторную команду пропустила.");return true}
 last111=signature;lastTime111=performance.now();
 const token=++epoch111;
 browserBusy111=true;
 notice("Проверяю кнопку в активном окне…");
 rpc("native-button125",{label,text:"Нажми кнопку "+label}).then(result=>{
   if(token!==epoch111)return;
   browserBusy111=false;
   inform(result.message||result.error||"Не удалось подтвердить действие в окне.");
 },()=>{if(token===epoch111){browserBusy111=false;inform("Нет ответа от активного окна.")}});
 return true;
}
function local(text,skill=""){
 if(!skill&&(window.AstraNative?.route(text)||routeBrowser111(text)))return true;
 const p=text.toLowerCase().replace(/^астра[, ]+/,"").replace(/[.!?]+$/,"");
 if(skill&&(!full||!$("resume").hidden)&&!["patrol_mode","conversation_mode"].includes(skill))return false;
 if(skill==="open_application"){
   const app=text.slice("Открой ".length);
   if(/^(opera|chrome|edge)$/i.test(app))post("desk-navigate open "+app[0].toUpperCase()+app.slice(1).toLowerCase());
   else post("program "+app);
   return true
 }
 if(skill==="window_control"){post("desk-focus window|all|"+text.slice("Переключись на окно ".length));return true}
 if(skill==="search_web"){browser(true);post("search-tab "+text.slice("Поищи в интернете ".length));return true}
 if(/^(?:включи |начни )?(?:разговорный режим|голосовой (?:режим|чат)|разговор)$/.test(p)){listen("talk");return true}
 if(/^(?:открой|покажи|выведи)(?: мне)?(?: на экран)?(?: свои| свои личные| твои| свой| твой)? (?:фото|фотографии|фотки|альбом|фотоальбом)(?: астры| на экране| на экран)?$/.test(p.replace(/\s+/g," ").trim())){
   if(web)browser(false);
   openProfile("galleryTab");return true;
 }
 if(/^(?:покажи|открой) (?:свою )?(?:память|характер и память)$/.test(p)){openProfile("memoryTab");return true}
 if(/^(покажи |открой )?квоты$/.test(p)){$("quota").click();return true}
 if(/^(?:(?:перейди|переходи|вернись|возвращайся|уходи|уйди|включи|начни) )?(?:в |на )?(?:режим )?(?:охот[аыу]|патрулировани[ея]|патрул[ья]|дежурство|ожидани[ея])$/.test(p)){listen(p.includes("охот")?"hunt":"patrol");return true}
 if(p==="свернись"){post("minimize");return true}
 const plan=window.browserIntent?.(text);
 if(plan&&["operaRun","operaSync","operaAnalyse","operaStep","operaOpen","operaNew","move","hint"].includes(plan.mode)&&!plan.inside){
   if(!config.modules.opera){notice("Добавь компонент «Шахматы» через установщик.");return true}
   if(!full||!$("resume").hidden){notice("Включи «Полный доступ» и верни управление Астре.");return true}
   plan.browser=plan.browser||(/опер[аеу]|opera/u.test(p)?"opera":"");
   plan.explicit=/ч[её]рными|белыми|за ч[её]рных|за белых/u.test(p);
   openChess(({operaRun:"run",operaSync:/свяжи|синхронизируй/u.test(p)?"sync":"snapshot",operaAnalyse:"hint",operaStep:"single",operaNew:"new",operaOpen:"open",move:"single",hint:"hint"})[plan.mode],plan);return true;
 }
 if(plan&&["internal","handoff","takeback","focusGemini","openGemini","search"].includes(plan.mode)){
   if(!full){notice("Для управления браузером включи «Полный доступ».");return true}
   if(plan.mode==="takeback")post("resume-control");
   else if(plan.mode==="handoff"||plan.mode==="internal"){
     window.Shell112.open("browser",true);
     post("show "+($("url").value?"":"https://www.google.com/"));
     if(plan.mode==="handoff")post("handoff");
   }
   else if(plan.mode==="search")post("desk-navigate new Opera|search|"+plan.text);
   else if(plan.mode==="focusGemini")post("desk-focus open|Opera|Google Gemini");
   else post("opera https://gemini.google.com/app");
   return true;
 }
 const name=/опера|оперу|опере|opera/.test(p)?"Opera":/chrome|хром/.test(p)?"Chrome":/edge/.test(p)?"Edge":"auto";
 let command="",m;
 if(/^открой браузер$/.test(p)){$("web").click();return true}
 if((m=p.match(/^(?:перейди на|покажи|переключись на|открой) вкладку (.{2,70})$/)))
  command="desk-focus tab|"+(name==="auto"?"all":name)+"|"+m[1].replace(/джемини|джемни/,"gemini");
 if((m=p.match(/^(?:перейди в|переключись на) окно (.{2,70})$/)))command="desk-focus window|all|"+m[1];
 if(/^(покажи |какие )?вкладки( сейчас)?( открыты)?$/.test(p))command="view-tab all list";
 if((m=p.match(/^(?:нажми|кликни)(?: на)? (красную|зел[её]ную|ж[её]лтую|синюю) кнопку/))){
   if($("see").disabled){notice("Модуль зрения не установлен.");return true}
   command="desk-button "+(name==="auto"?"Current":name)+" press color "+({красную:"red",зеленую:"green",желтую:"yellow",синюю:"blue"})[m[1].replace("ё","е")];
 }
 if(/^(открой|запусти) (браузер|оперу|opera|chrome|хром|edge)/.test(p))command="desk-navigate open "+name;
 if(/^(?:листай|прокрути|пролистай)(?: страницу)? (?:вниз|вверх)$/.test(p)&&web)command="scroll "+(p.endsWith("вниз")?"down":"up");
 if(/^(перейди на |открой |переключись на )?(следующую|другую|предыдущую) вкладку/.test(p))command="desk-navigate "+(p.includes("пред")?"prev":"next")+" "+name;
 if((m=p.match(/^(?:открой новую вкладку и (?:напиши|пропиши)|найди в браузере|поищи в интернете) (.+)$/))){
  if(name==="auto"){
    if(!full)notice("Для управления браузером включи «Полный доступ».");
    else{browser(true);post("search-tab "+m[1])}return true;
  }
  command="desk-navigate new "+name+"|search|"+m[1];
 }
 if(/^(покажи |прочитай )?(какая |текущая )?вкладка/.test(p))command="view-tab "+name+" one";
 if((m=p.match(/^(?:нажми фильтр|нажми кнопку) ((?:19|20)\d\d)$/)))command="year-filter "+m[1];
 if((m=p.match(/^(?:открой|запусти) (.+)$/))&&!command)command="program "+m[1];
 if(/^(посмотри на экран|что на экране|видишь .*кнопк)/.test(p)){
  if(!$("see").disabled){query=p;command="look 1 active"}else{notice("Модуль зрения не установлен.");return true}
 }
 if(!command)return false;
 if(!full)notice("Чтобы выполнить эту команду, включи «Полный доступ».");
 else{react("working",3200);post(command)}
 return true;
}
$("stop").onclick=()=>{if(browserBusy111){routeBrowser111("Стоп");if(!working)$("stop").hidden=true;return}silent();if(!working)return;stopping=true;rpc("stop");notice("Останавливаю…")};
$("draft").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("send").requestSubmit()}};
$("send").onsubmit=async e=>{
 e.preventDefault();let text=$("draft").value.trim();if(!text||!active||!$("gate").hidden||$("profileDialog").open)return;
 const recovery=window.Aurora113?.takeRecovery1221?.($("send"),text)||window.Resources125?.take($("send"),text);
 const language=window.Aurora113?.language1221?.(text)||"ru";
 if(text.length>32000&&Array.from(text).length>32000){notice("Раздели запрос на части до 32 000 символов. Текст сохранён в поле ввода.");return}
 if(!recovery&&globalThis.AstraTour?.handle(text)){$("draft").value="";return}
 if(!recovery)text=Clarify117.resolve(text);
 if(!text){$("draft").value="";return}
 if(!recovery&&window.AstraNative?.closeRoute?.(text)){$("draft").value="";return}
 const information=!!recovery||Clarify117.info(text);
 if(!information&&(window.Aurora113?.route(text)||window.AstraNative?.route(text)||routeBrowser111(text))){$("draft").value="";return}
 if(working||connecting||$("modelDialog").open)return;
 if(startupJobs119.has("model")&&config.mode==="commands"){
  notice("Модель запускается. Оставила текст в поле ввода. Команды браузера уже работают.");return;
 }
 $("draft").value="";notice("");if(!information&&local(text))return;
 working=true;stopping=false;deferredMood="";silent();work(true);
 $("submit").hidden=true;$("stop").hidden=false;$("active").disabled=true;
 window.Shell112?.syncModels?.();
 $("empty")?.remove();if(!recovery?.resourceResume)message({role:"user",text});
 const area=$("messages");
 let live=null,partial=null;
 const r=await rpc("chat",{text,sid,online:window.astraInternetAllowed?.()===true,...recovery},(delta,restart,deferSpeech)=>{
   if(stopping)return;
   if(deferSpeech&&live){live.abort();live=null}
   if(restart){partial?.remove();partial=null}
   if(!delta){if(restart)live?.feed("",true);return}
   const follow=area.scrollHeight-area.scrollTop-area.clientHeight<48;
   if(!partial){
      partial=node("section","");partial.className="assistant streaming";
      area.append(partial);notice("");mood("working");post("desk-badge type");
   }
   partial.textContent+=delta;
   if(follow)area.scrollTop=area.scrollHeight;
   if(!deferSpeech){
     live??=AstraVoice.live119?.();
     live?.feed(delta,restart);
   }
 });
 partial?.remove();
 if(stopping||r.skill||r.error||!r.session?.messages?.length)live?.abort();
 working=false;$("submit").hidden=false;$("stop").hidden=true;
 $("active").disabled=connecting||["local","commands"].includes(config.mode);
 window.Shell112?.syncModels?.();
 if(stopping){work(false);notice(window.Aurora113?.stage122?.(language,"stopped")||"Остановила ответ.");if(!recovery&&!$("draft").value)$("draft").value=text;render();return}
 if(r.skill&&!r.error){work(false);runSkill(r.skill);return}
 if(r.error||!r.session?.messages?.length){work(false);react("surprised");notice(r.error||window.Aurora113?.stage122?.(language,"error")||"Не получила ответ. Попробуй ещё раз.");if(!recovery&&!$("draft").value)$("draft").value=text;render();return}
 sid=r.session.id;sessions=[r.session,...sessions.filter(s=>s.id!==sid)];render();notice("");
 deferredMood=["playful","surprised","happy"].includes(r.emotion)?r.emotion:/шутк|анекдот|рассмеши|joke/i.test(text)?"playful":"happy";
 const reply=r.session.messages.at(-1);
 if(reply.noSpeech||(reply.failedDocument&&!reply.file)||(reply.role&&reply.role!=="assistant")||!reply.text?.trim()){
   live?.abort();work(false);return;
 }
 if(live?.finish(reply.speech||reply.text))return;
 if($("voice").checked)say(reply.speech||reply.text);else work(false);
};
function modal(title){txt("modalTitle",title);$("inside").replaceChildren();$("modal").showModal();return $("inside")}
$("closemodal").onclick=()=>$("modal").close();
$("quota").onclick=async()=>{
 const box=modal("Квоты и резерв");const r=await rpc("quotas");if(r.error)return box.append(r.error);
 for(const x of r.quotas.rows)box.append(node("p",x.label+" · "+({OK:"Ответила",COOLDOWN:"Пауза",NO_KEY:"Нет проверки",NO_ACCESS:"Нет доступа",UNTESTED:"Нет замера"})[x.state]+(x.http?" · HTTP "+x.http:"")+" · осталось "+(x.requests??"—")+(x.until>r.quotas.now?" до "+new Date(x.until*1000).toLocaleTimeString():"")));
 const cap=node("input","");cap.type="number";cap.min=0;cap.max=100000;cap.value=r.quotas.daily;
 box.append(node("label","Вызовов на модель в день · 0 — только лимиты API"),cap,node("button","Сохранить",async()=>{const a=await rpc("quotas",{daily:cap.valueAsNumber});if(!a.error)$("modal").close()}));
};
$("backup").onclick=async()=>{const r=await rpc("export");notice(r.message||r.error)};
function openChess(initial="",plan={}){
 const box=modal("Шахматы · Stockfish");const img=new Image(),msg=node("p",""),fen=node("input",""),move=node("input","");
 move.placeholder="Ход, например e2e4";
 let linked=false,busy=false,stop=false,page="",app="",manualSide=!!plan.explicit,copy=false;
 let preview=false,detached=false,browserBusy=false,botSnapshot=false;
 const controls=node("div",""),actions=node("div",""),source=node("small","Локальная тренировка"),flip=node("input","");
 flip.type="checkbox";flip.checked=!!plan.black;flip.onchange=()=>{manualSide=true};
 const phaseLabel=node("label"," Чёрные внизу");phaseLabel.prepend(flip);
 const turn=node("input",""),turnLabel=node("label"," Ход чёрных");
 turn.type="checkbox";turnLabel.prepend(turn);turnLabel.hidden=true;
 const takeCopy=node("button","Продолжить на копии",()=>{
   if(busy||!preview||!fen.value)return;
   preview=linked=false;detached=copy=true;page=app=move.value="";
   msg.textContent="Локальная тренировка. Проверь очередь хода. На сайт ходы не передаются.";
   sync();
 });
 takeCopy.hidden=true;takeCopy.className="primary";
 fen.placeholder="Позиция FEN";
 msg.setAttribute("role","status");
 const cancel=node("button","Стоп · Esc",()=>{if(browserBusy){stop=true;rpc("opera-match",{mode:"stop"})}});
 cancel.disabled=true;cancel.className="danger";
 const draw=r=>{
   msg.textContent=r.message||r.error;
   if(r.svg&&fen.value!==r.fen){img.src="data:image/svg+xml;base64,"+r.svg;fen.value=r.fen}
 };
 async function play(mode){
   if(busy||preview)return;
   if(linked&&["play","manual","hint"].includes(mode))return opera(mode==="play"?"step":mode);
   if(linked)return;
   busy=true;sync();
   try{
     const fields=fen.value.split(" ");
     if(detached)fields[1]=turn.checked?"b":"w";
     const r=await rpc("chess",{mode,fen:fields.join(" "),move:move.value.trim()});
     draw(r);
     if(r.fen){
       if(mode==="new"||mode==="puzzle")detached=copy=false;
       turn.checked=r.fen.split(" ")[1]==="b";
     }
   }finally{busy=false;sync()}
 }
 function sync(){
   source.textContent=preview?"Только просмотр · "+(app||"браузер"):linked?"Связано с ботом · "+app:copy?"Локальная копия · без ходов на сайте":"Локальная тренировка";
   flip.disabled=linked||busy;fen.readOnly=linked||busy||preview;
   move.disabled=preview||busy;
   turnLabel.hidden=!detached&&!preview;turn.disabled=busy;
   takeCopy.hidden=!preview;
   connect.textContent=linked?"Отвязать доску":"Связать с браузером";
   for(const b of box.querySelectorAll("button"))b.disabled=b===cancel?!browserBusy:busy||linked&&b.dataset.local==="true"||preview&&actions.contains(b);
   connect.disabled=controls.children[1].disabled=busy||preview&&!botSnapshot||detached;
 }
 async function opera(mode){
   if(busy)return;
   if((preview&&!botSnapshot||detached)&&mode!=="snapshot")return;
   if(!full||!$("resume").hidden){msg.textContent="Для игры в браузере включите полный доступ и верните управление Астре.";return}
   busy=browserBusy=true;stop=false;sync();work(true);msg.textContent="Проверяю активную вкладку…";
   const close=()=>cancel.click();
   $("modal").addEventListener("close",close);
   try{
     const fresh=!!plan.fresh&&mode==="run";plan.fresh=false;
     const bound=linked&&mode!=="snapshot"&&!fresh;
     for(let next=mode;;){
       const r=await rpc("opera-match",next!==mode?{mode:next}:{mode,active:!fresh&&!["open","new"].includes(mode),fresh,
         black:flip.checked,autoSide:!bound&&!manualSide,expected:bound?fen.value:"",page:bound?page:"",
         browser:bound?app:plan.browser||"",analyse:mode==="hint"||mode==="run",move:mode==="manual"?move.value.trim():""});
       const bot=r.kind==="bot"&&r.copyOnly===false;
       const review=!!r.fen&&!bot;
       if(review){
         const label=r.kind==="online"?"Игра с человеком.":r.kind==="bot"?"Снимок доски.":"Игра с ботом не подтверждена.";
         draw({...r,message:label+" Проверь фигуры и очередь хода. Продолжить можно на локальной копии."});
       }else draw(r);
       if(!r.running){
         preview=copy=review;detached=false;
         botSnapshot=mode==="snapshot"&&r.kind==="bot"&&!!r.fen;
         linked=!!r.fen&&bot&&!r.over&&!r.paused&&!r.error;
         if(r.fen){flip.checked=!!r.black;app=r.app||"";page=linked?r.page||"":"";turn.checked=r.fen.split(" ")[1]==="b";move.value=""}
         else{img.removeAttribute("src");fen.value=app=page=""}
         if(r.result)source.textContent=r.message;
         notice(msg.textContent);break
       }
       await new Promise(resolve=>setTimeout(resolve,480));
       next=stop||!full||!$("modal").open?"stop":"status";
     }
   }finally{
     $("modal").removeEventListener("close",close);
     busy=browserBusy=false;sync();work(false)
   }
 }
 const connect=node("button","Связать с браузером",()=>{if(linked){linked=false;copy=true;page="";sync()}else opera("sync")});
 controls.append(connect,node("button","Продолжить в браузере",()=>opera("run")),node("button","Считать доску",()=>opera("snapshot")),cancel);
 controls.children[1].className="primary";
 box.append(source,img,msg,takeCopy,turnLabel,controls,phaseLabel,fen,move,actions);
 for(const [k,v] of Object.entries({manual:"Мой ход",hint:"Подсказка",play:"Ход Астры",puzzle:"Задача",new:"Сначала"})){
   const b=node("button",v,()=>play(k));b.dataset.local=String(k==="puzzle"||k==="new");actions.append(b);
 }
 if(!config.modules.opera){controls.hidden=phaseLabel.hidden=true}
 else box.append(node("small","Покажите всю доску в активной вкладке. Ходы в браузере доступны только против подтверждённого бота. Для остановки нажмите Esc."));
 if(initial)opera(initial);else play("new");
};
$("chess").onclick=()=>openChess();
const profileTabs=["personaTab","memoryTab","galleryTab"];
const bioFields=["name","persona","biography","scenario","speaking_style","personality","user_relationship","humor","friendliness","initiative","preferences"];
let photos=[],photoIndex=0,profileBusy=false,profileDirty=false,profileEpoch=0;
function selectProfileTab(id){
 for(const key of profileTabs){
  const b=$(key);
  b.setAttribute("aria-pressed",String(key===id));
  $(b.getAttribute("aria-controls")).hidden=key!==id;
 }
 $("profileBody").scrollTop=0;txt("profileStatus","");
}
for(const id of profileTabs)$(id).onclick=()=>selectProfileTab(id);
function displayPhoto(n){
 if(!photos.length)return;
 photoIndex=(n+photos.length)%photos.length;
 const photo=photos[photoIndex];
 $("photoLarge").src=photo.src;$("photoLarge").alt=photo.name;
 txt("photoLabel",(photoIndex+1)+" / "+photos.length+" · "+photo.name);
 $("photoPrev").disabled=$("photoNext").disabled=photos.length===1;
 if(!$("photoViewer").open)$("photoViewer").showModal();
}
function renderProfile(r,fields){
 if(fields){
  const legacy={biography:"story",speaking_style:"style"};
  for(const key of bioFields)$(key).value=r[key]??r[legacy[key]]??r.defaults?.[key]??"";
  profileDirty=false;
 }
 $("memoryEnabled").checked=!!r.enabled;
 const items=r.items||[],activity=r.activity||[];
 txt("factsCount","Записи · "+items.length);$("clearMemory").disabled=!(items.length+activity.length);
 $("activityTitle").hidden=!activity.length;
 for(const [id,list] of [["facts",items],["activity",activity]])$(id).replaceChildren(...list.map(item=>{
  const row=node("div","");row.className="modelRow";
  const info=node("div","");
  const scope=item.private===false?"Доступно для облачного контекста":"Только на этом ПК";
  const when=Date.parse(item.time);
  const stamp=Number.isFinite(when)?new Date(when).toLocaleString("ru-RU",{day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit"}):"";
  const label=[item.kind,stamp,scope].filter(Boolean).join(" · ");
  info.append(node("small",label),node("p",item.text));
  const remove=node("button","Удалить",()=>{if(confirm("Удалить эту запись из памяти?"))syncProfile({remove:item.id})});
  row.append(info,remove);return row;
 }));
 if(!items.length)$("facts").append(node("p","Здесь появятся сохранённые сведения и предпочтения."));
 photos=(r.photos||[]).filter(photo=>/^data:image\/(?:jpeg|png);base64,/.test(photo.src));
 txt("photoCount","Фотографии · "+photos.length+" / 8");
 $("addPhoto").disabled=photos.length>=8;
 $("gallery").replaceChildren(...photos.map((photo,i)=>{
  const b=node("button","",()=>displayPhoto(i)),image=new Image();
  image.src=photo.src;image.alt=photo.name;
  b.append(image,node("span",photo.name));return b;
 }));
 if(!photos.length)$("gallery").append(node("p","Альбом пока пуст. Добавь первую фотографию Астры."));
}
async function syncProfile(data={},fields=false){
 if(profileBusy)return;
 const epoch=profileEpoch;
 profileBusy=true;$("profileBody").inert=true;
 txt("profileStatus",Object.keys(data).length?"Сохраняю…":"Читаю профиль…");
 const r=await rpc("memory",data);
 if(epoch!==profileEpoch)return;
 profileBusy=false;
 if(r.error){
  if("enabled" in data)$("memoryEnabled").checked=!data.enabled;
  $("profileBody").inert=!Object.keys(data).length;
  txt("profileStatus",r.error);
  return;
 }
 renderProfile(r,fields);
 $("profileBody").inert=false;
 txt("profileStatus",Object.keys(data).length?"Сохранено в профиле.":"");
}
function openProfile(id="personaTab"){
 if(!active||working||connecting||$("modal").open||$("modelDialog").open)return;
 ++profileEpoch;profileBusy=profileDirty=false;
 selectProfileTab(id);
 $("profileDialog").showModal();
 syncProfile({},true);
}
$("memory").onclick=()=>openProfile();
function leaveProfile(){
 if(!profileDirty||confirm("Закрыть без сохранения изменений характера?"))$("profileDialog").close();
}
$("profileDialog").oncancel=e=>{e.preventDefault();leaveProfile()};
$("closeProfile").onclick=leaveProfile;
$("profileDialog").onclose=()=>{
 ++profileEpoch;photos=[];
 $("gallery").replaceChildren();$("facts").replaceChildren();$("activity").replaceChildren();
 for(const d of $("profileForm").querySelectorAll("details"))d.open=false;
 for(const id of bioFields)$(id).value="";
};
$("profileForm").oninput=()=>{profileDirty=true;txt("profileStatus","Есть несохранённые изменения.")};
$("profileForm").onsubmit=e=>{
 e.preventDefault();
 syncProfile(Object.fromEntries(bioFields.map(key=>[key,$(key).value.trim()])),true);
};
$("resetProfile").onclick=()=>{if(confirm("Вернуть все поля характера к исходным значениям? Альбом и записи памяти сохранятся."))syncProfile({reset:true},true)};
$("clearMemory").onclick=()=>{if(confirm("Удалить все сохранённые записи памяти?"))syncProfile({clear:true})};
$("memoryEnabled").onchange=e=>syncProfile({enabled:e.target.checked});
$("addPhoto").onclick=()=>$("photoFile").click();
$("photoFile").onchange=async e=>{
 const file=e.target.files[0];e.target.value="";
 if(!file)return;
 if(!["image/jpeg","image/png"].includes(file.type)||file.size>5000000)return txt("profileStatus","Выбери JPG или PNG размером до 5 МБ.");
 const epoch=profileEpoch;
 try{
  const image=await createImageBitmap(file);
  const scale=Math.min(1,1152/Math.max(image.width,image.height));
  const canvas=document.createElement("canvas");
  canvas.width=Math.max(1,Math.round(image.width*scale));canvas.height=Math.max(1,Math.round(image.height*scale));
  const ctx=canvas.getContext("2d");ctx.fillStyle="#091d2a";ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(image,0,0,canvas.width,canvas.height);image.close();
  let src=canvas.toDataURL("image/jpeg",.88);
  if(src.length>750000)src=canvas.toDataURL("image/jpeg",.66);
  if(epoch===profileEpoch)await syncProfile({photo:{name:file.name.split(/[\\/]/).pop().slice(0,96),src}});
 }catch{if(epoch===profileEpoch)txt("profileStatus","Не удалось прочитать изображение. Выбери другой файл.")}
};
$("photoPrev").onclick=()=>displayPhoto(photoIndex-1);
$("photoNext").onclick=()=>displayPhoto(photoIndex+1);
$("photoClose").onclick=()=>$("photoViewer").close();
$("photoViewer").onclose=()=>$("photoLarge").removeAttribute("src");
$("photoViewer").onkeydown=e=>{
 if(e.key==="ArrowLeft")displayPhoto(photoIndex-1);
 if(e.key==="ArrowRight")displayPhoto(photoIndex+1);
};
$("deletePhoto").onclick=()=>{
 if(!confirm("Удалить эту фотографию из альбома Астры?"))return;
 $("photoViewer").close();
 syncProfile({removePhoto:photos[photoIndex].id});
};
let connecting=false,progress={},listVersion=0,localReady=false;
const modeButtons={local:"modeLocal",cloud:"modeCloud",hybrid:"modeHybrid"};
const formatNumber=(n,k=1)=>Number(n).toLocaleString("ru-RU",{maximumFractionDigits:k});
function bytes(n){
 if(!Number.isFinite(n)||n<0)return "—";
 if(n>=1e9)return formatNumber(n/1e9,2)+" ГБ";
 if(n>=1e6)return formatNumber(n/1e6)+" МБ";
 if(n>=1000)return formatNumber(n/1e3)+" КБ";
 return n+" Б";
}
function remaining(seconds){
 if(!Number.isFinite(seconds)||seconds<=0)return "";
 const s=Math.ceil(seconds);
 return s<60?s+" с":s<3600?Math.ceil(s/60)+" мин":Math.floor(s/3600)+" ч "+Math.floor(s%3600/60)+" мин";
}
function modeView(){
 const mode=config.mode;
 for(const [key,id] of Object.entries(modeButtons))$(id).setAttribute("aria-pressed",String(mode===key&&active));
 txt("modeHint",active?({local:"Отвечаю на этом компьютере. Беседы не отправляются облачным моделям.",cloud:"Отвечаю через API. Вопрос и контекст беседы передаются провайдеру.",hybrid:"Разрешены облачные и локальные ответы. Вопрос и контекст могут уйти провайдеру."})[mode]||"Выбери режим ответа.":"Подключи локальную модель или выбери облачный API.");
}
function busyModels(busy){
 connecting=busy;
 $("continueCommands").hidden=!busy;
 // Browsing the catalog is independent of changing the running backend.
 for(const id of ["startLocal","closeModels","refreshModels","pickFile","pickFolder","acceptHybrid","downloadLocal","chooseCloud","browseModels",...Object.values(modeButtons)])$(id).disabled=busy;
 $("active").disabled=working||busy||["local","commands"].includes(config.mode);
 window.Shell112?.syncModels?.();
 for(const b of $("modelList").querySelectorAll("button"))b.disabled=busy||b.dataset.available!=="true";
 $("modelList").setAttribute("aria-busy",String(busy));
}
function transferView(p){
 progress=p||{};
 const {state,done,total,speed,eta,message}=progress;
 const labels={checking:"Проверяю файлы",starting:"Запускаю модель",paused:"Загрузка приостановлена",downloading:"Загружаю модель"};
 $("transfer").hidden=!labels[state];
 $("pauseLocal").hidden=state!=="downloading";
 txt("startLocal",state==="paused"||state==="error"&&done?"Продолжить":"Скачать");
 $("startLocal").hidden=connecting;
 txt("modelStatus",message||(state==="error"?"Не удалось запустить модель. Попробуй снова.":""));
 $("modelStatus").classList.toggle("problem",state==="error");
 if(!labels[state])return;
 txt("transferName",labels[state]);
 const measurable=Number.isFinite(done)&&total>0&&["downloading","paused"].includes(state);
 const fraction=measurable?Math.min(1,Math.max(0,done/total)):0;
 if(measurable)$("localProgress").value=fraction;
 else $("localProgress").removeAttribute("value");
 txt("percent",measurable?formatNumber(fraction*100)+" %":"");
 const info=measurable?[bytes(done)+" из "+bytes(total)]:[];
 if(state==="downloading"&&speed>0)info.push(bytes(speed)+"/с");
 if(state==="downloading"&&remaining(eta))info.push("ещё "+remaining(eta));
 txt("transferInfo",info.join(" · "));
}
async function refreshModels(){
 const version=++listVersion;
 const list=$("modelList");
 list.replaceChildren(node("p","Проверяю папки и локальные сервисы…"));
 const reply=await rpc("models");
 if(version!==listVersion||!$("modelDialog").open)return;
 if(reply.error){list.replaceChildren(node("p",reply.error));return}
 if(!connecting&&reply.progress)transferView(reply.progress);
 list.replaceChildren();
 for(const model of reply.models||[]){
  const row=node("div","");row.className="modelRow";
  const info=node("div",""),name=node("strong",model.name);
  name.title=model.name;
  info.append(name,node("small",[model.kind,model.size>0?bytes(model.size):"",model.status].filter(Boolean).join(" · ")));
  const enabled=!!model.compatible;
  const b=node("button",enabled?"Подключить":"Несовместимо",()=>startModel(model.id));
  b.dataset.available=String(enabled);b.disabled=connecting||!enabled;
  row.append(info,b);list.append(row);
 }
 if(!list.children.length)list.append(node("p","Моделей пока нет. Укажи файл или папку, либо запусти локальный сервер."));
}
function showModels(scan=true){
 if(working||testing.size||startupJobs119.has("model"))return;
 consentView(false);
 modeView();transferView(progress);
 if(!$("modelDialog").open)$("modelDialog").showModal();
 $("modelDialog").scrollTop=0;
 if(scan&&!connecting)refreshModels();
}
function useProfile(r){
 config=r;order=r.order.slice();sessions=r.sessions||sessions;
 if(!active)sid=sessions[0]?.id||"";
 reveal();
}
// Restore the model in the background without opening the picker or closing
// a tab, replacing a draft, or replaying onboarding when the connection finishes.
async function resumeLocal119(hybrid){
 await commandsOnly();
 if(!active)return;
 const initial=config;
 const saved=hybrid&&config.access118.internet?order.filter(p=>config.states[p]==="Сохранён"):[];
 loading119("model","Запуск локальной модели");
 const checking=Promise.all(saved.map(test));
 try{
  let r=await rpc("connect-model",{id:"saved",resume119:true});
  for(;;){
   if(r.error||!["ready","starting","checking","downloading"].includes(r.progress?.state)){
    notice(r.error||r.progress?.message||"Модель недоступна. Выбери другую в разделе «Модели».");return;
   }
   if(r.progress.state==="ready"&&r.entered&&r.sessions)break;
   await new Promise(resolve=>setTimeout(resolve,240));
   r=await rpc("local-status");
  }
  localReady=true;
  if(config!==initial||pendingKeys.size)return;
  loading119("model",saved.length?"Проверка облачного резерва":"");
  await checking;
  if(config!==initial||pendingKeys.size)return;
  if(saved.some(p=>config.states[p]==="OK")&&config.access118.internet){
   const h=await rpc("mode",{mode:"hybrid"});
   if(h.entered&&!h.error)r=h;
  }
  config=r;progress=r.progress;updateActive116();
  $("active").hidden=config.mode==="local";$("modelChoice112").hidden=!$("active").hidden;
  $("modelChoice112").firstElementChild.textContent=config.localName||"Локально";
  if(hybrid&&config.mode!=="hybrid")notice("Работаю локально. Облачный резерв не подключён.");
 }finally{loading119("model")}
}
async function startModel(id){
 if(startupJobs119.has("model"))return notice("Дождись запуска модели.");
 if(connecting||working||testing.size)return;
 showModels(false);
 ++listVersion;
 busyModels(true);$("pauseLocal").disabled=false;
 let ready;
 try{
  transferView({state:id===undefined?"checking":"starting"});
  let r=await rpc(id===undefined?"download":"connect-model",id===undefined?{}:{id}),unconfirmed=0;
  for(;;){
   if(r.error){transferView({...progress,state:"error",message:r.error});break}
   transferView(r.progress);
   if(progress.state==="ready"&&r.entered&&r.sessions){
    localReady=true;ready=r;break;
   }
   if(progress.state==="ready"&&++unconfirmed>4)throw Error();
   if(!["ready","checking","starting","downloading"].includes(progress.state))break;
   await new Promise(resolve=>setTimeout(resolve,progress.state==="ready"?150:540));
   r=await rpc("local-status");
  }
 }catch{transferView({state:"error",message:"Не удалось подтвердить подключение. Повтори попытку."})}
 finally{busyModels(false);$("startLocal").hidden=false}
 if(ready){useProfile(ready);return}
 if(progress.state==="error"&&!$("modelDialog").open)notice($("modelStatus").textContent);
 if(progress.state==="paused")txt("downloadLocalLabel","Продолжить загрузку");
 if(!$("modelList").children.length)refreshModels();
}
async function changeMode(mode){
 if(startupJobs119.has("model"))return notice("Дождись запуска модели.");
 if(connecting||working||testing.size)return;
 if(mode==="local"&&!localReady){
  if(config.savedModel)return startModel("saved");
  txt("modelStatus","Выбери модель ниже или скачай Qwen3.");return;
 }
 if(mode==="hybrid"&&!localReady){
  txt("modelStatus","Сначала подключи локальную модель, затем добавь облачный ключ.");return;
 }
 if(mode!=="local"&&(pendingKeys.size||!order.some(p=>config.states[p]==="OK")))return showKeys(mode==="hybrid");
 busyModels(true);
 let r;
 try{r=await rpc("mode",{mode})}
 catch{r={error:"Не удалось подтвердить смену режима. Повтори попытку."}}
 finally{busyModels(false)}
 if(r.error){if($("modelDialog").open)txt("modelStatus",r.error);else notice(r.error);return}
 useProfile(r);
}
$("downloadLocal").onclick=$("startLocal").onclick=()=>startModel();
$("pauseLocal").onclick=async()=>{
 $("pauseLocal").disabled=true;
 const r=await rpc("pause-download");
 if(r.error&&connecting){txt("modelStatus",r.error);$("pauseLocal").disabled=false}
};
$("models").onclick=$("browseModels").onclick=()=>showModels();
async function commandsOnly(){
 if(active&&$("chat").hidden===false){$("modelDialog").close();return}
 const r=await rpc("commands");
 if(r.error){notice(r.error);return}
 useProfile(r);
}
$("onlyCommands").onclick=$("continueCommands").onclick=commandsOnly;
$("closeModels").onclick=()=>$("modelDialog").close();
$("modelDialog").oncancel=e=>{if(connecting)e.preventDefault()};
$("modelDialog").onclose=()=>{++listVersion;consentView(false)};
$("refreshModels").onclick=refreshModels;
$("pickFile").onclick=()=>post("pick-model file");
$("pickFolder").onclick=()=>post("pick-model folder");
$("modeLocal").onclick=()=>changeMode("local");
$("modeCloud").onclick=()=>changeMode("cloud");
function consentView(visible){
 $("consentHybrid").hidden=!visible;
 for(const section of $("modelDialog").children)if(section.id!=="consentHybrid")section.inert=visible;
}
$("modeHybrid").onclick=()=>{consentView(true);$("acceptHybrid").focus()};
$("rejectHybrid").onclick=()=>{consentView(false);$("modeHybrid").focus()};
$("acceptHybrid").onclick=()=>{consentView(false);changeMode("hybrid")};
(async()=>{
 if(document.readyState==="loading"||!window.Shell112)await new Promise(r=>document.addEventListener("DOMContentLoaded",r,{once:true}));
 place();config=await rpc("init");
 if(config.error)return txt("boot119",config.error);
 if(!config.access118?.accepted)loadScene112();
 await window.AstraAccess118.ensure(config);
 // Start exactly one offline worker while the model/provider restores. The
 // microphone has its own opt-in and is never accessed by this request.
 if(window.AstraAccess118.ready)warmVoice118(true);
 $("boot119").hidden=false;$("home").hidden=true;
 AstraVoice.init();
 $("onlyCommands").disabled=false;
 order=config.order.slice();
 for(const p of order)$("provider").add(new Option(config.providers[p][0]+" · "+config.providers[p][1],p));
 for(const [index,n] of Object.keys(config.providers).entries()){
   const b=node("button",config.providers[n][0]+" ↗",()=>{select(n);post("provider "+index)});
   b.dataset.slot=n;b.title="Регистрация и создание API-ключа · "+config.providers[n][0];$("signups").append(b);
 }
 select(order[0]);post("ui-ready");txt("status","Личный профиль Windows");
 for(const [id,module] of Object.entries({chess:"chess_lib",see:"vision",backup:"tools"})){
  if(!config.modules[module]){$(id).disabled=true;$(id).title="Не установлено"}
 }
 progress=config.progress||{};
 busyModels(false);
 if(progress.state==="paused")txt("downloadLocalLabel","Продолжить загрузку");
 if((config.mode==="local"||config.mode==="hybrid")&&config.savedModel){
  await resumeLocal119(config.mode==="hybrid");
 }else if(config.mode==="cloud"){
  const saved=order.filter(p=>config.states[p]==="Сохранён");
  if(saved.length){
   // The WebView and local skills are usable even if an endpoint is taking 18s.
   await commandsOnly();
   const initial=config;
   loading119("model","Проверка облачной модели");
   try{
    await Promise.all(saved.map(test));
    // A user viewing a modal or an in-flight turn is temporary. Don't drop
    // the successful probe, commit a pending key or overwrite a new profile.
    while(config===initial&&config.mode==="commands"&&!pendingKeys.size&&
      (working||!$("gate").hidden||$("modelDialog").open||connecting||testing.size))
     await new Promise(resolve=>setTimeout(resolve,240));
    if(config!==initial||config.mode!=="commands"||pendingKeys.size)return;
    if(saved.some(n=>config.states[n]==="OK")){
     const restored=await rpc("enter",{order});
     if(restored.error)return notice(restored.error);
     if(config===initial){
      config=restored;updateActive116();
      $("active").hidden=false;$("modelChoice112").hidden=true;
     }
    }else notice("Облако недоступно. Команды работают. Модель можно выбрать в разделе «Модели».");
   }finally{loading119("model")}
  }
 }
 if(!active)await commandsOnly();
 if(!active)txt("boot119","Не удалось открыть профиль. Перезапусти приложение.");
})();
