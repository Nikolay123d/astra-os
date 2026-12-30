"use strict";
// Simulates the native boundary only. The input, form, routing and JSON wire
// code come directly from the shipping scripts. No profile, network or disk writes.
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm"),assert=require("node:assert/strict");
const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8").replace(/^\uFEFF/,"");
const reqOpt=process.argv.indexOf("--requests");
const requests=reqOpt<0?{
 long:"Подготовь аналитический отчёт в файл test.md с источниками. Тема — энергия солнца.\n"+"Приведи сравнение в виде таблицы. ".repeat(45)+"\nОбозначь выводы.",
 short:"Создай файл example.md и дай его на скачивание. Добавь источники."
}:JSON.parse(read(process.argv[reqOpt+1]));
assert(requests.long&&requests.short);
const html=read("web/index.html"),app=read("web/app.js"),native=read("web/native112.js"),
 aurora=read("web/aurora.js"),guide=read("web/guide112.js"),cs=read("Client.cs");
const source=(code,start,end)=>{
 const a=code.indexOf(start),b=code.indexOf(end,a+start.length);
 assert(a>=0&&b>a,"Source boundaries changed: "+start);return code.slice(a,b);
};
const draft=html.match(/<textarea\b[^>]*\bid="draft"[^>]*>/i)?.[0];
assert(draft&&!/maxlength/i.test(draft));
assert(html.includes('id="send"')&&html.includes('id="submit"'));
assert.match(cs,/MaxJsonLength\s*=\s*24000000/);
const rpcHost=source(cs,'if(cmd=="rpc")','if(cmd=="provider")');
assert.match(rpcHost,/service\.StandardInput\.WriteLine\(value\);/);
const cap=Number(rpcHost.match(/value\.Length\s*>\s*(\d+)/)?.[1]);
assert(cap>=16000000);
let errors=0,passed=0;
const noop=()=>{};
function form(){
 const controls=Object.create(null),traffic=[],gallery=[],notices=[];
 let clock=0,wire="",submitted;
 const intervals=new Map();
 const el=()=>({value:"",style:{},hidden:true,open:false,dataset:{},classList:{add:noop,remove:noop},click:noop,insertAdjacentElement:noop,append:noop,remove:noop,setAttribute:noop});
 const ctrl=id=>controls[id]??=el();
 const ctx={console,setTimeout:()=>0,clearTimeout:noop,performance:{now:()=>clock+=1000},addEventListener:noop,
  setInterval(fn,ms){assert(ms>0);const key=Symbol();intervals.set(key,fn);return key},
  clearInterval(key){assert(intervals.delete(key),"Unexpected timer cleanup")},
  document:{getElementById:ctrl,createElement:el,body:el()},startupJobs119:new Set(),
  AstraVoice:{},silent:noop,react:noop,mood:noop,warmVoice118:noop,browser:noop,work:noop,render:noop,
  say:noop,message:noop,notice:s=>notices.push(s),openProfile:n=>gallery.push(n),Shell112:{open:noop},
  chrome:{webview:{postMessage(msg){
    if(!msg.startsWith("rpc ")){traffic.push({op:"native"});return}
    wire=msg.slice(4);
    assert(wire.length<cap&&!/[^\x20-\x7e]/.test(wire));
    const r=JSON.parse(wire);traffic.push(r);
    // Browser calls return success. A chat error should preserve user input.
    if(r.op==="chat"){
      assert.equal(intervals.size,1);
      assert(!ctrl("job122").hidden);
      for(const tick of intervals.values())tick();
      assert.match(ctrl("latency").textContent,/^\d+:\d\d$/);
    }
    ctx.reply=r.op==="chat"?{error:"synthetic rejection"}:{state:"VERIFIED",message:"fixture"};
    vm.runInContext("pending.get("+r.i+").finish(reply)",ctx);
  }}}
 };
 ctx.window=ctx;
 vm.createContext(ctx);
 const run=code=>vm.runInContext(code,ctx);
 run(source(app,"const $=id=>","const frame="));
 run('active=true;full=true;sid="fixture";config={modules:{},mode:"local"};let stopping=false,connecting=false,listening="off",deferredMood="";');
 for(const code of [read("web/clarify117.js"),read("web/intent111.js"),read("../browser_intent.js")])run(code);
 run(source(app,"const adapters111","function modal("));
 run(source(native,"(() => {",' if($("apps"))')+"})();");
 run("window.Aurora113=(()=>{"+source(aurora," function route(t){"," return {format,")+"return {route}})();");
 run("window.AstraTour=(()=>{const activeTour=false,dialog={open:false};"+source(guide," function handle(raw){"," return {get active(){")+"return {handle}})();");
 ctrl("send").requestSubmit=()=>submitted=ctrl("send").onsubmit({preventDefault:noop});
 return async text=>{
   ctrl("draft").value=text;
   ctrl("draft").onkeydown({key:"Enter",shiftKey:true,preventDefault:()=>assert.fail("Shift+Enter submitted")});
   assert(!submitted);
   ctrl("draft").onkeydown({key:"Enter",shiftKey:false,preventDefault:noop});
   await submitted;await new Promise(r=>setImmediate(r));
   assert.equal(intervals.size,0,"Request timer leaked");
   assert(ctrl("job122").hidden);
   return {traffic,gallery,restored:ctrl("draft").value===text.trim(),wireBytes:Buffer.byteLength(wire),notices};
 };
}
async function check(id,text,expected="chat",argument,target){
 const r=await form()(text);
 const op=r.gallery[0]||r.traffic.map(x=>x.action||x.op).join(" ")||"blocked";
 const intact=expected!=="chat"||r.traffic.length===1&&r.traffic[0].text===text.trim()&&r.restored;
 const ok=op===expected&&intact&&(!argument||argument===r.traffic[0]?.arg)&&(!target||target===r.traffic[0]?.browser);
 if(ok)passed++;else errors++;
 console.log(JSON.stringify({id,length:text.trim().length,op,wire:r.wireBytes,ok,...(!ok?{expected,intact}:{}),...(expected==="chat"?{restored:r.restored}:{})}));
}
(async()=>{
 for(const [id,text,expected,argument,target] of [
  ["long",requests.long],["short",requests.short],["long+long",requests.long+requests.long],
  ["long x4",[requests.long,requests.long,requests.long,requests.long].join("\n")],
  ["new subject","Подготовь эссе о вулканах Исландии. Сохрани в файле вулканы.md."],
  ["rc12 Ukrainian","Підготуй документ українською мовою про історію Праги, додай 3 джерела."],
  ["rc12 English","Write a two-part overview of Prague in English and save it as a Markdown file."],
  ["rc12 ten photos","Найди десять фотографий Праги и отправь в чат."],
  ["report","Напиши отчёт о выращивании яблонь"],
  ["markdown","Напиши в файле notes.md памятку о выращивании яблонь"],
  ["file","Напиши файл memo.md о том, как выбирать книги"],
  ["no file","Не создавай файл. Напиши отчёт о местных библиотеках прямо в чате."],
  ["negation last","Напиши отчёт о пользе чтения, не создавай файл"],
  ["photos","Найди фотографии Праги и пришли в чат"],
  ["photo","Найди фото Праги"],
  ["movie-ranking","Найди лучшие фильмы ужасов, проанализируй и пришли мне в чат топ-5"],
  ["movie in chat","Найди фильмы ужасов и пришли в чат"],
  ["video in chat","Найди видео о Праге и пришли в чат"],
  ["video here","Найди видео о Праге и покажи прямо здесь"],
  ["UA in chat","Знайди відео з Праги та надішли мені в чат"],
  ["chat priority","Найди в браузере видео про Прагу и пришли мне в чат"],
  ["unrelated browser term","Напиши отчёт о том, как управлять вкладками в браузере"],
  ["movie in browser","Открой в браузере фильмы ужасов","search","фильмы ужасов","webview"],
  ["pictures in browser","Открой в браузере фотографии Праги","search","фотографии Праги","webview"],
  ["video in browser","Найди видео про Прагу и открой в браузере","search","видео про Прагу","webview"],
  ["pictures in Opera","Найди фотографии Праги в опере","search","фотографии Праги","opera"],
  ["video in Opera","Найди видео и открой его в браузере Opera","search","видео","opera"],
  ["video in Chrome","Открой в Chrome видео про Прагу","search","видео про Прагу","chrome"],
  ["photos in Chrome","Найди в браузере Chrome фотографии Праги","search","фотографии Праги","chrome"],
  ["negative browser","Не открывай в браузере фотографии Праги","blocked"],
  ["negative address","Не нажимай кнопку Сохранить файл","blocked"],
  ["no photos","Напиши текст про Прагу без фотографий, не создавай файл"],
  ["album","Открой альбом Астры","galleryTab"],
  ["own photos","Покажи свои фотографии","galleryTab"],
  ["own photo","Покажи свои фото","galleryTab"],
  ["address","Напиши в адресной строке фотографии Праги","search","фотографии Праги"],
  ["address file","Напиши в адресной строке отчёт за год","search","отчёт за год"],
  ["address quoted","Напиши в адресной строке видео в чат","search","видео в чат"],
  ["explicit field","Напиши в поле поиска отчёт за год","typeSearch"],
  ["negated action","Не открывай вкладку","blocked"],
  ["browser","Открой вкладку в браузере и напиши фильм ужасов","new search"],
  ["unicode over 6000","Создай файл journal.md.\n"+"История Лиссабона. ".repeat(380)+"\nФинальный абзац 🔎"],
  ["32000","Подготовь отчёт. ".padEnd(31999,"т")+"Я"]
 ])await check(id,text,expected,argument,target);
 console.log(JSON.stringify({passed,errors,scope:"Form and RPC boundary. No Python chat generation."}));
 if(errors)process.exitCode=1;
})().catch(err=>{console.error(err);process.exitCode=1});
