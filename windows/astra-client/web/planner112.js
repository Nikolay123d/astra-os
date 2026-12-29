"use strict";
// A local calendar. Only trusted, static icons and labels enter the HTML template.
window.AstraPlanner = (() => {
  const view = document.getElementById("plannerView");
  const by = id => document.getElementById("pl" + id);
  const icon = (name, size) => icon112(name, size);
  const pad = n => String(n).padStart(2, "0");
  const key = d => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  const date = day => new Date(day + "T12:00:00");
  const move = (day, offset) => {
    const d = date(day);
    d.setDate(d.getDate() + offset);
    return key(d);
  };
  const monday = day => move(day, -(date(day).getDay() + 6) % 7);
  const title = s => s[0].toUpperCase() + s.slice(1);
  const full = d => date(d).toLocaleDateString("ru-RU", {day:"numeric",month:"long"});
  const month = day => title(date(day).toLocaleDateString("ru-RU", {month:"long"})) + " " + day.slice(0,4);
  const names = ["Пн","Вт","Ср","Чт","Пт","Сб","Вс"];
  const leads = new Map([[-1,"Не напоминать"],[0,"В срок"],[5,"За 5 минут"],[10,"За 10 минут"],
                         [15,"За 15 минут"],[30,"За 30 минут"],[60,"За час"],[1440,"За сутки"]]);
  let today=key(new Date()), selection=today, mode="day", records=[], loaded=false;
  let timer=0, toast=0, marker=null, editing=null, saving=false, sequence=0, mounted=false;
  let signature="", lastDay="";
  function label(day) {
    return day===today?"Сегодня":day===move(today,1)?"Завтра":day===move(today,-1)?"Вчера":full(day);
  }
  function el(tag, cls, text) {
    const node=document.createElement(tag);
    node.className=cls;
    if(text!=null)node.textContent=text;
    return node;
  }
  function showMessage(text,error=false) {
    clearTimeout(toast);
    by("Status").classList.toggle("pl-bad",error);
    by("Status").textContent=text;
    by("Status").hidden=!text;
    if(text)toast=setTimeout(()=>by("Status").hidden=true,error?6500:3500);
  }
  function build() {
    view.innerHTML=`
      <div class="pl-head"><h2>${icon("spark",38)}Планировщик</h2>
      <button id="plNew" class="pl-bright">${icon("plus",23)}Задача</button></div>
      <div class="pl-nav">
        <button id="plPrev" aria-label="Предыдущая неделя" title="Предыдущая неделя">${icon("chevron-left",26)}</button>
        <button id="plMonth" title="Выбрать дату"></button>
        <input type="date" id="plJump" min="2000-01-01" max="2099-12-31" tabindex="-1" aria-label="Дата">
        <button id="plNext" aria-label="Следующая неделя" title="Следующая неделя">${icon("chevron-right",26)}</button>
      </div>
      <div class="pl-dates" id="plDates" role="group" aria-label="Дни недели"></div>
      <div class="pl-tools">
        <h3 id="plHeading"></h3><button id="plToday">Сегодня</button>
        <div class="pl-switch" role="group" aria-label="Период">
          <button id="plDay">День</button><button id="plWeek">Неделя</button>
        </div>
      </div>
      <div class="pl-list" id="plList" role="region" aria-labelledby="plHeading"></div>
      <div class="pl-footer">
        <div id="plStatus" role="status" hidden></div>
        <form id="plQuick">
          <input id="plPrompt" placeholder="Напомни мне…" maxlength="230" autocomplete="off"
            aria-label="Быстрое напоминание" title="Например, «Завтра в 10:30 встреча» или «Через пять минут сделать перерыв»">
          <button id="plMic" type="button" aria-label="Голосовой режим">${icon("mic",24)}</button>
          <button id="plSend" type="submit" aria-label="Добавить напоминание" title="Добавить напоминание">${icon("send",28)}</button>
        </form>
      </div>
      <dialog id="plEditor" aria-labelledby="plTitle">
        <form id="plFields">
          <div class="pl-editor-title"><h3 id="plTitle"></h3><button id="plClose" type="button" aria-label="Закрыть">${icon("close",22)}</button></div>
          <label>Задача<input id="plText" maxlength="140" placeholder="Что запланировать?" autocomplete="off" required></label>
          <div class="pl-when">
            <label>Дата<input id="plDate" type="date" min="2000-01-01" max="2099-12-31" required></label>
            <label>Время<input id="plClock" type="time" required></label>
          </div>
          <label>Напоминание<select id="plLead"></select></label>
          <label id="plSeries"><input id="plRepeat" type="checkbox">По будням в течение двух недель</label>
          <p id="plTip">Напомню по местному времени, пока Астра запущена. Озвучку можно включить справа.</p>
          <p id="plError" role="alert" hidden></p>
          <div class="pl-actions">
            <button type="button" id="plRemove">${icon("trash",19)}<span>Удалить</span></button>
            <button type="submit" id="plSave" class="pl-bright">Сохранить</button>
          </div>
        </form>
      </dialog>`;
    for(const [value,name] of leads)by("Lead").add(new Option(name,value));
    by("Prev").onclick=()=>select(move(selection,-7));
    by("Next").onclick=()=>select(move(selection,7));
    by("Month").onclick=()=>{
      const jump=by("Jump");
      jump.value=selection;
      if(jump.showPicker)jump.showPicker();else jump.focus();
    };
    by("Jump").onchange=e=>{if(e.target.value)select(e.target.value)};
    by("Today").onclick=()=>select(today,"day");
    by("Day").onclick=()=>select(selection,"day");
    by("Week").onclick=()=>select(selection,"week");
    by("New").onclick=()=>edit();
    by("Mic").onclick=()=>{
      const mic=document.getElementById("mic");
      if(!mic||mic.disabled)return showMessage("Проверь доступ к микрофону.",true);
      mic.click();
      showMessage("Скажи, например, «Напомни завтра в девять позвонить»."); 
    };
    by("Quick").onsubmit=e=>{e.preventDefault();quick(by("Prompt").value.trim())};
    by("Close").onclick=()=>by("Editor").close();
    by("Remove").onclick=()=>{
      if(!editing)return;
      if(!by("Remove").classList.contains("pl-confirm")){
        by("Remove").classList.add("pl-confirm");
        by("Remove").querySelector("span").textContent="Подтвердить удаление";
        return;
      }
      change({action:"delete",id:editing.id});
    };
    by("Fields").onsubmit=e=>{
      e.preventDefault();
      change({action:"save",id:editing?.id,text:by("Text").value,date:by("Date").value,
              clock:by("Clock").value,lead:Number(by("Lead").value),weekdays:by("Repeat").checked});
    };
    by("Editor").oncancel=e=>{if(saving)e.preventDefault()};
    // A phrase sent by the existing listener is handled before chat routing in this view.
    document.getElementById("send")?.addEventListener("submit",e=>{
      if(!mounted||by("Editor").open)return;
      const input=document.getElementById("draft"), text=input.value.trim();
      if(/^(?:астра[, ]+)?напомни(?: мне)?[, ]+(?:о ч[её]м|чем|что|как|сколько|где|когда|какие)(?:\s|$)/i.test(text))return;
      if(!/^(?:астра[, ]+)?(?:напомни|(?:добавь|запиши|создай) задачу|через |(?:завтра|сегодня) в )/i.test(text))return;
      e.preventDefault();e.stopImmediatePropagation();input.value="";
      quick(text,true);
    },true);
    const mic=document.getElementById("mic");
    if(mic)new MutationObserver(syncMic).observe(mic,{attributes:true,attributeFilter:["class","title"]});
    const alarm=document.getElementById("reminder");
    if(alarm)new MutationObserver(()=>{if(mounted)refresh()}).observe(alarm,{attributes:true,attributeFilter:["hidden"]});
  }
  function syncMic(){
    if(!mounted)return;
    const mic=document.getElementById("mic");
    const on=mic?.classList.contains("accent")||false;
    by("Mic").setAttribute("aria-pressed",String(on));
    by("Mic").title=on?"Отключить микрофон":"Включить голосовой режим";
  }
  function edit(task=null, text="") {
    if(saving||by("Editor").open)return;
    editing=task;
    const next=new Date(Date.now()+3600000);
    next.setMinutes(Math.ceil(next.getMinutes()/5)*5);
    by("Title").textContent=task?"Изменить задачу":"Новая задача";
    by("Text").value=task?.text||text;
    by("Date").value=task?.date||(selection===today?key(next):selection);
    by("Clock").value=task?.clock||(selection===today?pad(next.getHours())+":"+pad(next.getMinutes()):"09:00");
    by("Lead").value=task?.lead??(selection<today?-1:0);
    by("Repeat").checked=false;
    by("Series").hidden=!!task;
    by("Remove").hidden=!task;
    by("Remove").classList.remove("pl-confirm");
    by("Remove").querySelector("span").textContent="Удалить";
    by("Error").hidden=true;
    by("Tip").textContent=(task?.weekdays?"Изменения затронут только эту дату. ":"")+"Напомню по местному времени, пока Астра запущена. Озвучку можно включить справа.";
    by("Editor").showModal();
    by("Text").focus();
  }
  function quick(text, spoken=false) {
    if(!text)return edit();
    if(!/\d{1,2}[:.]\d{2}|(?:^|\s)(?:через\s|в\s+(?:\d|ноль|один|два|три|четыр|пят|шест|сем|вос|дев|деся|двен))/i.test(text))
      return edit(null,text.replace(/^напомни(?: мне)?[, ]*/i,"").slice(0,140));
    change({action:"quick",text,date:spoken?today:selection},spoken);
  }
  function select(day,period=mode){
    if(day<"2000-01-01"||day>"2099-12-31")return;
    selection=day;mode=period;draw();by("List").scrollTop=0;
  }
  function card(row){
    const line=el("div","pl-task"+(row.done?" pl-done":""));
    const stamp=el("time","",row.clock);
    stamp.dateTime=row.date+"T"+row.clock;
    const check=el("button","pl-check");
    check.innerHTML=icon("check",16);
    check.title=row.done?"Вернуть в работу":"Отметить выполненной";
    check.setAttribute("aria-label",check.title+" · "+row.text);
    check.setAttribute("aria-pressed",String(row.done));
    check.onclick=()=>change({action:"check",id:row.id,done:!row.done});
    const box=el("button","pl-card");
    box.title="Изменить задачу";
    box.append(el("strong","",row.text));
    if(!row.done&&(row.lead>=0||row.weekdays)){
      const note=el("span","pl-detail");
      if(row.lead>=0)note.innerHTML=icon("bell",18);
      const lead=row.lead<0?"":row.sent?"Уже напомнила":leads.get(row.lead);
      note.append([lead,row.weekdays?"По будням":""].filter(Boolean).join(" · "));
      box.append(note);
    }
    box.onclick=()=>edit(row);
    line.append(stamp,check,box);
    return line;
  }
  function draw() {
    const start=monday(selection), end=move(start,6);
    by("Month").textContent=month(selection);
    by("Dates").replaceChildren();
    by("Prev").disabled=move(selection,-7)<"2000-01-01";
    by("Next").disabled=move(selection,7)>"2099-12-31";
    for(let i=0;i<7;i++){
      const d=move(start,i), btn=el("button","pl-day");
      btn.append(el("span","",names[i]),el("strong","",Number(d.slice(8))));
      btn.setAttribute("aria-pressed",String(selection===d));
      const count=records.filter(item=>item.date===d&&!item.done).length;
      if(count)btn.dataset.pending=String(count);
      if(d===today)btn.setAttribute("aria-current","date");
      btn.title=full(d)+(count?" · В работе "+count:"");
      btn.onclick=()=>select(d,"day");
      by("Dates").append(btn);
    }
    by("Day").setAttribute("aria-pressed",String(mode==="day"));
    by("Week").setAttribute("aria-pressed",String(mode==="week"));
    by("Today").hidden=selection===today;
    by("Heading").textContent=mode==="day"?label(selection):
      (start.slice(0,7)===end.slice(0,7)?Number(start.slice(8)):full(start))+" – "+full(end);
    const list=by("List"), fragment=document.createDocumentFragment();
    let previous="";
    for(const row of records){
      if(mode==="day"?row.date!==selection:row.date<start||row.date>end)continue;
      if(mode==="week"&&previous!==row.date){
        const dateButton=el("button","pl-group",label(row.date)+" · "+names[(date(row.date).getDay()+6)%7]);
        dateButton.onclick=()=>select(row.date,"day");
        fragment.append(dateButton);
      }
      fragment.append(card(row));
      previous=row.date;
    }
    if(!previous){
      const empty=el("div","pl-empty");
      empty.append(el("strong","",loaded?(mode==="week"?"На эту неделю пока нет задач":"На этот день пока нет задач"):"Загружаю расписание…"));
      if(loaded){
        const example=el("p","","Напиши внизу «Завтра в 10:30 встреча» или выбери время вручную.");
        const add=el("button","","Добавить задачу");
        add.onclick=()=>edit();
        empty.append(example,add);
      }
      fragment.append(empty);
    }
    list.replaceChildren(fragment);
  }
  function update(data,force=false) {
    if(!Array.isArray(data?.items)){showMessage(data?.error||"Не удалось прочитать расписание.",true);return}
    const next=JSON.stringify(data.items);
    if(!force&&signature===next&&data.today===lastDay)return;
    if(selection===today)selection=data.today;
    today=lastDay=data.today;
    records=data.items;signature=next;loaded=true;
    if(data.saved)selection=data.saved.date;
    draw();
  }
  async function refresh() {
    if(!mounted||saving)return;
    const id=++sequence;
    const data=await rpc("planner",{action:"list"});
    if(mounted&&id===sequence)update(data);
  }
  async function change(payload,spoken=false){
    if(saving)return;
    saving=true;
    const seq=++sequence;
    const controls=["Save","Close","Remove","Send","New"];
    controls.forEach(id=>by(id).disabled=true);
    try{
      const data=await rpc("planner",payload);
      if(!mounted||seq!==sequence)return;
      if(data?.error||!Array.isArray(data?.items)){
        const message=data?.error||"Не удалось сохранить задачу.";
        if(by("Editor").open){by("Error").hidden=false;by("Error").textContent=message}
        else showMessage(message,true);
        return;
      }
      if(by("Editor").open)by("Editor").close();
      if(!spoken&&by("Prompt").value.trim()===payload.text)by("Prompt").value="";
      update(data,true);
      if(data.saved){
        const row=data.saved;
        const line=(payload.weekdays?"Создала 10 задач с ":row.done?"Сохранила задачу на ":"Запланировала на ")+full(row.date)+" в "+row.clock;
        showMessage(line);
        if(spoken&&typeof say==="function"&&!working&&!talking)say(line);
      }else if(payload.action==="delete")showMessage("Задача удалена.");
    }finally{
      controls.forEach(id=>by(id).disabled=false);
      saving=false;
      if(mounted&&seq!==sequence)refresh();
    }
  }
  function open(){
    if(mounted)return refresh();
    mounted=true;
    if(!by("Dates"))build();
    const alarm=document.getElementById("reminder");
    if(alarm&&alarm.parentNode!==view){
      marker=document.createComment("reminder position");
      alarm.replaceWith(marker);view.append(alarm);
    }
    view.hidden=false;
    syncMic();draw();
    timer=setInterval(()=>{if(!document.hidden)refresh()},10000);
    return refresh();
  }
  function close(){
    if(!mounted)return;
    mounted=false;sequence++;
    clearInterval(timer);clearTimeout(toast);
    if(by("Editor").open)by("Editor").close();
    by("Status").hidden=true;
    const alarm=document.getElementById("reminder");
    if(marker&&alarm)marker.replaceWith(alarm);
    marker=null;view.hidden=true;
  }
  return {open,close,refresh,compose:text=>edit(null,text)};
})();
