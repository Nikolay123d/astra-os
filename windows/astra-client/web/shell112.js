"use strict";
window.Shell112=(()=>{
 const icon=icon112;
 function paintButton(id,name,size=22){
  const el=$(id);el.insertAdjacentHTML("afterbegin",icon(name,size));if(el.title)el.setAttribute('aria-label',el.title);
 }
 const tabs={chat:"talk112",browser:"web",planner:"plan112",models:"models",memory:"memory",tools:"more112",settings:"prefs112"};
 const art={chat:6,browser:2,planner:7,models:8,memory:3,tools:5,settings:4};
 const root=$("chat"),pane=$("pane112"),portrait=$("portrait112");
 let view="chat",testing=false,startingTest=false,awake=null,entries=[],onlyNotes=false,scan=0,timer;
 // When a status row appears, keep the last line in view only if the
 // reader was already at the bottom. Never pull someone out of history.
 if(window.ResizeObserver){
  const log=$("messages");
  let height=0;
  new ResizeObserver(()=>{
   const next=log.clientHeight;
   if(next&&next<height&&log.scrollHeight-log.scrollTop<=height+1)log.scrollTop=log.scrollHeight;
   height=next;
  }).observe(log);
 }
 const choose=(ids,id)=>ids.forEach(x=>$(x).setAttribute("aria-pressed",x===id));
 for(const [k,id] of Object.entries(tabs)){
  paintButton(id,k==="tools"?"more":k,25);
  $(id).onclick=()=>open(k);
 }
 for(const [id,k] of Object.entries({new:"plus",brandSpark:"spark",submit:"send",patrol:"desk",voiceRow:"speaker",recents112:"history",attach112:"attach",mic:"mic",add112:"plus",detail112:"lock",micInfo:"info",sample112:"play",findModels112:"search",gguf112:"folder",advanced112:"lock"}))paintButton(id,k);
 paintButton("scene112","spark",36);paintButton("headStar","spark",34);
 for(const b of document.querySelectorAll(".brand button[data-native]"))b.innerHTML=icon(b.dataset.native,20);
 for(const b of document.querySelectorAll("#pane112>section>h1,#memoryView h1"))b.insertAdjacentHTML("afterbegin",icon("spark",43));
 for(const b of document.querySelectorAll(".find112"))b.insertAdjacentHTML("afterbegin",icon("search",27));
 for(const [i,b] of Array.from($("toolGrid").children).entries()){
   const pic=node("span","");pic.className="toolArt";
   pic.style.backgroundPosition=(-(i%2?595:275))+"px -"+[235,405,577][i>>1]+"px";b.prepend(pic);
 }
 const extras=$("extras112");const x=node("button","",()=>{extras.classList.toggle("expanded");x.innerHTML=icon(extras.classList.contains("expanded")?"close":"more",24)});
 x.title="Программы и игры, квоты, обучение и копия профиля";x.id="extrasLauncher";x.innerHTML=icon("more",24);$("toolsView").prepend(x);
 extras.before(node("p",""));const none=extras.previousSibling;
 $("toolQuery").oninput=()=>{
   extras.classList.remove("expanded");x.innerHTML=icon("more",24);const q=$("toolQuery").value.toLowerCase().trim();let count=0;
   for(const b of document.querySelectorAll("#toolGrid button,#extras112 button")){
     b.hidden=!b.textContent.toLowerCase().includes(q);if(!b.hidden)count++;
   }
   none.textContent=count?"":"Такого инструмента нет.";
 };
 const show3D=()=>{root.classList.toggle("live112",localStorage.getItem("astra.3d")!=="no");if(root.classList.contains("live112"))loadScene112();$("scene112").setAttribute("aria-pressed",root.classList.contains("live112"));place()};
 $("scene112").onclick=()=>{localStorage.setItem("astra.3d",root.classList.contains("live112")?"no":"yes");show3D()};
 function welcome(empty){
   empty.innerHTML='<div class="star112"><svg viewBox="0 0 300 210"><defs><linearGradient id="stone112" x2="1" y2="1"><stop stop-color="#f6fffe"/><stop offset=".45" stop-color="#45ffe3"/><stop offset=".6" stop-color="#06978d"/><stop offset="1" stop-color="#bbfff4"/></linearGradient><linearGradient id="trace112"><stop stop-color="#b797ff"/><stop offset=".4" stop-color="#7654ff" stop-opacity=".2"/><stop offset="1" stop-color="#81ffef"/></linearGradient></defs><g transform="rotate(-20 150 110)"><ellipse rx="140" ry="33" cx="150" cy="110" fill="none" stroke="url(#trace112)" stroke-width="2"/></g><g stroke="#cdfff3" stroke-width="1.5" fill="url(#stone112)"><path d="M150 14Q163 90 233 100Q163 112 150 189Q137 112 67 100Q137 90 150 14Z"/><path d="M150 14 150 100 67 100Q137 90 150 14M233 100 150 100 150 189Q163 112 233 100" fill="#c6fff7" opacity=".58"/></g><path fill="#adffef" d="M72 30q2 12 11 13-9 2-11 13-1-11-10-13 9-1 10-13M226 142q1 7 9 10-8 1-9 10-1-8-8-10 7-1 8-10"/></svg></div><h2>Привет!</h2><p>С чего начнём?</p>';
   const quick=node("div","");quick.id="quick112";
   for(const [k,label,fn] of [["browser","Открыть браузер",()=>open("browser")],["planner","Составить план",()=>open("planner")],["bell","Напомнить",()=>{open("planner");$("plNew")?.click()}]]){
    const b=node("button",label,fn);b.insertAdjacentHTML("afterbegin",icon(k,22));quick.append(b)
   }
   empty.append(quick);
   rpc("memory").then(r=>{
    const name=r.enabled&&r.items?.find(x=>x.kind==="Имя")?.text.replace(/^(?:меня зовут|зови меня|обращайся ко мне(?: как)?|мене звати|my name is|call me) +/i,"");
    const display=window.astraDisplayName?.()||(name&&name.length<32?name:"");empty.querySelector("h2").textContent=display?"Привет, "+display+"!":"Привет! Я Астра.";
    if(r.name)txt("actorName",r.name.split(" ")[0].slice(0,16));
   });
 }
 function title(row){
   txt("title112",row?.title||"");$("headStar").hidden=!row;$("recentBox").hidden=true;
 }
 function illustrate(el,m){
   const last=$("messages").lastElementChild;
   if(last?.classList.contains("user")&&/праг[аеуи]/i.test(last.textContent)&&/карлов мост/i.test(m.text)){
     const photo=node("div","");photo.className="praha112";photo.role="img";photo.ariaLabel="Карлов мост в Праге • иллюстрация";
     el.append(photo);
   }
 }
 function reveal(){
  open("chat");show3D();AstraTour.offer();
  const local=["commands","local"].includes(config.mode);
  $("active").hidden=local;$("modelChoice112").hidden=!local;
  $("modelChoice112").firstElementChild.textContent=config.mode==="local"?(config.localName||"Локально"):"Выбрать модель";
 }
 function open(k,live=false){
   if(!(k in tabs))return;
   if(view==="models"&&k!=="models"){++scan;clearServices125()}
   if(view==="browser"&&k!=="browser")window.Browser112.close();
   if(view==="planner"&&k!=="planner")window.AstraPlanner.close();
   if(view==="settings"&&k!=="settings")endTest();
   // Keep the live regions in the conversation layout while chat is visible.
   // Other views (including the planner) use their own notification placement.
   if(k==="chat")$("messages").before($("notice"),$("reminder"));
   else if(view==="chat")pane.append($("reminder"),$("notice"));
   view=k;root.dataset.view=k;window.Aurora113?.scene(k);if(k==="settings")$("settingsView").scrollTop=0;
   for(const id of Object.keys(tabs)){
    $(id==="chat"?"conversation112":id+"View").hidden=k!==id;
    $(tabs[id]).classList.toggle("here112",k===id);
   }
   $("recentBox").hidden=true;portrait.style.backgroundImage='url("art'+art[k]+'.png")';
   $("notice").textContent="";
   switch(k){
    case "browser":window.Browser112.open(live);break;
    case "planner":window.AstraPlanner.open();break;
    case "settings":settings("audio112");break;
    case "models":machines(false);break;
    case "memory":onlyNotes=false;$("find112").value="";memory();break;
    case "tools":$("toolQuery").value="";$("toolQuery").oninput();break;
    case "chat":$("draft").focus();$("messages").scrollTop=$("messages").scrollHeight;break;
   }
   place();
 }
 const origNew=$("new").onclick;
 $("new").onclick=()=>{open("chat");origNew()};
 $("closeweb").onclick=()=>open("chat");
 $("recents112").onclick=()=>{$("recentBox").hidden=!$("recentBox").hidden};
 $("recents112").setAttribute("aria-label","История");
 const pick=node("button","",()=>open("models"));pick.type="button";pick.id="modelChoice112";pick.title="Выбрать модель на ПК или подключить облачный API";
 pick.innerHTML="<span></span>"+icon("chevron-right",15);$("active").before(pick);
 $("nav112").appendChild($("prefs112"));
 $("adapter111").remove();$("control112").prepend(adapter111);
 $("see").addEventListener("click",()=>{if(!full)access()});
 function access(){open("settings");settings("permission112")}
 function edit(entry={}){
   const box=modal(entry.id?"Изменить запись":"Новая запись");
   const title=node("input",""),body=node("textarea",""),msg=node("p","");
   title.placeholder="Тема";title.value=entry.kind||"Заметка";title.maxLength=40;
   body.rows=5;body.maxLength=600;body.placeholder="Что запомнить?";body.value=entry.text||"";
   const save=node("button","Сохранить на этом ПК",async()=>{
    save.disabled=true;
    const r=await rpc("memory",{note:{id:entry.id||"",kind:title.value.trim(),text:body.value.trim()}});
    if(r.error){msg.textContent=r.error;save.disabled=false;return}
    $("modal").close();if(view==="memory")memory();
   });save.className="primary";
   box.append(title,body,node("p","Только на этом компьютере. Пароли и ключи сюда не добавляй."),msg,save);
   body.focus();
 }
 function draw(){
  const q=$("find112").value.trim().toLowerCase(),list=$("records112");
  list.replaceChildren();
  for(const entry of entries){
    if(onlyNotes&&entry.kind!=="Заметка"||!(entry.text+" "+entry.kind).toLowerCase().includes(q))continue;
    const row=node("div",""),info=node("div","");
    row.className="record112";row.innerHTML=icon(/имя|общение|подробность/i.test(entry.kind)?"chat":/путеш/i.test(entry.kind)?"pin":"star",40);
    info.append(node("strong",entry.kind),node("p",entry.text));info.title=entry.text;row.append(info);
    for(const [k,label,fn] of [["edit","Изменить",()=>edit(entry)],["more","Подробнее",()=>{
      const box=modal(entry.kind);box.append(node("p",entry.text),node("small",entry.private===false?"Доступно для облачного контекста":"Только на этом ПК"),node("button","Удалить",async()=>{
       if(!confirm("Удалить запись?"))return;
       $("modal").close();await memory({remove:entry.id});
      }));
    }]]){
     const b=node("button","",fn);b.title=label;b.innerHTML=icon(k,24);row.append(b);
    }
    list.append(row)
  }
  if(!list.children.length)list.append(node("p",q?"Совпадений нет.":onlyNotes?"Добавь первую заметку.":"Здесь появятся твои записи. Чтобы я запомнила предпочтение, скажи «Запомни, что я люблю пешие прогулки»."));
 }
 async function memory(data={}){
   const r=await rpc("memory",data);
   if(r.error){notice(r.error);return}
   $("remember112").checked=r.enabled;entries=(r.items||[]).slice().reverse();draw();
 }
 $("find112").oninput=draw;$("remember112").onchange=()=>memory({enabled:$("remember112").checked});
 $("add112").onclick=()=>edit(onlyNotes?{}:{kind:"Общение"});
 $("detail112").onclick=()=>openProfile("memoryTab");
 $("profileDialog").addEventListener("close",()=>{if(view==="memory")memory();if(view==="settings")settings("persona112")});
 $("notes112").onclick=()=>{open("memory");onlyNotes=true;draw()};
 $("album112").onclick=$("photos112").onclick=()=>openProfile("galleryTab");
 $("editBio112").onclick=()=>openProfile();
 $("catalog112").onclick=()=>window.AstraNative.catalog();
 $("credits112").onclick=()=>$("credits").click();
 $("timer112").onclick=()=>{
   const box=modal("Таймер"),min=node("input",""),label=node("input",""),msg=node("p","");
   min.type="number";min.min=1;min.max=1440;min.value=5;label.placeholder="Например, заварить чай";
   box.append(node("label","Через сколько минут?"),min,label,msg,node("button","Запустить",async()=>{
     if(!min.reportValidity()||!min.valueAsNumber)return;
     const r=await rpc("chat",{sid,text:"Напомни через "+min.value+" минут "+(label.value.trim()||"Таймер")});
     if(!r.session){msg.textContent=r.error||"Не удалось создать напоминание.";return}
     sid=r.session.id;sessions=[r.session,...sessions.filter(s=>s.id!==sid)];render();
     $("modal").close();open("planner");
   }));
 };
 $("files112").onclick=$("attach112").onclick=()=>$("file112").click();
 $("file112").onchange=async()=>{
  const f=$("file112").files[0];$("file112").value="";
  if(!f)return;if(f.size>1000000||!/\.(txt|md|log|csv|json)$/i.test(f.name))return notice("Выбери текстовый файл до 1 МБ.");
  const box=modal(f.name),t=await f.text();
  box.append(node("pre",t),node("button","Вставить в черновик",()=>{
    if(t.length>8000)return alert("Вставь в чат нужный фрагмент вручную.");
    $("modal").close();open("chat");$("draft").value+=t;
  }));
 };
 function card(list,index,name,description,label,fn,selected=false){
  const row=node("div",""),info=node("div",""),cube=node("span","");
  cube.className="cube112";cube.style.backgroundPosition="-284px -"+[255,380,501][index%3]+"px";
  row.className="machine112"+(selected?" selected112":"");info.append(node("strong",name),node("small",description));row.title=name;
  row.append(cube,info,node("button",label,fn));list.append(row);
 }
 const modelState=node("small","");
 modelState.id="modelState1223";modelState.setAttribute("role","status");
 $("modelsView").querySelector(".tabs112").after(modelState);
 const imageTab=node("button","Генерация картинок");
 imageTab.id="imagesTab125";imageTab.type="button";
 $("inCloud112").after(imageTab);
 const searchKeys=node("div",""),imageKeys=node("div","");
 searchKeys.id="searchKeys125";imageKeys.id="imageKeys125";
 searchKeys.hidden=imageKeys.hidden=true;
 $("slots112").before(searchKeys);$("providers112").after(imageKeys);
 let serviceBusy=false;
 function clearServices125(){
   for(const area of [imageKeys,searchKeys]){
     for(const input of area.querySelectorAll("input"))input.value="";
     area.replaceChildren();area.hidden=true;
   }
 }
 function lockServices125(){
   for(const area of [imageKeys,searchKeys]){
     for(const button of area.querySelectorAll("button")){
       button.disabled=serviceBusy||button.dataset.op!=="open"&&(working||connecting);
     }
   }
 }
 async function services125(kind,seq,gesture){
   // A programmatic tour or a voice route may show a panel. Only a local
   // gesture can inspect configured slots or initiate a credentials request.
   if(!gesture?.isTrusted||view!=="models")return;
   const area=kind==="image"?imageKeys:searchKeys;
   const legal=node("small",kind==="image"?
     "Запрос получат подключённые сервисы по очереди до первого успешного ответа. Каждая попытка может расходовать квоту. Проверь условия и тарифы сервисов.":
     "Поисковые запросы получают подключённые сервисы. Поиск и проверка ключа могут расходовать квоту. Проверь условия сервиса и свой тариф.");
   const list=node("div",""),feedback=node("div","Читаю настройки…");
   list.className="serviceList125";feedback.setAttribute("role","status");
   area.hidden=false;area.replaceChildren(legal,feedback,list);
   const current=()=>view==="models"&&seq===scan&&area.isConnected&&!area.hidden;
   const cards=new Map();
   function field(label,limit){
     const input=node("input","");
     input.type="password";input.autocomplete="off";input.spellcheck=false;input.maxLength=limit;
     input.placeholder=label;input.setAttribute("aria-label",label);return input;
   }
   function build(slot,meta){
     const anonymous=slot==="horde_anon_image";
     const row=node("div",""),head=node("div",""),status=node("span","");
     row.className="serviceCard125";row.dataset.service=slot;
     head.className="serviceHead125";
     const title=kind==="search"?"Поиск · "+meta.name:meta.name;
     head.append(node("strong",title),status);row.append(head);
     const note=[kind==="image"?meta.model:"",meta.quota].filter(Boolean).join(" · ");
     if(note)row.append(node("small",note));
     const form=node("div",""),key=field("API-ключ · "+meta.name,1024);
     form.className="serviceFields125";
     const account=meta.account?field("Account ID · "+meta.name,96):null;
     if(slot==="cf_image"&&account){
       account.placeholder="1 · Account ID · 32 символа";
       key.placeholder="2 · API Token · cfut_… / cfat_…";
       const hint=node("small","В адресе кабинета Account ID стоит сразу после dash.cloudflare.com/. Вставляй только 32 знака, без ссылки. Не используй Zone ID или User ID.");
       row.append(hint);
     }
     if(account)form.append(account);form.append(key);if(!anonymous)row.append(form);
     const bar=node("div",""),result=node("div","");
     result.className="serviceResult125";result.setAttribute("role","status");
     bar.className="serviceActions125";
     function operation(action,label){
       const button=node("button",label,async event=>{
         if(!event.isTrusted||serviceBusy||button.disabled||!current())return;
         if(action!=="open"&&(working||connecting))return;
         const payload={action,slot};
         if(action==="check"&&anonymous){
           if(!confirm("AI Horde без регистрации передаст запрос добровольцу, в том числе при автоматическом переключении сервисов. Задания публичные. Описание и результат могут увидеть другие люди. Приоритет низкий. Не добавляй личные данные. Разрешить передачу и включить этот режим?")){
             result.textContent="Подключение отменено. Запрос не отправляла.";return;
           }
           payload.volunteerConsent=true;
         }else if(action==="check"){
           payload.key=key.value.trim();payload.account=account?.value.trim()||"";
           if(!payload.key||account&&!payload.account){
             result.textContent=!payload.key?"Введи API-ключ.":"Введи идентификатор аккаунта.";
             (!payload.key?key:account).focus();return;
           }
           if(slot==="horde_image"){
             if(!confirm("AI Horde передаёт описание изображения компьютеру добровольца, в том числе при автоматическом переключении сервисов. Не добавляй личные данные. Разрешить такую передачу и подключить AI Horde?")){
               result.textContent="Подключение отменено. Ключ не отправляла.";return;
             }
             payload.volunteerConsent=true;
           }
           key.value="";if(account)account.value="";
         }
         if(action==="remove"&&!confirm(anonymous?"Отключить AI Horde без регистрации?":"Удалить ключ "+meta.name+" с этого компьютера?"))return;
         serviceBusy=true;lockServices125();
         result.textContent=action==="check"?(anonymous?"Проверяю доступность AI Horde… До 40 с.":slot==="cf_image"?"Проверяю токен и каталог Workers AI… До 24 с.":["hf_image","horde_image"].includes(slot)?"Проверяю ключ… До 40 с с учётом повторного соединения.":"Проверяю ключ…"):"Выполняю…";
         try{
           const reply=await rpc("keys125",payload);
           if(!current())return;
           let text=reply.message||reply.error||(reply.ok?"Готово.":"Не удалось выполнить действие.");
           for(const secret of [payload.key,payload.account])if(secret)text=text.replaceAll(secret,"•••");
           result.textContent=text;
           if(!reply.ok){
             if(action==="check"&&["cf_image","horde_image","hf_image","horde_anon_image"].includes(slot)){
               await refresh();
               if(!current())return;
               const failure=window.Resources125?.status(reply.reason)||"Проверка не завершена";
               status.textContent=(remove.hidden||anonymous?"":"Проверка замены · ")+failure+(reply.http?" · HTTP "+reply.http:"");
               if(!remove.hidden&&!anonymous)result.textContent+=" Сохранённый ключ не заменён.";
               result.scrollIntoView({block:"nearest"});
             }
             return;
           }
           if(action==="open")return;
           if(action==="check"&&kind==="image")result.textContent+=" Попробуй в чате «Сгенерируй картинку северного сияния над озером».";
           if(action==="remove"){key.value="";if(account)account.value=""}
           await refresh();
         }catch{if(current())result.textContent="Не получила подтверждение. Проверь состояние сервиса."}
         finally{serviceBusy=false;lockServices125()}
       });
       button.type="button";button.dataset.op=action;bar.append(button);return button;
     }
     operation("check",anonymous?"Включить без регистрации":"Проверить и подключить");
     const openKey=operation("open",anonymous?"Условия сервиса ↗":"Получить ключ ↗");openKey.title=meta.url||meta.name;
     const prefer=operation("prefer","Сделать первым"),remove=operation("remove",anonymous?"Отключить":"Удалить");
     row.append(bar,result);
     return {row,status,prefer,remove};
   }
   async function refresh(){
     const reply=await rpc("keys125",{action:"status"});
     if(!current())return;
     if(!reply.providers){feedback.textContent="Не удалось прочитать состояние сервисов.";return}
     const names=Object.keys(reply.providers).filter(s=>reply.providers[s]?.kind===kind);
     if(kind==="image"){
       const tier=s=>s==="horde_anon_image"?0:s==="horde_image"?1:s==="hf_image"?3:2;
       names.sort((a,b)=>tier(a)-tier(b));
     }
     const rank=((kind==="search"?reply.searchOrder:reply.order)||[]).filter(s=>names.includes(s)&&reply.providers[s].connected);
     const ordered=Array.from(new Set([...rank,...names]));
     feedback.textContent=ordered.length?"":"Для этой версии нет доступных сервисов.";
     if(kind==="image"&&names.length===5&&names.includes("horde_anon_image")&&names.includes("horde_image"))
       feedback.textContent="4 поставщика · 5 способов подключения. AI Horde доступен с ключом или без регистрации.";
     for(const slot of ordered){
       const meta=reply.providers[slot],n=rank.indexOf(slot);
       if(!cards.has(slot))cards.set(slot,build(slot,meta));
       const {row,status,prefer,remove}=cards.get(slot);
       row.classList.toggle("connected125",!!meta.connected&&(!meta.status||meta.status==="active"));
       const state=({active:"Подключён",quota_exhausted:"Квота исчерпана",invalid_key:"Ключ не принят",rate_limited:"Лимит запросов",disabled:"Отключён"})[meta.status];
       const reason=meta.reason&&window.Resources125?.status(meta.reason);
       status.textContent=(reason||(!meta.connected&&meta.status==="disabled"?(slot==="horde_anon_image"?"По выбору":"Ключ не задан"):state)||(meta.connected?"Подключён":"Не подключён"))+(n>=0?" · №"+(n+1):"");
       remove.hidden=!meta.connected;prefer.hidden=n<=0;
       list.append(row);
     }
     lockServices125();
   }
   try{await refresh()}catch{if(current())feedback.textContent="Не удалось прочитать состояние сервисов."}
 }
 function syncModels(){
  const warm=startupJobs119.has("model");
  modelState.textContent=working?"Сменить модель можно после ответа или остановки.":connecting?"Идёт подключение модели.":warm?startupJobs119.get("model")+"…":"";
  modelState.hidden=!modelState.textContent;
  for(const button of $("machines112").querySelectorAll("button"))button.disabled=working||connecting||warm;
  for(const id of ["gguf112","findModels112","hybrid112"])$(id).disabled=working||connecting||warm;
  $("connect112").disabled=working||connecting;
  $("advanced112").disabled=working||warm;
  $("advanced112").lastChild.textContent=connecting?"Показать ход подключения":"Локальный чат работает без интернета.";
  lockServices125();
 }
 async function machines(cloud,event){
  const seq=++scan;
  clearServices125();
  syncModels();
  choose(["onPC112","inCloud112","imagesTab125"],cloud?"inCloud112":"onPC112");
  $("chooseLocal112").hidden=cloud;$("providers112").hidden=!cloud;
  if(cloud){
   const list=$("slots112");list.replaceChildren();
   for(const [i,n] of Object.keys(config.providers).entries()){
    const b=node("button","Создать ключ ↗",e=>{if(e.isTrusted)post("provider "+i)}),row=node("div","");
    row.append(node("strong",config.providers[n][0]),node("small",config.states[n]||"Не задан"),b);list.append(row);
   }
   return services125("search",seq,event);
  }
  const list=$("machines112");list.replaceChildren();
  const base=localReady&&/qwen3[-\s]*1[.,]7/i.test(config.localName);
  card(list,0,"Qwen3 1.7B",base?"Локально · GGUF":"Для повседневных задач · 1,83 ГБ",base?"✓ Активна":progress.state==="paused"?"Продолжить":"Скачать ↓",()=>base?showModels():startModel(),base);
  syncModels();
  if(window.AstraTour?.active)return;
  const r=await rpc("models");if(seq!==scan)return;
  let i=1;
  for(const m of r.models||[]){
   if(base&&m.name===config.localName)continue;
   const current=localReady&&m.name===config.localName;
   card(list,i++,m.name,[m.kind,m.size?bytes(m.size):"",m.status].filter(Boolean).join(" · "),current?"✓ Активна":m.compatible?"Выбрать":"Подробнее",()=>current||!m.compatible?showModels():startModel(m.id),current);
  }
  if(r.error)list.append(node("p",r.error));
  syncModels();
 }
 $("onPC112").onclick=()=>machines(false);$("inCloud112").onclick=e=>machines(true,e);
 imageTab.onclick=e=>{
   if(!e.isTrusted)return;
   const seq=++scan;
   clearServices125();
   choose(["onPC112","inCloud112","imagesTab125"],"imagesTab125");
   $("chooseLocal112").hidden=$("providers112").hidden=true;
   services125("image",seq,e);
 };
 $("connect112").onclick=()=>$("keys").click();$("hybrid112").onclick=()=>{showModels(false);if($("modelDialog").open&&!connecting)consentView(true)};
 $("advanced112").onclick=$("findModels112").onclick=()=>showModels();
 $("gguf112").onclick=()=>{showModels(false);if($("modelDialog").open)$("pickFile").click()};
 function feedback(t){txt("feedback112",t||"")}
 const floor=$("floor116"),cal=$("cal116");
 let sample=null,lastHeard="";
 const showFloor=()=>txt("floorLabel116",+floor.value?floor.value+"%":"Авто");
 floor.oninput=showFloor;
 floor.onchange=async()=>{
  if(!awake||testing)return;
  const r=await astraWake.configure({device:$("device112").value,threshold:+floor.value});
  if(r.error){floor.value=awake.threshold;showFloor();feedback(r.error)}
  else{awake.threshold=+floor.value;feedback(+floor.value?"Ниже этого уровня микрофон игнорирует звук.":"Порог подстраивается под шум автоматически.")}
 };
 cal.onclick=async()=>{
  if(!awake||testing||startingTest)return;
  sample={noise:[],phrases:[],since:0};lastHeard="";
  $("test112").click();
 };
 function calibrate(d){
  const c=sample;
  if(!c||!d.testing||d.mode==="off")return;
  if(!c.since)c.since=performance.now();
  if(d.error)return feedback(d.error);
  if(performance.now()-c.since<2200||c.noise.length<6){
   c.noise.push(d.level);feedback("Две секунды тишины, измеряю фоновый шум…");return;
  }
  const lines=["Привет, Астра","Открой браузер","Новая вкладка"];
  if(d.woken||d.phrase){
   const heard=[d.woken?"Привет, Астра":"",d.phrase].filter(Boolean).join(" ");
   if(heard!==lastHeard){c.phrases.push(heard);lastHeard=heard}
  }
  if(c.phrases.length<3){
   feedback((lastHeard?"Услышала «"+lastHeard+"». ":"")+"Скажи «"+lines[c.phrases.length]+"» · "+(c.phrases.length+1)+"/3");return
  }
  const noise=c.noise.sort((a,b)=>a-b)[Math.floor(c.noise.length*.75)];
  const suggestion=Math.min(90,noise+7);
  endTest().then(()=>feedback("Услышала «"+lastHeard+"». Фон "+noise+"%. Оставь «Авто» или поставь порог "+suggestion+"% вручную."));
 }
 async function endTest(){
  if(!testing)return;testing=false;sample=null;floor.disabled=cal.disabled=false;txt("test112","Начать тест");$("mic112").classList.remove("testing112");
  await astraWake.endTest();feedback("");
 }
 const revoke117=node("button","Отозвать доступ к микрофону");
 revoke117.id="revokeMic117";
 $("micInfo").after(revoke117);
 function showPermission117(granted,error){
  revoke117.hidden=!granted&&!error;
  revoke117.textContent=error?"Повторить отзыв доступа":"Отозвать доступ к микрофону";
  $("micInfo").textContent=error||(granted?
   "Доступ к микрофону сохранён. Остановка разговора не отменяет разрешение.":
   "Микрофон возле ввода принимает одну команду без приветствия. Для беседы нажми «Голосовой режим». Доступ запрошу один раз.");
 }
 window.addEventListener("astra-mic-permission",e=>showPermission117(e.detail.allowed,e.detail.error));
 revoke117.onclick=async()=>{
  revoke117.disabled=true;
  try{
   const r=await astraWake.revoke();
   if(testing)await endTest();
   $("wake112").checked=false;
   feedback(r.error||"Микрофон выключен. Для следующего разговора понадобится разрешение.");
  }finally{revoke117.disabled=false}
 };
 async function settings(tab){
   choose(["audio112","permission112","persona112"],tab);
   $("listen112").hidden=tab!=="audio112";$("control112").hidden=tab!=="permission112";$("traits112").hidden=tab!=="persona112";
   if(tab!=="audio112")endTest();
   if(tab==="persona112"){const r=await rpc("memory");txt("bio112",r.personality||r.error);return}
   if(tab!=="audio112")return;
   $("speaker112").replaceChildren(...Array.from($("speaker").options,o=>new Option(o.text,o.value)));
   $("speaker112").value=$("speaker").value;
   awake=await astraWake.settings();
   showPermission117(awake.consent,awake.permissionError);
   $("device112").replaceChildren(...awake.devices.map(d=>new Option(d.label,d.id)));
   floor.value=awake.threshold||0;showFloor();$("device112").value=awake.device;$("wake112").checked=awake.auto;
 }
 for(const t of ["audio112","permission112","persona112"])$(t).onclick=()=>settings(t);
 $("speaker112").onchange=()=>{$("speaker").value=$("speaker112").value;AstraVoice.save()};
 $("sample112").onclick=()=>$("testSpeech").click();
 paintButton("sound112","mic",72);
 for(const side of $("mic112").querySelectorAll("span"))for(let j=0;j<27;j++){
   const bar=node("b","");bar.style.height=(4+Math.exp(-Math.pow((j-18)/3,2))*94+Math.exp(-Math.pow((j-8)/3,2))*38+8*Math.sin(j/2))+"px";side.append(bar);
 }
 $("test112").onclick=$("sound112").onclick=async()=>{
  if(startingTest)return;
  if(testing)return endTest();
  if(!awake)return;
  testing=true;floor.disabled=cal.disabled=true;lastHeard="";txt("test112","Остановить тест");$("mic112").classList.add("testing112");
  // Switching from patrol to a trial emits a transient "off" before the test starts.
  startingTest=true;
  let x;
  try{x=await astraWake.test({device:$("device112").value,threshold:sample?0:awake.threshold,restore:true})}
  finally{startingTest=false}
  if(!x.ok||view!=="settings"){await endTest();feedback(x.error)}
 };
 $("device112").onchange=$("wake112").onchange=async(e)=>{
  await endTest();
  const opts={device:$("device112").value,auto:$("wake112").checked};if(e.target.id==="device112")opts.threshold=0;
  if(e.target.id==="wake112")opts.enabled=opts.auto;
  const x=await astraWake.configure(opts);
  feedback(x.error);settings("audio112");
 };
 const talk117=$("micBadge112"),talkLabel117=node("span","");
 talk117.innerHTML=icon("mic",22);
 talk117.append(talkLabel117);
 talk117.hidden=false;
 function showTalk117(mode,trial,manual=false){
  const active=mode==="talk"&&!trial&&!manual;
  const line=trial?"Проверка микрофона":active?"Остановить разговор":"Голосовой режим";
  if(talkLabel117.textContent===line&&talk117.dataset.mode===(manual?"manual":mode))return;
  talk117.disabled=trial;
  talk117.dataset.mode=trial?"test":manual?"manual":mode;
  talk117.setAttribute("aria-pressed",String(active));
  talk117.title=trial?"Заверши проверку в настройках":active?"Остановить разговор и выключить микрофон":mode==="patrol"?"Жду «Привет, Астра». Нажми для разговора без приветствия":"Начать разговор с Астрой";
  talkLabel117.textContent=line;
 }
 showTalk117("off",false);
 talk117.onclick=async()=>{
  if(talk117.disabled)return;
  talk117.disabled=true;
  try{await astraWake.listen(talk117.dataset.mode==="talk"?"off":"talk")}
  finally{talk117.disabled=talk117.dataset.mode==="test"}
 };
 window.addEventListener("astra-mic",({detail:d})=>{
  showTalk117(d.mode,d.testing,d.manual);
  if(testing&&!d.testing&&d.mode==="off"){if(!startingTest)endTest();return}if(testing){$("mic112").style.setProperty("--level",Math.max(.05,d.level/60));if(sample)calibrate(d);else{if(d.phrase||d.woken)lastHeard=d.phrase||"Привет, Астра";feedback(d.error||d.info||lastHeard||"Уровень "+d.level+"%")}}
 });
 $("commands112").onclick=()=>window.AstraTour.commands();
 $("guide112").onclick=$("again112").onclick=()=>window.AstraTour.offer(true);
 $("notice").onclick=()=>{if(!full&&/доступ/i.test($("notice").textContent))access();else notice("")};
 new MutationObserver(()=>{clearTimeout(timer);if(!working&&$("notice").textContent)timer=setTimeout(()=>{if(!working)notice("")},7500)}).observe($("notice"),{childList:true});
 return {open,reveal,welcome,title,illustrate,access,syncModels,get view(){return view}};
})();
