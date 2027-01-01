/* Trusted, packaged function invoked with JSON data in an isolated JS world. */
(function astraDom127({action:a,arg:q=""},ctx=globalThis,depth=0){
 // Only media controls may enter an unsandboxed, same-origin frame. Each
 // document gets its own security checks and isolated-world playback state.
 const {document,location,innerWidth,innerHeight}=ctx;
 const getComputedStyle=e=>ctx.getComputedStyle(e);
 if(a==="down"&&q==="player"){a="locatePlayer";q=""}
 const roots=[document];
 for(const root of roots)for(const e of root.querySelectorAll("*"))if(e.shadowRoot)roots.push(e.shadowRoot);
 const all=sel=>roots.flatMap(root=>Array.from(root.querySelectorAll(sel)));
 const host=e=>e?.getRootNode?.().host;
 const contains=(parent,e)=>{
   for(let p=e;p;p=host(p))if(parent.contains(p))return true;
   return false;
 };
 const nearest=(e,sel)=>{
   for(let p=e;p;p=host(p)){const n=p.closest?.(sel);if(n)return n}
   return null;
 };
 const at=(x,y)=>{
   let hit=document.elementFromPoint(x,y);
   for(let depth=0;hit?.shadowRoot&&depth<32;depth++){
     const inner=hit.shadowRoot.elementFromPoint?.(x,y);
     if(!inner||inner===hit)break;
     hit=inner;
   }
   return hit;
 };
 const ref=(e,id)=>(e.getRootNode?.()||document).getElementById(id);
 const visible=e=>!!e&&e.getClientRects().length&&getComputedStyle(e).visibility==="visible"&&getComputedStyle(e).opacity!=="0";
 const norm=s=>String(s||"").normalize("NFKC").replace(/[\u00ad\u200b-\u200f\ufeff]/g,"").replace(/\s+/g," ").trim().toLowerCase().replace(/ё/g,"е");
 const ok=(message,more={})=>({state:"VERIFIED",message,...more});
 const fail=(message,state="FAILED")=>({state,message});
 const one=xs=>xs.length===1?xs[0]:xs.length?fail("Вижу несколько вариантов. Уточни название.","NEEDS_CLARIFICATION"):fail("Не нашла подходящий элемент на странице.");
 const sensitive=/войти|логин|регистрац|парол|капч|оплат|плат[еёі]ж|купить|заказ|подтверд|удалить|скачать|отправить|увійти|вхід|логін|реєстрац|купити|замовити|підтверд|видалити|завантажити|надіслати|відправити|обліковий запис|sign.?in|log.?in|password|captcha|checkout|billing|payment|purchase|buy|bank|credit.card|one.time|authoriz|delete|download|submit|send/i;
 const blocked=()=>fail("Здесь нужен человек. Выполни действие самостоятельно.","PERMISSION_REQUIRED");
 const meta=e=>[e.name,e.id,e.autocomplete,e.getAttribute("aria-label"),e.placeholder,e.title].join(" ");
 const credential='input[type=password],input[autocomplete=one-time-code],iframe[src*="captcha"],iframe[src*=challenges],[id*="captcha"],#challenge-form,input[autocomplete^="cc-"],input[name*="otp" i],input[autocomplete=current-password],input[autocomplete=new-password]';
 const challenge='iframe[title*="captcha" i],iframe[src*="captcha" i],iframe[src*="challenges.cloudflare" i],.g-recaptcha,.h-captcha,.cf-turnstile,#challenge-form,#recaptcha,[id*="captcha" i]';
 if(/^\/(?:sorry(?:\/|$)|captcha(?:\/|$)|challenge(?:\/|$))/i.test(location.pathname)||all(challenge).some(visible))
   return {state:"PERMISSION_REQUIRED",requiresLogin:true,message:"На странице проверка безопасности. Пройди её вручную и верни управление Астре."};
 if(!["https:","http:","about:"].includes(location.protocol)||sensitive.test(location.pathname)||all(credential).some(visible))return {...blocked(),requiresLogin:true};
 const shown=e=>visible(e)&&!nearest(e,'[inert],[hidden],[aria-hidden=true]')&&
   (!e.checkVisibility||e.checkVisibility({opacityProperty:true,visibilityProperty:true}));
 const dialogs=all('dialog[open],[role="dialog"],[role="alertdialog"],[aria-modal="true"]').filter(e=>{
   if(!shown(e))return false;
   const r=e.getBoundingClientRect();
   return r.right>0&&r.left<innerWidth&&r.bottom>0&&r.top<innerHeight;
 });
 const activeDialogs=dialogs.filter(e=>!dialogs.some(other=>other!==e&&contains(e,other)));
 const scope=activeDialogs.length===1?activeDialogs[0]:document;
 const within=sel=>scope===document?all(sel):all(sel).filter(e=>contains(scope,e)&&e!==scope);
 if(a==="inspect")return ok("Страница доступна.",{ready:document.readyState!=="loading",active:document.visibilityState==="visible",title:document.title.slice(0,200)});
 if(activeDialogs.length>1&&a!=="pointerOutcome")return fail("На странице несколько открытых окон. Сначала выбери одно вручную.","NEEDS_CLARIFICATION");
 if(a==="find"){
   const found=window.find(q,false,false,true,false,false,false);
   return found&&norm(String(getSelection()))===norm(q)?ok("Нашла совпадение на странице."):fail("Такого текста на странице не вижу.");
 }
 if(a==="result"||a==="resultNew"){
   const links=within('a[href] > h3, h2 > a[href], a[data-testid="result-title-a"], a.result__a, [data-result] a[href], a[data-result]').map(e=>e.closest("a")).filter(e=>shown(e)&&/^https?:/.test(e.href));
   const link=[...new Set(links)][Number(q)-1];
   if(!link)return fail("Не нашла такой результат поиска.");
   if(sensitive.test(link.innerText+" "+link.href))return blocked();
   return ok("Нашла результат.",{link:link.href});
 }
 if(a==="focus"||a==="type"||a==="typeSearch"){
   const inputs=within('input[type="search"],input[type="text"],input:not([type]),textarea').filter(e=>shown(e)&&!e.readOnly&&!e.disabled&&!sensitive.test(meta(e)));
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
 const names=e=>[e.innerText,e instanceof HTMLInputElement?e.value:"",e.getAttribute("aria-label"),e.title,
   (e.getAttribute("aria-labelledby")||"").split(/\s+/).map(id=>ref(e,id)?.textContent).join(" "),
   e.querySelector("img[alt]")?.alt,
   !e.innerText?.trim()?e.querySelector('[aria-label]:not([aria-hidden=true])')?.getAttribute("aria-label"):""
 ].map(norm).filter(Boolean);
 const controls='button,[role="button"],input[type="button"],input[type="submit"],[role="tab"],[role="menuitem"],[role="link"],summary';
 const eligible=e=>contains(scope,e)&&shown(e)&&!e.matches(":disabled")&&!nearest(e,'[aria-disabled=true]')&&getComputedStyle(e).pointerEvents!=="none";
 const mark=e=>JSON.stringify([names(e),...["aria-expanded","aria-pressed","aria-checked","aria-selected","data-state","aria-disabled","disabled","open","aria-controls"].map(k=>e.getAttribute(k))]);
 const hit=(e,p)=>{
   if(document.visibilityState!=="visible"||p.x<0||p.x>=innerWidth||p.y<0||p.y>=innerHeight)return false;
   const child=at(p.x,p.y);
   if(!contains(e,child))return false;
   if(["up","down","top","bottom"].includes(a))return true;
   // A parent card can contain a separate action. Never send its click to
   // a nested link, submit button or other control.
   const inner=nearest(child,controls+',a[href],input,textarea,select,[contenteditable=true]');
   return !inner||inner===e||!contains(e,inner);
 };
 const aim=e=>{
   const r=e.getBoundingClientRect();
   const left=Math.max(0,r.left),right=Math.min(innerWidth,r.right),top=Math.max(0,r.top),bottom=Math.min(innerHeight,r.bottom);
   if(right-left<2||bottom-top<2)return;
   for(const [x,y] of [[.5,.5],[.25,.5],[.75,.5],[.5,.25],[.5,.75],[.1,.1],[.9,.1],[.1,.9],[.9,.9]]){
     const p={x:Math.floor(left+(right-left)*x),y:Math.floor(top+(bottom-top)*y)};
     if(hit(e,p))return p;
   }
 };
 const aliases=[
   ["принять все","принимаю все","прийняти все","прийняти всі","прийняти всі файли cookie","accept all","accept all cookies","принять все файлы cookie","принять все cookie","принять все куки","přijmout vše","přijmout všechny soubory cookie"],
   ["воспроизвести","play","грати","відтворити"],["поиск","найти","search","знайти","пошук"]
 ];
 const color=e=>{
   const style=getComputedStyle(e),m=style.backgroundColor.match(/^rgb\((\d+),\s*(\d+),\s*(\d+)\)$/);
   if(!m||style.backgroundImage!=="none")return "";
   const [,r,g,b]=m.map(Number);
   return Math.max(r,g,b)<=50?"black":b>100&&b-r>45&&b-g>20?"blue":r>100&&r-g>45&&r-b>35?"red":g>80&&g-r>30&&g-b>15?"green":r>150&&g>130&&b+65<Math.min(r,g)?"yellow":"";
 };
 // An exact cookie request is the only supported POST consent. No guessed
 // colour, arbitrary forms or form-action overrides. Do not read field values.
 const cookiePost=(e,form,wanted)=>{
   if(!aliases[0].includes(wanted)||!aliases[0].includes(names(e)[0])||form.method!=="post")return false;
   if(!["https://www.google.com","https://google.com","https://consent.google.com"].includes(location.origin)||
      form.action!=="https://consent.google.com/save"||e.hasAttribute("formaction")||e.hasAttribute("formmethod")||
      form.target&&!/^_self$/i.test(form.target)||e.hasAttribute("formtarget"))return false;
   if(!/cookies?|куки/i.test((scope===document?document.body:scope).innerText))return false;
   return !Array.from(form.elements).some(field=>!["hidden","submit","button"].includes(field.type)||
     /password|otp|passcode|credit|secret|captcha|account|credential|api.?key/i.test(meta(field)));
 };
 const allowed=(e,wanted)=>{
   const labels=names(e),anchor=nearest(e,"a[href]"),form=e.form||nearest(e,"form");
   if(!labels.length||sensitive.test(labels.join(" ")+" "+(anchor?.href||""))||anchor&&(anchor.hasAttribute("download")||!/^https?:/.test(anchor.href)))return false;
   if(nearest(e.parentElement||host(e),'button,[role="button"],[role="link"],a[href]')&&anchor!==e)return false;
   if(labels.some(n=>aliases[0].includes(n))&&!aliases[0].includes(wanted))return false;
   if(!form)return true;
   if(sensitive.test(form.action))return false;
   if(e.type!=="submit")return true;
   return aliases[2].includes(labels[0])&&form.method==="get"&&!e.hasAttribute("formaction")&&!e.hasAttribute("formmethod")||cookiePost(e,form,wanted);
 };
 // A search result often contains a domain, breadcrumbs, title and snippet
 // in a single link. Match the visible heading without treating random text
 // elsewhere on the page as a button.
 const youtube=location.origin==="https://www.youtube.com"||location.origin==="https://m.youtube.com";
 const sponsor=e=>nearest(e,'[data-text-ad],[data-ta-slot],[data-ad-slot],[data-ad-client],.ads-ad,.commercial-unit-desktop-top,ytd-ad-slot-renderer,ytd-promoted-video-renderer,ytd-promoted-sparkles-web-renderer,ytd-in-feed-ad-layout-renderer,[is-ad],[aria-label="Sponsored" i],[aria-label="Реклама" i]');
 const cleanTitle=s=>norm(s).replace(/[^\p{L}\p{N}]+/gu," ").trim();
 const adPlaying=()=>all("#movie_player.ad-showing,#movie_player.ad-interrupting,.html5-video-player.ad-showing,.html5-video-player.ad-interrupting").length>0;
 const adFail=()=>fail("Сейчас идёт реклама. Воспроизведение выбранного видео не подтверждено.");
 const playTitle=a==="playTitle"||a==="playYouTube";
 const primary=e=>!sponsor(e)&&!nearest(e,"ytd-video-preview,ytd-moving-thumbnail-renderer,ytd-thumbnail,#inline-preview-player,[data-preview]")&&
     (!youtube||e.matches("video.html5-main-video")&&nearest(e,"#movie_player"));
 // Restricted case agreement, not fuzzy matching. Every word must occur
 // in the same position, including numbers, qualifiers and negation.
 const endings=[
   ["ия",["ию","ии","ией"]],["ая",["ую","ой"]],["яя",["юю","ей"]],
   ["ое",["ого","ому","ом"]],["ый",["ого","ому","ым","ом"]],
   ["ий",["его","ему","им","ем"]],["ые",["ых","ым","ыми"]],
   ["ие",["их","им","ими"]],["а",["у","е","ой","ою","і"]],
   ["я",["ю","е","ей","і"]],["ы",["ов","ам","ами","ах"]],
   ["и",["ей","ям","ями","ях","ів"]],["і",["их","ім","ими"]]
 ];
 const inflected=(word,spoken)=>{
   if(word===spoken)return true;
   if(!/^[а-яіїєґ]{4,}$/u.test(word)||!/^[а-яіїєґ]{4,}$/u.test(spoken))return false;
   return endings.some(([suffix,forms])=>word.endsWith(suffix)&&word.length-suffix.length>=3&&
     forms.some(form=>word.slice(0,-suffix.length)+form===spoken));
 };
 const equivalent=(name,wanted)=>{
   const words=cleanTitle(name).split(" "),asked=cleanTitle(wanted).split(" ");
   return asked.length===words.length&&words.every((w,i)=>inflected(w,asked[i]));
 };
 const matchTitle=(subject,wanted,partial)=>{
   if(norm(subject)===wanted)return 3;
   const title=cleanTitle(subject),key=cleanTitle(wanted);
   if(!key)return 0;
   if(title===key)return 2;
   if(key.length>=5&&title.startsWith(key+" ")&&/^(?:19|20)\d{2}$/.test(title.slice(key.length+1)))return 1;
   if(!partial||key.length<5||!title.startsWith(key+" "))return 0;
   if(/(?:^| )(?:трейлер|тизер|обзор|отзыв|реакция|trailer|review|teaser|реакція|огляд)(?: |$)/u.test(title.slice(key.length)))return 0;
   return 1;
 };
 if(a==="click"||a==="color"||a==="link"||playTitle){
   const [shade,label]=a==="color"?q.split("|",2):["",q],wanted=norm(label);
   if(!wanted&&!shade)return fail("Уточни надпись или цвет.","NEEDS_CLARIFICATION");
   if(playTitle&&(sensitive.test(wanted)||aliases.some(group=>group.includes(wanted))))return blocked();
   if(playTitle&&activeDialogs.length)return fail("Сначала закрой открытое окно или прими решение вручную.","PERMISSION_REQUIRED");
   if(a==="playYouTube"&&(!youtube||location.pathname!=="/results"))return fail("Страница выдачи YouTube ещё не открылась.","NOT_READY");
   if(a==="playTitle"&&within("video").some(v=>shown(v)&&primary(v))&&
      [document.title,...within("h1").filter(shown).map(e=>e.innerText)].some(t=>matchTitle(t,wanted,true))){
     if(adPlaying())return adFail();
     return ok("Проверяю плеер на странице.",{player:true});
   }
   const selector=a==="link"||a==="playYouTube"?"a[href]":controls+(shade?"":",a[href]");
   const elements=within(selector);
   const candidates=elements.filter(e=>eligible(e)&&!sponsor(e)&&(!shade||color(e)===shade));
   const group=aliases.find(g=>g.includes(wanted));
   const descriptive=!!wanted&&!group&&!shade&&!playTitle&&!sensitive.test(wanted)&&cleanTitle(wanted).length>=4;
   let best=0,matches=[];
   const target=new Map();
   for(const e of candidates){
     const anchor=e.closest("a[href]");
     if(a==="playYouTube"){
       if(!anchor.matches('a#video-title,a#video-title-link,a.yt-lockup-metadata-view-model__title,a[href*="/watch?"]:has(h3)'))continue;
       const path=new URL(anchor.href);
       const id=path.searchParams.get("v");
       if(path.origin!==location.origin||path.pathname!=="/watch"||path.username||path.password||path.searchParams.getAll("v").length!==1||
          !/^[A-Za-z0-9_-]{11}$/.test(id||""))continue;
       target.set(e,"https://www.youtube.com/watch?v="+id);
     }
     if(!wanted){matches.push(e);continue}
     const texts=names(e);
     if((anchor||descriptive)&&!shade){
       const headings=Array.from(e.querySelectorAll?.('h1,h2,h3,h4,[role=heading],#video-title')||[]).filter(shown);
       texts.push(...headings.map(h=>h.innerText));
       if(descriptive&&!headings.length){
         // A visible title can have a separate count, duration or description.
         // Only the leading label is a target, never arbitrary body fragments.
         const first=norm(e.innerText?.split(/\r?\n/).find(s=>s.trim()));
         if(first&&first!==texts[0])texts.push(first);
         const label=e.querySelector("span,strong,b,[data-title]");
         if(label&&shown(label)&&norm(e.innerText).startsWith(norm(label.innerText)+" "))texts.push(label.innerText);
       }
     }
     const partial=!!anchor&&playTitle;
     const score=texts.reduce((n,t)=>Math.max(n,anchor?matchTitle(t,wanted,partial):norm(t)===wanted?3:0,
       descriptive&&equivalent(t,wanted)?1:0),0);
     if(score>best){best=score;matches=[]}
     if(score>0&&score===best)matches.push(e);
   }
   if(!matches.length&&group&&a!=="link")matches=candidates.filter(e=>names(e).some(n=>group.includes(n)));
   if(!matches.length){
     if(playTitle)return fail("Не нашла видео с таким заголовком. Назови точное название.",a==="playYouTube"&&!target.size||a==="playTitle"&&!candidates.length?"NOT_READY":"FAILED");
     const retryable=descriptive&&(a==="click"||a==="link"&&!candidates.length)&&!activeDialogs.length&&
       !elements.some(e=>names(e).some(n=>equivalent(n,wanted)));
     return fail(a==="link"?"Не нашла ссылку с такой надписью.":"Не нашла доступную кнопку или ссылку на странице.",retryable?"NOT_READY":"FAILED");
   }
   // A thumbnail and its title may lead to exactly the same video.
   if(matches.length>1&&matches.every(e=>e.matches("a[href]"))&&
      matches.every(e=>allowed(e,wanted))&&new Set(matches.map(e=>target.get(e)||e.href)).size===1)matches=matches.slice(0,1);
   const e=one(matches);
   if(e.state)return e;
   const labels=names(e),anchor=e.closest("a[href]");
   if(!allowed(e,wanted))return blocked();
   const original=anchor?.href,signature=mark(e);
   if(!aim(e))e.scrollIntoView({block:"center",inline:"center",behavior:"instant"});
   const p=aim(e);
   if(!eligible(e)||!p||!allowed(e,wanted)||sponsor(e)||original!==e.closest("a[href]")?.href||signature!==mark(e))return fail("Элемент изменился, перекрыт или за пределами экрана.");
   if(anchor&&!shade){
     const path=new URL(anchor.href);
     if(path.username||path.password||anchor.hasAttribute("download")||
        /^(?:localhost|127\.|0\.|169\.254\.|10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.|\[)/i.test(path.hostname)||
        /(?:^|\.)(?:local|internal|localhost)$/i.test(path.hostname))return blocked();
     // SPA controls sometimes use href="#" or the current URL. Merely
     // verifying this URL would report success without dispatching a click.
     if(path.origin!==location.origin||path.pathname!==location.pathname||path.search!==location.search)
       return ok("Нашла ссылку.",{link:target.get(e)||anchor.href});
     if(a==="link")return fail("Ссылка указывает на текущую страницу. Попробуй нажать её по названию.");
   }
   // The reference exists in the named isolated world only. Never reuse a stale coordinate.
   const before=globalThis.__astraPointer118;
   if(before)document.removeEventListener("click",before.listener,true);
   const panel=(e.getAttribute("aria-controls")||"").trim();
   const item=globalThis.__astraPointer118={e,p,wanted,scope,mark:mark(e),shade,href:anchor?.href,play:labels.some(n=>aliases[1].includes(n)),media:new Map(within("video,audio").map(v=>[v,{time:v.currentTime,paused:v.paused}])),
     panel,panelShown:!!panel&&!!shown(ref(e,panel)),dialogs:activeDialogs,details:e.closest("details")?.open};
   item.listener=event=>{item.trusted=event.isTrusted&&event.composedPath().includes(e)};
   document.addEventListener("click",item.listener,{once:true,capture:true});
   return ok("Нашла кнопку.",p);
 }
 if(a==="pointerCheck"||a==="pointerOutcome"){
   const item=globalThis.__astraPointer118;
   if(!item||document.visibilityState!=="visible")return fail("Вкладка изменилась.");
   const {e,p}=item;
   if(a==="pointerCheck"){
     if(scope!==item.scope||!eligible(e)||!hit(e,p)||mark(e)!==item.mark||!allowed(e,item.wanted)||item.shade&&color(e)!==item.shade||item.href!==e.closest("a[href]")?.href)
       return fail("Кнопка изменилась или перекрыта. Остановилась.");
     return ok("Проверила кнопку.");
   }
   if((item.play||youtube)&&adPlaying())return adFail();
   const started=all("video,audio").some(v=>shown(v)&&primary(v)&&!v.paused&&!v.ended&&v.readyState>=2&&
     (!item.media.has(v)||item.media.get(v).paused)&&v.currentTime>(item.media.get(v)?.time||0));
   const panelChanged=item.panel&&!!shown(ref(e,item.panel))!==item.panelShown;
   const detailsChanged=e.matches("summary")&&item.details!==e.closest("details")?.open;
   const modalOpened=activeDialogs.length===1&&!item.dialogs.includes(activeDialogs[0]);
   const changed=!e.isConnected||!shown(e)||mark(e)!==item.mark||panelChanged||detailsChanged||modalOpened;
   const confirmed=!!item.trusted&&(started||!item.play&&changed);
   if(confirmed||q==="last"){
     document.removeEventListener("click",item.listener,true);
     delete globalThis.__astraPointer118;
   }
   if(!confirmed&&q==="last")return fail("Нажала один раз. Не смогла подтвердить результат, повторять не буду.");
   return ok(started?"Проверила воспроизведение.":confirmed?"Нажала и проверила изменение кнопки.":"Проверяю результат.",{confirmed});
 }
 if(["up","down","top","bottom"].includes(a)){
   if(document.visibilityState!=="visible")return fail("Вкладка скрыта. Сначала открой её.");
   let root=document.scrollingElement||document.documentElement;
   const modal=scope!==document;
   const locked=[root,document.body].some(e=>e&&/^(hidden|clip)$/.test(getComputedStyle(e).overflowY));
   if(modal||root.scrollHeight<=root.clientHeight+1||locked){
     const panes=within("*").filter(e=>e!==root&&e.clientHeight>=64&&e.scrollHeight>e.clientHeight+1&&
       !e.matches("textarea,input,[contenteditable=true]")&&/^(auto|scroll|overlay)$/.test(getComputedStyle(e).overflowY)&&shown(e)&&aim(e));
     if(modal&&!panes.length&&scope.scrollHeight>scope.clientHeight+1&&/^(auto|scroll|overlay)$/.test(getComputedStyle(scope).overflowY)&&aim(scope))panes.push(scope);
     if(panes.length>1)return fail("Вижу несколько областей прокрутки. Выбери нужную вручную.","NEEDS_CLARIFICATION");
     if(panes.length===1)root=panes[0];
     else if(modal)return fail("В открытом окне нет доступной области прокрутки. Страницу за ним не трогала.");
     else if(locked)return fail("Прокрутка страницы заблокирована.");
   }
   const y=root.scrollTop,delta=Math.round(root.clientHeight*(q==="small"?.24:.8));
   root.scrollTo({top:a==="top"?0:a==="bottom"?root.scrollHeight:y+(a==="up"?-delta:delta),behavior:"instant"});
   const now=root.scrollTop;
   return (a==="top"?now===0:a==="bottom"?now+root.clientHeight>=root.scrollHeight-2:a==="down"?now>y:now<y)?ok("Прокрутила страницу.",{y:now}):fail("Дальше прокрутить не удалось.");
 }
 if(a==="exitfull"){
   if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});
   return ok("Проверяю выход из полноэкранного режима.");
 }
 if(a==="checkexit")return !document.fullscreenElement?ok("Вышла из полноэкранного режима."):fail("Страница осталась в полноэкранном режиме.");
 if(["play","checkplay","fullscreen","checkfull","pause","mute","unmute","volume","louder","softer","locatePlayer"].includes(a)){
   if(document.visibilityState!=="visible")return fail("Вкладка с видео скрыта.","NEEDS_CLARIFICATION");
   if(activeDialogs.length&&!within("video,audio").some(v=>shown(v)&&primary(v)))return fail("Сначала закрой открытое окно вручную.","PERMISSION_REQUIRED");
   if(adPlaying())return adFail();
   if(!within("video,audio").some(v=>shown(v)&&primary(v))){
     const frames=within("iframe").filter(e=>shown(e)&&!sponsor(e)&&e.clientWidth>=125&&e.clientHeight>=72);
     const players=[],foreign=[];
     for(const frame of frames){
       const child=frame.contentDocument;
       if(!child||frame.hasAttribute("sandbox")){
         if(frame.hasAttribute("allowfullscreen")||/video|movie|player|embed|плеер|відео/i.test(frame.title+" "+frame.src))foreign.push(frame);
         continue;
       }
       if(child.querySelector("video,audio")||child.fullscreenElement)players.push(frame);
     }
     if(players.length>1||players.length&&foreign.length)return fail("Нашла несколько встроенных плееров. Выбери нужный вручную.","NEEDS_CLARIFICATION");
     if(players.length===1){
       const frame=players[0],child=frame.contentDocument;
       if(depth>=1||!child||!child.defaultView)return blocked();
       if(["play","fullscreen","locatePlayer"].includes(a)&&!aim(frame))frame.scrollIntoView({block:"center",inline:"center",behavior:"instant"});
       if(!aim(frame)||!shown(frame)||frame.contentDocument!==child)return fail("Встроенный плеер перекрыт или изменился.");
       if(a==="checkfull"&&document.fullscreenElement!==frame)return fail("Полный экран плеера пока не подтверждён.");
       return astraDom127({action:a,arg:q},child.defaultView,depth+1);
     }
     if(foreign.length)return fail("Плеер находится в защищённом фрейме. Открой его отдельно или запусти вручную.","PERMISSION_REQUIRED");
   }
 }
 // A player's own play overlay can cover its <video>. Never click it or a
 // surrounding ad; use the media API and still require an advancing clock.
 const playerAim=v=>{
   if(aim(v))return true;
   const player=nearest(v,"#movie_player,.html5-video-player,.video-js,.plyr,[data-player],[data-vjs-player]");
   if(!player||player.querySelectorAll("video,audio").length!==1)return false;
   const box=v.getBoundingClientRect();
   const node=at((box.left+box.right)/2,(box.top+box.bottom)/2);
   const overlay=nearest(node,'button,[role="button"],.ytp-cued-thumbnail-overlay,.vjs-poster,.plyr__poster');
   return !!overlay&&contains(player,overlay)&&!sponsor(overlay)&&
      (overlay.matches(".ytp-cued-thumbnail-overlay,.vjs-poster,.plyr__poster")||
       names(overlay).some(n=>aliases[1].includes(n))&&allowed(overlay,"play"));
 };
 let media=within("video,audio").filter(e=>shown(e)&&primary(e)&&(e.readyState>=1||
   a==="checkplay"&&ctx.__astraMedia121?.v===e||
   ["play","locatePlayer"].includes(a)&&(e.srcObject||e.currentSrc||e.src||e.querySelector("source[src]"))));
 if(media.length>1){
   const onscreen=media.filter(playerAim);
   if(onscreen.length===1)media=onscreen;
 }
 if(!media.length&&a==="play")return fail("Плеер ещё не появился на странице.","NOT_READY");
 const v=one(media);
 if(v.state)return v;
 if(["play","fullscreen","locatePlayer"].includes(a)){
   if(!playerAim(v))v.scrollIntoView({block:"center",inline:"center",behavior:"instant"});
   if(!playerAim(v)||!primary(v)||!shown(v))return fail("Плеер перекрыт или недоступен.");
   if(a==="locatePlayer")return ok("Плеер на экране. Воспроизведение не включала.");
 }
 const capture=()=>({v,src:v.currentSrc||v.src,stream:v.srcObject,url:location.href});
 const samePlayer=s=>s&&s.v===v&&s.src===(v.currentSrc||v.src)&&s.stream===v.srcObject&&s.url===location.href;
 if(a==="fullscreen"||a==="checkfull"){
   const last=ctx.__astraMedia121;
   if(q&&(!samePlayer(last)||last.token!==q||!last.verified||v.paused||v.ended||v.readyState<2))
     return fail("Запущенное видео сменилось или остановилось. Другой плеер не разворачиваю.","NEEDS_CLARIFICATION");
   if(a==="fullscreen"){
     if(document.fullscreenEnabled===false||typeof v.requestFullscreen!=="function")return fail("На этой странице браузер запретил полный экран.","PERMISSION_REQUIRED");
     ctx.__astraFull121={...capture(),token:q};
     v.requestFullscreen().catch(()=>{});
     return ok("Проверяю полноэкранный режим.");
   }
   const request=ctx.__astraFull121;
   if(!samePlayer(request)||request.token!==q)
     return fail("Плеер или вкладка изменились. Полный экран не подтверждён.","NEEDS_CLARIFICATION");
   if(document.fullscreenElement!==v)return fail("Браузер не разрешил полноэкранный режим.");
   delete ctx.__astraFull121;
   return ok("Развернула видео на весь экран.");
 }
 if(a==="play"){
   if(v.error)return fail("Плеер не смог открыть видео. Проверь источник и формат.","UNSUPPORTED");
   const time=v.currentTime;
   const request=ctx.__astraMedia121={...capture(),time,token:q,verified:false};
   v.play().catch(e=>{request.error=e.name});
   return ok("Проверяю воспроизведение.",{time});
 }
 if(a==="checkplay"){
   const last=ctx.__astraMedia121;
   if(!last||last.url!==location.href||last.v!==v||last.stream!==v.srcObject||last.src&&last.src!==(v.currentSrc||v.src))return fail("Плеер или источник изменился. Воспроизведение не подтверждено.");
   if(last.error==="NotAllowedError")return fail("Браузер заблокировал запуск. Нажми Play вручную.","PERMISSION_REQUIRED");
   if(last.error==="NotSupportedError"||v.error)return fail("Плеер не смог открыть видео. Проверь источник и формат.","UNSUPPORTED");
   if(!v.paused&&!v.ended&&v.readyState>=2&&v.currentTime>Math.max(last.time,Number(q))&&playerAim(v)){
     last.src=v.currentSrc||v.src;
     last.verified=true;
     return ok("Видео воспроизводится.");
   }
   return fail("Не смогла подтвердить воспроизведение. Нажми Play на странице.");
 }
 if(a==="pause"){v.pause();return v.paused?ok("Поставила на паузу."):fail("Не получилось поставить на паузу.")}
 if(a==="mute"||a==="unmute"){
   v.muted=a==="mute";
   return v.muted===(a==="mute")?ok(v.muted?"Выключила звук.":"Вернула звук."):fail("Не получилось изменить состояние звука.");
 }
 if(["volume","louder","softer"].includes(a)){
   if(a==="volume"&&!/^(?:\d{1,2}|100)$/.test(String(q)))return fail("Выбери громкость от 0 до 100.");
   const value=a==="volume"?Number(q)/100:Math.max(0,Math.min(1,v.volume+(a==="louder"?.1:-.1)));
   v.volume=value;
   return Math.abs(v.volume-value)<.001?ok("Громкость "+Math.round(v.volume*100)+" %.",{volume:v.volume}):fail("Не получилось изменить громкость.");
 }
 return fail("Это действие на странице недоступно.","UNSUPPORTED");
})
