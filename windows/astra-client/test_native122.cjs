"use strict";
// No native bridge. Evaluate the shipping closeRoute in an isolated JS environment.
const fs=require("node:fs"), vm=require("node:vm"), path=require("node:path"), crypto=require("node:crypto");
const out=path.join(__dirname,"out","win122"),stage=process.argv.includes("--stage");
const source=fs.readFileSync(path.join(stage?path.join(out,"release"):__dirname,"web","native112.js"),"utf8");
const results=[],posted=[],notices=[];
let receive;
const resume={hidden:true},host={addEventListener(tag,cb){if(tag==="message")receive=cb}};
const env={active:true,full:true,web:false,window:{addEventListener(){}},document:{querySelector(){return null}},
           host,$:id=>id==="resume"?resume:null,post:value=>posted.push(value),notice:value=>notices.push(value)};
vm.runInNewContext(source,env,{filename:"native112.js",timeout:500});
const catalog=["Android Studio","Notepad","Word","Visual Studio Code","Steam","Telegram","Telegram Desktop",
               "Counter-Strike 1.6","Блокнот.exe","pwsh","PowerShell","cmd","node","bash","../bad","Bad&Co"];
function sendCatalog(rows){receive({data:"catalog "+JSON.stringify(rows)})}
sendCatalog(catalog);
const ui=env.window.AstraNative;
function check(input,expected,route="closeRoute",kind="match"){
 posted.length=notices.length=0;
 const claimed=ui[route](input);
 const ok=expected===false?claimed===false&&!posted.length:expected===null?
  claimed===true&&!posted.length&&notices.length>0:
  claimed===true&&posted.length===1&&posted[0]==="close118 "+expected;
 results.push({input,kind,route,expected,claimed,posted:[...posted],notices:[...notices],ok});
}
for(const text of ["Закрой Android Studio","Пожалуйста, закрой Android Studio.","Астра, закрой андроид студию!",
  "Закрой приложение Android Studio","Закрой программу «Android Studio»","Закрой Android Studio, пожалуйста",
  "Закрыть андроид студия","Закрой андроид студио","Выйди из Android Studio","Заверши работу Android Studio",
  "Закрий Android Studio","close Android Studio","quit Android Studio"]){
 check(text,"Android Studio"); check(text,"Android Studio","route");
}
for(const [input,expected] of [["Закрой приложение","@last"],["Закрой последнее приложение","@last"],
  ["Закрой блокнот","Notepad"],["Закрой стим","Steam"],["Закрой ВС код","Visual Studio Code"]])check(input,expected);
for(const input of ["Не закрывай Android Studio","Как закрыть Android Studio?","открой приложение","Закрой браузер",
  "Закрой вкладку","Закрой таблицу вкладок","Закрой текущую вкладку","Закрой микрофон","Закрой окно","Закрой голосовой режим",
  "Закрой все","Закрой чат","Закрой окно вкладки","Закрой страницу","Закрой видео","Закрой историю"])check(input,false,"closeRoute","other-route");
for(const input of ["Закрой телеграм","Закрой неизвестный редактор","Закрой Android Studio & другое",
 "Закрой C:\\Demo.exe", "Закрой ../bad","Закрой PowerShell","Закрой cmd","Закрой node","Закрой bash",
 "Закрой Блокнот.exe","Закрой https://example.org","Закрой Android Studio; другая команда"]){
 check(input,null,"closeRoute","denied");
}
for(const [active,full,hidden,reason] of [[false,true,true,"client-locked"],[true,false,true,"no-access"],[true,true,false,"handoff"]]){
 Object.assign(env,{active,full});resume.hidden=hidden;
 for(const input of ["Закрой приложение","Закрой Android Studio"])check(input,null,"route",reason);
}
Object.assign(env,{active:true,full:true});resume.hidden=true;
sendCatalog(["Android Studio","Android-Studio"]);check("Закрой Android Studio",null,"route","ambiguous");
sendCatalog([]);check("Закрой Android Studio",null,"route","no-catalog");
const failed=results.filter(t=>!t.ok);
const report={scope:"Synthetic catalog. VM only. No native command sent.",stage,sha256:crypto.createHash("sha256").update(source).digest("hex"),
              total:results.length,passed:results.length-failed.length,cases:results};
fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(path.join(out,stage?"native122-stage.json":"native122.json"),JSON.stringify(report,null,2));
console.log(JSON.stringify({total:report.total,passed:report.passed,failed}));
process.exitCode=failed.length?1:0;
