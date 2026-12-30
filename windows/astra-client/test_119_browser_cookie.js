"use strict";
// Policy unit tests only. No WebView, external URL opened, network or dispatch.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const code=fs.readFileSync(__dirname+"/web/intent_dom.js","utf8");
let cases=0;
function policy({origin="https://www.google.com",action="https://consent.google.com/save",text="Принять всё",wanted="Принять всё",page="Google использует файлы cookie",override="",field="",captcha=false}={}){
 const form={action,method:"post",target:"",elements:field?[{type:"hidden",name:field,getAttribute(){}}]:[]};
 const button={innerText:text,type:"submit",form,isConnected:true,
   getAttribute(){},hasAttribute(n){return override===n},querySelector(){},matches(){return false},closest(){return null},
   contains(e){return this===e},getClientRects(){return [1]},getBoundingClientRect(){return {top:10,left:10,right:110,bottom:40}}};
 const context={location:{origin,protocol:"https:",pathname:"/"},innerWidth:1000,innerHeight:500,
   getComputedStyle:()=>({opacity:"1",visibility:"visible",pointerEvents:"auto",backgroundColor:"rgb(0, 0, 0)",backgroundImage:"none"}),
   HTMLInputElement:class{},document:{
     body:{innerText:page},visibilityState:"visible",contains(e){return e===button},
     querySelectorAll(selector){
       if(captcha&&selector.includes(".cf-turnstile"))return [button];
       return selector.startsWith("button,")?[button]:[];
     },
     getElementById(){},elementFromPoint(){return button},addEventListener(){},removeEventListener(){}
   }};
 const result=vm.runInNewContext(code,context)({action:wanted?"click":"color",arg:wanted||"black"});
 cases++;
 return result;
}
for(const options of [{},{origin:"https://consent.google.com"},{text:"Přijmout vše"},{text:"Accept all cookies"}]){
 const r=policy(options);assert.equal(r.state,"VERIFIED");assert.equal(r.x,60);assert.equal(r.y,25);
}
for(const options of [
 {origin:"https://other.invalid"},{action:"https://other.invalid/save"},
 {action:"https://consent.google.com/account"},{action:"https://consent.google.com/save?more"},
 {override:"formaction"},{override:"formmethod"},{override:"formtarget"},{field:"credential"},
 {page:"Terms of purchase"},{wanted:""},{text:"Оплатить",wanted:"Оплатить"},
 {text:"Войти",wanted:"Войти"},{text:"Да",wanted:"Да"},{captcha:true}
])assert.equal(policy(options).state,"PERMISSION_REQUIRED",JSON.stringify(options));
assert.equal(policy({captcha:true}).requiresLogin,true);
console.log({cases,scope:"isolated pre-click checks only",network:false});
