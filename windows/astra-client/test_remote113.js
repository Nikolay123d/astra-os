"use strict";
// Unit-test status events, without loading WebView or hitting an endpoint.
const assert=require("node:assert/strict"),vm=require("node:vm"),fs=require("node:fs"),path=require("node:path");
const sent=[],observers=[],handlers=[];
function node(type,textContent=""){
 return {type,textContent,style:{},children:[],append(...items){this.children.push(...items)},setAttribute(){},getClientRects(){return this.hidden?[]:[{}]}};
}
const block=node("div");block.hidden=true;
const context={
 $:id=>id==="control112"?block:null,node,active:false,
 host:{addEventListener:(name,fn)=>handlers.push(fn)},post:msg=>sent.push(msg),
 requestAnimationFrame:fn=>fn(),
 ResizeObserver:class{observe(){}},
 MutationObserver:class{constructor(fn){observers.push(fn)}observe(){}}
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"web/remote113.js"),"utf8"),context);
const [title,detail,open,check]=block.children[0].children;
assert.equal(title.textContent,"Облачный браузер не подключён");
assert.equal(open.hidden,true);
assert.equal(sent.length,0);
observers[0]();
assert.equal(sent.length,0);
context.active=true;block.hidden=false;observers[0]();
assert.deepEqual(sent,["remote113 status"]);
handlers[0]({data:"remote113 OFF"});assert.equal(open.hidden,true);
handlers[0]({data:"remote113 CONFIGURED https://remote.example.org"});
assert.equal(open.hidden,false);
assert.ok(detail.textContent.includes("remote.example.org"));
assert.equal(title.textContent,"Сервер указан");
open.onclick({isTrusted:false});assert.equal(sent.length,1);
open.onclick({isTrusted:true});assert.equal(sent.at(-1),"remote113 open");
handlers[0]({data:"remote113 UNCONFIRMED"});assert.ok(detail.textContent.includes("не подтвердил"));
console.log("remote113: deferred initialization, status, click and disconnect labels verified");
