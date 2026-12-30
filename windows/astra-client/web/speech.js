'use strict';
const AstraVoice=(()=>{
  function spokenReport(source) {
    const digits="ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split(" ");
    const tens="_ _ двадцать тридцать сорок пятьдесят шестьдесят семьдесят восемьдесят девяносто".split(" ");
    const hundreds="_ сто двести триста четыреста пятьсот шестьсот семьсот восемьсот девятьсот".split(" ");
    function number(value,female=false){
      const n=Number(value);
      if(n<0)return "минус "+number(-n,female);
      if(n>=1000)return String(value);
      if(n<20)return female&&n===1?"одна":female&&n===2?"две":digits[n];
      const by=n>=100?100:10;
      return (by===100?hundreds:tens)[Math.floor(n/by)]+(n%by?" "+number(n%by,female):"");
    }
    const unit=(v,a,b,c)=>{const n=Math.abs(Number(v));return n%100>=11&&n%100<=14?c:n%10===1?a:n%10>=2&&n%10<=4?b:c;};
    const degree=v=>number(v)+" "+unit(v,"градус","градуса","градусов");
    const months="января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(" ");
    const days="_ первое второе третье четвёртое пятое шестое седьмое восьмое девятое десятое одиннадцатое двенадцатое тринадцатое четырнадцатое пятнадцатое шестнадцатое семнадцатое восемнадцатое девятнадцатое двадцатое".split(" ");
    const date=d=>d<=20?days[d]:d===30?"тридцатое":(d<30?"двадцать ":"тридцать ")+days[d%10];
    return source
      .replace(/(\d\d)\.(\d\d)\.(20\d\d)/gu,(s,d,m,y)=>+d&&+d<=31&&+m&&+m<=12?
        date(+d)+" "+months[+m-1]+(+y===new Date().getFullYear()?"":", "+y+" года"):s)
      .replace(/от (-?\d+) до (-?\d+) ?°[СC]/gu,(_,a,b)=>"минимум "+degree(a)+". Максимум "+degree(b))
      .replace(/(-?\d+) ?°[СC]/gu,(_,n)=>degree(n))
      .replace(/вероятность осадков до (\d+) ?%/giu,(_,n)=>"Вероятность осадков — максимум "+number(n)+" "+unit(n,"процент","процента","процентов"))
      .replace(/(\d+) ?%/gu,(_,n)=>number(n)+" "+unit(n,"процент","процента","процентов"))
      .replace(/(\d+) км\/ч/gu,(_,n)=>number(n)+" "+unit(n,"километр","километра","километров")+" в час")
      .replace(/(\d+) часов/gu,(_,n)=>number(n)+" "+unit(n,"час","часа","часов"))
      .replace(/НБУ/gu,"Национального банка Украины").replace(/Open-Meteo/giu,"сервиса Опен Метео")
      .replace(/1 (гривна|чешская крона) ≈/gu,"одна $1 — примерно").replace(/1 доллар США ≈/gu,"один доллар США — примерно").replace(/1 евро ≈/gu,"один евро — примерно")
      .replace(/(\d+)[,.](\d{1,8}) (грн|CZK|USD|евро)/gu,(_,a,b,u)=>{
        const label={грн:"гривны",CZK:"чешской кроны",USD:"доллара",евро:"евро"}[u];
        const one=Number(b)%10===1 && Number(b)!==11;
        if(b.length>3)return number(a)+" запятая, "+Array.from(b,d=>digits[+d]).join(" ")+" "+label;
        const fraction=one?["","десятая","сотая","тысячная"]:["","десятых","сотых","тысячных"];
        return number(a,true)+" "+unit(a,"целая","целых","целых")+" "+number(b,true)+" "+fraction[b.length]+" "+label;
      })
      .replace(/(\d+) (грн|CZK|USD)/gu,(_,n,u)=>number(n,u!=="USD")+" "+unit(n,...({грн:["гривна","гривны","гривен"],CZK:["крона","кроны","крон"],USD:["доллар","доллара","долларов"]})[u]))
      .replace(/(?<!\p{L})ИИ(?!\p{L})/gu,"и-и").replace(/OpenAI/gu,"Оупен Эй Ай").replace(/≈/gu,"примерно");
  }
  function plain121(input) {
    // Keep readable captions, never the URL, table separators or code fences.
    let fence="";
    return String(input||"").split(/\r\n?|\n/u).filter(line=>{
        const s=line.trim();
        if(fence){
          if(s.startsWith(fence)&&!s.split(fence[0]).join(""))fence="";
          return false;
        }
        fence=s.match(/^(?:\x60{3,}|~{3,})/u)?.[0]||"";
        return !fence&&!s.includes("|");
      }).join("\n")
      .replace(/^[ \t]*\[[^\]\n]+\]:[ \t]*\S+.*$/gmu," ")
      .replace(/!?\[([^\]\n]*)\]\((?:[^()\n]|\([^()\n]*\))*\)/gu,"$1")
      .replace(/!?\[([^\]\n]+)\]\[[^\]\n]*\]/gu,"$1")
      .replace(/\[(?:s?\d+(?:\s*[,–-]\s*s?\d+)*|\^[^\]]+)\]|<\/?[a-z][^>\n]*>/giu," ")
      .replace(/(?:[a-z][a-z0-9+.-]{1,20}:\/\/|www\.|mailto:|data:|[\p{L}\d._+-]{1,128}@)\S+/giu," ")
      .replace(/(?<![\p{L}\d_.-])(?:[\p{L}\d_-]{1,63}\.)+(?:com|org|net|io|dev|gov|edu|info|ai|ru|рф|ua|uk|cz|de|eu|me|app|test|example|[a-z]{2,20}(?=[/?#]))(?![\p{L}\d_-])(?:[/?#:%]\S*)?/giu,
        s=>s.toLowerCase()==="chess.com"?"Чес точка ком":" ")
      .replace(/^[ \t]*(?:#{1,6}\s*|[-+*>]\s+|[-=_]{3,}\s*$)/gmu," ")
      .replace(/[\x60*_#|~<>\[\]]+/gu," ").replace(/[ \t]+/gu," ")
      .replace(/[ \t]+([.,!?])/gu,"$1").trim();
  }
  function speechParts(input,brief=false) {
    input=plain121(input);
    if(!/[\p{L}\d]/u.test(input))return [];
    const clear=brief||/погод|осадк|прогноз|°[СC]|крон[аыеу]|гривн|новост|новый релиз|НБУ|кур[сз] валют|по данным|по материалам/iu.test(input);
    const brands={gemini:"Джемини",chatgpt:"Чат Джи Пи Ти",youtube:"Ютуб",github:"Гитхаб",gitlab:"Гитлаб",gmail:"Джи мейл",
      google:"Гугл",chrome:"Хром",edge:"Эдж",firefox:"Файрфокс",opera:"Опера",openai:"Оупен Эй Ай",nvidia:"Энвидиа",
      "chess.com":"Чес точка ком",lichess:"Личесс",deepseek:"Дипсик",perplexity:"Перплексити",claude:"Клод",qwen:"Квен"};
    const text=(clear?spokenReport(input):input).replace(/(?<![\p{L}\d./@])(?:gemini|chatgpt|youtube|github|gitlab|gmail|google|chrome|edge|firefox|opera|openai|nvidia|chess\.com|lichess|deepseek|perplexity|claude|qwen)(?![\p{L}\d]|\.[a-z])/giu,
      name=>brands[name.toLowerCase()]);
    return chunks(text).map(text=>({text,clear}));
  }
  function chunks(text) {
    const sentences = text.split(/(?<=[.!?])\s+|\n+/gu);
    const result = [];
    let segment = "";
    for (const sentence of sentences) {
      for (const part of sentence.match(/.{1,156}(?=\s|$)|\S{1,156}/gu) || []) {
        if(!part.trim())continue;
        if (segment && (segment.length >= 20 || segment.length + part.length + 1 > 170 ||
            (!result.length && segment.length>=6 && (part.length>30 || /[!?]$/u.test(segment))))) {
          result.push(segment);
          segment = "";
        }
        segment += (segment ? " " : "") + part.trim();
      }
    }
    if (segment) result.push(segment);
    // Let the first natural clause play while the synthesizer prepares the rest.
    if(result[0]?.length>84){
      const first=result[0];
      const cut=first.slice(0,82).match(/^.{23,76}?(?:[,;:!?]|\s[—–])(?=\s)/u)?.[0].length||first.slice(0,84).lastIndexOf(" ");
      if(cut>=23)result.splice(0,1,first.slice(0,cut),first.slice(cut).trimStart());
    }
    return result;
  }


 function rate(text,clear,value){
  if(clear)return .91;
  return /^(?:Мне жаль|Давай выдохнем|Я рядом)/u.test(text)?Math.min(value,1.05):value;
 }
 function issue(message){
  txt("speechStatus",message);notice(message);
 }
 function sync(){
  const v=config.speech;
  $("voice").checked=v.enabled;
  $("speaker").value=v.speaker;
  $("pace").value=String(v.rate);
  $("pace").disabled=v.speaker==="windows";
  txt("speechStatus",v.speaker==="windows"?"Выбран синтез речи Windows.":!v.installed||v.speaker==="unavailable"?"Переустанови голосовой компонент или выбери доступный голос.":"");
 }
 let chain=Promise.resolve();
 function save(){
  silent();
  const values={speaker:$("speaker").value,rate:Number($("pace").value),enabled:$("voice").checked};
  return chain=chain.then(async()=>{
   const r=await rpc("save-speech",values);
   if(r.speech){config.speech=r.speech;sync();if(typeof warmVoice118==="function")warmVoice118()}
   else{sync();issue(r.error||"Не удалось сохранить голос.")}
  });
 }
 function init(){
  sync();
  $("speaker").onchange=$("pace").onchange=save;
  $("speechSettings").onclick=()=>{sync();$("speechDialog").showModal()};
  $("closeSpeech").onclick=()=>$("speechDialog").close();
  $("testSpeech").onclick=async()=>{
   await chain;
   txt("speechStatus","Проверяю голос…");
   await say("Привет! Я Астра. Рада тебя слышать.",true);
  };
 }
 // Every request owns one text cursor. Only a stable prefix is spoken.
 // The final answer drains the tail; it does not restart the whole player.
 function boundary119(text){
   for(const hit of text.matchAll(/[.?!…]+["»”)]?(?=\s|$)|\n+|[,;:](?=\s)|[—–](?=\s)/gu)){
     const end=hit.index+hit[0].length,part=text.slice(0,end);
     if(/^[,;:—–]/u.test(hit[0])&&end<42)continue;
     if((/^(?:\s*[-#*]?\s*\d{1,3}\.|\s*)$/u.test(part)||/(?:^|\s)(?:[А-ЯІЇЄA-Z]|г|стр|т|и т|напр|рис|см|им|ул)\.$/u.test(part)))continue;
     if(end===text.length&&/\d\.$/u.test(part))continue;
     if(end>2)return end;
   }
   if(text.length>=145)return Math.max(0,text.lastIndexOf(" ",130));
   return 0;
 }
 let current119=null,sapi119=null,cancelling121=null;
 function afterPaint121(){
   if(typeof requestAnimationFrame!=="function")return Promise.resolve();
   return new Promise(resolve=>{
     let fired=false;
     const done=()=>{if(!fired){fired=true;clearTimeout(timer);resolve()}};
     // A minimized chat may get no animation frames. Keep desktop voice usable.
     const timer=setTimeout(done,90);
     requestAnimationFrame(()=>{if(!fired)setTimeout(done,0)});
   });
 }
 function playbackEvent(value){
   if(!sapi119)return false;
   if(value==="1")sapi119.started=true;
   if(value==="0"&&sapi119.started)sapi119.resolve(true);
   return true;
 }
 function abort119(){
   current119?.abort();
   sapi119?.resolve(false);
 }
 function live119(manual=false){
   const voice=config.speech;
   if(!voice||(!manual&&(!$("voice").checked||window.AstraTour?.active)))return null;
   let source="",cursor=0,finished=false,aborted=false,busy=false,started=false,fence122="";
   let retry=false,heard="",generation=0,playing=false,pending=0;
   const queue=[];
   function release(){
     if(current119!==stream)return;
     current119=null;
     talking=false;
     if(!working&&!browserBusy111)$("stop").hidden=true;
     if(!working)work(false);
   }
   function reset(){
     generation++;queue.length=0;busy=false;playing=false;
     if(current119===stream){
       if(pending&&!cancelling121){
         cancelling121=rpc("cancel-voice121").catch(()=>{}).finally(()=>{cancelling121=null});
       }
       if(player){player.pause();player=null}
       if(sapi119){sapi119.resolve(false);post("speak ")}
       talking=false;
     }
   }
   function abort(){aborted=true;reset();release()}
   async function load(item,id){
     if(cancelling121)await cancelling121;
     if(id!==generation||aborted)return {};
     pending++;
     try{return await rpc("voice",{line:item.text})}
     catch{return {}}
     finally{pending--}
   }
   function prepare(){
     const item=queue[0];
     if(item&&!item.request&&voice.speaker!=="windows")item.request=load(item,generation);
   }
   function windows(line){
     return new Promise(resolve=>{
       const timer=setTimeout(()=>sapi119?.resolve(false),45000);
       sapi119={started:false,resolve(ok){clearTimeout(timer);sapi119=null;resolve(ok)}};
       post("speak "+line);
     });
   }
   async function play(){
     if(aborted||busy||!queue.length)return;
     const first=!started;
     if(first){
       if(talking)silent();
       current119=stream;started=true;
     }
     if(current119!==stream)return;
     busy=true;
     const id=generation;
     try{
       if(first){
         talking=true;
         if(!working&&!browserBusy111)$("stop").hidden=false;
         await afterPaint121();
         if(id!==generation||aborted||current119!==stream)return;
       }
       while(id===generation&&queue.length){
         prepare();
         const item=queue.shift(),line=item.text;
         talking=true;
         if(!playing)txt("phase","Готовлю озвучку");
         let done;
         if(voice.speaker==="windows"){
           done=windows(line);
         }else{
           const r=await item.request;
           if(id!==generation)return;
           if(!r.wav){issue(r.error||"Проверь установку Silero.");abort();return}
           player=new Audio("data:audio/wav;base64,"+r.wav);
           window.Aurora113?.level(player,r.wav);
           player.preservesPitch=true;
           player.defaultPlaybackRate=player.playbackRate=rate(line,item.clear,voice.rate);
           const audio=player;
           done=new Promise(resolve=>{
             audio.onended=()=>resolve(true);
             audio.onpause=()=>resolve(audio.ended===true);
             audio.onerror=()=>resolve(false);
           });
           await player.play();
           if(id!==generation)return;
         }
         playing=true;heard+=(heard?" ":"")+line;
         globalThis.astraWake?.speech(line);
         mood("speaking");
         prepare(); // At most one future phrase in the local synthesizer.
         const ok=await done;
         if(id!==generation)return;
         player=null;playing=false;
         if(!ok)throw Error();
       }
       if(id!==generation)return;
       busy=false;
       txt("speechStatus","Готово");
       if(finished)release();
       else{talking=false;if(working)mood("thinking")}
     }catch{
       if(id===generation){
         issue("Не удалось воспроизвести звук. Проверь устройство вывода.");
         abort();
       }
     }
   }
   function drain(){
     if(aborted||!$("voice").checked)return;
     while(cursor<source.length){
       const rest=source.slice(cursor);
       // Streaming deltas may split a URL, link caption, fenced block or row.
       // Never pronounce a prefix of one before the complete unit arrives.
       const firstLine=rest.indexOf("\n");
       const row=rest.slice(0,firstLine<0?undefined:firstLine);
       if(fence122||/^\s*(?:\x60{3,}|~{3,})/u.test(row)){
         if(firstLine<0&&!finished)break;
         const s=row.trim();
         if(!fence122)fence122=s.match(/^(?:\x60{3,}|~{3,})/u)[0];
         else if(s.startsWith(fence122)&&!s.split(fence122[0]).join(""))fence122="";
         cursor+=firstLine<0?rest.length:firstLine+1;
         continue;
       }
       let n=boundary119(rest);
       // A URL later in the same delta must not delay an already complete
       // first sentence. A whole table row must always be discarded.
       const marker=row.search(/[\[<@]|[a-z][a-z0-9+.-]{1,20}:\/\/|www\.|mailto:|data:|[\p{L}\d-]{1,63}\.[a-z]{2,20}\//iu);
       // boundary119 can also return a length-based cut at a space, e.g.
       // just before a long incomplete Markdown link. Only release a real
       // sentence there, never an orphaned lead-in such as "Смотрите".
       const complete=marker>=0&&n>0&&n<=marker&&/[.!?…]["»”)]?$/u.test(row.slice(0,n).trimEnd());
       if(row.includes("|")||marker>=0&&!complete){
         if(firstLine<0&&!finished)break;
         n=firstLine<0?rest.length:firstLine+1;
       }
       if(!n){if(!finished)break;n=rest.length}
       cursor+=n;
       const line=rest.slice(0,n).trim();
       if(!line||!/[\p{L}\d]/u.test(line))continue;
       for(const item of speechParts(line)){
         if(retry&&heard){
           if(heard===item.text||heard.startsWith(item.text+" ")){heard=heard.slice(item.text.length).trimStart();continue}
           if(item.text.startsWith(heard+" "))item.text=item.text.slice(heard.length).trimStart();
           heard="";
         }
         queue.push(item);
       }
     }
     if(playing)prepare();
     else play();
   }
   function feed(delta,restart){
     if(aborted||finished)return;
     if(restart){
       reset();source="";cursor=0;fence122="";retry=started;
     }
     source+=delta;
     if(!retry)drain();
   }
   function finish(answer){
     if(aborted){if(!working&&!talking)work(false);return true}
     if(!started)return false;
     if(source.trim()!==answer.trim()){
       reset();retry=true;cursor=0;fence122="";source=answer;
     }
     finished=true;
     drain();
     if(busy)$("stop").hidden=false;
     else release();
     return true;
   }
   async function speak(text){
     // Reserve the player before yielding. Stop or a new turn invalidates the
     // request even while the document and its download button are painting.
     finished=true;started=true;current119=stream;talking=true;
     if(!working&&!browserBusy111)$("stop").hidden=false;
     await afterPaint121();
     if(aborted||current119!==stream)return;
     const items=window.AstraTour?.active?[{text,clear:true}]:text==="Привет! Я слушаю."?[{text,clear:false}]:speechParts(text);
     if(!items.length){release();return}
     queue.push(...items);
     return play();
   }
   const stream={feed,finish,abort,speak};
   return stream;
 }
 return {init,save,issue,parts:speechParts,rate,live119,abort119,playbackEvent};
})();
