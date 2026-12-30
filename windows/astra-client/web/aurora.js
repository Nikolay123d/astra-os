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
 function markdown(el,str){
   let list=null,table=null;
   for(const line of str.split("\n")){
    let m=line.match(/^ *(?:([-*•])|\d+[.)]) +(.+)/);
    if(!m)list=null;
    if(!/^\s*\|.+\|\s*$/.test(line))table=null;
    else{
     if(/^[ |:-]+$/.test(line))continue;
     const kind=table?"td":"th";
     if(!table){table=node("table","");el.append(table)}
     const row=node("tr","");table.append(row);
     for(const cell of line.trim().slice(1,-1).split("|")){const col=node(kind,"");inline(col,cell.trim());row.append(col)}
     continue;
    }
    if(m){
     if(!list){list=node(m[1]?"ul":"ol","");el.append(list)}
     const li=node("li","");inline(li,m[2]);list.append(li)
    }else{const p=node(/^#{1,4} /.test(line)?"h4":"div","");inline(p,line.replace(/^#{1,4} /,"")||"\u00a0");el.append(p)}
   }
 }
 function format(el,m){
  if(m.role!=="assistant"){el.textContent=m.text;return}
  m.text.split("\x60\x60\x60").forEach((part,i)=>{if(i%2)el.append(node("pre",part));else markdown(el,part)});
  const tools=node("div","");tools.className="tools113";
  const user=$("messages").lastElementChild?.textContent||"";
  if(m.file){
    const f=m.file,b=node("button","Сохранить "+f.format.toUpperCase()+" · "+Math.ceil(f.size/1024)+" КБ",e=>{
      if(e.isTrusted)post("save117 "+f.sha256+" "+f.name);
    });
    b.className="file117";b.title=f.suggested||f.name;
    if(f.suggested)b.textContent="Сохранить "+f.suggested+" · "+Math.ceil(f.size/1024)+" КБ";
    tools.append(b);
  }
  const latest=()=>sessions.find(s=>s.id===sid)?.messages.at(-1);
  function submitDocument(e,phrase){
    if(!e.isTrusted||working)return;
    if(latest()!==m)return notice("Открой последний ответ этого чата.");
    const field=$("draft"),before=field.value;
    try{field.value=phrase;$("send").requestSubmit()}finally{field.value=before}
  }
  if(m.draftOffer===true&&latest()===m){
    tools.append(node("button","Сделать черновик без источников",e=>submitDocument(e,"Да, сделай черновик без источников")));
  }else if(m.draft&&m.remaining>0){
    const uk=m.language==="uk";
    tools.append(node("button",uk?"Наступний розділ":"Следующая глава",e=>
      submitDocument(e,uk?"Напиши наступний розділ":"Продолжи следующую главу")));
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
      if(video.rating)card.append(node("b",[video.ratingSource,video.rating].filter(Boolean).join(" ")));
      if(video.description)card.append(node("small",video.description));
      cards.append(card);
    }
    el.append(cards);
  }
  for(const r of m.videos?.length?[]:m.sources||[]){
    const b=node("button","↗ "+r.title,e=>go(r.url,e));
    if(r.note)b.append(node("small"," · "+r.note));
    b.title=r.url;tools.append(b)
  }
  if(/\bPrague\b|праг[аеуи]/i.test(user)&&/маршрут|мост|парк|площад|посетить|турист|прогул/i.test(m.text)){
   tools.append(node("button","Открыть карту",e=>go("https://www.openstreetmap.org/search?query="+encodeURIComponent("Praha "+(m.text.match(/Карлов мост/i)?.[0]||"")),e)),
     node("button","В план",()=>{Shell112.open("planner");AstraPlanner.compose(m.text.slice(0,150))}));
  }
  tools.append(node("button","Копировать",async()=>{try{await navigator.clipboard.writeText(m.text);notice("Скопировала ответ.")}catch{notice("Разреши копирование или выдели текст.")}}),
    node("button","Озвучить",()=>talking?silent():say(m.text,true)));
  if(user)tools.append(node("button","Повторить",()=>{if(!working){$("draft").value=user;$("send").requestSubmit()}}));
  el.append(tools);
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
 return {format,go,level,scene,route,requiresSources:t=>/погод|курс (чешск|крон|евро|доллар)|в интернете|исследуй|источник|новост|актуальн|что нового|сравни /i.test(t)};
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
