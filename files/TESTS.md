# Проверка Windows 1.1.1-rc12.5

Исходный коммит `061ef6e344ba19144fc092349934fda42eb8f686`. Предварительная Windows-сборка для проверки пользователями.

| Проверка | Статус | Границы проверки |
|---|---|---|
| Сборка | PASS | `python -B -X utf8 pack1225.py --stage --pack --setup`, код 0. EXE 370 888 622 байта, ProductVersion 1.1.1-rc12.5 |
| Архив и манифест | PASS | `restore1225.py --check-only`, код 0. SHA-256 и CRC, 4 743 файла ядра, 588 файлов шахмат |
| Изолированная установка | PASS | `AstraOS-1.1.1-rc12.5-Windows-x64.exe --verify`, код 0, 92,07 с. Временный профиль, локальный шахматный пакет. Не проверяет все шаги обычной установки или обновление реального профиля |
| Архив исходников | PASS | ZIP, 505 файлов из windows и NOTICE.md. Сверены git-объекты и коммит в комментарии архива |
| Целевые тесты | PASS | 165 тестов unittest и отдельно test_search1222.py, test_chatsearch1223.py, test_noise125.cjs, все с кодом 0. В последнем наборе 58 из 58 синтетических сценариев |
| Исторические тесты документов без сети | FAIL | В сравнительном прогоне одинаковые 17 из 54 не прошли на старой и обновлённой базе. Пять требуют сети, двенадцать подменяют прежние точки входа. Эти проверки в 165 не включены |
| Authenticode | NOT SIGNED | Подпись издателя отсутствует. SHA-256 есть в SHA256SUMS.txt |
| Установка поверх реального профиля через новый EXE, физический микрофон, Linux | NOT TESTED | Проверки отдельного клиента и распаковки не охватывают эти сценарии |
| API генерации изображений, Brave Search, Z.AI, Cerebras, Cohere с реальными ключами | NOT TESTED | Некоторые ответы API и исчерпание квот проверялись на имитациях |

## Проверки функционального патча перед упаковкой

В установленном клиенте RC12.4 с изменениями из `1575baf` прошли проверка обычного чата с Gemini, поиск с Tavily и Wikipedia, а также продолжение текстовой задачи без генерации изображения. В контрольном ответе о капиллярности использован прочитанный источник без кэша. Наличие ссылок не гарантирует точность каждого вывода. Распознавание кнопок проверено на тестовых страницах и фикстурах. Поддержка произвольных сайтов и окон не гарантируется.

В Evidence.zip каталог patched-rc12.4 содержит три снимка этого клиента. Семь PNG в корне и отдельные rc12-*.png в релизе иллюстрируют предыдущую RC12. Снимки не являются доказательством повторного запуска каждого экрана из нового EXE. Файлы stream-check.json, installer-check.json и package.json относятся к RC12.5.

## Повторение целевой проверки

В каталоге windows/astra-client подготовьте окружение по windows/BUILD_INSTRUCTIONS.md.

```powershell
$env:PYTHONPATH="shared"
python -B -X utf8 -m unittest test_services125 test_search_cascade125 test_llm_cascade125 test_resourceflow125 test_stream122 test_tavily125 test_textproviders1224 test_docbrief125 test_titles1224 test_transport1224 test_docflow1221 test_pipeline1222 test_combined124 test_evidence1222 test_intents1223 test_models1223 test_pause124 test_overlays1224 test_grounding1223 test_local_prompt123 test_imageproviders125
python -B -X utf8 test_search1222.py
python -B -X utf8 test_chatsearch1223.py
node test_noise125.cjs
```
