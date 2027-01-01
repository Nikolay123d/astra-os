/* Optional resources live on the latest reply. The bridge owns credentials
   and provider order. No keys go to the composer or into chat history. */
window.Resources125=(()=>{
 "use strict";
 const resumes=new WeakMap(),dismissed=new Set();
 function take(form,text){
   const obj=resumes.get(form);resumes.delete(form);
   return obj?.id===sid&&obj.text===text?obj.payload:null;
 }
 function stateText(code,t){
   const labels={
    active:t("Подключён","Підключено","Connected"),disabled:t("Отключён","Вимкнено","Disabled"),
    cf_access:t("Проверь Account ID и право Workers AI","Перевір Account ID і дозвіл Workers AI","Check Account ID and Workers AI permission"),
    invalid_key:t("Ключ не принят","Ключ відхилено","Invalid key"),rate_limited:t("Лимит запросов","Ліміт запитів","Rate limited"),
    quota_exhausted:t("Квота исчерпана","Квоту вичерпано","Quota exhausted"),
    exhausted:t("Нет свободной квоты","Немає вільної квоти","Quota exhausted"),
    unconfigured:t("Нет подключения","Не підключено","Not connected"),
    unavailable:t("Сервис недоступен","Сервіс недоступний","Unavailable"),
    success:t("Готово","Готово","Success"),failed:t("Ошибка","Помилка","Failed"),
    ok:"OK",network:t("Нет ответа","Немає відповіді","No response"),blocked:t("Заблокировано","Заблоковано","Blocked"),
    format:t("Проверь формат ключа","Перевір формат ключа","Check key format"),
    missing:t("Ключ не задан","Ключ не вказано","No key"),scope_missing:t("Нет права","Немає права","Missing permission")+" Make calls to Inference Providers",
    dns:t("Ошибка DNS","Помилка DNS","DNS error"),tls:t("Ошибка TLS","Помилка TLS","TLS error"),
    certificate:t("Ошибка сертификата","Помилка сертифіката","Certificate error"),proxy:t("Проверь прокси","Перевір проксі","Check proxy"),
    refused:t("Соединение отклонено","З’єднання відхилено","Connection refused"),interrupted:t("Соединение прервано","З’єднання перервано","Connection interrupted"),
    response:t("Ответ не подтверждён","Відповідь не підтверджено","Unverified response"),
    service:t("Сервис недоступен","Сервіс недоступний","Service unavailable"),forbidden:t("Нет доступа","Немає доступу","Access denied"),
    not_found:t("Данные не найдены","Дані не знайдено","Not found"),anonymous:t("Нужен личный ключ","Потрібен особистий ключ","Personal key required"),
    shared:t("Общий ключ","Спільний ключ","Shared key"),redirect:t("Перенаправление запрещено","Переспрямування заборонене","Redirect blocked"),
    http:t("Ошибка HTTP","Помилка HTTP","HTTP error"),
    rejected:t("Результат отклонён","Результат відхилено","Rejected"),empty:t("Пустой ответ","Порожня відповідь","Empty response"),
    cancelled:t("Отменено","Скасовано","Cancelled"),cooldown:t("Пауза","Пауза","Cooldown"),
    no_safe_results:t("Нет подходящих результатов","Немає відповідних результатів","No suitable results"),
    skipped:t("Пропущен","Пропущено","Skipped"),timeout:t("Истекло время","Час вичерпано","Timeout")
   };
   return typeof code==="string"&&Object.hasOwn(labels,code)?labels[code]:String(code||"");
 }
 function receipt(el,record,t){
   if(!record)return;
   const events=Array.isArray(record.events)?record.events.filter(e=>e&&typeof e==="object"):[];
   if(!record.summary&&!events.length)return;
   const info=node(events.length?"details":"div","");info.className="resourceTrail125";
   info.append(node(events.length?"summary":"span",record.summary||t("Переходы между сервисами","Переходи між сервісами","Service history")));
   for(const e of events){
     const label=[e.name||e.slot||e.layer,e.status==="active"&&e.reason?"":stateText(e.status,t),e.code,e.reason!==e.status?stateText(e.reason,t):""].filter(Boolean).join(" · ");
     if(label)info.append(node("div",label));
   }
   el.append(info);
 }
 function profile(data,successful){
   if(!data?.providers||!data.states||!Array.isArray(data.order))return;
   order=[...new Set([...successful,...data.order])].filter(s=>Object.hasOwn(data.providers,s));config={...data,order:order.slice()};
   updateActive116();
   $("active").hidden=["commands","local"].includes(config.mode);$("modelChoice112").hidden=!$("active").hidden;
 }
 function render(el,m,t){
   receipt(el,m.resourceManifest,t);
   const request=m.resourceRequest;
   if(!request?.active||!["images","search","llm"].includes(request.layer)||!/^[a-f0-9]{16}$/i.test(request.id))return;
   const {layer,id}=request,session=sid,token=session+"|"+id;
   const last=()=>sessions.find(s=>s.id===session)?.messages;
   if(dismissed.has(token)||last()?.at(-1)?.resourceRequest?.id!==id)return;
   const previous=last().at(-2),original=previous?.role==="user"?previous.text?.trim():"";
   const done=!!request.completed,search=layer==="search",llm=layer==="llm",images=layer==="images";
   const card=node("div","");card.className="resourceCard125";card.dataset.layer=layer;
   const title=images?t("Генерация картинок","Генерація зображень","Image generation"):search?t("Поиск","Пошук","Search"):t("Модель для ответа","Модель для відповіді","Chat model");
   card.append(node("strong",title+" · "+stateText(request.reason,t)));
   const note=done?t("Ответ уже в чате. Можно подключить сервис для следующих запросов.","Відповідь уже в чаті. Можна підключити сервіс для наступних запитів.","The answer is in chat. Connect a service for future requests."):
    t("Выбери один или несколько сервисов. После успешной проверки хотя бы одного ключа я продолжу запрос в этом чате.",
      "Вибери один або кілька сервісів. Після успішної перевірки хоча б одного ключа я продовжу запит у цьому чаті.",
      "Choose one or more services. Once at least one key is verified, I’ll resume this request in this chat.");
   card.append(node("div",images&&!done?
     t("Можно выбрать AI Horde без регистрации или сервис со своим ключом. После подтверждения я продолжу запрос в этом чате.",
       "Можна вибрати AI Horde без реєстрації або сервіс із власним ключем. Після підтвердження я продовжу запит у цьому чаті.",
       "Choose AI Horde without registration or use your own service key. Once confirmed, I’ll resume in this chat."):note));
   const links=node("div",""),panel=node("div",""),feedback=node("div","");
   panel.hidden=true;links.className="resourceLinks125";feedback.setAttribute("role","status");
   card.append(links,panel,feedback);el.append(card);
   const selected=new Map();
   let busy=false;
   const current=()=>card.isConnected&&sid===session&&last()?.at(-1)?.resourceRequest?.id===id&&!dismissed.has(token);
   const ready=()=>current()&&active&&!working&&!connecting&&$("gate").hidden&&!$("profileDialog").open&&!$("modelDialog").open&&!$("conversation112").hidden;
   const wait=t("Вернись в этот чат после завершения действия.","Повернися в цей чат після завершення дії.","Return to this chat when the current action finishes.");
   function lock(value){
     busy=value;card.setAttribute("aria-busy",String(value));
     for(const item of card.querySelectorAll("input,button"))item.disabled=value;
   }
   function clear(){
     for(const field of card.querySelectorAll("input[type=password]"))field.value="";
   }
   function dismiss(){
     clear();dismissed.add(token);card.remove();
   }
   function button(action,label,fn){
     const b=node("button",label,async event=>{
       if(!event.isTrusted||busy||b.disabled||!current())return;
       if(!ready()){feedback.textContent=wait;return}
       lock(true);
       try{await fn()}catch{if(current())feedback.textContent=t("Не удалось подтвердить результат.","Не вдалося підтвердити результат.","Could not confirm the result.")}
       finally{if(current())lock(false)}
     });
     b.type="button";b.dataset.action=action;return b;
   }
   function resume(action,slots=[]){
     clear();
     if(!ready()){feedback.textContent=wait;return}
     if(done){dismiss();return}
     if(!original||startupJobs119.has("model")&&config.mode==="commands"){
       feedback.textContent=t("Открой «Модели» и проверь подключение.","Відкрий «Моделі» й перевір підключення.","Open Models to check the connection.");return;
     }
     const field=$("draft"),before=field.value,form=$("send");
     resumes.set(form,{id:session,text:original,payload:{resourceResume:id,resourceAction:action,resourceOrder:slots}});
     try{field.value=original;form.requestSubmit()}finally{resumes.delete(form);field.value=before}
     if(working)card.remove();
   }
   function secret(label,maxLength){
     const field=node("input","");field.type="password";field.autocomplete="off";field.spellcheck=false;
     field.maxLength=maxLength;field.placeholder=label;field.setAttribute("aria-label",label);return field;
   }
   const rank=node("div","");
   function updateRank(){
     rank.textContent=selected.size?t("Порядок","Порядок","Order")+" · "+Array.from(selected.values(),row=>row.meta.name).join(" → "):"";
   }
   const clean=(reply,secrets=[])=>{
     let message=String(reply.message||reply.error||(reply.ok?t("Готово","Готово","Done"):t("Ошибка","Помилка","Failed")));
     for(const s of secrets)if(s)message=message.replaceAll(s,"•••");
     return message;
   };
   function provider(slot,meta){
     const anonymous=slot==="horde_anon_image";
     const row=node("div",""),head=node("div",""),label=node("label",""),tick=node("input","");
     row.className="resourceSlot125";row.dataset.slot=slot;tick.type="checkbox";
     label.append(tick,node("span",meta.name||slot));
     const open=button("open",(anonymous?t("Условия сервиса","Умови сервісу","Terms"):t("Получить ключ","Отримати ключ","Get key"))+" ↗",async()=>{
       const r=await rpc("resource125",{action:"open",layer,slot});
       if(current())feedback.textContent=clean(r);
     });
     head.append(label,open);row.append(head);
     const state=anonymous&&!meta.connected?"":stateText(meta.reason||(!meta.connected&&meta.status==="disabled"?"missing":meta.status),t)||(meta.connected?stateText("active",t):"");
     const note=[state,meta.model,meta.quota].filter(Boolean).join(" · ");
     if(note)row.append(node("div",note));
     const inputs=node("div",""),key=secret(t("API-ключ","API-ключ","API key")+" · "+meta.name,llm?500:1024),account=meta.account?secret("Account ID · "+meta.name,96):null;
     inputs.className="serviceFields125";inputs.hidden=true;
     if(slot==="cf_image"&&account){
       account.placeholder="1 · Account ID · 32 hex";
       key.placeholder="2 · API Token · cfut_… / cfat_…";
     }
     if(account)inputs.append(account);inputs.append(key);
     const result=node("div","");result.setAttribute("role","status");
     if(!anonymous)row.append(inputs);row.append(result);
     tick.onchange=e=>{
       if(!e.isTrusted||busy||!current()){tick.checked=selected.has(slot);return}
       inputs.hidden=!tick.checked;
       if(tick.checked){selected.set(slot,{meta,key,account,result,anonymous});if(!anonymous)(account||key).focus()}
       else{selected.delete(slot);key.value="";if(account)account.value=""}
       updateRank();
     };
     return row;
   }
   async function connect(){
     if(!selected.size){feedback.textContent=t("Выбери сервис.","Вибери сервіс.","Select a service.");return}
     const warning=t("AI Horde передаёт описание изображения компьютеру добровольца, в том числе при переключении сервисов. Не добавляй личные данные. Разрешить передачу?",
      "AI Horde передає опис зображення комп’ютеру добровольця, зокрема під час зміни сервісів. Не додавай особистих даних. Дозволити передачу?",
      "AI Horde shares the prompt with a volunteer computer, including on fallback. Don’t include personal data. Allow this?");
     for(const {meta,key,account,anonymous} of selected.values()){
       if(anonymous)continue;
       if(!key.value.trim()||account&&!account.value.trim()){feedback.textContent=t("Заполни поля","Заповни поля","Complete the fields")+" · "+meta.name;return}
     }
     if(selected.has("horde_anon_image")&&!confirm(t(
       "AI Horde без регистрации передаст описание добровольцу, в том числе при переключении сервисов. Задания публичные. Описание и картинку могут увидеть другие люди. Низкий приоритет. Не добавляй личные данные. Разрешить передачу?",
       "AI Horde без реєстрації передасть опис добровольцю, зокрема під час зміни сервісів. Завдання публічні. Опис і зображення можуть побачити інші люди. Низький пріоритет. Не додавай особистих даних. Дозволити передачу?",
       "AI Horde without registration shares your prompt with a volunteer, including on fallback. Anonymous jobs are public and have low priority. Other people may see the prompt and result. Don’t include personal data. Allow this?")))return;
     if(selected.has("horde_image")&&!confirm(warning))return;
     const ok=[];
     for(const [slot,{meta,key,account,result,anonymous}] of selected){
       if(!ready()){clear();return}
       feedback.textContent=t("Проверяю","Перевіряю","Checking")+" · "+meta.name+"…";
       if(anonymous||slot==="hf_image"||slot==="horde_image")feedback.textContent+=t(" До 40 с с учётом повторного соединения."," До 40 с з урахуванням повторного з’єднання."," Up to 40 s including a retry.");
       const payload=anonymous?{action:"check",layer,slot,volunteerConsent:true}:{action:"check",layer,slot,key:key.value.trim(),account:account?.value.trim()||"",volunteerConsent:slot==="horde_image"};
       key.value="";if(account)account.value="";
       let r;
       try{r=await rpc("resource125",payload)}catch{r={ok:false}}
       if(!current()){clear();return}
       result.textContent=clean(r,[payload.key,payload.account]);
       if(r.ok===true){ok.push(slot);if(llm)profile(r.profile,ok)}
     }
     if(!ok.length){
       feedback.textContent=selected.has("horde_anon_image")?t("Нет доступных сервисов. См. причину выше.","Немає доступних сервісів. Причина вище.","No service available. See the error above."):t("Нет проверенных ключей. См. причину рядом с сервисом.","Немає перевірених ключів. Дивись причину біля сервісу.","No keys verified. Check the message next to the service.");
       selected.values().next().value.result.scrollIntoView({block:"nearest"});return;
     }
     if(done){
       panel.hidden=true;choose.hidden=true;
       feedback.textContent=t("Подключено для следующих запросов","Підключено для наступних запитів","Connected for future requests")+" · "+ok.map(k=>selected.get(k).meta.name).join(" → ");
       return;
     }
     feedback.textContent=t("Продолжаю запрос…","Продовжую запит…","Resuming…");resume("retry",ok);
   }
   const choose=button("choose",llm?t("Подключить облачную модель","Підключити хмарну модель","Connect cloud model"):t("Выбрать сервисы","Вибрати сервіси","Choose services"),async()=>{
     if(!panel.hidden){clear();panel.hidden=true;selected.clear();feedback.textContent="";return}
     feedback.textContent=t("Проверяю настройки…","Перевіряю налаштування…","Checking settings…");
     const response=await rpc("resource125",{action:"status",layer});
     if(!current())return;
     const providers=response.providers||{},names=Object.keys(providers);
     if(!names.length){feedback.textContent=response.error||t("Нет доступных сервисов.","Немає доступних сервісів.","No available services.");return}
     const slots=[...new Set([...(response.order||[]),...names])].filter(x=>Object.hasOwn(providers,x));
     selected.clear();updateRank();feedback.textContent="";
     panel.replaceChildren(node("div",t("Приоритет задаётся порядком выбора. Проверка и запросы могут расходовать квоту. Проверь условия тарифов. Запрос может передаваться подключённым сервисам по очереди.",
       "Пріоритет задається порядком вибору. Перевірка й запити можуть витрачати квоту. Перевір умови тарифів. Запит може передаватися підключеним сервісам по черзі.",
       "Selection order sets priority. Checks and requests can use your quota. Check pricing. Connected services may receive your request in turn.")));
     const groups=[
       [["free"],t("Бесплатная очередь","Безкоштовна черга","Free queue")],
       [["regular"],t("Регулярные квоты","Регулярні квоти","Recurring quotas")],
       [["starter","trial"],t("Стартовые и пробные","Стартові й пробні","Starter and trial")],
       [[],t("Другие условия","Інші умови","Other terms")]
     ];
     const rest=new Set(slots);
     if(images&&slots.includes("horde_anon_image")&&slots.includes("horde_image"))
       panel.prepend(node("small",t("Сервисов","Сервісів","Providers")+" · "+(slots.length-1)+" / "+t("Способов подключения","Способів підключення","Connection options")+" · "+slots.length));
     for(const [types,title] of groups){
       const group=Array.from(rest).filter(s=>providers[s]&&(!types.length||types.includes(providers[s].quotaType)));
       if(!group.length)continue;
       panel.append(node("strong",title));
       for(const slot of group){rest.delete(slot);panel.append(provider(slot,providers[slot]))}
     }
     panel.append(rank,button("check",t("Проверить и сохранить","Перевірити й зберегти","Verify and save"),connect));
     panel.hidden=false;
   });
   links.append(choose);
   if(llm){
     links.append(button("models",t("Открыть модели","Відкрити моделі","Open Models"),()=>{clear();window.Shell112.open("models")}));
     if(!done)links.append(button("local",t("Повторить с активной моделью","Повторити з активною моделлю","Retry with current model"),()=>resume("local")));
   }
   if(request.allowSkip)links.append(button("skip",done?t("Скрыть","Приховати","Dismiss"):
     images?t("Продолжить без генерации картинок","Продовжити без генерації зображень","Continue without images"):
     search?t("Продолжить с открытым поиском","Продовжити з відкритим пошуком","Continue with open search"):
     t("Пропустить","Пропустити","Skip"),()=>resume("skip")));
 }
 return {render,take,status:code=>stateText(code,ru=>ru)};
})();
