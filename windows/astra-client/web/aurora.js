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
  for(const r of m.sources||[]){
    const b=node("button","↗ "+r.title,e=>go(r.url,e));b.title=r.url;tools.append(b)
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
   const show=q.match(/^(?:покажи|выведи|открой)(?: мне)? во? (?:сво[её]м )?(?:встроенном )?браузере (.+)$/);
   if(show){
    if(!full||!$("resume").hidden){notice("Разреши управление браузером в настройках доступа.");return true}
    return routeBrowser111("Найди "+show[1]);
   }
   return false;
 }
 return {format,go,level,scene,route,requiresSources:t=>/погод|курс (чешск|крон|евро|доллар)|в интернете|исследуй|источник|новост|актуальн|что нового|сравни /i.test(t)};
})();
