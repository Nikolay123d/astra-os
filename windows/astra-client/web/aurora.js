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
   const searchState=fallback?"unavailable":cached&&["verified","fetched","unused",undefined].includes(status.search)?"cached":status.search;
   const panel=node("div","");panel.className="toolInfo120";let count=0;
   const add=(line,style)=>{const entry=node("span",line);entry.className=style;panel.append(entry);count++};
   const search={
    verified:record?.version>=3?t("Поиск выполнен","Пошук виконано","Search completed"):t("Поиск · проверено","Пошук · перевірено","Search · verified"),
    fetched:t("Поиск · страницы получены","Пошук · сторінки отримано","Search · pages fetched"),
    disabled:t("Поиск отключён","Пошук вимкнено","Search disabled"),
    unavailable:fallback?t("Поиск недоступен · Ответ модели без проверки по источникам","Пошук недоступний · Відповідь моделі без перевірки за джерелами","Search unavailable · Model answer not verified against sources"):
      t("Поиск недоступен · Не удалось подтвердить по источникам","Пошук недоступний · Не вдалося підтвердити за джерелами","Search unavailable · Could not verify against sources"),
    cached:t("Из кэша · Без повторной проверки","Із кешу · Без повторної перевірки","From cache · Not checked again"),
    unverified:t("Поиск · без подтверждения","Пошук · без підтвердження","Search · unverified"),
    unused:t("Поиск не использовался","Пошук не використовувався","Search not used")};
   const output={saved:t("Файл сохранён","Файл збережено","File saved"),unavailable:t("Экспорт недоступен","Експорт недоступний","Export unavailable"),
    partial:t("Частичный экспорт","Частковий експорт","Partial export"),unused:t("Экспорт не запрашивался","Експорт не запитувався","Export not requested")};
   const {done,planned}=m.document||m;
   const rejected=m.noSpeech||m.failedDocument||fallback||["unavailable","disabled","unverified"].includes(searchState)||status.export==="unavailable";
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
    list.append(node("small",info));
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
  if(user)tools.append(node("button",t("Повторить","Повторити","Retry"),()=>{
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
 return {format,stage122,go,level,scene,route,language1221,takeRecovery1221,requiresSources:t=>/погод|курс (чешск|крон|евро|доллар)|в интернете|исследуй|источник|новост|актуальн|что нового|сравни /i.test(t)};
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
