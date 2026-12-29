'use strict';
const $=id=>document.getElementById(id),host=window.chrome.webview,post=x=>host.postMessage(x);
const pending=new Map(),values={},testing=new Set();
let number=0,config,order=[],selected="",sessions=[],sid="",active=false,full=false,working=false,phase="idle",talking=false,task=0,query="",web=false;
const txt=(id,s)=>$(id).textContent=s;
function node(type,text,action){
 const el=document.createElement(type);el.textContent=text;if(action)el.onclick=action;return el;
}
function rpc(op,data={}){
 const i=++number;
 return new Promise(res=>{
  const alarm=setTimeout(()=>{pending.delete(i);res({error:"Истекло время ожидания."});},op==="test"?22000:125000);
  pending.set(i,r=>{clearTimeout(alarm);res(r)});
  post("rpc "+JSON.stringify({...data,i,op}).replace(/[^\x00-\x7f]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0")));
 });
}
const frame=$("avatar").firstElementChild;
function place(){
 const box=$($("gate").hidden?"anchor":"intro").getBoundingClientRect();
 Object.assign($("avatar").style,{left:box.left+"px",top:box.top+"px",height:box.height+"px",width:box.width+"px"});
}
new ResizeObserver(place).observe($("anchor"));new ResizeObserver(place).observe($("intro"));
window.onresize=place;$("gate").onscroll=place;document.querySelector("aside").onscroll=place;
function actor(s){frame.contentWindow.postMessage(s,location.origin)}
function mood(name){
 phase=name;txt("phase",({idle:"Готова",thinking:"Обдумываю",speaking:"Говорю",acting:"Выполняю",listening:"Слушаю"})[name]);
 post("desk-state "+name+" 0");actor(name+" 0");
}
let sit;
function work(on){
 clearTimeout(sit);
 if(on){
  post("desk-work "+(++task));post("desk-badge think");actor("office alert");mood("thinking");
  sit=setTimeout(()=>actor("office sit"),480);
 }else{
  post("desk-work 0");post("desk-badge none");actor("office dismiss");mood("idle");
 }
}
let voiceEpoch=0,player=null;
function silent(){
 ++voiceEpoch;talking=false;
 if(player){player.pause();player=null}
 post("speak ");
 if(!working)work(false);
}
async function say(s){
 if(!$("voice").checked)return;
 const epoch=++voiceEpoch;
 talking=true;txt("phase","Готовлю озвучку");
 const chunks=s.match(/[\s\S]{1,380}(?:\s|$)|[\s\S]{1,380}/g)||[];
 for(const line of chunks){
  if(epoch!==voiceEpoch)return;
  const r=await rpc("voice",{line});
  if(epoch!==voiceEpoch)return;
  if(!r.wav){post("speak "+s);return}
  player=new Audio("data:audio/wav;base64,"+r.wav);
  mood("speaking");
  try{
   const ended=new Promise(resolve=>{player.onended=player.onpause=player.onerror=resolve});
   await player.play();await ended;
  }catch{post("speak "+line);return}
 }
 if(epoch===voiceEpoch){player=null;talking=false;if(!working)work(false)}
}
function notice(s){txt("notice",s)}
function permission(){
 $("security").classList.toggle("full",full);
 txt("permission",full?"●　Полный доступ до выхода":"◇　Только чат");
 txt("access",full?"Отключить":"Полный доступ");
}
function browser(on){
 web=on;$("bar").hidden=!web;$("avatar").hidden=web;
 if(!web){post("hide");place();return}
 post("bounds 0 "+(62/innerHeight));post("show https://www.google.com/");
}
host.addEventListener("message",async e=>{
 const at=e.data.indexOf(" "),tag=e.data.slice(0,at),v=e.data.slice(at+1);
 if(tag==="reply"){const msg=JSON.parse(v);pending.get(msg.i)?.(msg);pending.delete(msg.i);return}
 if(tag==="model-picked"&&$("modelDialog").open){
  if(v==="1")refreshModels();
  else txt("modelStatus",v==="0"?"Выбор отменён.":v);
  return;
 }
 if(tag==="fatal"){txt("status",v);return}
 if(tag==="access"){full=v==="on";permission();if(!full&&web)browser(false);return}
 if(tag==="talking"){talking=v==="1";if(talking)mood("speaking");else if(!working)work(false);return}
 if(tag==="desk-patrol-click"&&active)listen("patrol");
 if(tag==="listen-tick"&&listening!=="off")listen("poll");
 if(tag==="desk-render")window.spriteStatus=v;
 if(tag==="desk-talk"&&active)listen("talk");
 if(tag==="dictated"){
   mood("idle");
   if(full&&/^(?:астра[, ]+)?(?:бери|забери|верни|возьми) управление(?: астре)?[.!? ]*$/i.test(v)&&!$("resume").hidden){$("resume").click();return}
   $("draft").value=v;
   if(document.hidden&&v.trim()&&active&&!working)$("send").requestSubmit();else $("draft").focus()
 }
 if(["appstatus","error","launched","windowname"].includes(tag)){notice(v);if(!working)mood("idle");if(listening==="talk"&&!working&&!talking&&v&&v.length<280&&!/голосовой пакет/.test(v))say(v)}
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
setInterval(()=>{if(talking){const s="speaking "+(.48+.42*Math.sin(performance.now()/90));post("desk-state "+s);actor(s)}},90);
function keep(){
 if(selected)values[selected]={key:$("key").value};
}
function select(p){
 keep();selected=p;$("provider").value=p;
 $("key").value=values[p]?.key||"";
 txt("tip",({groq:"Groq · Free Plan. Войдите и нажмите Create API Key.",gemini:"Google AI Studio · создайте ключ в проекте Free tier без биллинга.",openrouter:"OpenRouter · создайте ключ в разделе Keys. Астра запрашивает только модели :free.",nvidia:"NVIDIA Build · выберите модель и Generate API Key. Проверьте доступность бесплатной квоты."})[p]);
 for(const b of $("signups").children)b.setAttribute("aria-current",String(b.dataset.slot===p));
 txt("model",config.providers[p][1]);paint();
}
function paint(){
 const valid=order.filter(n=>config.states[n]==="OK");
 $("enter").disabled=!valid.length||!!testing.size;
 $("count").classList.toggle("ok",valid.length>0);
 txt("count",testing.size?"Проверяю ключи…":valid.length?"Проверено · "+valid.length+"   /   Приоритет · "+config.providers[valid[0]][0]:"Активных ключей нет");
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
 const result=await rpc("test",{provider:n,...value});
 testing.delete(n);
 if(result.error){config.states[n]=result.error}else{
  config.states[n]=result.status;
  config.entered=result.entered;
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
 config=r;delete values[selected];$("key").value="";paint();
};
function reveal(){
 if($("modelDialog").open)$("modelDialog").close();
 $("gate").hidden=true;$("chat").hidden=false;active=true;place();render();
 const localOnly=config.mode==="local";
 $("active").replaceChildren(...(localOnly?[]:order.filter(n=>config.states[n]==="OK").map(n=>new Option(config.providers[n][0],n))));
 if(!$("active").length)$("active").add(new Option(config.localName||"Локальная модель",""));
 $("active").disabled=localOnly;
 $("active").title=localOnly?"Для смены модели открой «Модели ИИ»":"Основной облачный провайдер";
 $("active").setAttribute("aria-label",$("active").title);
 txt("status",modeText());
 $("draft").focus();
}
function modeText(){
 if(config.mode==="local")return "На этом ПК · "+(config.localName||"Локальная модель");
 if(config.mode==="hybrid")return "Гибридный режим · "+(config.localName||"ПК и облако");
 return config.mode==="cloud"?"Облачный режим":"Личный профиль Windows";
}
async function enter(){
 keep();
 const toTest=order.filter(n=>values[n]?.key);
 if(toTest.length){await Promise.all(toTest.map(test));if(toTest.some(n=>config.states[n]!=="OK"))return txt("count","Сбой проверки. Исправь или очисти неподходящий ключ.")}
 const r=await rpc("enter",{order});if(r.error)return txt("count",r.error);
 config=r;sessions=r.sessions;if(!active)sid=sessions[0]?.id||"";
 reveal();
}
$("enter").onclick=enter;
$("active").onchange=async e=>{
 if(config.mode==="local")return;
 const n=e.target.value,hybrid=config.mode==="hybrid";
 order=[n,...order.filter(p=>p!==n)];await enter();
 if(hybrid&&config.mode==="cloud")await changeMode("hybrid");
};
$("keys").onclick=()=>{
 if(working||connecting)return;
 if(full)post("access off");
 if($("modelDialog").open)$("modelDialog").close();
 silent();$("chat").hidden=true;$("gate").hidden=false;$("home").hidden=true;$("setup").hidden=false;
 txt("first",active?"УПРАВЛЕНИЕ КЛЮЧАМИ":"ОБЛАЧНЫЙ РЕЖИМ");
 txt("enter",active?"Включить облако":"Подключить и войти в чат");select(order[0]);$("gate").scrollTop=0;place();
};
function clearKeys(){for(const n of Object.keys(values))delete values[n];$("key").value=""}
$("back").onclick=()=>{clearKeys();reveal()};
$("returnHome").onclick=()=>{clearKeys();$("setup").hidden=true;$("home").hidden=false;place()};
$("chooseCloud").onclick=()=>$("keys").click();
function render(){
 const row=sessions.find(r=>r.id===sid);
 $("history").replaceChildren(...sessions.map(r=>{
   const b=node("button",r.title,()=>{if(!working){sid=r.id;render()}});b.title=r.title;if(sid===r.id)b.className="selected";return b;
 }));
 if(!sessions.length)$("history").append(node("small","Здесь появятся ваши чаты"));
 const area=$("messages");area.replaceChildren();txt("latency","");
 if(!row){
   const empty=node("div","");empty.id="empty";
   const icon=new Image();icon.src="logo.png";empty.append(icon,node("h2","Чем помочь?"),node("p","Напишите вопрос или выберите инструмент."));area.append(empty);
 }
 for(const m of row?.messages||[])message(m);
 area.scrollTop=area.scrollHeight;
}
function message(m){
 const el=node("section","");el.className=m.role;
 m.text.split("\x60\x60\x60").forEach((part,i)=>el.append(i%2?node("pre",part):document.createTextNode(part)));
 if(m.model){const label=m.model+" · "+(m.ms/1000).toFixed(2)+" с";el.append(node("small",label));txt("latency",label)}
 const area=$("messages");area.append(el);area.scrollTop=area.scrollHeight;
}
$("new").onclick=()=>{if(!working){sid="";render();notice("");$("draft").focus()}};
$("access").onclick=()=>post("access "+(full?"off":"on"));
$("patrol").onclick=()=>post("minimize");
$("voice").onchange=()=>{if(!$("voice").checked)silent()};
let listening="off",polling=false,consent=false,epoch=0;
async function listen(mode){
 if(mode==="poll"&&(polling||listening==="off"))return;
 if(mode!=="off"&&mode!=="poll"&&!consent){
   if(!confirm("Включить микрофон? В режиме охоты фраза «Привет, Астра» начинает разговор. Звук распознаётся на ПК. В облачном и гибридном режимах текст вопросов может передаваться выбранному API. Отключить микрофон можно кнопкой или голосом."))return;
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
   post("desk-mode "+(listening==="talk"?"talk":"patrol"));
   if(listening==="talk"&&!r.phrase&&!working&&!talking)say("Слушаю.");
 }
 if(listening==="patrol"&&(old!=="patrol"||mode==="patrol"))post("minimize");
 if(r.phrase&&listening==="talk"&&!working&&!talking&&active&&$("gate").hidden&&!$("modelDialog").open&&!$("profileDialog").open&&!connecting){
   const draft=$("draft").value;
   $("draft").value=r.phrase;$("send").requestSubmit();$("draft").value=draft;
 }
}
setInterval(()=>{if(listening!=="off")listen("poll")},280);
$("mic").onclick=()=>listen(listening==="off"?"talk":"off");
$("hunt").onclick=()=>listen("patrol");
$("mute").onclick=()=>listen("off");
$("web").onclick=()=>full?browser(true):notice("Для управления браузером включи «Полный доступ».");
$("closeweb").onclick=()=>browser(false);
$("go").onclick=()=>{const v=$("url").value;post("show "+(/^https?:\/\//i.test(v)?v:"https://www.google.com/search?q="+encodeURIComponent(v)))};
$("url").onkeydown=e=>{if(e.key==="Enter")$("go").click()};
$("resume").onclick=()=>post("resume-control");
$("give").onclick=()=>post("handoff");
$("webmic").onclick=()=>$("mic").click();
$("see").onclick=()=>{if(!full)return notice("Доступ к экрану отключён.");query="Что видно?";post("look 1 active")};
function local(text){
 const p=text.toLowerCase().replace(/^астра[, ]+/,"").replace(/[.!?]+$/,"");
 if(/^(?:открой|покажи|выведи)(?: мне)?(?: на экран)?(?: свои| свои личные| твои| свой| твой)? (?:фото|фотографии|фотки|альбом|фотоальбом)(?: астры| на экране| на экран)?$/.test(p.replace(/\s+/g," ").trim())){
   if(web)browser(false);
   openProfile("galleryTab");return true;
 }
 if(/^(?:покажи|открой) (?:свою )?(?:память|характер и память)$/.test(p)){openProfile("memoryTab");return true}
 if(/^(покажи |открой )?квоты$/.test(p)){$("quota").click();return true}
 if(/^(?:(?:перейди|переходи|включи) (?:в )?)?(?:режим (?:охоты|патрулирования)|патруль)$/.test(p)){listen("patrol");return true}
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
     web=true;$("bar").hidden=false;$("avatar").hidden=true;
     post("bounds 0 "+(62/innerHeight));post("show "+($("url").value?"":"https://www.google.com/"));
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
 else{mood("acting");post(command);setTimeout(()=>{if(phase==="acting")mood("idle")},3200)}
 return true;
}
$("stop").onclick=()=>{post("speak ");rpc("stop");notice("Останавливаю…")};
$("draft").onkeydown=e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("send").requestSubmit()}};
$("send").onsubmit=async e=>{
 e.preventDefault();const text=$("draft").value.trim();if(!text||working||connecting||!active||!$("gate").hidden||$("modelDialog").open||$("profileDialog").open)return;
 $("draft").value="";notice("");if(local(text))return;
 working=true;silent();work(true);
 $("submit").hidden=true;$("stop").hidden=false;$("active").disabled=true;
 $("empty")?.remove();message({role:"user",text});notice("Готовлю ответ…");
 const r=await rpc("chat",{text,sid});
 working=false;$("submit").hidden=false;$("stop").hidden=true;$("active").disabled=config.mode==="local";
 if(r.error){work(false);notice(r.error);if(!$("draft").value)$("draft").value=text;render();return}
 sid=r.session.id;sessions=[r.session,...sessions.filter(s=>s.id!==sid)];render();notice("");
 if($("voice").checked)say(r.session.messages.at(-1).text);else work(false);
 setTimeout(()=>{if(!working&&!talking)work(false)},2200);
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
 const controls=node("div",""),actions=node("div",""),source=node("small","Локальная тренировка"),flip=node("input","");
 flip.type="checkbox";flip.checked=!!plan.black;flip.onchange=()=>{manualSide=true};
 const phaseLabel=node("label"," Чёрные внизу");phaseLabel.prepend(flip);
 fen.placeholder="Позиция FEN";
 msg.setAttribute("role","status");
 const cancel=node("button","Стоп · Esc",()=>{stop=true;rpc("opera-match",{mode:"stop"})});
 cancel.disabled=true;cancel.className="danger";
 const draw=r=>{
   msg.textContent=r.message||r.error;
   if(r.svg&&fen.value!==r.fen){img.src="data:image/svg+xml;base64,"+r.svg;fen.value=r.fen}
 };
 async function play(mode){
   if(busy)return;
   if(linked&&["play","manual","hint"].includes(mode))return opera(mode==="play"?"step":mode);
   if(linked)return;
   busy=true;
   try{draw(await rpc("chess",{mode,fen:fen.value,move:move.value.trim()}))}
   finally{busy=false}
 }
 function sync(){
   source.textContent=linked?"Связано с браузером · "+app:copy?"Копия позиции · без ходов на сайте":"Локальная тренировка";
   flip.disabled=fen.readOnly=linked||busy;
   connect.textContent=linked?"Отвязать доску":"Связать с браузером";
   for(const b of box.querySelectorAll("button"))b.disabled=b===cancel?!busy:busy||linked&&b.dataset.local==="true";
 }
 async function opera(mode){
   if(busy)return;
   if(!full||!$("resume").hidden){msg.textContent="Для игры в браузере включите полный доступ и верните управление Астре.";return}
   busy=true;stop=false;sync();work(true);msg.textContent="Проверяю активную вкладку…";
   const close=()=>cancel.click();
   $("modal").addEventListener("close",close);
   try{
     const fresh=!!plan.fresh&&mode==="run";plan.fresh=false;
     const bound=linked&&mode!=="snapshot"&&!fresh;
     for(let next=mode;;){
       const r=await rpc("opera-match",next!==mode?{mode:next}:{mode,active:!fresh&&!["open","new"].includes(mode),fresh,
         black:flip.checked,autoSide:!bound&&!manualSide,expected:bound?fen.value:"",page:bound?page:"",
         browser:bound?app:plan.browser||"",analyse:mode==="hint"||mode==="run",move:mode==="manual"?move.value.trim():""});
       draw(r);
       if(!r.running){
         copy=!!r.copyOnly;
         linked=!!r.fen&&!copy&&!r.over&&!r.paused&&!r.error;
         if(r.fen){flip.checked=!!r.black;app=r.app||"";page=r.page||""}
         else{img.removeAttribute("src");fen.value=""}
         if(r.result)source.textContent=r.message;
         notice(msg.textContent);break
       }
       await new Promise(resolve=>setTimeout(resolve,480));
       next=stop||!full||!$("modal").open?"stop":"status";
     }
   }finally{
     $("modal").removeEventListener("close",close);
     busy=false;sync();work(false)
   }
 }
 const connect=node("button","Связать с браузером",()=>{if(linked){linked=false;copy=true;sync()}else opera("sync")});
 controls.append(connect,node("button","Продолжить в браузере",()=>opera("run")),node("button","Считать доску",()=>opera("snapshot")),cancel);
 controls.children[1].className="primary";
 box.append(source,img,msg,controls,phaseLabel,fen,move,actions);
 for(const [k,v] of Object.entries({manual:"Мой ход",hint:"Подсказка",play:"Ход Астры",puzzle:"Задача",new:"Сначала"})){
   const b=node("button",v,()=>play(k));b.dataset.local=String(k==="puzzle"||k==="new");actions.append(b);
 }
 if(!config.modules.opera){controls.hidden=phaseLabel.hidden=true}
 else box.append(node("small","Покажите всю доску в активной вкладке. Для остановки нажмите Esc. Используйте движок там, где он разрешён. На Chess.com против людей это запрещено."));
 if(initial)opera(initial);else play("new");
};
$("chess").onclick=()=>openChess();
const profileTabs=["personaTab","memoryTab","galleryTab"];
const bioFields=["persona","story","scenario","style"];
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
  for(const key of bioFields)$(key).value=r[key]??r.defaults?.[key]??"";
  profileDirty=false;
 }
 $("memoryEnabled").checked=!!r.enabled;
 const items=r.items||[];
 txt("factsCount","Записи · "+items.length);$("clearMemory").disabled=!items.length;
 $("facts").replaceChildren(...items.map(item=>{
  const row=node("div","");row.className="modelRow";
  const info=node("div","");
  info.append(node("small",item.private===false?"Доступно для облачного контекста":"Только на этом ПК"),node("p",item.text));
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
 $("gallery").replaceChildren();$("facts").replaceChildren();
 for(const id of bioFields)$(id).value="";
};
$("profileForm").oninput=()=>{profileDirty=true;txt("profileStatus","Есть несохранённые изменения.")};
$("profileForm").onsubmit=e=>{
 e.preventDefault();
 syncProfile(Object.fromEntries(bioFields.map(key=>[key,$(key).value.trim()])),true);
};
$("resetProfile").onclick=()=>{if(confirm("Вернуть стандартную роль, биографию, сценарий и стиль общения?"))syncProfile({reset:true},true)};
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
 for(const id of ["startLocal","closeModels","refreshModels","pickFile","pickFolder","models","acceptHybrid","downloadLocal","chooseCloud","browseModels",...Object.values(modeButtons)])$(id).disabled=busy;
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
 if(working||connecting||testing.size)return;
 consentView(false);
 modeView();transferView(progress);
 if(!$("modelDialog").open)$("modelDialog").showModal();
 $("modelDialog").scrollTop=0;
 if(scan)refreshModels();
}
function useProfile(r){
 config=r;order=r.order.slice();sessions=r.sessions||sessions;
 if(!active)sid=sessions[0]?.id||"";
 reveal();
}
async function startModel(id){
 if(connecting||working)return;
 showModels(false);
 ++listVersion;
 busyModels(true);$("pauseLocal").disabled=false;
 transferView({state:id===undefined?"checking":"starting"});
 let r=await rpc(id===undefined?"download":"connect-model",id===undefined?{}:{id});
 for(;;){
  if(r.error){transferView({...progress,state:"error",message:r.error});break}
  transferView(r.progress);
  if(progress.state==="ready"&&r.entered&&r.sessions){
   localReady=true;busyModels(false);useProfile(r);return;
  }
  if(!["ready","checking","starting","downloading"].includes(progress.state))break;
  await new Promise(resolve=>setTimeout(resolve,progress.state==="ready"?150:540));
  r=await rpc("local-status");
 }
 busyModels(false);$("startLocal").hidden=false;
 if(progress.state==="paused")txt("downloadLocalLabel","Продолжить загрузку");
 if(!$("modelList").children.length)refreshModels();
}
async function changeMode(mode){
 if(connecting||working)return;
 if(mode==="local"&&!localReady){
  if(config.savedModel)return startModel("saved");
  txt("modelStatus","Выбери модель ниже или скачай Qwen3.");return;
 }
 if(mode==="hybrid"&&!localReady){
  txt("modelStatus","Сначала подключи локальную модель, затем добавь облачный ключ.");return;
 }
 if(mode!=="local"&&!order.some(p=>config.states[p]==="OK"))return $("keys").click();
 busyModels(true);
 const r=await rpc("mode",{mode});
 busyModels(false);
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
 place();config=await rpc("init");
 if(config.error)return txt("status",config.error);
 order=config.order.slice();
 for(const p of order)$("provider").add(new Option(config.providers[p][0]+" · "+config.providers[p][1],p));
 for(const [index,n] of Object.keys(config.providers).entries()){
   const b=node("button",config.providers[n][0]+" ↗",()=>{select(n);post("provider "+index)});
   b.dataset.slot=n;b.title="Регистрация и создание API-ключа · "+config.providers[n][0];$("signups").append(b);
 }
 select(order[0]);post("ui-ready");txt("status",modeText());
 for(const [id,module] of Object.entries({chess:"chess_lib",see:"vision",backup:"tools"})){
  if(!config.modules[module]){$(id).disabled=true;$(id).title="Не установлено"}
 }
 progress=config.progress||{};
 busyModels(false);
 if(progress.state==="paused")txt("downloadLocalLabel","Продолжить загрузку");
 if((config.mode==="local"||config.mode==="hybrid")&&config.savedModel){
  const hybrid=config.mode==="hybrid";
  await startModel("saved");
  if(hybrid&&localReady)notice("Сейчас отвечаю локально. Чтобы использовать облачный резерв, выбери «Модели ИИ» → «Гибридный».");
 }else if(config.mode==="cloud"){
  const saved=order.filter(p=>config.states[p]==="Сохранён");
  if(saved.length){
   busyModels(true);txt("restoreMessage","Проверяю сохранённые ключи…");
   await Promise.all(saved.map(test));busyModels(false);
   if(saved.some(n=>config.states[n]==="OK"))await enter();
   else txt("restoreMessage","Облако недоступно. Запусти локальную модель или проверь ключи.");
  }
 }
})();
