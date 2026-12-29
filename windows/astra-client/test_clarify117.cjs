const assert=require("node:assert/strict");
const parser=require("./web/intent111.js");
const {make,info,suggest}=require("./web/clarify117.js");
let t=0,n=0;
function check(q,last="",scope="chat"){n++;return ask.check(q,scope,last,!!parser.parse(q)?.steps)}
const ask=make(()=>t);
for(const [q,expect] of [
 ["Отрой браузир","Открой браузер"],["открой брау","Открой браузер"],["Астра, открй браузер","Открой браузер"],
 ["пириключи вклдку","Перейди на следующую вкладку"],["перключи вкладку","Перейди на следующую вкладку"],
 ["открой нвую вкладк","Открой новую вкладку"],["завтра пагода Прага","Прогноз погоды на завтра в Праге"],
 ["прогноз на завтра прого","Прогноз погоды на завтра в Праге"],["сделай погромчи","Сделай погромче"],
 ["постаь на пауз","Поставь на паузу"]
]){
 assert.equal(check(q).ask,expect,q);
 assert.equal(check("да").text,expect);
 if(!info(expect))assert.ok(parser.parse(expect)?.steps,expect);
 assert.equal(check("да").text,"да");
}
assert.ok(check("про").repeat);
assert.equal(check("про","Уточни город для прогноза").ask,"Прогноз погоды");
assert.ok(check("нет").cancel);
assert.ok(check("открой брау").ask);t+=31000;assert.ok(check("да").cancel);
assert.ok(check("открой брау").ask);assert.ok(check("так","","второй чат").cancel);
assert.ok(check("открой брау").ask);check("где парк");assert.equal(check("да").text,"да");
for(const q of ["Не открывай браузер","Нет, не надо","Закрой вкладку","открой браузер и купи билет","открой браузер","В опере открой новую вкладку","Перемкни на вкладку другу","запусти пароль","открой вкладку с банком","прогноз погоды на завтра прага"])assert.equal(check(q).text,q,q);
for(const q of ["Найди картинки Праги","Напиши документ о Праге","прогноз погоды на завтра прага","найди информацию о квазарах с источниками"])assert.ok(info(q),q);
for(const q of ["Открой браузер","Найди фильм ужасов","В Опере найди погоду","Переключи вкладку"])assert.ok(!info(q),q);
console.log("Clarification checks",n,"passed + 8 information routes");
