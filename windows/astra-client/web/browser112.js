/* Browser controls run only on the local, trusted shell. The live page is a separate HWND. */
(()=>{
 "use strict";
 const view=$("browserView"),bar=$("bar"),url=$("url"),go=$("go"),give=$("give"),resume=$("resume"),close=$("closeweb"),micButton=$("webmic");
 if(!view||!bar)return;
 const separate=document.documentElement.classList.contains("window113");
 let detached=false,dictating=false,loading113=false;
 function svg(name,size=20){
   const icon=window.icon112(name,size);
   if(typeof icon!=="string")return icon;
   const tmp=document.createElement("template");tmp.innerHTML=icon;
   const shape=tmp.content.firstElementChild;
   if(shape){shape.style.width=size+"px";shape.style.height=size+"px"}
   return tmp.content;
 }
 function icon(button,name,title,size){
   button.title=title;button.setAttribute("aria-label",title);button.type="button";button.replaceChildren(svg(name,size));return button;
 }
 function action(name,title,fn,size=20){
   return icon(node("button","",fn),name,title,size);
 }
 const tabs=node("div",""),nav=node("div",""),rail=node("div",""),group=node("div",""),home=node("div",""),stars=document.createElement("canvas");
 const viewport=document.createElement("div"),search=document.createElement("form"),address=document.createElement("input"),logo=node("div",""),links=node("div",""),foot=document.createElement("form"),ask=document.createElement("input"),status=node("div","");
 const tools=node("div",""),agent=node("span","");
 for(const [el,id] of [[tabs,"browserTabs"],[nav,"browserNav"],[rail,"browserRail"],[group,"browserAddress"],[home,"browserHome"],[viewport,"browserViewport"],[search,"browserSearch"],[logo,"browserLogo"],[links,"browserLinks"],[foot,"browserAsk"],[status,"browserAlert"],[tools,"browserTools"]])el.id=id;
 let live=false,current="",selected=0,labels=["Новая вкладка"],saved=[],recent=[];
 // Never save page text, query strings, cookies, fragments or sign-in routes.
 const BOOKS="astraBookmarks113",HISTORY="astraSites113";
 function cleanURL(text){
   try{
     const parsed=new URL(text);
     if(!/^https?:$/.test(parsed.protocol)||parsed.username||parsed.password||!parsed.hostname.includes(".")||parsed.hostname.endsWith(".local"))return "";
     const path=parsed.pathname;
     if(/password|auth|oauth|account|reset|verify|token|key|api|sso|sign.?in|log.?in|captcha|checkout|session|code|pin|otp|credential|payment|[0-9]{5,}|[\w-]{25,}/i.test(parsed.host+path))return parsed.origin+"/";
     return parsed.origin+path;
   }catch{return ""}
 }
 function records(key){
   try{
     let data=localStorage.getItem(key);
     if(!data&&key===BOOKS)data=localStorage.getItem("astraBookmarks112");
     return JSON.parse(data||"[]").map(x=>typeof x==="string"?{url:x}:x).filter(x=>x?.url&&cleanURL(x.url)===x.url)
       .map(x=>({url:x.url,label:String(x.label||new URL(x.url).hostname).slice(0,56),time:Number(x.time)||0})).slice(0,key===HISTORY?60:24);
   }catch{return []}
 }
 function read(){saved=records(BOOKS);recent=records(HISTORY)}
 read();
 function persist(key=BOOKS){
   try{localStorage.setItem(key,JSON.stringify(key===BOOKS?saved:recent))}catch{hint("Не удалось сохранить данные браузера.")}
   if(key===BOOKS){mark();shortcuts()}
 }
 function remember(){
   const url=cleanURL(current);
   if(!live||!url||recent[0]?.url===url)return;
   recent=[{url,label:new URL(url).hostname,time:Date.now()},...recent.filter(x=>x.url!==url)].slice(0,60);
   persist(HISTORY);
 }
 window.addEventListener("storage",e=>{if([BOOKS,HISTORY].includes(e.key)){read();mark();shortcuts()}});
 let timer;
 function hint(line){
   clearTimeout(timer);status.textContent=line;status.hidden=!line;
   if(line)timer=setTimeout(()=>status.hidden=true,5500);
 }
 function engine119(){
   try{return localStorage.getItem("astra.engine119")==="bing"?"bing":"google"}catch{return "google"}
 }
 function search119(){return engine119()==="bing"?"https://www.bing.com/search?q=":"https://www.google.com/search?q="}
 function endpoint(text){
   const q=text.trim();
   if(!q||q.length>2048)return "";
   const candidate=/^https?:\/\//i.test(q)?q:/^[\p{L}\d.-]+\.[\p{L}]{2,}(?:[\/?#][^\s]*)?$/u.test(q)?"https://"+q:"";
   if(!candidate)return /^(?:[a-z][\w+-]*:|[\\\/])/i.test(q)?"":search119()+encodeURIComponent(q);
   try{const u=new URL(candidate);return u.username||u.password||!/^https?:$/.test(u.protocol)?"":u.href}catch{return ""}
 }
 const back=action("back","Назад",e=>manual(e,"back")),forward=action("forward","Вперёд",e=>manual(e,"forward")),reload=action("reload","Обновить страницу",e=>manual(e,"reload"));
 const star=action("star","Добавить сайт в закладки",()=>{
   const value=currentSite();
   if(!value){address.focus();return}
   if(saved.some(x=>x.url===value))saved=saved.filter(x=>x.url!==value);
   else saved=[{url:value,label:new URL(value).hostname},...saved].slice(0,24);
   persist();hint(saved.some(x=>x.url===value)?"Сайт добавлен в закладки.":"Закладка удалена.");
 });
 function currentSite(){return cleanURL(current)}
 function mark(){const selected=saved.some(x=>x.url===currentSite());star.setAttribute("aria-pressed",String(selected));star.title=selected?"Удалить закладку":"Добавить сайт в закладки"}
 function surface(on){
   live=on;
   home.hidden=on;viewport.hidden=!on;
   view.classList.toggle("live112",on);
   star.disabled=!on;back.disabled=forward.disabled=true;reload.disabled=!on;
   control();if(on)AstraNative.bounds();
 }
 function manual(event,cmd){
   if(!event?.isTrusted)return;
   if(!live)surface(true);
   AstraNative.manual(event,cmd);
 }
 function navigate(event,text){
   const target=endpoint(text);
   if(!target){hint("Введи поисковый запрос или адрес HTTP / HTTPS.");return}
   manual(event,"show "+target);
 }
 function home112(){
   post("hide");surface(false);url.value="";drawTabs();address.focus();
 }
 function drawTabs(){
   rail.replaceChildren();
   const make=(label,id)=>{
     const row=node("div",""),btn=node("button","",e=>{
       if(id===-1)return address.focus();
       if(!live){manual(e,"show");if(id===selected)return}
       manual(e,"tab "+id);
     });
     btn.title=label;btn.append(svg("spark",19),node("span",label));
     if(id===(live?selected:-1))row.classList.add("current112");
     row.append(btn);
     if(id===-1||id===selected&&live)row.append(action("close","Закрыть вкладку",e=>{
       if(id===-1)close.click();
       else if(labels.length<=1)home112();
       else manual(e,"tab close");
     },16));
     rail.append(row);
   };
   // A real blank WebView tab uses the local start surface. Keep its siblings
   // selectable, without inventing a second blank tab for the start surface.
   if(!live&&current)make("Новая вкладка",-1);
   labels.forEach((name,id)=>!live&&!current&&id===selected?make("Новая вкладка",-1):make(name,id));
   const item=rail.querySelector(".current112");
   if(item)rail.scrollLeft=Math.max(0,item.offsetLeft-rail.offsetLeft);
 }
 function addTab(e){
   if(!live){
     if(!current){navigate(e,"https://www.google.com/");return}
     manual(e,"show");
   }
   manual(e,"tab new");
 }
 tabs.append(rail,action("plus","Новая вкладка",addTab));
 go.onclick=e=>navigate(e,url.value);icon(go,"search","Искать или перейти",19);
 url.placeholder="Поиск или адрес";url.type="text";url.autocomplete="off";url.spellcheck=false;
 url.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();navigate(e,url.value)}if(e.key==="Escape")url.value=current};
 url.onfocus=()=>url.select();url.onblur=()=>{if(!url.value&&live)url.value=current};
 group.append(go,url,star);
 function panel(title){
   if(live)home112();
   const d=document.createElement("dialog");d.className="browserLibrary";
   const heading=node("div","");heading.append(node("h3",title),action("close","Закрыть",()=>d.close()));
   d.append(heading);d.onclose=()=>d.remove();view.append(d);d.showModal();return d;
 }
 function edit(record=null){
   const d=panel(record?"Изменить закладку":"Добавить сайт");
   const form=document.createElement("form"),name=document.createElement("input"),entry=document.createElement("input");
   name.placeholder="Название";name.maxLength=56;name.value=record?.label||"";name.setAttribute("aria-label",name.placeholder);
   entry.placeholder="https://example.com";entry.required=true;entry.value=record?.url||"";entry.setAttribute("aria-label","Адрес сайта");
   const note=node("p","Сохраняю ссылки без параметров запроса и данных входа.");
   const save=node("button","Сохранить");save.type="submit";
   form.onsubmit=e=>{
     e.preventDefault();
     const raw=entry.value.trim(),url=cleanURL(/^https?:\/\//i.test(raw)?raw:"https://"+raw);
     if(!url||(!/^https?:\/\//i.test(raw)&&/^[^\/]*:/.test(raw))||/\s/.test(raw)){note.textContent="Проверь адрес сайта.";return}
     const label=name.value.trim()||new URL(url).hostname;
     saved=[{url,label},...saved.filter(x=>x!==record&&x.url!==url)].slice(0,24);persist();d.close();
   };
   form.append(name,entry,note,save);d.append(form);entry.focus();
 }
 function library(history){
   const d=panel(history?"История сайтов":"Закладки");
   const list=node("section","");
   function render(){
     list.replaceChildren();const group=history?recent:saved;
     if(!group.length)list.append(node("p",history?"Нет недавних сайтов.":"Сохрани сайт со звёздочкой в адресной строке."));
     for(const item of group){
       const row=node("div",""),open=node("button","",e=>{d.close();navigate(e,item.url)});
       open.append(node("strong",item.label),node("small",(history?new Date(item.time).toLocaleString("ru-RU")+" · ":"")+item.url));
       row.append(open);
       if(!history)row.append(action("edit","Изменить",()=>{d.close();edit(item)}));
       row.append(action("trash","Удалить",()=>{group.splice(group.indexOf(item),1);persist(history?HISTORY:BOOKS);render()}));
       list.append(row);
     }
   }
   const extra=history?node("button","Очистить список",()=>{recent=[];persist(HISTORY);render()}):node("button","Добавить сайт",()=>{d.close();edit()});
   d.append(list,extra);render();
 }
 const more=action("more","Закладки, история и браузеры",()=>{
   const d=panel("Браузер");
   function option(img,label,fn){const b=node("button","",()=>{d.close();fn()});b.append(svg(img),node("span",label));d.append(b)}
   option("star","Закладки",()=>library(false));option("history","История сайтов",()=>library(true));
   option("browser","Выбор браузера",()=>adapter111.click());
   const alt=engine119()==="google"?"Bing":"Google";
   option("search","Поиск через "+(alt==="Bing"?"Google":"Bing")+" · сменить на "+alt,()=>{
    try{localStorage.setItem("astra.engine119",alt.toLowerCase());hint("Следующий поиск пойдёт через "+alt+".")}
    catch{hint("Не удалось сохранить выбор поиска.")}
   });
   if(!separate)option("maximize","Открыть в отдельном окне",()=>post("window113 open"));
   option("chat","В чат",()=>close.click());
 });
 const start=action("spark","Стартовая страница",home112,22);
 const expand=action("maximize","Отдельное окно",()=>post("window113 open"));
 nav.append(back,forward,reload,group,start,...(separate?[]:[expand]),more);
 rail.setAttribute("aria-label","Вкладки браузера");
 logo.append(svg("spark",65),node("strong","ASTRA"));
 address.placeholder=separate?"Найти в интернете":"Введите запрос или адрес";address.setAttribute("aria-label",address.placeholder);address.autocomplete="off";
 const searchButton=action("search","Найти",null,28);searchButton.type="submit";
 icon(micButton,"mic","Продиктовать поисковый запрос",25);
 micButton.onclick=e=>{
   if(!e.isTrusted||dictating)return;
   dictating=true;hint("Продиктуй запрос. Для поиска нажми Enter.");post("window113 dictate");
   setTimeout(()=>{dictating=false},20000);
 };
 search.append(searchButton,address,micButton);
 search.onsubmit=e=>{e.preventDefault();navigate(e,address.value)};
 function shortcuts(){
   links.replaceChildren();
   const defaults=[
    ["YouTube","https://www.youtube.com/",'<rect x="1" y="6" width="38" height="28" rx="8" fill="#ff1525"/><path d="M17 13v14l11-7z" fill="#fff"/>'],
    ["ВКонтакте","https://vk.com/",'<rect x="2" y="2" width="36" height="36" rx="10" fill="#168bf9"/><path d="M6 12h5q1 10 7 11V12h4v6q5-1 7-6h5q-2 6-7 8 5 2 7 9h-5q-2-6-7-7v7Q8 30 6 12" fill="white"/>'],
    ["Telegram","https://web.telegram.org/",'<circle fill="#179fe4" cx="20" cy="20" r="19"/><path d="M7 19 32 9 28 31 16 24 26 15 13 22Z" fill="#fff"/>'],
    ["GitHub","https://github.com/",'<circle fill="#f3f8ff" cx="20" cy="20" r="19"/><path fill="#081529" d="M9 10Q8 12 10 16C6 21 9 27 16 28L15 30Q12 31 10 28L7 27 11 32 15 33V39H25V31L23 28Q35 26 30 16L31 10 25 13Q20 11 15 13Z"/>']
   ];
   for(const [name,target,d] of defaults){
     const shortcut=node("button","",e=>navigate(e,target));shortcut.title=name;shortcut.setAttribute("aria-label",name);
     shortcut.innerHTML='<svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">'+d+'</svg>';links.append(shortcut);
   }
   links.append(action("plus","Добавить сайт",()=>edit(),28));
   if(saved.length){
     const custom=node("div","");
     for(const link of saved){
       const button=node("button",link.label,e=>navigate(e,link.url));button.title=link.url;custom.append(button);
     }
     links.append(custom);
   }
 }
 shortcuts();stars.setAttribute("aria-hidden","true");home.append(stars,logo,search,links);
 ask.placeholder="Спросить Астру…";ask.setAttribute("aria-label",ask.placeholder);ask.autocomplete="off";
 const send=action("send","Отправить Астре",null,24);send.type="submit";
 foot.append(svg("spark",23),ask,send);
 function askAstra(text,fromWindow=false){
   if(!text)return;
   if(separate){post("window113 ask "+text);ask.value="";return}
   if(working||browserBusy111){hint("Заверши текущую задачу и повтори вопрос.");return}
   const draft=$("draft").value;$("draft").value=text;$("send").requestSubmit();
   if(!$("draft").value){
     ask.value="";
     if(!browserBusy111&&working){
       if(fromWindow)post("window113 chat");
       window.Shell112.open("chat");
     }
   }
   $("draft").value=draft;
 }
 foot.onsubmit=e=>{
   e.preventDefault();askAstra(ask.value.trim());
 };
 icon(close,"close","Закрыть браузер и вернуться в чат",17);
 if(separate){
   const caption=$("caption113");
   caption.querySelector(".space113").append(tabs);
   close.replaceChildren(svg("chat",21),node("span","В чат"));
   give.replaceChildren(svg("lock",19),node("span","Ручной вход"));
   nav.append(close,give,resume);tools.append(agent,barStatus111);
 }else tools.append(agent,barStatus111,give,resume,close);
 bar.replaceChildren(tabs,nav,tools);status.hidden=true;view.replaceChildren(bar,home,viewport,status,foot);
 if(separate)$("caption113").querySelector(".space113").append(tabs);
 // The native layout is measured relative to this rectangle on every resize.
 new ResizeObserver(()=>{if(web&&live)AstraNative.bounds()}).observe(viewport);
 function control(){
   agent.textContent=!full?"Только ручное управление":resume.hidden?"Управляет Астра":"Управляешь ты";
   resume.disabled=!full;resume.title=full?"Вернуть управление Астре":"Сначала включи полный доступ";
   give.disabled=false;tools.hidden=separate?barStatus111.hidden:!live;
 }
 host.addEventListener("message",e=>{
   const i=e.data.indexOf(" "),tag=e.data.slice(0,i),value=e.data.slice(i+1);
   if(tag==="dictated113"&&dictating){
     dictating=false;
     if(value){address.value=value;address.focus();hint("Проверь запрос и нажми Enter.")}
     else hint("Диктовка отменена или запрос не распознан.");
   }
   if(tag==="window113"&&!separate){
     detached=value==="opened";
     if(value==="chat"||value==="adapters"){
       window.Shell112.open("chat");
       if(value==="adapters")adapter111.click();
     }
   }
   if(tag==="ask113"&&!separate)askAstra(value,true);
   if(tag==="tabs"){
     const parts=value.replace(/Новая вкладка/g,"Новая\u00a0вкладка").split(" ");
     selected=+parts.shift();labels=parts;drawTabs();
   }
   if(tag==="start112"&&web){current="";url.value="";surface(false);drawTabs();address.focus()}
   if(tag==="url"){current=value;mark();if(!live)url.value="";else if(document.activeElement!==url)url.value=value;if(!loading113)remember()}
   if(tag==="nav"){
     back.disabled=value[0]!=="1";forward.disabled=value[1]!=="1";reload.disabled=false;
     loading113=value[2]==="1";
     icon(reload,value[2]==="1"?"close":"reload",value[2]==="1"?"Остановить загрузку":"Обновить страницу",20);
   }
   if(["control","access","nav","url"].includes(tag))control();
   if(tag==="control"&&value==="HANDOFF_TO_USER"&&!live){
     address.focus();hint("Управляешь ты. Введи адрес сайта и выполни вход вручную.");
   }
   if(web&&["error","appstatus"].includes(tag))hint(value);
 });
 // Use the packaged wallpaper. The CSS background also works offline.
 stars.remove();
 function open(on=false){
   if(typeof target111!=="undefined")target111="webview";
   web=true;bar.hidden=false;surface(on);control();drawTabs();
   if(on){url.value=current;AstraNative.bounds()}
   else{url.value="";post("hide");address.focus()}
 }
 function leave(){web=false;bar.hidden=true;post("hide");surface(false)}
 window.addEventListener("keydown",event=>{
   if(!web||!event.ctrlKey||event.altKey||document.querySelector("dialog[open]"))return;
   switch(event.code){
    case "KeyL": url.focus();url.select();break;
    case "KeyT": addTab(event);break;
    case "KeyH": library(true);break;
    case "KeyD": if(live)star.click();else library(false);break;
    default:return;
   }
   event.preventDefault();
 });
 window.Browser112=Object.freeze({engine119,open,close:leave,isDetached:()=>detached,history:()=>library(true),bookmarks:()=>library(false)});
})();
