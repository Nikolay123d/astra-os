/* Trusted local chat only. No path, URL, shell or page text is used to launch apps. */
(() => {
 "use strict";
 const titles={all:"Все",apps:"Приложения",games:"Игры",browsers:"Браузеры"};
 let apps=[],games=new Set(),browsers=new Set(),cs=new Set(),filter="all",dialog,query,list,total,filters;
 const clean=s=>String(s).toLowerCase().replace(/ё/g,"е").replace(/[\s._–—-]+/g," ").trim();
 const kind=s=>games.has(s)||cs.has(s)?"games":browsers.has(s)?"browsers":"apps";
 const aliases={
  "андроид студио":["android studio"],"андроид студия":["android studio"],"андроид студию":["android studio"],
  "android студио":["android studio"],"android студию":["android studio"],"android studio":["android studio"],
  "телеграм":["telegram","telegram desktop"],"телеграмм":["telegram","telegram desktop"],"тг":["telegram","telegram desktop"],
  "стим":["steam"],"дискорд":["discord"],"ватсап":["whatsapp"],"вайбер":["viber"],
  "блокнот":["notepad","windows notepad"],"калькулятор":["calc","calculator"],"пейнт":["paint","mspaint"],
  "ворд":["word","winword","microsoft word"],"эксель":["excel","microsoft excel"],"блендер":["blender"],
  "визуал студио код":["visual studio code","code"],"вс код":["visual studio code","code"],
  "дота":["dota 2"],"дота 2":["dota 2"],"кс 2":["counter strike 2"],"майнкрафт":["minecraft launcher","minecraft"]
 };
 function names(name){
   const key=clean(name),exact=apps.filter(x=>clean(x)===key);
   if(exact.length)return exact;
   if(/^(?:кс|cs|каэс|контр страйк|counter strike)(?: 1 6| один и шесть| один шесть)?$/.test(key))
     return apps.filter(x=>cs.has(x)||/^(counter strike|cs) 1 6(?: |$)/.test(clean(x)));
   const variants=aliases[key]||[];
   return apps.filter(x=>variants.includes(clean(x)));
 }
 function permitted(){
   if(!active||!full){notice("Чтобы открыть каталог и запускать приложения, включи «Полный доступ».");return false}
   if(!$("resume").hidden){notice("Верни управление Астре.");return false}
   return true;
 }
 function launch(name){
   if(!permitted()||!apps.includes(name))return;
   if(dialog?.open)dialog.close();
   post("program "+name);
 }
 function draw(){
   if(!dialog?.open)return;
   const q=clean(query.value),hits=new Set(names(q));
   const matched=apps.filter(s=>(filter==="all"||kind(s)===filter)&&(!q||hits.has(s)||clean(s).includes(q)));
   total.textContent=matched.length+" из "+apps.length;
   list.replaceChildren();
   for(const button of filters.children)button.setAttribute("aria-pressed",button.dataset.kind===filter?"true":"false");
   if(!matched.length)list.append(node("p",apps.length?"Нет совпадений. Попробуй другое название.":"Список пока пуст. Обнови каталог."));
   for(const type of ["apps","games","browsers"]){
     const rows=matched.filter(s=>kind(s)===type);
     if(!rows.length)continue;
     list.append(node("h4",titles[type]+" · "+rows.length));
     for(const name of rows){
       const row=node("button","",()=>launch(name));
       row.append(node("span",name),node("small","Открыть ↗"));list.append(row);
     }
   }
 }
 function create(){
   dialog=document.createElement("dialog");dialog.id="appCatalog";dialog.setAttribute("aria-label","Программы и игры");
   const head=node("header",""),foot=node("footer",""),close=node("button","Закрыть",()=>dialog.close());
   head.append(node("h2","Программы и игры"),close);
   query=document.createElement("input");query.type="search";query.placeholder="Поиск по названию";query.setAttribute("aria-label",query.placeholder);query.oninput=draw;
   list=node("section","");filters=node("nav","");total=node("span","");
   for(const [key,title] of Object.entries(titles)){
     const button=node("button",title,()=>{filter=key;draw()});button.dataset.kind=key;filters.append(button);
   }
   const refresh=node("button","Обновить список",()=>{if(permitted()){total.textContent="Проверяю…";post("refresh112")}});
   foot.append(total,refresh);
   dialog.append(head,node("p","Скажи «Астра, открой Блокнот» или выбери программу. Список хранится на этом ПК. Для запуска нужен полный доступ."),query,filters,list,foot);
   document.body.append(dialog);
 }
 function catalog(k="all",q=""){
   if(!permitted())return;
   if(web)browser(false);
   if(!dialog)create();
   filter=k;query.value=q;
   if(!dialog.open)dialog.showModal();
   draw();query.focus();post("catalog112");
 }
 function closeRoute(text){
   const p=text.toLowerCase().replace(/^(?:(?:привет|астра|astra|ну|пожалуйста|давай|можешь)[!,.: ]+)+/iu,"").replace(/(?:,? пожалуйста)?[.!? ]*$/u,"").trim();
   const m=p.match(/^(?:закрой|закрыть|заверши работу|выйди из|закрий|close|quit)\s+([^\r\n]{1,110})$/u);
   if(!m||/^(?:все|всё|окн[оа]$|эту |текущую |вкладк|чат|страниц|сайт|браузер|голос|микрофон|модел|режим|настройк|обучени|шахмат|видео|доступ|истори|каталог|вручную|диалог|меню|профил|tab|window|browser)/u.test(m[1]))return false;
   if(/(?:^| )(?:вкладк|вкладок|таб |страниц)/u.test(m[1]))return false;
   const raw=m[1].replace(/^(?:(?:это|эту|последнее|последнюю) )?(?:приложение|программу|игру|приложения|программы|игры|окно|app)(?: |$)/u,"").replace(/^[«"“]|[»"”]$/gu,"").trim();
   if(!permitted())return true;
   if(!raw){post("close118 @last");return true}
   if(/[\\/:?;&|<>\r\n]|\.\./u.test(raw)){notice("Назови только приложение из каталога.");return true}
   const hits=names(raw);
   if(hits.length!==1){notice(hits.length?"Есть несколько совпадений. Назови приложение точнее.":"Не нашла приложение в каталоге. Уточни название или обнови список.");return true}
   post("close118 "+hits[0]);return true;
 }
 function route(text){
   if(closeRoute(text))return true;
   const p=text.toLowerCase().replace(/^(?:(?:привет|астра|astra|ну|пожалуйста|давай|можешь)[!,.: ]+)+/iu,"").replace(/[.!? ]+$/,"").trim();
   if(/^(?:вернись |верни меня |перейди |назад )?в (?:основной )?чат$|^закрой браузер астры$/iu.test(p)){
      if(window.Browser112?.isDetached())post("window113 chat");
      window.Shell112.open("chat");return true;
   }
   if(/^(?:открой|запусти|покажи|разверни) (?:(?:отдельный|полноразмерный) браузер|(?:встроенный )?браузер(?: астры)? (?:в отдельном окне|отдельно)|отдельное окно браузера)$/iu.test(p)){
     if(permitted())post("window113 open");return true;
   }
   if(/^(?:открой|покажи) (?:историю (?:сайтов|браузера)|закладки(?: браузера)?)$/iu.test(p)){
     window.Shell112.open("browser");if(p.includes("историю"))window.Browser112.history();else window.Browser112.bookmarks();return true;
   }
   const request=p.match(/^(?:(?:покажи|выведи|открой|обнови|какие)(?: мне)? )?(?:список |каталог )?(?:установленные |установленных |есть |у меня |мои )?(программы|программ|приложения|приложений|игры|игр|программы и игры|браузеры|каталог приложений|каталог программ)(?: (?:установлены|на компьютере|на пк|у меня))*$/u);
   if(request){
     catalog(/^иг/.test(request[1])?"games":request[1]==="браузеры"?"browsers":"all");
     if(p.startsWith("обнови")&&permitted())post("refresh112");
     return true;
   }
   const match=p.match(/^(?:открой|открывай|запусти|запускай|включи|зайди в|open|start)(?: мне)? (?:(приложение|программу|игру) )?[«“"]?(.{1,90}?)["”»]?(?: на (?:пк|компьютере)|,? пожалуйста)?$/u);
   if(!match||/[\\/:?;&|<>\r\n]|\.\./.test(match[2]))return false;
   const q=match[2].trim(),hits=names(q).filter(s=>!match[1]||(match[1]==="игру"?kind(s)==="games":kind(s)!=="games"));
   if(!match[1]&&(!hits.length||hits.every(s=>kind(s)==="browsers")||/шахмат|вкладк|браузер|альбом|фото|квот|патрул|режим|память|опера|chrome|хром|opera|edge/.test(q)))return false;
   if(hits.length===1)launch(hits[0]);
   else catalog(match[1]==="игру"?"games":"all",q);
   return true;
 }
 function bounds(){
   const box=$("browserViewport")?.getBoundingClientRect();
   if(box?.width&&box.height&&innerWidth&&innerHeight){
     const x=Math.max(0,box.left/innerWidth),y=Math.max(0,box.top/innerHeight);
     post("viewport112 "+JSON.stringify([x,y,Math.min(1-x,box.width/innerWidth),Math.min(1-y,box.height/innerHeight)]));
   }else post("bounds 0 "+62/innerHeight);
 }
 function manual(event,command){
   if(!event?.isTrusted||!["click","submit","keydown"].includes(event.type)||!active)return false;
   if(command==="hide")post("hide");
   else{bounds();post("manual112 "+command)}
   return true;
 }
 window.AstraNative=Object.freeze({catalog,route,closeRoute,bounds,manual});
 if($("apps"))$("apps").onclick=()=>catalog();
 host.addEventListener("message",e=>{
   const i=e.data.indexOf(" "),tag=e.data.slice(0,i),value=e.data.slice(i+1);
   if(["games","browsers","cs16","catalog"].includes(tag)){
     const rows=JSON.parse(value);
     if(tag==="games")games=new Set(rows);
     if(tag==="browsers")browsers=new Set(rows);
     if(tag==="cs16")cs=new Set(rows);
     if(tag==="catalog"){
       apps=rows.filter(s=>typeof s==="string"&&!/[\\/:*?"&]|\.\.|^[-.]|\.exe$|\b(?:cmd|pwsh|python(?:w|\d+)?|node|wsl|wscript|cscript|mshta|bash|mmc|powershell|regsvr32|rundll32|ubuntu|debian|terminal|uninstaller)\b/i.test(s));
       draw();
     }
   }
   if((tag==="access"&&value==="off")||(tag==="control"&&value==="HANDOFF_TO_USER"))dialog?.close();
   if(tag==="window-state"){
     const button=document.querySelector('[data-native="maximize"]');
     if(button){button.title=value==="maximized"?"Восстановить":"Развернуть";button.setAttribute("aria-label",button.title);button.dataset.state=value}
   }
 });
 const target=$("browserViewport");
 if(target)new ResizeObserver(()=>{if(web)bounds()}).observe(target);
 window.addEventListener("resize",()=>{if(web)bounds()});
 const drag=document.querySelector('[data-native="drag"]');
 if(!drag||!document.querySelector('[data-native="close"]'))return;
 const control=e=>e.target.closest("button,a,input,select,textarea,[role=button],[contenteditable]");
 for(const button of document.querySelectorAll("[data-native]")){
   if(["minimize","maximize","close"].includes(button.dataset.native))button.addEventListener("click",()=>post("window112 "+button.dataset.native));
 }
 let start;
 drag.style.userSelect="none";
 drag.addEventListener("pointerdown",e=>{if(e.button===0&&!control(e)){start=[e.clientX,e.clientY];drag.setPointerCapture(e.pointerId)}});
 drag.addEventListener("pointermove",e=>{
   if(!start||!(e.buttons&1)||Math.hypot(start[0]-e.clientX,start[1]-e.clientY)<4)return;
   start=null;drag.releasePointerCapture(e.pointerId);post("window112 drag");
 });
 for(const evt of ["pointerup","pointercancel","lostpointercapture"])drag.addEventListener(evt,()=>start=null);
 drag.addEventListener("dblclick",e=>{if(!control(e))post("window112 maximize")});
 drag.addEventListener("contextmenu",e=>{if(!control(e)){e.preventDefault();post("window112 menu")}});
 window.addEventListener("keydown",e=>{
   if(e.altKey&&e.code==="Space"){e.preventDefault();post("window112 menu")}
 });
 post("window112 ready");
})();
