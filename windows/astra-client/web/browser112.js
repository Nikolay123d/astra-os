/* Browser controls run only on the local, trusted shell. The live page is a separate HWND. */
(()=>{
 "use strict";
 const view=$("browserView"),bar=$("bar"),url=$("url"),go=$("go"),give=$("give"),resume=$("resume"),close=$("closeweb"),micButton=$("webmic");
 if(!view||!bar)return;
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
 let live=false,current="",selected=0,labels=["Новая вкладка"],saved=[];
 try{saved=JSON.parse(localStorage.getItem("astraBookmarks112")||"[]").filter(x=>typeof x==="string"&&/^https?:\/\/[^/]+\/$/i.test(x)).slice(0,8)}catch{}
 function persist(){try{localStorage.setItem("astraBookmarks112",JSON.stringify(saved))}catch{hint("Не удалось сохранить закладки.")}}
 let timer;
 function hint(line){
   clearTimeout(timer);status.textContent=line;status.hidden=!line;
   if(line)timer=setTimeout(()=>status.hidden=true,5500);
 }
 function endpoint(text){
   const q=text.trim();
   if(!q||q.length>2048)return "";
   const candidate=/^https?:\/\//i.test(q)?q:/^[\p{L}\d.-]+\.[\p{L}]{2,}(?:[\/?#][^\s]*)?$/u.test(q)?"https://"+q:"";
   if(!candidate)return /^(?:[a-z][\w+-]*:|[\\\/])/i.test(q)?"":"https://www.google.com/search?q="+encodeURIComponent(q);
   try{const u=new URL(candidate);return u.username||u.password||!/^https?:$/.test(u.protocol)?"":u.href}catch{return ""}
 }
 const back=action("back","Назад",e=>manual(e,"back")),forward=action("forward","Вперёд",e=>manual(e,"forward")),reload=action("reload","Обновить страницу",e=>manual(e,"reload"));
 const star=action("star","Добавить сайт в закладки",()=>{
   const value=currentSite();
   if(!value){address.focus();return}
   if(saved.includes(value))saved=saved.filter(x=>x!==value);
   else saved=[value,...saved].slice(0,8);
   persist();mark();shortcuts();hint(saved.includes(value)?"Главная страница сайта добавлена в закладки.":"Закладка удалена.");
 });
 function currentSite(){try{return new URL(current).origin+"/"}catch{return ""}}
 function mark(){star.setAttribute("aria-pressed",saved.includes(currentSite())?"true":"false");star.title=saved.includes(currentSite())?"Удалить закладку":"Добавить главную страницу сайта"}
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
   if(!live)make("Новая вкладка",-1);
   if(live||current)labels.forEach(make);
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
 const more=action("more","Выбор браузера",()=>{
   // A native child window covers HTML dialogs, so show the local start view first.
   if(live)home112();
   adapter111.click();
 });
 const start=action("spark","Стартовая страница",home112,22);
 nav.append(back,forward,reload,group,start,more);
 rail.setAttribute("aria-label","Вкладки браузера");
 logo.append(svg("spark",65),node("strong","ASTRA"));
 address.placeholder="Введите запрос или адрес";address.setAttribute("aria-label",address.placeholder);address.autocomplete="off";
 const searchButton=action("search","Найти",null,28);searchButton.type="submit";
 icon(micButton,"mic","Голосовой режим Астры",25);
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
   links.append(action("plus","Добавить закладку",()=>{
     const d=document.createElement("dialog"),form=document.createElement("form"),entry=document.createElement("input"),message=node("p","Сохранится только адрес главной страницы, без параметров.");
     entry.placeholder="https://example.com";entry.required=true;entry.type="url";entry.setAttribute("aria-label","Адрес сайта");
     const submit=node("button","Добавить");submit.type="submit";const cancel=node("button","Отмена",()=>d.close());cancel.type="button";
     form.onsubmit=e=>{e.preventDefault();const valid=endpoint(entry.value);if(!valid||!/^https?:\/\//i.test(entry.value)){message.textContent="Нужен адрес HTTP или HTTPS.";return}
       const value=new URL(valid).origin+"/";saved=[value,...saved.filter(s=>s!==value)].slice(0,8);persist();shortcuts();d.close()};
     form.append(node("h3","Добавить сайт"),entry,message,cancel,submit);d.append(form);d.onclose=()=>d.remove();view.append(d);d.showModal();
   },28));
   if(saved.length){
     const custom=node("div","");
     for(const link of saved){
       try{const button=node("button",new URL(link).hostname,e=>navigate(e,link));button.title=link;custom.append(button)}catch{}
     }
     links.append(custom);
   }
 }
 shortcuts();stars.setAttribute("aria-hidden","true");home.append(stars,logo,search,links);
 ask.placeholder="Спросить Астру…";ask.setAttribute("aria-label",ask.placeholder);ask.autocomplete="off";
 const send=action("send","Отправить Астре",null,24);send.type="submit";
 foot.append(svg("spark",23),ask,send);
 foot.onsubmit=e=>{
   e.preventDefault();const text=ask.value.trim();if(!text||working||browserBusy111)return;
   const draft=$("draft").value;$("draft").value=text;$("send").requestSubmit();
   if(!$("draft").value){ask.value="";if(!browserBusy111&&working)window.Shell112.open("chat")}
   $("draft").value=draft;
 };
 icon(close,"close","Закрыть браузер и вернуться в чат",17);
 tools.append(agent,barStatus111,give,resume,close);
 bar.replaceChildren(tabs,nav,tools);status.hidden=true;view.replaceChildren(bar,home,viewport,status,foot);
 // The native layout is measured relative to this rectangle on every resize.
 new ResizeObserver(()=>{if(web&&live)AstraNative.bounds()}).observe(viewport);
 function control(){
   agent.textContent=!full?"Только ручное управление":resume.hidden?"Управляет Астра":"Управляешь ты";
   resume.disabled=!full;resume.title=full?"Вернуть управление Астре":"Сначала включи полный доступ";
   give.disabled=!full;tools.hidden=!live;
 }
 host.addEventListener("message",e=>{
   const i=e.data.indexOf(" "),tag=e.data.slice(0,i),value=e.data.slice(i+1);
   if(tag==="tabs"){
     const parts=value.replace(/Новая вкладка/g,"Новая\u00a0вкладка").split(" ");
     selected=+parts.shift();labels=parts;drawTabs();
   }
   if(tag==="start112"&&web){current="";url.value="";surface(false);drawTabs();address.focus()}
   if(tag==="url"){current=value;mark();if(!live)url.value="";else if(document.activeElement!==url)url.value=value}
   if(tag==="nav"){
     back.disabled=value[0]!=="1";forward.disabled=value[1]!=="1";reload.disabled=false;
     icon(reload,value[2]==="1"?"close":"reload",value[2]==="1"?"Остановить загрузку":"Обновить страницу",20);
   }
   if(["control","access","nav","url"].includes(tag))control();
   if(web&&["error","appstatus"].includes(tag))hint(value);
 });
 function paintStars(){
   const w=stars.width=1200,h=stars.height=900,c=stars.getContext("2d");
   let seed=112;
   const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
   c.globalCompositeOperation="lighter";
   for(let i=0;i<670;i++){
     c.fillStyle="rgba(176,231,255,"+(.08+rnd()*.7)+")";
     const x=rnd()*w,y=rnd()*h,r=.4+rnd()**5*2.15;
     c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fill();
     if(r>2.42){c.fillRect(x-7,y-.45,14,.9);c.fillRect(x-.45,y-7,.9,14)}
   }
   function arc(x,y,rx,ry,angle,start,end,color){
     const map=t=>[x+rx*Math.cos(t)*Math.cos(angle)-ry*Math.sin(t)*Math.sin(angle),y+rx*Math.cos(t)*Math.sin(angle)+ry*Math.sin(t)*Math.cos(angle)];
     const tint=c.createLinearGradient(...map(start),...map(end));
     tint.addColorStop(0,color+"00");tint.addColorStop(.33,color);tint.addColorStop(.70,color);tint.addColorStop(1,color+"00");
     c.lineCap="round";
     for(let i=0;i<18;i++){
       const t=i===0?0:(rnd()-.5)*110;
       c.beginPath();c.ellipse(x,y,rx+t,ry+t*.6,angle+.0007*t,start,end);
       c.shadowColor=color;c.shadowBlur=i===0?26:0;c.strokeStyle=tint;
       c.lineWidth=i===0?5:1+rnd()*6;c.globalAlpha=i===0?.88:.06+rnd()*.12;c.stroke();
     }
   }
   arc(560,410,739,458,-.28,.12,2.1,"#22e2e8");
   arc(717,303,734,482,-.16,1.33,3.4,"#8a43eb");
   arc(567,526,944,537,.32,4.42,5.91,"#934ee5");
 }
 paintStars();
 function open(on=false){
   web=true;bar.hidden=false;surface(on);control();drawTabs();
   if(on){url.value=current;AstraNative.bounds()}
   else{url.value="";post("hide");address.focus()}
 }
 function leave(){web=false;bar.hidden=true;post("hide");surface(false)}
 window.Browser112=Object.freeze({open,close:leave});
})();
