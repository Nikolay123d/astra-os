"use strict";
// This document only has the native browser bridge. The chat and any models
// remain in the main Astra window. The separate site WebView has no bridge.
const $=id=>document.getElementById(id),host=window.chrome.webview,post=msg=>host.postMessage(msg);
let web=false,full=false;
const active=true,adapter111=node("button","",()=>post("window113 adapters")),barStatus111=node("button","");
barStatus111.hidden=true;
function node(tag,text,fn){
 const item=document.createElement(tag);item.textContent=text;if(fn)item.onclick=fn;return item;
}
function notice(line){if($("browserAlert")){$("browserAlert").hidden=false;$("browserAlert").textContent=line}}
function browser(){post("window113 chat")}
$("closeweb").onclick=browser;
$("give").onclick=()=>post("handoff");
$("resume").onclick=()=>post("resume-control");
for(const button of document.querySelectorAll("button[data-native]"))button.innerHTML=icon112(button.dataset.native,20);
document.querySelector(".brand113").insertAdjacentHTML("afterbegin",icon112("spark",30));
host.addEventListener("message",e=>{
 const i=e.data.indexOf(" "),tag=e.data.slice(0,i),value=e.data.slice(i+1);
 if(tag==="access")full=value==="on";
 if(tag==="control"){
   $("resume").hidden=value!=="HANDOFF_TO_USER";$("give").hidden=!$("resume").hidden;
   if(!$("resume").hidden)post("window113 lock");
 }
 if(tag==="live113")window.Browser112.open(true);
});
window.addEventListener("DOMContentLoaded",()=>{window.Browser112.open(false);post("window113 ready")});
