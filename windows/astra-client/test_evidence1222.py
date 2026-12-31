"""Local synthetic regressions for the evidence check. No network or user profile."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parent
if "--stage" in sys.argv:
    directory=ROOT/"out/win1223/release"
    sys.path.insert(0,str(directory))
else:
    directory=ROOT
import editorial120 as ed

assert Path(ed.__file__).parent==directory


def issue(body,*excerpts,lang="ru",task="Обзор"):
    return ed.evidence_issue(body,[dict(excerpt=x,verified=True) for x in excerpts],lang,task)


class Evidence(unittest.TestCase):
    def test_execution_environment(self):
        broken="""| Характеристика | Локальный вызов функции | Model Context Protocol |
| :--- | :--- | :--- |
| Среда исполнения | Внутри модели | Внешний сервер |"""
        self.assertIn("Строка 3",issue(broken))
        fixed=broken.replace("Внутри модели","В приложении")
        self.assertTrue(issue(fixed))
        self.assertFalse(issue(fixed.replace("Внешний сервер","Сервер локальный или удалённый")))
        self.assertTrue(issue("Локальный вызов внутри модели, MCP внешний сервер."))
        self.assertTrue(issue("Local function calls run inside the model.",lang="en",task="MCP protocol"))
        self.assertTrue(issue("Локальний виклик працює всередині моделі.",lang="uk",task="MCP протокол"))

    def test_no_mcp_false_positives(self):
        for body in ("MCP не требует удалённого сервера.", "MCP может использовать внешний сервер.",
                     "Локальный вызов функции выполняется не внутри модели, а приложением.",
                     "MCP — клиент-серверная архитектура.", "Сервер бывает локальным или удалённым."):
            self.assertFalse(issue(body,task="MCP для ИИ"),body)
        self.assertFalse(issue("При симуляции локальный вызов выполняется внутри модели."))

    def test_metric_scope(self):
        refs=("Delay 12 ms.","Latency 50 milliseconds.")
        self.assertFalse(issue("Задержка 50 мс [2].",*refs))
        self.assertTrue(issue("Задержка 50 мс [1].",*refs))
        self.assertTrue(issue("Точность 70%.","Стоимость снизилась на 70%."))
        self.assertTrue(issue("Задержка 0,7 с.","Задержка 0,7 мс."))
        self.assertFalse(issue("Скорость 16,5 токенов в секунду.","Throughput 16.5 tokens/s."))
        self.assertTrue(issue("Скорость 116,5 токенов в секунду.","Throughput 16.5 tokens/s."))

    def test_units_in_headings(self):
        table="| Режим | Задержка (мс) |\n| --- | --- |\n| База | 30 [1] |"
        self.assertTrue(issue(table,"База: 50 мс."))
        self.assertFalse(issue(table,"База: 30 мс."))
        inverse="| Показатель | Станция |\n| --- | --- |\n| Мощность, МВт | 500 |"
        self.assertTrue(issue(inverse,"Мощность 500 кВт."))
        self.assertFalse(issue(inverse,"Мощность 500 МВт."))

    def test_repeated_units(self):
        self.assertFalse(issue("КПД 45 %–55 %.","КПД 45-55%."))
        self.assertTrue(issue("КПД 45–55%.","КПД 55%."))
        self.assertFalse(issue("КПД 45–55% превышает 20–25%.","КПД 45–55% и 20–25%."))
        self.assertIn("знак",issue("КПД 45–55% превышает 70–80%.","КПД 45–55% и 70–80%."))
        self.assertIn("знак",issue("ККД 45 %–55 %, що перевищує результат (20 %–25 %) і результат (70 %–80 %)."))

    def test_offline(self):
        self.assertFalse(issue("Условный пример: задержка 5 мс."))
        self.assertFalse(issue("Задержка 5 мс.",task="Придумай пример работы программы."))
        self.assertTrue(issue("Замеры подтвердили 5 мс."))
        self.assertFalse(issue("В 2026 с 1 января работает две станции."))
        self.assertFalse(issue("Сначала выполни задачу 3 раза."))

    def test_status(self):
        for ref in (dict(verified=False),dict(status="unverified"),dict(source_kind="snippet")):
            self.assertTrue(ed.evidence_issue("Замеры 7 мс [1].",[dict(ref,excerpt="Замеры 7 мс.")],"ru","Сеть"))
        self.assertTrue(issue("На странице нет цифр [2].","Один материал."))

    def test_comparison(self):
        self.assertTrue(issue("Локальная версия всегда быстрее облачной.","Тестов не было."))
        self.assertFalse(issue("Локальная версия не всегда быстрее облачной."))
        self.assertFalse(issue("При слабой сети локальная версия может быть быстрее облачной."))
        self.assertTrue(issue("Cloud is always cheaper.",lang="en"))
        self.assertTrue(issue("Хмарний сервіс завжди швидший.",lang="uk"))
        self.assertFalse(issue("В этом тесте модель работает быстрее.","В этом тесте модель работает быстрее."))

    def test_rankings(self):
        table="|Тип|Стоимость|\n|---|---|\n|Базовый|Низкая|"
        self.assertTrue(issue(table,"Базовый тариф существует."))
        self.assertFalse(issue(table,"Базовый тариф, стоимость низкая."))
        self.assertFalse(issue(table.replace("Низкая","Зависит от региона.")))

    def test_opposite(self):
        self.assertTrue(issue("Сервис поддерживает экспорт [1].","Сервис не поддерживает экспорт."))
        self.assertFalse(issue("Сервис поддерживает экспорт [1].","Сервис не поддерживает импорт."))
        self.assertTrue(issue("Service requires authentication.","Service does not require authentication.",lang="en"))
        table="|Сервис|Экспорт|\n|---|---|\n|Модуль|Нет|"
        self.assertTrue(issue(table,"Модуль поддерживает экспорт."))
        self.assertTrue(issue("Модуль поддерживает экспорт.\n"+table))
        self.assertFalse(issue(table,"Модуль не поддерживает экспорт."))
        self.assertFalse(issue(table,"Модуль поддерживает импорт."))

    def test_no_echo(self):
        self.assertNotIn("sensitive-example",issue("Задержка 70 мс.","sensitive-example"))


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]])
