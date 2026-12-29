/* This card has no free-text server field. Only a machine administrator may
   configure the endpoint. No chat messages or API keys cross this channel. */
(()=>{
 "use strict";
 const parent=$("control112");
 if(!parent)return;
 const box=node("section",""),title=node("strong","Облачный браузер не подключён"),detail=node("p",""),open=node("button","Открыть сессию"),refresh=node("button","Проверить настройки"),help=node("details","");
 box.id="remoteCloud113";title.setAttribute("role","status");
 box.style.cssText="margin:14px 0;padding:16px;border:1px solid #47787f;border-radius:16px;background:#06232e85;display:block;font-size:15px;line-height:1.55";
 title.style.cssText="display:block;color:#a6fbee;font-size:17px";
 detail.style.cssText="margin:6px 0 11px;color:#c5dbe6;overflow-wrap:anywhere";
 help.style.marginTop="12px";
 const summary=node("summary","Как подключить");summary.style.cursor="pointer";
 help.append(summary,node("p","Нужен сервер с поддержкой Astra Remote v1. Попроси администратора проверить сервис и указать его HTTPS-адрес в настройках Windows. Обычная ссылка на сайт или API-ключ не подойдут."),
   node("code","HKLM\\SOFTWARE\\AstraOS\\RemoteBrowser · Endpoint (REG_SZ)"),
   node("p","После настройки нажми «Проверить настройки», затем «Открыть сессию». Подключение подтверждается только после ответа сервера. Сервис может иметь собственный тариф."),
   node("p","Вход выполняешь ты. Кнопка «Ручной вход» скрывает окно до подтверждения паузы сервером. Возобновляй работу только после завершения входа. Для окончания выбери «Завершить»."));
 open.style.marginRight="8px";open.hidden=true;
 box.append(title,detail,open,refresh,help);parent.append(box);
 const labels={
  OFF:["Облачный браузер не подключён","Доступен локальный браузер на этом компьютере."],
  CONFIGURED:["Сервер указан","Подключение ещё не проверено. "],
  CONNECTING:["Проверяю подключение…","Жду подтверждения сервера."],
  MANUAL:["Ручное управление","Сервер подтвердил паузу в удалённой сессии."],
  ACTIVE:["Сессия подключена","Сервер подтвердил возврат управления сервису."],
  FAILED:["Подключение не подтверждено","Закрой окно и проверь настройки сервера."],
  CLOSED:["Сессия закрыта","Сервер подтвердил завершение."],
  UNCONFIRMED:["Окно закрыто","Сервер не подтвердил завершение. Проверь сессию у администратора."]
 };
 function show(state,info=""){
   const [label,text]=labels[state]||labels.OFF;
   title.textContent=label;detail.textContent=text+(state==="CONFIGURED"?info:"");
   open.hidden=state==="OFF"||!labels[state];
   open.textContent=["CONFIGURED","CLOSED","UNCONFIRMED"].includes(state)?"Открыть сессию":"Показать окно";
 }
 host.addEventListener("message",e=>{
   if(typeof e.data!=="string"||!e.data.startsWith("remote113 "))return;
   const [state,info]=e.data.slice(10).split(" ");show(state,info);
 });
 function check(){
   if(active&&!parent.hidden&&parent.getClientRects().length)post("remote113 status");
 }
 open.onclick=e=>{if(e.isTrusted&&active&&!parent.hidden)post("remote113 open")};
 refresh.onclick=check;
 show("OFF");
 // Do not touch the native channel before the profile and settings are ready.
 new MutationObserver(()=>requestAnimationFrame(check)).observe(parent,{attributes:true,attributeFilter:["hidden"]});
 new ResizeObserver(entries=>{if(entries[0].contentRect.width>0)check()}).observe(parent);
})();
