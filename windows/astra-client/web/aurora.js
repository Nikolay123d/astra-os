"use strict";
window.Aurora113=(()=>{
 const defaults={theme:"aurora",wall:"lake",light:100,glass:43,glow:100,motion:true,eco:false};
 let pref={...defaults};
 try{Object.assign(pref,JSON.parse(localStorage.getItem('aurora.113')||'{}'))}catch{}
 const appearance=node("button","Вид",()=>{settings.showModal()});
 appearance.id="appearance113";appearance.title="Темы, обои и эффекты";
 $("settingsView").querySelector(".tabs112").append(appearance);
 const settings=node('dialog',"");settings.id='design113';
 document.body.append(settings);
 const look=node('div','');look.id='look113';settings.append(look);
 const heading=node('div','');heading.className='between';
 heading.append(node('h2','Оформление'),node('button','Готово',()=>settings.close()));look.append(heading);
 const entries={};
 const err=node('small','');
 function add(key,title,options){
  const el=node(options instanceof Array?'select':'input','');
  el.id='look-'+key;
  if(options instanceof Array)for(const [k,v] of options)el.add(new Option(v,k));
  else if(options){el.type='range';el.min=options.min;el.max=options.max}
  else el.type='checkbox';
  el.oninput=()=>{pref[key]=el.type==='range'?+el.value:el.type==='checkbox'?el.checked:el.value;apply()};
  const x=node('label',title);x.append(el);look.append(x);
  entries[key]=el;
 }
 add('theme','Тема',[['aurora','Aurora'],['nova','Nova Dark']]);
 add('wall','Обои',[['lake','Северное сияние'],['orbit','Орбита'],['custom','Свои обои']]);
 const file=node('input','');file.hidden=true;file.type='file';file.accept='image/png,image/jpeg,image/webp';
 file.onchange=async()=>{
   const f=file.files[0];file.value='';if(!f)return;
   try{
    if(!/^image\/(?:jpeg|png|webp)$/.test(f.type)||f.size>16e6)throw Error();
    const pic=await createImageBitmap(f),canvas=document.createElement('canvas'),s=Math.min(1,2304/pic.width,1600/pic.height);
    canvas.width=pic.width*s;canvas.height=pic.height*s;canvas.getContext('2d').drawImage(pic,0,0,canvas.width,canvas.height);pic.close();
    localStorage.setItem("aurora.photo",canvas.toDataURL('image/jpeg',.88));pref.wall='custom';pref.theme='aurora';apply();
   }catch{err.textContent="Выбери PNG, JPEG или WebP до 16 МБ."}
 };
 const pick=node("button","Выбрать свои обои…",()=>file.click());look.append(file,pick);
 add('light','Яркость обоев',{min:35,max:135});
 add('glass','Плотность стекла',{min:20,max:78});
 add('glow','Свечение',{min:0,max:160});
 add('motion','Анимации интерфейса');add('eco','Экономичный режим');
 look.append(node("button","Восстановить оформление",()=>{pref={...defaults};localStorage.removeItem("aurora.photo");apply()}),err);
 const doc=document.body;
 function scene(k){
   frame.contentWindow?.postMessage("scene113 "+k+" "+(pref.eco?"eco":"normal"),location.origin);
   if(!working)actor(k==="browser"?"office sit":"office dismiss");
 }
 frame.addEventListener("load",()=>scene($("chat").dataset.view||"chat"));
 function apply(){
   err.textContent="";
   let bg=pref.wall==="custom"&&localStorage.getItem("aurora.photo");
   if(pref.wall==="custom"&&!bg)err.textContent="Выбери изображение с компьютера.";
   for(const [k,v] of Object.entries(entries)){
    if(v.type==='checkbox')v.checked=pref[k];else v.value=pref[k];
    if(v.type==='range')v.title=v.value+'%';
   }
   doc.dataset.theme=pref.theme;
   doc.classList.toggle("custom113",!!bg||pref.wall==="orbit");
   doc.style.setProperty("--wall",bg&&/^data:image\/jpeg;base64,[\w+/=]+$/.test(bg)?'url("'+bg+'")':pref.wall==="orbit"?"url(orbit.png)":"");
   for(const [k,v] of Object.entries({lamp:pref.light,glass:pref.glass,aura:pref.glow}))doc.style.setProperty("--"+k,String(v/100));
   doc.classList.toggle("noMotion113",!pref.motion||pref.eco);
   doc.classList.toggle("eco113",pref.eco);
   localStorage.setItem("aurora.113",JSON.stringify(pref));scene($("chat").dataset.view||"chat");
 }
 apply();
 function go(url,e){
  if(!$("resume").hidden)return notice("Сначала верни управление после ручного входа.");
  if(!/^https:\/\/[^/@?#\s]+(?:\/|$)/i.test(url))return;
  if(!e?.isTrusted&&!full)return notice("Нажми на источник или включи доступ к браузеру.");
  Shell112.open("browser",true);if(e?.isTrusted)AstraNative.manual(e,"show "+url);else post("show "+url);
 }
 function inline(p,t){
  for(const s of t.split(/(\*\*[^*\n]+\*\*|\x60[^\x60\n]+\x60)/g)){
   if(s.startsWith("**")&&s.endsWith("**"))p.append(node("strong",s.slice(2,-2)));
   else if(s.startsWith("\x60")&&s.endsWith("\x60"))p.append(node("code",s.slice(1,-1)));
   else p.append(document.createTextNode(s));
  }
 }
 function tableCells120(line){
   if(!line?.includes("|"))return null;
   const cells=[];let s="",code=false;
   for(const c of line.trim().replace(/^\|/,"")){
    if(c==="|"&&s.endsWith("\\")){s=s.slice(0,-1)+"|";continue}
    if(c==="\x60")code=!code;
    if(c==="|"&&!code){cells.push(s.trim());s=""}else s+=c;
   }
   if(s)cells.push(s.trim());
   return cells.length>1?cells:null;
 }
 function markdown(el,str,lang){
   const lines=str.split(/\r?\n/);
   let list=null;
   for(let i=0;i<lines.length;i++){
    const line=lines[i],head=tableCells120(line),divider=head&&tableCells120(lines[i+1]);
    if(divider&&divider.length===head.length&&divider.every(c=>/^:?-{2,}:?$/.test(c))){
     const scroll=node("div",""),table=node("table",""),thead=node("thead",""),tbody=node("tbody","");
     scroll.className="scrollTable120";scroll.tabIndex=0;
     scroll.setAttribute("role","region");scroll.setAttribute("aria-label",language122(lang)("Таблица ответа","Таблиця відповіді","Response table"));
     table.append(thead,tbody);scroll.append(table);el.append(scroll);
     function drawRow(container,cells,tag){
      const tr=node("tr","");container.append(tr);
      for(const value of cells){const cell=node(tag,"");if(tag==="th")cell.scope="col";inline(cell,value);tr.append(cell)}
     }
     drawRow(thead,head,"th");list=null;i++;
     while(i+1<lines.length){
       const row=tableCells120(lines[i+1]);
       if(!row||row.length!==head.length)break;
       drawRow(tbody,row,"td");i++;
     }
     continue;
    }
    let m=line.match(/^ *(?:([-*•])|\d+[.)]) +(.+)/);
    if(!m)list=null;
    if(m){
     if(!list){list=node(m[1]?"ul":"ol","");el.append(list)}
     const li=node("li","");inline(li,m[2]);list.append(li)
    }else{const p=node(/^#{1,6} /.test(line)?"h4":"div","");inline(p,line.replace(/^#{1,6} /,"")||"\u00a0");el.append(p)}
   }
 }
 // Only remove matching, generated references from the visible answer. Never
 // edit the stored Markdown, anchors, fenced code or any following disclosure.
 function visibleAnswer120(text,refs){
   if(!refs.length)return text;
   const lines=text.split(/\r?\n/);let code=false,start=-1;
   for(let i=0;i<lines.length;i++){
    if((lines[i].match(/\x60{3}/g)||[]).length%2)code=!code;
    if(code)continue;
    if(/^#{1,6}\s/.test(lines[i].trim()))start=-1;
    if(/^(?:#{1,6}\s*)?(?:\*\*)?(?:источники|список источников|джерела|список джерел|sources|references)\s*:?(?:\*\*)?:?\s*$/iu.test(lines[i].trim()))start=i;
   }
   if(start<0)return text;
   const tokens=new Set();
   for(const r of refs){
     const title=String(r.title||"").trim(),note=String(r.note||"").trim();
     const names=[title,r.url,"<"+r.url+">","["+title+"]("+r.url+")"];
     if(note)names.push(title+" — "+note,title+" · "+note);
     for(const name of names)if(name){
       tokens.add(name);
       for(const sep of [" "," — ",": "," · "])tokens.add(name+sep+r.url);
     }
   }
   let stop=start+1,matched=false;
   for(;stop<lines.length;stop++){
     const raw=lines[stop].trim();
     if(!raw)continue;
     const value=raw.replace(/^(?:[-*•] |\d+[.)]\s+|\[\d+\]\s*)/u,"").trim();
     if(!tokens.has(raw)&&!tokens.has(value)&&!tokens.has(value.replace(/^\*\*(.+?)\*\*/,"$1")))break;
     matched=true;
   }
   if(!matched)return text;
   lines.splice(start,stop-start);
   return lines.join("\n").trimEnd();
 }
 function language122(lang){
   const i=lang==="uk"?1:lang==="en"?2:0;
   return (ru,uk,en)=>[ru,uk,en][i];
 }
 // Only the trusted, synchronous requestSubmit below can supply identifiers.
 // Neither field can leak into a later typed command, including after failure.
 const recovery1221=new WeakMap();
 function takeRecovery1221(form,text){
   const entry=recovery1221.get(form);
   recovery1221.delete(form);
   return entry?.phrase===text&&entry.sid===sid?entry.ids:null;
 }
 function language1221(text){
   if(/англійською|английском|\bin english\b|\blanguage\s*[:=]\s*english\b/iu.test(text))return "en";
   if(/українською|украинском|\bin ukrainian\b/iu.test(text))return "uk";
   if(/російською|русском|\bin russian\b/iu.test(text))return "ru";
   if(/[іїґє]|(?:^|\s)(?:створи|зроби|збережи|джерел|знайди)(?!\p{L})/iu.test(text))return "uk";
   if(/^Повторити експорт$/iu.test(text))return "uk";
   return /\b(?:write|create|prepare|compose|draft|generate|save|report|document|retry export)\b/iu.test(text)?"en":"ru";
 }
 function stage122(lang,step){
   const t=language122(lang);
   const labels={
     preparing:t("Готовлю ответ…","Готую відповідь…","Preparing an answer…"),
     compress:t("Разбираю задание","Розбираю завдання","Reviewing the request"),
     sources:t("Проверяю источники…","Перевіряю джерела…","Checking sources…"),
     outline:t("Составляю план…","Складаю план…","Preparing an outline…"),
     model:t("Пишу документ…","Пишу документ…","Writing the document…"),
     review:t("Проверяю текст и структуру…","Звіряю текст і структуру…","Reviewing the text and structure…"),
     save:t("Проверяю файл…","Перевіряю файл…","Checking the file…"),
     stream:t("Пишу ответ…","Пишу відповідь…","Writing the reply…"),
     chapter:t("Пишу раздел…","Пишу розділ…","Writing a section…"),
     section:t("Пишу раздел…","Пишу розділ…","Writing a section…"),
     timeout:t("Истекло время ожидания.","Час очікування минув.","The request timed out."),
     error:t("Не получила ответ. Попробуй ещё раз.","Не отримала відповіді. Спробуй ще раз.","No response. Please try again."),
     stopped:t("Остановила ответ.","Зупинила відповідь.","Reply stopped."),
     retry:t("Пробую другой вариант…","Пробую інший варіант…","Trying another option…"),
     stop:t("Останавливаю…","Зупиняю…","Stopping…")
   };
   return Object.hasOwn(labels,step)?labels[step]:labels.preparing;
 }
 function sourceState122(r){
   if(["unverified","unavailable"].includes(r?.status))return r.status;
   if(r?.status==="cached"||r?.cache_hit===true)return "cached";
   if(["fetched","verified"].includes(r?.status))return r.status;
   return r?.verified===true?"verified":"unverified";
 }
 function isCached1222(m){
   const record=m.sourceManifest;
   return m.toolStatus?.search==="cached"||record?.cache_hit===true||record?.cache_hit>0&&!record.cache_miss;
 }
 function cachedDate1222(date,t){
   const stamp=typeof date==="string"?new Date(date):null;
   return stamp&&Number.isFinite(stamp.getTime())?stamp.toLocaleString(t("ru","uk","en")):
     t("Дата неизвестна","Дата невідома","Date unknown");
 }
 function sourceStatus120(r){
   return ["verified","fetched"].includes(sourceState122(r));
 }
 function sourceRows120(rows){
   const distinct=new Map();
   for(const r of Array.isArray(rows)?rows:[]){
    if(typeof r?.url!=="string"||!r.url)continue;
    const known=distinct.get(r.url);
    if(!known)distinct.set(r.url,{...r,status:sourceState122(r),notes:new Set(r.note?[r.note]:[])});
    else{
     const states=["verified","fetched","cached","unverified","unavailable"];
     if(states.indexOf(sourceState122(r))>states.indexOf(known.status))known.status=sourceState122(r);
     if(r.note)known.notes.add(r.note);
    }
   }
   return [...distinct.values()];
 }
 function verification120(r,t=language122("ru")){
   const labels={verified:t("Проверено","Перевірено","Verified"),fetched:t("Страница получена","Сторінку отримано","Page fetched"),
     cached:t("Из кэша","Із кешу","From cache"),
     unverified:t("Не проверено","Не перевірено","Unverified"),unavailable:t("Недоступно","Недоступно","Unavailable")};
   const ok=sourceStatus120(r),mark=node("span",labels[sourceState122(r)]);
   mark.className=ok?"verified120":"uncertain120";return mark;
 }
 function toolInfo120(el,m,t){
   const status=m.toolStatus||{},record=m.sourceManifest;
   const fallback=record?.mode==="search_unavailable_llm_fallback";
   const cached=isCached1222(m);
   // Zero usable results can follow real requests. Only an explicit skip
   // confirms that no search was attempted.
   const skipped=status.search==="skipped"||record?.search==="skipped";
   const searchState=skipped?"skipped":fallback?"unavailable":cached&&["verified","fetched","unused",undefined].includes(status.search)?"cached":status.search;
   const panel=node("div","");panel.className="toolInfo120";let count=0;
   const add=(line,style)=>{const entry=node("span",line);entry.className=style;panel.append(entry);count++};
   const search={
    verified:record?.version>=3?t("Поиск выполнен","Пошук виконано","Search completed"):t("Поиск · проверено","Пошук · перевірено","Search · verified"),
    fetched:t("Поиск · страницы получены","Пошук · сторінки отримано","Search · pages fetched"),
    disabled:t("Поиск отключён","Пошук вимкнено","Search disabled"),
    skipped:t("Поиск не запускался","Пошук не запускався","Search not started"),
    unavailable:fallback?t("Поиск недоступен · Ответ модели без проверки по источникам","Пошук недоступний · Відповідь моделі без перевірки за джерелами","Search unavailable · Model answer not verified against sources"):
      t("Поиск недоступен · Не удалось подтвердить по источникам","Пошук недоступний · Не вдалося підтвердити за джерелами","Search unavailable · Could not verify against sources"),
    cached:t("Из кэша · Без повторной проверки","Із кешу · Без повторної перевірки","From cache · Not checked again"),
    unverified:t("Поиск · без подтверждения","Пошук · без підтвердження","Search · unverified"),
    unused:t("Поиск не использовался","Пошук не використовувався","Search not used")};
   const output={saved:t("Файл сохранён","Файл збережено","File saved"),unavailable:t("Экспорт недоступен","Експорт недоступний","Export unavailable"),
    not_created:t("Файл не создан","Файл не створено","File not created"),
    partial:t("Частичный экспорт","Частковий експорт","Partial export"),unused:t("Экспорт не запрашивался","Експорт не запитувався","Export not requested")};
   const {done,planned}=m.document||m;
   const rejected=m.noSpeech||m.failedDocument||fallback||["unavailable","disabled","unverified","skipped"].includes(searchState)||["unavailable","not_created"].includes(status.export);
   if(Number.isSafeInteger(done)&&Number.isSafeInteger(planned)&&planned>0&&done>=0&&done<=planned&&(done>0||!rejected))
     add(t("Выполнено","Виконано","Completed")+" · "+done+"/"+planned,done===planned?"verified120":"uncertain120");
   if(Object.hasOwn(search,searchState)){
     const suffix=searchState==="cached"?" · "+cachedDate1222(record?.checkedAt,t):"";
     add(search[searchState]+suffix,["verified","fetched"].includes(searchState)?"verified120":searchState==="unused"?"idle120":"uncertain120");
   }
   const state=status.export==="saved"&&!m.file?"unavailable":status.export;
   if(Object.hasOwn(output,state))add(output[state],state==="saved"?"verified120":state==="unused"?"idle120":"uncertain120");
   if(record?.id!=null){
     const id=String(record.id),version=record.version==null?"":" · v"+String(record.version).replace(/^v/i,"");
     add(t("Манифест источников","Маніфест джерел","Source manifest")+" · "+id+version,"manifest120");
   }
   if(count)el.append(panel);
 }
 function searchDiagnostics1224(el,providers,t){
   if(!Array.isArray(providers))return;
   const present=v=>typeof v==="string"?!!v.trim():Number.isFinite(v);
   const rows=providers.filter(p=>p&&(present(p.provider)||present(p.request_url)));
   if(!rows.length)return;
   const details=node("details","");
   details.className="searchDiagnostics1224";
   details.append(node("summary",t("Диагностика поиска","Діагностика пошуку","Search diagnostics")+" · "+rows.length));
   const ms=t(" мс"," мс"," ms");
   // Provider data never goes through the Markdown or navigation handlers.
   function result(box,r){
     const metrics=[];
     const add=(name,value,suffix="")=>{if(present(value))metrics.push(name+" "+value+suffix)};
     if(Object.hasOwn(r,"http_status"))add("HTTP",present(r.http_status)?r.http_status:"—");
     add(t("Ожидание","Ліміт часу","Timeout"),r.timeout_ms,ms);
     add(t("Время ответа","Час відповіді","Latency"),r.latency_ms,ms);
     add(t("Получено","Отримано","Raw results"),r.raw_count);
     add(t("Отобрано","Відібрано","Selected"),r.count);
     if(metrics.length)box.append(node("div",metrics.join(" · ")));
     if(present(r.reason))box.append(node("div",t("Причина","Причина","Reason")+" · "+r.reason));
     if(present(r.error)){
       const error=node("div",t("Ошибка","Помилка","Error")+" · "+r.error);
       error.className="uncertain120";box.append(error);
     }
   }
   for(const p of rows){
     const group=node("div",""),title=present(p.provider)?p.provider:t("Поиск","Пошук","Search");
     const level=present(p.level)?" · "+t("Уровень","Рівень","Level")+" "+p.level:"";
     group.append(node("strong",title+level));
     if(present(p.request_url))group.append(node("code",p.request_url));
     if(p.method==="POST"&&present(p.public_query))group.append(node("small","POST · "+p.public_query));
     result(group,p);
     if(p.rejected&&typeof p.rejected==="object"&&!Array.isArray(p.rejected)){
       const reasons=Object.entries(p.rejected).filter(([,n])=>Number.isSafeInteger(n)&&n>=0).map(([k,n])=>k+" × "+n);
       if(reasons.length)group.append(node("div",t("Отсеяно","Відсіяно","Rejected")+" · "+reasons.join(", ")));
     }
     if(Array.isArray(p.requests)){
       const steps=node("ol","");
       for(const entry of p.requests){
         if(!entry||typeof entry!=="object")continue;
         const item=node("li","");
         result(item,entry);
         if(item.childElementCount)steps.append(item);
       }
       if(steps.childElementCount)group.append(node("div",t("Запросы","Запити","Requests")),steps);
     }
     details.append(group);
   }
   el.append(details);
 }
 let generationId124=0;
 // All geometry is local. The suffix is our numeric instance counter. No
 // request, log, prompt or server content is ever interpolated into SVG.
 function artwork124(id,photo){
   const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join("");
   const line=(x,y,X,Y)=>'<path d="M'+x+" "+y+"L"+X+" "+Y+'"/>';
   const box=(x,y,w,h=w)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'"/>';
   const sprite=(x,y,size)=>box(x,y,size);
   const svg='<svg aria-hidden="true" viewBox="0 0 266 288" xmlns="http://www.w3.org/2000/svg" fill="none" stroke="#92efff" stroke-width=".8" stroke-linejoin="round">';
   if(!photo){
     const paper="M34 10H198L232 44V273Q232 278 227 278H34Q28 278 28 272V16Q28 10 34 10Z";
     const para=(y,n,w)=>'<g fill="#97edff" fill-opacity=".29" stroke-opacity=".6">'+box(45,y,69,5)+
       repeat(n,i=>box(45,y+11+8*i,i===n-1?w:170,2.7))+'</g>';
     return svg+'<defs><linearGradient id="glass'+id+'" x2="1" y2="1"><stop stop-color="#6bdeff" stop-opacity=".2"/><stop offset=".55" stop-color="#68bdff" stop-opacity=".09"/><stop offset="1" stop-color="#90edff" stop-opacity=".18"/></linearGradient></defs>'+
       '<path opacity=".36" transform="translate(-6,6)" d="'+paper+'"/><path opacity=".33" d="M17 42v42m0 7v4M21 287h47m5 0h19M238 228v28m0 7v3"/>'+
       '<path fill="url(#glass'+id+')" d="'+paper+'"/><path stroke-width="1.3" fill="#6cebff55" d="M198 10v30q0 4 4 4h30Z"/>'+
       '<g fill="#86edff55">'+box(45,30,82,11)+'</g>'+para(55,4,132)+para(104,3,111)+
       '<g stroke-opacity=".74">'+box(45,146,69,5)+box(45,157,170,60)+
       repeat(4,i=>line(45,169+i*12,215,169+i*12)+line(89+i*31.5,157,89+i*31.5,217))+
       '<path d="M45 169L89 157" stroke-dasharray="2 2"/><g fill="#aaf7ff66">'+
       repeat(4,i=>box(50,173+i*12,31,3)+box(95+i*31.5,161,19,3))+
       '</g></g><g stroke="none" fill="#acffff">'+repeat(16,i=>'<circle cx="'+(104+i%4*31.5)+'" cy="'+(175+Math.floor(i/4)*12)+'" r="2"/>')+
       '</g>'+para(229,3,108)+'<path opacity=".6" d="M225 90h32m-29 5h23m-23 5h16M78 11h56M123 277h82"/></svg>';
   }
   const grid=repeat(19,i=>{
     const a=20+i*226/18,b=66+i*134/18;
     return line(a,30,b,76)+line(a,256,b,210)+line(20,a+10,66,b+10)+line(246,a+10,200,b+10);
   })+repeat(10,i=>{const n=46*i/(18-i);return box(20+n,30+n,226-2*n)});
   const pixels=repeat(104,i=>sprite(16+(i*137)%233,30+(i*i*73+i*19)%227,i%13===0?4:i%6===0?2.3:1.1));
   const ring=(x,y,r)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+(.85*r)+'" ry="'+r+'" transform="rotate(-16 '+x+" "+y+')"/>';
   return svg+'<path stroke-width="2.2" d="M10 40V20h20m206 0h20v20m0 206v20h-20m-206 0H10v-20"/>'+
     '<g stroke-opacity=".52" stroke-width=".5">'+grid+'</g>'+box(20,30,226)+box(66,76,134)+
     '<path stroke-width="1.1" d="M20 30l46 46m180-46-46 46M20 256l46-46m180 46-46-46"/>'+
     '<g fill="#96faff" stroke="none" opacity=".8">'+pixels+'</g>'+
     '<g opacity=".6">'+repeat(13,i=>'<path stroke-opacity=".63" stroke-dasharray="1 2" d="M32 '+(206+i*4)+'Q80 '+(139+i*4)+' 145 '+(186+i*3)+'"/>')+'</g>'+
     '<g stroke-width="1" fill="#0f3958c9"><path d="M143 183l10-6 15 1 7-8 18 2 6 9 23 5 5 6-1 35-8 9-74-12Z"/>'+
     '<path d="M143 183l18 3 6-8 17 2 6 9 25 4 3 5v38m-3-43 8-6m-39-7 9-8m-26 6 8-8"/>'+
     '<path d="M151 191l28-7q13-2 17 16t-8 23l-28 10Z"/>'+ring(159,212,21)+'</g>'+
     repeat(5,i=>ring(159,212,18-i*3.5))+
     repeat(4,i=>'<path d="M'+(158+i*5)+' '+(190-i*1.2)+'c16 0 23 28 9 39" stroke-dasharray="2 1"/>')+
     '<circle cx="158" cy="210" r="4" fill="#c6ffff"/><path d="M197 194l12 2v5l-12-2Z"/></svg>';
 }
 // This is a temporary chat row. It has no chat role or message text and is
 // never serialized into conversation history or passed to speech synthesis.
 function skeleton124({text="",kind="document",language,onPause}={}){
   const area=$("messages"),el=node("div","");
   el.className="generation124";el.setAttribute("role","group");
   const add=(parent,tag,name)=>{
     const child=node(tag,"");child.className=name;parent.append(child);return child;
   };
   const id=++generationId124;
   const head=add(el,"div","generationHead124");
   const title=add(head,"strong",""),count=add(head,"span","generationCount124");
   const summary=add(head,"div","generationSummary124");
   const stage=add(summary,"div","generationStage124");stage.setAttribute("role","status");
   const progress=add(summary,"progress","");progress.hidden=true;
   const body=add(el,"div","generationBody124");
   const paper=add(body,"div","generationPaper124");
   paper.setAttribute("aria-hidden","true");
   paper.innerHTML=artwork124(id,false);
   const photo=add(body,"div","generationPhoto124");photo.setAttribute("aria-hidden","true");
   photo.innerHTML=artwork124(id,true);
   const wave=add(body,"div","generationWave124");wave.setAttribute("aria-hidden","true");
   wave.innerHTML='<svg viewBox="0 0 560 200" preserveAspectRatio="none" fill="none" aria-hidden="true">'+
    '<path d="M-20 142Q118 215 272 109T580 56" stroke="#45eafc" stroke-width="16" opacity=".38"/>'+
    '<path d="M-20 142Q118 215 272 109T580 56" stroke="#96ffff" stroke-width="2"/>'+
    '<path d="M-20 121Q131 221 291 100T580 79" stroke="#bcefff" opacity=".5"/></svg>';
   const controls=add(el,"div","generationControls124");
   const pause=add(controls,"button","pause124"),details=add(controls,"button",""),history=add(controls,"button","");
   for(const b of [pause,details,history])b.type="button";
   pause.hidden=typeof onPause!=="function";
   const expanded=add(el,"div","generationExpanded124");expanded.id="generationLog124-"+id;
   const log=add(expanded,"ol","generationLog124"),diagnostics=add(expanded,"div","generationData124");
   expanded.hidden=true;log.setAttribute("role","log");
   for(const b of [details,history]){
     b.setAttribute("aria-controls",expanded.id);b.setAttribute("aria-expanded","false");
     b.onclick=()=>{
       if(ended)return;
       const opening=b.getAttribute("aria-expanded")!=="true";
       expanded.hidden=!opening;log.hidden=b!==history;
       for(const x of [details,history])x.setAttribute("aria-expanded",String(opening&&x===b));
       if(opening){
         const first=diagnostics.querySelector("details");if(first)first.open=true;
         log.scrollTop=log.scrollHeight;
         // Only scroll the chat. The input field and outer document stay put.
         const end=expanded.getBoundingClientRect().bottom-area.getBoundingClientRect().bottom;
         const room=controls.getBoundingClientRect().top-area.getBoundingClientRect().top;
         area.scrollTop+=Math.max(0,Math.min(end+8,room-4));
       }
     };
   }
   const start=performance.now();
   let lang=language||language1221(text),phase="preparing",paused=false,pending=false,ended=false;
   let completed=null,part="",last="",providers=[],providerSerial="",lastLanguage="",hint="";
   const set=(n,v)=>{if(n.textContent!==v)n.textContent=v};
   function record(label){
     if(!label||label===last)return;
     last=label;
     const sec=Math.floor((performance.now()-start)/1000);
     const stamp=[Math.floor(sec/60),sec%60].map(n=>String(n).padStart(2,"0")).join(":");
     const follow=log.scrollHeight-log.scrollTop-log.clientHeight<16;
     const li=node("li","");li.append(node("time",stamp),node("span",label));log.append(li);
     if(log.childElementCount>100)log.firstElementChild.remove();
     if(follow)log.scrollTop=log.scrollHeight;
   }
   function update(msg={}){
     if(ended)return;
     if(typeof msg.paused==="boolean"){paused=msg.paused;pending=false;hint=""}
     if(typeof msg.pausePending==="boolean")pending=msg.pausePending;
     if(["document","photo","both"].includes(msg.kind))kind=msg.kind;
     if(["ru","uk","en"].includes(msg.documentLanguage))lang=msg.documentLanguage;
     const t=language122(lang);
     const next=msg.document119||msg.phase||msg.step||(msg.searching?"sources":msg.restart?"retry":"");
     if(next&&typeof next==="string"&&next!==phase){phase=next;part=""}
     const info=msg.document||msg.progress||msg;
     const valid=(a,b)=>Number.isSafeInteger(a)&&Number.isSafeInteger(b)&&b>0&&a>=0&&a<=b;
     if(phase==="image125"){completed=null;part=""}
     else if(valid(info.done,info.planned))completed=[info.done,info.planned];
     if(valid(msg.part,msg.parts)&&msg.part>0)part=msg.part+"/"+msg.parts;
     const n=completed?completed.join("/"):"";
     const label=phase==="image125"?t("Генерация изображения","Створення зображення","Image generation"):kind==="photo"?t("Поиск фотографий","Пошук фотографій","Photo search"):
       kind==="both"?t("Генерация документа и фото","Створення документа й фото","Document and photo generation"):
       t("Генерация документа","Створення документа","Document generation");
     set(title,label);el.setAttribute("aria-label",label);el.dataset.kind=kind;
     paper.hidden=kind==="photo";photo.hidden=kind==="document";
     count.hidden=!completed;set(count,n);progress.hidden=!completed;
     if(completed){progress.max=completed[1];progress.value=completed[0];progress.setAttribute("aria-label",label)}
     const queue=msg.queue;
     const seconds=queue?.wait_time;
     const eta=Number.isSafeInteger(seconds)&&seconds>0?
       seconds>=60?"≈ "+Math.ceil(seconds/60)+t(" мин"," хв"," min"):"≈ "+seconds+t(" с"," с"," s"):"";
     const waiting=queue&&phase==="image125"?[
       Number.isSafeInteger(queue.queue_position)?t("Место в очереди","Місце в черзі","Queue position")+" "+queue.queue_position:"",
       eta
     ].filter(Boolean).join(" · "):"";
     const current=waiting?"AI Horde · "+waiting:phase==="image125"?(t("Создаю изображение","Створюю зображення","Generating image")+(msg.generator?" · "+msg.generator:"")):phase==="photos"||phase==="photo"||(phase==="sources"&&kind==="photo")?
       t("Ищу фотографии…","Шукаю фотографії…","Looking for photos…"):stage122(lang,phase);
     const action=hint|| (pending?(paused?t("Возобновляю…","Відновлюю…","Resuming…"):t("Запрашиваю паузу…","Запитую паузу…","Requesting a pause…")):
       paused?t("На паузе","Призупинено","Paused"):current+(part?" · "+part:""));
     const percent=completed&&!paused&&!pending?" ["+Math.floor(completed[0]*100/completed[1])+"%]":"";
     set(stage,action+percent);record(action+(n?" · "+n:""));
     el.classList.toggle("paused124",paused);
     pause.disabled=pending;
     set(pause,paused?t("Продолжить","Продовжити","Resume"):t("Приостановить","Призупинити","Pause"));
     set(details,t("Детали","Деталі","Details"));
     set(history,t("Лог генерации","Журнал генерації","Generation log"));
     const incoming=msg.sourceManifest?.providers||msg.providers;
     if(Array.isArray(incoming))providers=incoming;
     const serial=incoming?JSON.stringify(providers):providerSerial;
     if(serial!==providerSerial||lastLanguage!==lang){
       const wasOpen=diagnostics.querySelector("details")?.open;
       diagnostics.replaceChildren();
       searchDiagnostics1224(diagnostics,providers,t);
       const panel=diagnostics.querySelector("details");
       if(panel)panel.open=wasOpen??!expanded.hidden;
       else set(diagnostics,t("Пока нет данных о поиске.","Ще немає даних про пошук.","No search data yet."));
       lastLanguage=lang;providerSerial=serial;
     }
   }
   pause.onclick=async()=>{
     if(ended||pending||pause.hidden)return;
     const want=!paused;
     hint="";update({pausePending:true});
     try{
       const result=await onPause(want);
       if(result?.error)throw Error();
       if(typeof result?.paused==="boolean")update(result);
     }catch{
       hint=language122(lang)("Не удалось изменить состояние.","Не вдалося змінити стан.","Could not change the pause state.");
       update({pausePending:false});
     }
   };
   update();area.append(el);area.scrollTop=area.scrollHeight;
   function end(immediate=false){
     if(ended&&!immediate)return;
     ended=true;el.inert=true;
     if(immediate||!el.isConnected||document.body.classList.contains("noMotion113")||matchMedia("(prefers-reduced-motion: reduce)").matches){el.remove();return}
     el.classList.add("leaving124");
     return new Promise(resolve=>setTimeout(()=>{el.remove();resolve()},175));
   }
   return {el,update,end};
 }
 function documentDiagnostics127(el,m,t){
   const d=m.sourceManifest?.diagnostics;
   if(d){
     const root=node("details","");
     root.className="searchDiagnostics1224";
     const {topic_extraction:q,transport:rows,filtering:f,export_gate:g}=d;
     root.append(node("summary",t("Проверка документа","Перевірка документа","Document checks")+" · "+g.verdict));
     function group(id,title,lines){
       const box=node("details","");box.dataset.check=id;
       box.append(node("summary",title));
       for(const line of lines.filter(Boolean))box.append(node("div",line));
       root.append(box);
     }
     group("topic_extraction",t("Тема и запросы","Тема і запити","Topic and queries"),
       [q.clean_topic,q.error,...(q.executed?.length?q.executed:q.search_queries)]);
     group("transport",t("Ответы сайтов","Відповіді сайтів","Site responses"),rows.map(r=>
       [r.provider,r.status&&"HTTP "+r.status,r.reason,r.latency_ms!=null&&r.latency_ms+" / "+(r.timeout_ms??"—")+" ms",
        ...r.redirects].filter(Boolean).join(" · ")));
     group("filtering",t("Отбор источников","Відбір джерел","Source selection"),
       [t("Доменов","Доменів","Domains")+" · "+f.domains,
        t("Процитировано","Процитовано","Cited")+" · "+f.cited_domains+" / "+f.minimum,
        ...Object.entries(f.rejected).map(([reason,n])=>reason+" · "+n)]);
     group("export_gate",t("Проверка файла","Перевірка файлу","File checks"),[
       g.verdict+" · "+g.done+" / "+g.planned,t("Таблиц","Таблиць","Tables")+" · "+g.tables,
       g.sanitized?t("Текст очищен","Текст очищено","Text sanitized"):g.export,
       ...g.checks.map(c=>c.section_index+" · "+c.word_count+t(" слов"," слів"," words")+" · "+c.source_ids.join(", "))]);
     el.append(root);
   }
   if(m.visual127){
     const v=m.visual127;
     const status=v.diagnostic_code==="CONDITIONAL_ONLY"?
       t("Визуал пропущен по условию задания","Візуал пропущено за умовою завдання","Optional visual skipped"):
       [t("Изображение","Зображення","Image"),v.provider,v.diagnostic_code,v.elapsed_ms+" ms"].join(" · ");
     el.append(node("small",status));
     if(v.promptEn){
       const details=node("details","");
       details.className="resourceTrail125";
       details.append(node("summary",t("Промпт генератора","Запит генератора","Image prompt")+" · "+v.imageModel),
         node("small",v.rewriter==="original"?t("Без перевода","Без перекладу","Original"):v.rewriter),
         node("p",v.promptEn));
       el.append(details);
     }
   }else if(m.visualJob127){
     const note=node("small",t("Изображение создаётся отдельно…","Зображення створюється окремо…","Creating image separately…"));
     el.append(note);
     const poll=async()=>{
       if(!note.isConnected)return;
       try{
         const r=await rpc("visual-status127",{key:m.visualJob127});
         if(!note.isConnected)return;
         if(r.pending){setTimeout(poll,750);return}
         if(r.visual127){Object.assign(m,r);el.replaceChildren();format(el,m);return}
       }catch(e){console.warn("visual-status127 unavailable")}
       note.textContent=t("Статус изображения недоступен","Статус зображення недоступний","Image status unavailable");
     };
     setTimeout(poll,500);
   }
 }
 function format(el,m){
  if(m.role!=="assistant"){el.textContent=m.text;return}
  const lang=m.documentLanguage||m.language||"ru",t=language122(lang);
  const receipt=m.sourceManifest,modern=Array.isArray(receipt?.entries);
  const cached=isCached1222(m);
  const entries=modern?receipt.entries.filter(e=>e&&typeof e.url==="string"&&/^https?:\/\//i.test(e.url)):[];
  const raw=Array.isArray(m.sources)?m.sources.filter(r=>r?.url):[];
  // v3 keeps one receipt per page. Keep exact links (including the section
  // hash) from the answer, not another duplicate link to the page root.
  const sameEntry=(e,r)=>e.url===r.url||(receipt.version>=3&&e.id&&e.id===r.id&&e.url.split("#")[0]===r.url.split("#")[0]);
  const combined=raw.map(r=>{
    const row=entries.find(e=>sameEntry(e,r));
    if(!row?.status)return r;
    return {...r,status:r.status==="unavailable"||r.status==="unverified"?r.status:sourceState122(row)};
  });
  const refs=sourceRows120([...combined,...entries.filter(e=>!raw.some(r=>sameEntry(e,r)))]);
  // A reused snapshot cannot establish a fresh read, even if an old row still
  // carries the original fetched label. Keep negative statuses intact.
  if(cached)for(const r of refs)if(sourceStatus120(r))r.status="cached";
  const visible=visibleAnswer120(m.text,raw.length?raw:refs);
  const file=(modern||m.documentLanguage)&&m.file&&["saved","partial"].includes(m.toolStatus?.export);
  const explanation=typeof m.explanation==="string"?m.explanation.trim():"";
  const view=file?node("details",""):el;
  let copy=visible,warning="";
  if(file){
    view.className="document121";view.append(node("summary",t("Прочитать текст в чате","Прочитати текст у чаті","Read in chat")));
    const tail=copy.trimEnd().split(/\r?\n/);
    if(/^(?:ИИ может ошибаться|ШІ може помилятися|AI (?:can|may) make mistakes)/iu.test(tail.at(-1)))warning=tail.pop();
    while(!tail.at(-1)?.trim()&&tail.length)tail.pop();
    if(/^(?:Файл готов|Сохранён неполный черновик|Файл готовий|Збережено неповну чернетку|File (?:is )?ready|Partial draft saved|Incomplete draft saved) · /iu.test(tail.at(-1)))el.append(node("strong",tail.pop()));
    copy=tail.join("\n").trimEnd();
    if(!warning||!warning.startsWith(t("ИИ","ШІ","AI")))warning=t("ИИ может ошибаться. Проверьте документ и источники.","ШІ може помилятися. Перевірте документ і джерела.","AI can make mistakes. Check the document and its sources.");
  }
  if(explanation&&(file||!copy.includes(explanation))){
    const explain=node("div","");explain.className="explain1221";
    markdown(explain,explanation,lang);el.append(explain);
    if(file&&copy.startsWith(explanation))copy=copy.slice(explanation.length).trimStart();
  }
  copy.split("\x60\x60\x60").forEach((part,i)=>{if(i%2)view.append(node("pre",part));else markdown(view,part,lang)});
  if(file&&copy.trim())el.append(view);
  toolInfo120(el,m,t);
  searchDiagnostics1224(el,receipt?.providers,t);
  documentDiagnostics127(el,m,t);
  const tools=node("div","");tools.className="tools113";
  const user=$("messages").lastElementChild?.textContent||"";
  if(m.file&&(file||(!modern&&!m.toolStatus?.export))){
    const f=m.file,b=node("button",t("Сохранить","Зберегти","Save")+" "+(f.suggested||f.format?.toUpperCase()||f.name)+" · "+Math.ceil(f.size/1024)+t(" КБ"," КБ"," KB"),e=>{
      if(e.isTrusted)post("save117 "+f.sha256+" "+f.name);
    });
    b.className="file117";b.title=f.suggested||f.name;
    tools.append(b);
  }
  const latest=()=>sessions.find(s=>s.id===sid)?.messages.at(-1);
  const current=!!m.documentLanguage,manifest=receipt?.id;
  const bound=typeof manifest==="string"&&/^[a-f0-9]{16}$/i.test(manifest);
  const draftId=typeof m.draft==="string"&&/^[a-f0-9]{32}$/i.test(m.draft);
  function submitDocument(e,phrase){
    if(!e.isTrusted||working)return;
    if(latest()!==m)return notice(t("Открой последний ответ этого чата.","Відкрий останню відповідь цього чату.","Open the last reply in this chat."));
    const field=$("draft"),before=field.value,form=$("send");
    if(current){
      if(!bound||(!m.draftOffer&&!draftId))return;
      const ids={manifest_id:manifest};
      if(draftId)ids.doc_id=m.draft;
      recovery1221.set(form,{sid,phrase,ids});
    }
    try{field.value=phrase;form.requestSubmit()}finally{recovery1221.delete(form);field.value=before}
  }
  const complete=m.document?.planned>0&&m.document?.done===m.document.planned;
  if(m.draftOffer===true&&!file&&!complete&&(!current||bound)&&latest()===m){
    const label=t(current?"Создать черновик без источников":"Сделать черновик без источников","Створити чернетку без джерел","Draft without sources");
    tools.append(node("button",label,e=>submitDocument(e,current?label:t("Да, сделай черновик без источников","Так, створи чернетку без джерел","Yes, draft without sources"))));
  }else if(current&&complete&&m.toolStatus?.export==="unavailable"&&!m.file&&m.resumable===true&&draftId&&bound&&latest()===m){
    const label=t("Повторить экспорт","Повторити експорт","Retry export");
    tools.append(node("button",label,e=>submitDocument(e,label)));
  }else if(m.draft&&!complete&&(current?m.resumable===true&&bound&&draftId:m.remaining>0)&&latest()===m){
    const label=t("Следующая глава","Наступний розділ",current?"Write the next chapter":"Next chapter");
    tools.append(node("button",label,e=>submitDocument(e,current?label:t("Продолжи следующую главу","Напиши наступний розділ","Write the next chapter"))));
  }
  if(m.generated125){
    const file=m.generated125;
    const img=node("img",""),card=node("button","",e=>{
      if(e.isTrusted)post("save117 "+file.sha256+" "+file.name);
    });
    img.alt=t("Созданное изображение","Створене зображення","Generated image");
    card.type="button";card.style.cssText="max-width:100%;display:grid;gap:8px;margin:12px 0";
    img.style.cssText="max-width:100%;max-height:48vh;object-fit:contain;border-radius:12px";
    const line=node("span",t("Загружаю изображение…","Завантажую зображення…","Loading image…"));
    card.append(img,line);el.append(card);
    rpc("generated-preview125",{name:file.name,sha256:file.sha256}).then(reply=>{
      if(!reply.jpg){img.hidden=true;line.textContent=t("Файл недоступен","Файл недоступний","File unavailable");card.disabled=true;return}
      img.src="data:image/jpeg;base64,"+reply.jpg;
      line.textContent=t("Сохранить PNG","Зберегти PNG","Save PNG")+" · "+file.width+" × "+file.height;
    });
    if(m.providerFallback?.length)el.append(node("small",t("Не ответили","Не відповіли","Unavailable")+" · "+m.providerFallback.join(", ")));
  }
  if(m.pictures?.length){
    const row=node("div","");row.className="images117";
    for(const pic of m.pictures){
      const card=node("button","",e=>go(pic.url,e)),img=node("img","");
      img.alt=pic.title;card.title=pic.url;card.append(img,node("strong",pic.title),node("small","↗ "+pic.by+" · "+pic.license));
      row.append(card);
      const observer=new IntersectionObserver(entries=>{
        if(!entries.some(x=>x.isIntersecting))return;
        observer.disconnect();
        rpc("thumb117",{key:pic.id}).then(r=>{if(r.jpg)img.src="data:image/jpeg;base64,"+r.jpg;else img.hidden=true});
      });
      observer.observe(card);
    }
    el.append(row);
  }
  if(m.videos?.length){
    const cards=node("div","");cards.className="watch119";
    for(const video of m.videos){
      if(!video.url||!video.title)continue;
      const card=node("button","",e=>go(video.url,e));
      card.type="button";card.title=video.url;
      const icon=node("span",video.kind==="video"?"▶":"↗");
      const label=node("span","");label.append(node("strong",video.title));
      label.append(node("small",[video.source,video.year,video.duration].filter(Boolean).join(" · ")));
      card.append(icon,label);
      const source=refs.find(r=>r.url===video.url);
      if(source)label.append(verification120(source,t));
      if(video.rating)card.append(node("b",[video.ratingSource,video.rating].filter(Boolean).join(" ")));
      if(video.description)card.append(node("small",video.description));
      cards.append(card);
    }
    el.append(cards);
  }
  const cards=refs.filter(r=>!m.videos?.some(v=>v.title&&v.url===r.url));
  const tier={tier_1_official:t("Официальный источник","Офіційне джерело","Official source"),
    tier_1_wiki:t("Википедия · неофициальный источник","Вікіпедія · неофіційне джерело","Wikipedia · unofficial source"),
    tier_2_web:t("Неофициальный источник","Неофіційне джерело","Unofficial source")};
  let list=tools;
  if(modern&&(cards.length||file)){
    list=node("div","");list.className="research121";tools.append(list);
    const fetched=refs.filter(sourceStatus120).length;
    list.append(node("strong",fetched?t("Как исследовала и откуда взяла","Як досліджувала і звідки взяла","Research and sources"):t("Источники","Джерела","Sources")));
    const reused=refs.filter(r=>sourceState122(r)==="cached").length;
    const info=reused&&!fetched?t("Сохранённые страницы","Збережені сторінки","Cached pages")+" · "+reused+"/"+refs.length
      :refs.length?t("Получено страниц","Отримано сторінок","Pages fetched")+" · "+fetched+"/"+refs.length
      : m.toolStatus?.search==="unverified"?t("Ссылки повторно не открывались.","Посилання повторно не відкривалися.","Links were not reopened."):
        m.toolStatus?.search==="unavailable"?t("Материалы получить не удалось.","Не вдалося отримати матеріали.","Could not retrieve sources."):
        t("Нет ссылок для показа.","Немає посилань для показу.","No links to display.");
    const coverage=m.evidenceCoverage;
    if(coverage?.pages>0 && Number.isSafeInteger(coverage.domains) && Number.isSafeInteger(coverage.requiredDomains)){
      const counts=node("small", t("Прочитано страниц","Прочитано сторінок","Pages read")+" · "+
        coverage.pages+" · "+t("Разных доменов","Різних доменів","Distinct domains")+" · "+
        coverage.domains+" ("+t("цель","ціль","target")+" ≥ "+coverage.requiredDomains+")"+(reused?" · "+t("Из кэша","Із кешу","Cached")+" "+reused:""));
      if(m.sourceShortfall)counts.className="uncertain120";
      list.append(counts);
    }else list.append(node("small",info));
  }else if(cards.length)tools.append(node("strong",t("Источники","Джерела","Sources")));
  for(const r of cards){
    const entry=entries.find(e=>sameEntry(e,r)),id=String(entry?.id??"").replace(/^S(?=\d)/i,"");
    const b=node("button","",e=>go(r.url,e));
    b.className="source120";b.type="button";
    const clean=value=>String(value||"").replace(/\s+/gu," ").trim();
    const missing=value=>/^(?:\[\s*)?(?:нет данных|немає даних|дані відсутні|no data|n\/a|без прям(?:ой ссылки в тексте|ого посилання в тексті)|not cited in the text)(?:\s*\])?\.?$/iu.test(clean(value));
    const title=clean([r.title,entry?.title,r.url].find(x=>clean(x)&&!missing(x))).replace(/^\d+\.\s*/u,"");
    b.append(node("strong",(id?"["+id+"] ":"↗ ")+title));
    const detail=child=>b.append(document.createTextNode("\n"),child);
    const kind=entry?.tier||r.tier;
    if(Object.hasOwn(tier,kind)){
      const sourceKind=node("small",tier[kind]);
      if(["tier_1_wiki","tier_2_web"].includes(kind))sourceKind.className="unofficial122";
      detail(sourceKind);
    }
    if(entry&&id){
      const sections=new Set((Array.isArray(receipt.sections)?receipt.sections:[]).filter(s=>s?.source===entry.id&&s.section&&!missing(s.section)).map(s=>clean(s.section)));
      if(sections.size)detail(node("small",[...sections].join(" · ")+" → ["+id+"]"));
    }
    if((entry||current)&&title!==r.url)detail(node("small",r.url));
    const fromCache=sourceState122(r)==="cached";
    if(fromCache)detail(node("small",t("Сохранено","Збережено","Saved")+" · "+cachedDate1222(entry?.fetched_at||r.fetched_at||receipt?.checkedAt,t)));
    else if(sourceStatus120(r)&&entry?.fetched_at){
      const at=new Date(entry.fetched_at);
      if(Number.isFinite(at.getTime()))detail(node("small",t("Получено","Отримано","Fetched")+" · "+at.toLocaleString(t("ru","uk","en"))));
    }
    for(const note of r.notes)if(clean(note)&&!missing(note)&&clean(note)!==title)detail(node("small",clean(note)));
    detail(verification120(r,t));
    b.title=r.url;list.append(b);
    if(entry?.excerpt&&!missing(entry.excerpt)&&(sourceStatus120(r)||fromCache)){
      const fragment=node("details","");fragment.append(node("summary",t("Прочитанный фрагмент","Прочитаний фрагмент","Retrieved excerpt")),node("p",entry.excerpt));list.append(fragment)
    }
  }
  if(/\bPrague\b|праг[аеуи]/i.test(user)&&/маршрут|мост|парк|площад|посетить|турист|прогул/i.test(m.text)){
   tools.append(node("button","Открыть карту",e=>go("https://www.openstreetmap.org/search?query="+encodeURIComponent("Praha "+(m.text.match(/Карлов мост/i)?.[0]||"")),e)),
     node("button","В план",()=>{Shell112.open("planner");AstraPlanner.compose(m.text.slice(0,150))}));
  }
  tools.append(node("button",t("Копировать","Скопіювати","Copy"),async()=>{
    try{await navigator.clipboard.writeText(m.text);notice(t("Скопировала ответ.","Скопіювала відповідь.","Reply copied."))}
    catch{notice(t("Разреши копирование или выдели текст.","Дозволь копіювання або виділи текст.","Allow copying or select the text."))}
  }));
  if(!m.noSpeech&&(!m.failedDocument||m.file)&&visible.trim())tools.append(node("button",t("Озвучить","Озвучити","Read aloud"),()=>talking?silent():say(visible,true)));
  if(m.resourceRequest||m.resourceManifest)window.Resources125?.render(el,m,t);
  if(user&&!m.resourceRequest?.active)tools.append(node("button",t("Повторить","Повторити","Retry"),()=>{
   if(working||connecting)return;
   const field=$("draft"),before=field.value;
   try{field.value=user;$("send").requestSubmit()}finally{if(before)field.value=before}
  }));
  el.append(tools);
  if(file){const disclosure=node("small",warning);disclosure.className="docWarning122";el.append(disclosure)}
 }
 function level(audio,wav){
  // Sample the PCM at the actual audio playhead, including pauses and rate changes.
  try{
   const pcm=atob(wav),val=i=>pcm.charCodeAt(i)+256*pcm.charCodeAt(i+1),n=i=>val(i)+65536*val(i+2);
   const p=pcm.indexOf("data",12)+8,stride=val(32);
   if(p<20||val(34)!==16||val(20)!==1||!stride)return;
   audio.amplitude=()=>{
     if(audio.paused||audio.ended)return 0;
     const start=p+stride*Math.floor(audio.currentTime*n(24));let power=0,c=0;
     for(let i=start;i<Math.min(pcm.length-1,start+stride*720);i+=stride*5){const x=(val(i)<<16)>>16;power+=x*x;c++}
     return Math.min(1,Math.sqrt(power/Math.max(1,c))/3900);
   }
  }catch{}
 }
 function route(t){
   const q=t.toLowerCase().replace(/^астра[, ]+/,"").trim().replace(/[.!?]+$/,"");
   if(/^(?:стоп|замолчи|перестань говорить|останови озвучку)$/.test(q)&&talking){silent();if(working)$("stop").click();return true}
   if(/^(?:открой|покажи|выведи)(?: мне)? (?:это |источник )?(?:во? (?:сво[её]м )?(?:встроенном )?браузере|источник)$/.test(q)){
    const row=sessions.find(x=>x.id===sid),src=row?.messages.at(-1)?.sources?.[0];
    if(src)go(src.url);else notice("У последнего ответа нет проверенной ссылки.");return true
   }
   if(window.AstraIntent?.parse(t))return routeBrowser111(t);
   const show=q.match(/^(?:покажи|выведи|открой)(?: мне)? во? (?:сво[её]м )?(?:встроенном )?браузере (.+)$/);
   if(show){
    if(!full||!$("resume").hidden){notice("Разреши управление браузером в настройках доступа.");return true}
    return routeBrowser111("Найди "+show[1]);
   }
   return false;
 }
 return {format,skeleton124,stage122,go,level,scene,route,language1221,takeRecovery1221,requiresSources:t=>/погод|курс (чешск|крон|евро|доллар)|в интернете|исследуй|источник|новост|актуальн|что нового|сравни /i.test(t)};
})();

// Recognition uses the existing microphone. Opening this panel never starts capture.
(function recognition114(){
 const models=[
  ['vosk','Vosk RU','Встроен · русский'],
  ['giga','GigaAM v3 int8','Русский · Silero VAD · 246 МБ с движком'],
  ['base','Whisper Base Q5_1','59,7 МБ · ниже нагрузка на процессор'],
  ['small','Whisper Small Q5_1','190,1 МБ · выше нагрузка на процессор']
 ];
 const dialog=node('dialog','');dialog.id='asrDialog114';
 dialog.setAttribute('aria-labelledby','asrTitle114');
 const trigger=node('button','Распознавание',()=>{
  if(dialog.open)return;
  state=null;draft=false;error.textContent='';status.textContent='Проверяю установленные модели…';
  dialog.showModal();request('status');
 });
 trigger.id='asr114';trigger.setAttribute('aria-haspopup','dialog');
 const test=$('test112'),actions=node('div','');actions.id='asrActions114';
 test.replaceWith(actions);actions.append(test,trigger);
 const header=node('div',''),title=node('h2','Распознавание речи');
 title.id='asrTitle114';header.append(title,node('button','Готово',()=>dialog.close()));
 const hint=node('p','Vosk слушает «Привет, Астра» и «Стоп». GigaAM распознаёт русскую речь, Silero отделяет её от шума. Для нескольких языков выбери Whisper.');
 const langLabel=node('label','Язык Whisper'),lang=node('select','');lang.id='asrLang114';
 for(const [code,label] of [['ru','Русский'],['uk','Українська'],['en','English']])lang.add(new Option(label,code));
 langLabel.append(lang);dialog.append(header,hint,langLabel);
 const cards=models.map(([key,name,detail])=>{
  const row=node('section',''),info=node('div',''),btn=node('button','');
  info.append(node('strong',name),node('small',detail));btn.id='asr-'+key;
  btn.onclick=()=>{
   if(!state||busy||state.busy)return;
   request(installed(key)?'select':'download',key);
  };
  row.append(info,btn);dialog.append(row);return {row,btn,key,name};
 });
 const status=node('div',''),error=node('div',''),progress=node('progress','');
 status.id='asrStatus114';status.setAttribute('role','status');
 error.setAttribute('role','alert');progress.setAttribute('aria-label','Загрузка модели');
 const cancel=node('button','Отменить загрузку',()=>request('cancel',state.downloading));
 cancel.id='asrCancel114';
 dialog.append(status,progress,cancel,error,node('small','При установке Windows можно сразу скачать GigaAM. Другие модели загружаются по кнопке. При первом выборе Whisper скачается и движок whisper.cpp (ещё 9,2 МБ). Модель включится автоматически. Звук остаётся на ПК. В облачном и гибридном режимах текст может передаваться API.'));
 document.body.append(dialog);
 const mb=n=>(n/1e6).toLocaleString('ru-RU',{maximumFractionDigits:1})+' МБ';
 let state=null,timer=0,epoch=0,busy=false,draft=false;
 const installed=k=>k==='vosk'||state?.installed?.includes(k);
 lang.onchange=()=>{draft=true;render()};
 function render(){
  const loading=!!state?.busy,model=state?.engine;
  for(const {row,btn,key} of cards){
   const current=key===model,ready=installed(key);
   const selected=current&&(key==='vosk'||key==='giga'||lang.value===state.language);
   row.classList.toggle('asrActive114',current);
   btn.disabled=busy||!state||loading||selected;
   btn.textContent=state?.downloading===key?'Загрузка…':selected?'Активно':current?'Сменить язык':ready?'Выбрать':'Скачать';
  }
  lang.disabled=busy||!state||loading;
  progress.hidden=!loading;cancel.hidden=!loading||!state.downloading;cancel.disabled=busy;
  if(!state)return;
  const name=k=>cards.find(c=>c.key===k)?.name||'';
  if(loading){
   const done=Math.max(0,state.done||0),total=state.total||0;
   if(total>0){progress.max=total;progress.value=done}else progress.removeAttribute('value');
   status.textContent=state.downloading?name(state.downloading)+' · '+mb(done)+(total>0?' из '+mb(total)+' · '+Math.min(100,Math.floor(done*100/total))+'%':''):'Подготавливаю модель…';
  }else{
   status.textContent='Сейчас используется '+name(model)+(model==='vosk'?'':' · '+(state.language||'ru').toUpperCase());
   if(draft&&(model==='vosk'||model==='giga'||state.language!==lang.value))status.textContent+=' · Подтверди язык кнопкой модели Whisper.';
  }
 }
 async function request(action,engine){
  if(!dialog.open)return;
  const seq=++epoch;
  clearTimeout(timer);
  busy=action!=='status';render();
  const data={action};
  if(engine)Object.assign(data,{engine,language:(engine==='vosk'||engine==='giga')?'ru':lang.value});
  let r;
  try{r=await rpc('asr114',data)}catch{r={error:'Нет ответа службы распознавания.'}}
  if(seq!==epoch||!dialog.open)return;
  busy=false;
  if(r?.engine&&Array.isArray(r.installed)){
   const finished=state?.busy&&!r.busy;
   state=r;
   if((action==='select'||action==='cancel'||finished||action==='download'&&!r.busy)&&!r.error)draft=false;
   if(!draft)lang.value=r.language||'ru';
   if(!r.error)error.textContent='';
  }else if(!state)status.textContent='Не удалось проверить модели. Повторяю попытку…';
  if(r?.error)error.textContent=r.error;
  render();timer=setTimeout(()=>request('status'),state?.busy?600:3000);
 }
 dialog.onclose=()=>{clearTimeout(timer);epoch++};
})();
