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
  function speechParts(input,brief=false) {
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
      const cut=first.slice(0,82).match(/^.{23,76}?(?:[,;:!?]|\s[—–])(?=\s)/u)?.[0].length;
      if(cut)result.splice(0,1,first.slice(0,cut),first.slice(cut).trimStart());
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
   if(r.speech){config.speech=r.speech;sync()}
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
 return {init,save,issue,parts:speechParts,rate};
})();
