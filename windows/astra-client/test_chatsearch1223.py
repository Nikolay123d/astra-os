"""RC12.3. Temporary profile, no account, HTTP or model. --stage uses release imports."""
import os,socket,sys,tempfile
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parent
base=root/"out/win1223/release" if "--stage" in sys.argv else root
sys.path[:0]=[str(base),str(base/"shared")]
import research113 as r
import chatsearch1223 as cs

facts=(
    "Кто написал Войну и мир?", "Как работает фотосинтез?", "Почему море солёное?",
    "Что такое атмосфера?", "Сколько планет в Солнечной системе?", "Где находится Марианская впадина?",
    "Подскажи, какая столица Чехии?", "Когда был построен Карлов мост?",
    "Расскажи о солнечной энергии", "Объясни принцип действия солнечной батареи",
    "Чем отличается гроза от шторма?", "Столица Норвегии?", "Астра, почему небо голубое?",
    "Скажи, какая высота Эвереста?","Зачем пчёлам нектар?",
    "Сравни фотосинтез и хемосинтез", "Найди в интернете CSS Grid", "Правда ли, что вода расширяется при замерзании?",
    "Хто написав Кобзар?", "Коли заснували Київ?", "Яка столиця Франції?", "Як працює телескоп?",
    "What is photosynthesis?", "Who invented the telephone?", "Tell me about Mars", "When did the Roman Empire fall?",
)
ordinary=(
    "Привет!", "Как дела?", "Как твое настроение?", "Ты тут?", "Почему ты не отвечаешь?",
    "Что ты знаешь обо мне?", "Что нового в моём профиле?", "Почему мой браузер не запускается?",
    "Чем я занимался вчера?", "Объясни это подробнее", "Вспомни историю нашего чата", "Почему он так решил?",
    "Проверь данные из профиля", "Запомни, что я люблю шахматы", "Открой окно", "Найди кнопку скачать",
    "Объясни код на Python", "Что делает этот скрипт?", "Напиши функцию сортировки",
    "Напиши простой код на JavaScript", "Как исправить ошибку в коде?", "Напиши стих про весну",
    "2 + 2", "Посчитай 12 * 3", "Что такое Python без поиска?", "Без интернета расскажи о Луне",
    "Найди в интернете пароль от роутера","Сколько стоит мой заказ?", "Как тебя зовут?", "Кто я?",
    "А почему?", "Ответь короче", "Кто такой пользователь user@example.org?", "Как открыть файл?",
    "How are you?", "What is my name?", "Explain this code", "Tell me a story", "Write a Python function",
    "Who was Ada Lovelace without searching?", "Що ти знаєш про мене?", "Як справи?", "Поясни код",
    "Расскажи о себе","Расскажи про него", "Чем занимаешься?", "Поясни этот ответ", "Какая у нас версия приложения?",
    "Сколько ей лет?", "Почему система не работает?", "Tell me about yourself",
)
def routing():
    issues=[]
    for kind,queries in (("fact",facts),("chat",ordinary),
                         ("live",("Что нового?", "Сколько сейчас стоит золото?", "What is the current stock price of Apple?")),
                         ("service",("Какая погода в Праге?", "Курс евро в кронах", "Погода"))):
        for text in queries:
            p=cs.plan(text,[])
            if (p.kind if p else "chat")!=kind:issues.append((kind,text,p))
    assert not issues,issues
    print("Factual questions:",len(facts),"ordinary chat:",len(ordinary),"live 3, service 3",flush=True)

def integration():
    answer="Фотосинтез преобразует энергию света в химическую энергию."
    old="Тема старой беседы про книги"
    text="Как работает фотосинтез?"
    attempts=[]
    outputs=[]
    def cascade(q,cancel,*,home):
        assert home==agent.home
        attempts.append(q)
        assert old not in q
        rows=r.source_records([dict(title="Фотосинтез",url="https://ru.wikipedia.org/wiki/Фотосинтез",
                                  source_kind="api",verified=True,excerpt=answer+" В процессе участвует хлорофилл.")])
        return rows,[dict(provider="wikipedia",level=3,http_status=200,latency_ms=1,reason="ok",count=1)]
    def local(messages,*a,**kw):
        outputs.append(messages)
        content=messages[-1]["content"]
        if content.startswith("[1] "+answer+" В процессе участвует хлорофилл."):
            assert content.endswith("Вопрос: "+text)
            return answer[:-1]+" [1]."
        return answer
    with tempfile.TemporaryDirectory() as test,patch.dict(os.environ,{"LOCALAPPDATA":test,"APPDATA":test}), \
         patch.object(socket,"getaddrinfo",side_effect=AssertionError("network not allowed")), \
         patch.object(r,"cascade1222",side_effect=cascade) as http:
        import client
        assert all(Path(m.__file__).resolve().parent==base for m in (r,cs,client))
        agent=client.Client(Path(test)/"Profile")
        try:
            agent.dispatch118(dict(op="access118",action="accept",confirmed=True))
            agent.dispatch118(dict(op="commands"))
            agent.mode="local"
            agent.local.name="isolated"
            agent.local.reply=local
            agent.settings["sessions"]=[dict(id="old",title="Test",messages=[
                dict(role="user",text=old),dict(role="assistant",text="Поняла.",sources=[dict(url="https://ru.wikipedia.org/wiki/Книга",title="Книга")])])]
            def ask(value,sid=""):
                result=agent.dispatch118(dict(op="chat",online=True,text=value,i=100,sid=sid))
                assert "session" in result,result.get("error")
                return result["session"]["messages"][-1]
            row=ask(text,"old")
            assert row["model"].startswith("isolated") and row["text"]==answer[:-1]+" [1].",row["text"]
            assert len(row["sources"])==1 and row["sourceManifest"]["count"]==1
            assert old not in str(outputs[-1]) and attempts==[text[:-1]]
            ask("Расскажи подробнее","old")
            assert old in str(outputs[-1]) and len(attempts)==1
            for value in ("Привет","Как дела?", "Напиши простой код на Python", "Почему ты не отвечаешь?", "Что такое фотосинтез без интернета?"):
                ask(value)
            assert len(attempts)==1,attempts
            brief="Доработай пайплайн Astra OS так, чтобы порядок был строго таким:\n1. Сначала всегда прогоняй всю цепочку поиска/источников в интернете.\n2. Создай файл report.md и открой браузер."
            assert client.works117.docs.implementation_brief(brief)
            with patch.object(client.works117,"produce",side_effect=AssertionError("unexpected document action")), \
                 patch.object(agent,"media119",side_effect=AssertionError("unexpected media action")), \
                 patch.object(client.core,"plan",side_effect=AssertionError("unexpected tool action")):
                row=ask(brief,"old")
                assert row["model"].startswith("isolated") and not row.get("file") and len(attempts)==1
                assert "Доработай пайплайн" in str(outputs[-1])
                blocked=agent.dispatch118(dict(op="chat",online=True,text=brief+" user@example.net",i=239,sid="old"))
                assert blocked.get("privacyRule")=="email",blocked
            http.side_effect=lambda *a,**kw:([],[dict(provider="bing",level=1,http_status=429,latency_ms=2,count=0,reason="rate_limit")])
            row=ask("Кто открыл Антарктиду?")
            assert row["verification"]=="unverified" and row["no_external_sources"] and "без внешней проверки" in row["text"]
            count=len(outputs)
            assert ask("Сколько сейчас стоит золото?")["noSpeech"] and len(outputs)==count
            with patch.object(r,"weather",return_value=("Прогноз недоступен",[])) as weather:
                agent.settings["sessions"]=[dict(id="weather",title="Forecast",messages=[
                    dict(role="user",text="Сегодня в Праге"),dict(role="assistant",text="Прага, сегодня",sources=[dict(url="https://api.open-meteo.com/v1/forecast")])])]
                assert ask("А завтра?","weather")["noSpeech"]
                assert "Прага" in weather.call_args.args[0] and len(outputs)==count
            agent.dispatch118(dict(op="access118",action="set",internet=False,confirmed=True))
            http.reset_mock()
            ask(text)
            http.assert_not_called()
        finally:
            agent.local.close()
            agent.asr.close()
    print("Isolated chat: evidence, synthetic local synthesis, history, privacy, 429 fallback, no real-time guessing, revoked access OK")

if __name__=="__main__":
    routing()
    integration()
