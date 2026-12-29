"use strict";
const assert=require("node:assert/strict");
const parser=require("./web/intent111.js");
const commands=[
 ["Открой браузер","open"],
 ["Найди фильм ужасов","search","фильм ужасов"],
 ["Открой новую вкладку","new"],
 ["Перейди на предыдущую вкладку","prev"],
 ["Перейди на вторую вкладку","ordinal","2"],
 ["Переключись на вкладку номер 2","ordinal","2"],
 ["Вторая вкладка","ordinal","2"],
 ["Открой третью вкладку","ordinal","3"],
 ["Закрой текущую вкладку","close"],
 ["Обнови страницу","refresh"],
 ["Назад","back"],
 ["Прокрути вниз","down"],
 ["Найди поле поиска","focus"],
 ["Нажми кнопку Поиск","click","Поиск"],
 ["Нажми на красную кнопку","color","red"],
 ["Открой первый результат","result","1"],
 ["Включи видео","play"],
 ["Пауза","pause"],
 ["Продолжи","play"],
 ["Погромче","louder"],
 ["Громкость 70%","volume","70"],
 ["Выключи звук","mute"],
 ["Верни звук","unmute"],
 ["Разверни во весь экран","fullscreen"],
 ["Выйди из полноэкранного режима","exitfull"],
 ["Перейди на вкладку Джемини","tab","Gemini"],
 ["Открой example.com","navigate","https://example.com"]
];
for(const [text,action,arg] of commands){
  const plan=parser.parse(text);
  assert.equal(plan?.state,"RECOGNIZED",text);
  assert.equal(plan.steps[0].action,action,text);
  if(arg!=null)assert.equal(plan.steps[0].arg,arg,text);
}
for(const text of ["Введи cookie","Введи мой пароль","Введи одноразовый код","Введи API key"])assert.equal(parser.parse(text).state,"UNSUPPORTED",text);
for(const text of ["Не открывай вкладку", "Остановись"])assert.equal(parser.parse(text).state,"CANCELLED",text);
for(const text of ["Открой вкладку номер 0","Вкладка 43","Открой вкладку"])assert.equal(parser.parse(text).state,"NEEDS_CLARIFICATION",text);
console.log({commands:commands.length,blocked:4,cancelled:2,ambiguous:3});
