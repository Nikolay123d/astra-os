/* Trusted, packaged function invoked with JSON data in an isolated JS world. */
(function({action:a,arg:q=""}){
 const all=sel=>Array.from(document.querySelectorAll(sel));
 const visible=e=>!!e&&e.getClientRects().length&&getComputedStyle(e).visibility==="visible"&&getComputedStyle(e).opacity!=="0";
 const norm=s=>String(s||"").replace(/\s+/g," ").trim().toLowerCase().replace(/ё/g,"е");
 const ok=(message,more={})=>({state:"VERIFIED",message,...more});
 const fail=(message,state="FAILED")=>({state,message});
 const one=xs=>xs.length===1?xs[0]:xs.length?fail("Вижу несколько вариантов. Уточни название.","NEEDS_CLARIFICATION"):fail("Не нашла подходящий элемент на странице.");
 const sensitive=/войти|логин|регистрац|парол|капч|оплат|плат[еёі]ж|купить|заказ|подтверд|удалить|скачать|отправить|увійти|вхід|логін|реєстрац|купити|замовити|підтверд|видалити|завантажити|надіслати|відправити|обліковий запис|sign.?in|log.?in|password|captcha|checkout|billing|payment|purchase|buy|bank|credit.card|one.time|authoriz|delete|download|submit|send/i;
 const blocked=()=>fail("Здесь нужен человек. Выполни действие самостоятельно.","PERMISSION_REQUIRED");
 const meta=e=>[e.name,e.id,e.autocomplete,e.getAttribute("aria-label"),e.placeholder,e.title].join(" ");
 const credential='input[type=password],input[autocomplete=one-time-code],iframe[src*="captcha"],iframe[src*=challenges],[id*="captcha"],#challenge-form,input[autocomplete^="cc-"],input[name*="otp" i],input[autocomplete=current-password],input[autocomplete=new-password]';
 if(!["https:","http:","about:"].includes(location.protocol)||sensitive.test(location.pathname)||all(credential).some(visible))return {...blocked(),requiresLogin:true};
 if(a==="inspect")return ok("Страница доступна.",{ready:document.readyState!=="loading",active:document.visibilityState==="visible",title:document.title.slice(0,200)});
 if(a==="find"){
   const found=window.find(q,false,false,true,false,false,false);
   return found&&norm(String(getSelection()))===norm(q)?ok("Нашла совпадение на странице."):fail("Такого текста на странице не вижу.");
 }
 if(a==="result"||a==="resultNew"){
   const links=all('a[href] > h3, h2 > a[href], a[data-testid="result-title-a"], a.result__a, [data-result] a[href], a[data-result]').map(e=>e.closest("a")).filter(e=>visible(e)&&/^https?:/.test(e.href));
   const link=[...new Set(links)][Number(q)-1];
   if(!link)return fail("Не нашла такой результат поиска.");
   if(sensitive.test(link.innerText+" "+link.href))return blocked();
   return ok("Нашла результат.",{link:link.href});
 }
 if(a==="focus"||a==="type"||a==="typeSearch"){
   const inputs=all('input[type="search"],input[type="text"],input:not([type]),textarea').filter(e=>visible(e)&&!e.readOnly&&!e.disabled&&!sensitive.test(meta(e)));
   const candidates=inputs.filter(e=>e.type==="search"||/search|поиск|найти|пошук|знайти|^q /i.test(meta(e))||e.getAttribute("role")==="searchbox");
   const e=one(a==="type"&&inputs.includes(document.activeElement)?[document.activeElement]:candidates.length?candidates:a==="type"?inputs:[]);
   if(e.state)return e;
   if(e.form&&sensitive.test(e.form.action))return blocked();
   e.focus();
   if(document.activeElement!==e)return fail("Не получилось выбрать поле.");
   if(a==="focus")return ok("Выбрала поле поиска.");
   if(!e.isConnected||!visible(e)||e.disabled||e.readOnly||sensitive.test(meta(e))||all(credential).some(visible))return blocked();
   if(!q||sensitive.test(q)||/cookie|api[ _-]?key|\botp\b|\d{6}/i.test(q))return blocked();
   if(e.value&&e.value!==q)return fail("В поле уже есть текст. Очисти его вручную.","NEEDS_CLARIFICATION");
   e.value=q;
   e.dispatchEvent(new Event("input",{bubbles:true}));
   e.dispatchEvent(new Event("change",{bubbles:true}));
   return e.isConnected&&visible(e)&&e.value===q?ok("Проверила текст в поле."):fail("Поле не приняло текст.");
 }
 if(a==="click"||a==="color"){
   const matches=all('button,[role="button"],input[type="button"],input[type="submit"]').filter(e=>visible(e)&&!e.disabled&&e.getAttribute("aria-disabled")!=="true").filter(e=>{
     if(a==="click")return [e.innerText,e.value,e.getAttribute("aria-label"),e.title].some(x=>norm(x)===norm(q));
     const [r,g,b]=(getComputedStyle(e).backgroundColor.match(/\d+/g)||[]).map(Number);
     return ({blue:b>100&&b-r>45&&b-g>20,red:r>100&&r-g>45&&r-b>35,green:g>80&&g-r>30&&g-b>15,yellow:r>150&&g>130&&b+65<Math.min(r,g)})[q];
   });
   const e=one(matches);
   if(e.state)return e;
   const label=norm(e.innerText||e.value||e.getAttribute("aria-label")||e.title);
   if(!label||sensitive.test(label+" "+e.getAttribute("aria-label")+" "+e.title)||e.closest("a[download]")||
     e.form&&e.type==="submit"&&(!/^(поиск|найти|пошук|знайти|search|go)$/i.test(label)||e.form.method!=="get"||sensitive.test(e.form.action)))return blocked();
   const box=e.getBoundingClientRect();
   if(box.y<0||box.bottom>innerHeight||box.x<0||box.right>innerWidth)e.scrollIntoView({block:"center",inline:"center",behavior:"instant"});
   const target=e.getBoundingClientRect();
   const pointed=document.elementFromPoint(target.left+target.width/2,target.top+target.height/2);
   if(!pointed||!e.contains(pointed))return fail("Кнопка перекрыта другим элементом.");
   const before=document.body.innerText,original=e.outerHTML;
   e.click();
   return !e.isConnected||e.outerHTML!==original||before!==document.body.innerText?ok("Кнопка изменила страницу."):fail("Нажала один раз. Изменение страницы не подтверждено, повторять не буду.");
 }
 if(["up","down","top","bottom"].includes(a)){
   const y=scrollY,delta=Math.round(innerHeight*(q==="small"?.24:.8));
   scrollTo({top:a==="top"?0:a==="bottom"?document.documentElement.scrollHeight:y+(a==="up"?-delta:delta),behavior:"instant"});
   return (a==="top"?scrollY===0:a==="bottom"?scrollY+innerHeight>=document.documentElement.scrollHeight-2:a==="down"?scrollY>y:scrollY<y)?ok("Прокрутила страницу.",{y:scrollY}):fail("Дальше прокрутить не удалось.");
 }
 if(a==="exitfull"){
   if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});
   return ok("Проверяю выход из полноэкранного режима.");
 }
 if(a==="checkexit")return !document.fullscreenElement?ok("Вышла из полноэкранного режима."):fail("Страница осталась в полноэкранном режиме.");
 const media=all("video,audio").filter(e=>visible(e)&&e.readyState>=1);
 const v=one(media);
 if(v.state)return v;
 if(a==="fullscreen"){v.requestFullscreen().catch(()=>{});return ok("Проверяю полноэкранный режим.")}
 if(a==="checkfull")return document.fullscreenElement===v?ok("Развернула видео на весь экран."):fail("Браузер не разрешил полноэкранный режим.");
 if(a==="play"){v.play().catch(()=>{});return ok("Проверяю воспроизведение.",{time:v.currentTime})}
 if(a==="checkplay")return !v.paused&&!v.ended&&v.readyState>=2&&v.currentTime>Number(q)?ok("Видео воспроизводится."):fail("Не смогла подтвердить воспроизведение. Нажми Play на странице.");
 if(a==="pause"){v.pause();return v.paused?ok("Поставила на паузу."):fail("Не получилось поставить на паузу.")}
 if(a==="mute"||a==="unmute"){
   v.muted=a==="mute";
   return v.muted===(a==="mute")?ok(v.muted?"Выключила звук.":"Вернула звук."):fail("Не получилось изменить состояние звука.");
 }
 if(["volume","louder","softer"].includes(a)){
   const value=a==="volume"?Number(q)/100:Math.max(0,Math.min(1,v.volume+(a==="louder"?.1:-.1)));
   v.volume=value;
   return Math.abs(v.volume-value)<.001?ok("Громкость "+Math.round(v.volume*100)+" %.",{volume:v.volume}):fail("Не получилось изменить громкость.");
 }
 return fail("Это действие на странице недоступно.","UNSUPPORTED");
})
