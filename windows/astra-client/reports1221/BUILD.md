# Astra OS Aurora 1.1.1-rc12.1 · Windows x64

## Что входит в архив

Распакуйте `AstraOS-1.1.1-rc12.1-Windows-Source.zip` в новый каталог. Запустите PowerShell в `windows\astra-client`. Сохраните соседние каталоги `windows\astra-incoming` и `windows\licenses`, а также вложенные `out\win110`, `out\win113`, `vendor` и `shared`. Они содержат модель, лицензии, исходники хоста, ресурсы и музыку. В корне ZIP находится `NOTICE.md`.

Для сборки нужны Windows x64, Python 3.14 x64, Node.js и компилятор .NET Framework по пути `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`. Для проверки интерфейса нужны интерактивный рабочий стол, WebView2 Runtime, Pillow и поддержка WebGL. Для отдельного теста макета установите Playwright для Python и его Chromium. Система сборки использует жёсткие ссылки внутри рабочего тома. Выберите локальный каталог NTFS с коротким путём и запасом свободного места для исходных файлов, промежуточного каталога, EXE и временной распаковки.

Исполняемые зависимости берутся из проверенного установщика RC12. Скачайте два файла в `C:\BuildInput` или измените путь ниже.

| Файл | SHA-256 |
|---|---|
| [AstraOS-1.1.1-rc12-Windows-x64.exe](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12/AstraOS-1.1.1-rc12-Windows-x64.exe) | `93caabe36d3935fe0791c36e9249385e4125197a327e18bdb90bde692a83a986` |
| [AstraOS-1.1.0-Chess.zip](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/download/v1.1.0-windows-beta/AstraOS-1.1.0-Chess.zip) | `6d333556f9ff5194b1bff253016ef524818f33620902c27e6ce3d570c3433d38` |

## Подготовка

Выполняйте блоки по порядку в одной сессии. Функция останавливает блок при ненулевом коде команды. При ошибке сначала устраните причину.

```powershell
$ErrorActionPreference = 'Stop'
function Invoke-AstraBuildStep {
    param([string]$Tool, [string[]]$Arguments)
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Ошибка запуска $Tool $Arguments ($LASTEXITCODE)" }
}
$inputDir = 'C:\BuildInput'
$base = Join-Path $inputDir 'AstraOS-1.1.1-rc12-Windows-x64.exe'
$chess = Join-Path $inputDir 'AstraOS-1.1.0-Chess.zip'
$pin = '93caabe36d3935fe0791c36e9249385e4125197a327e18bdb90bde692a83a986'
Invoke-AstraBuildStep python @('-B','-X','utf8','restore1221.py','--installer',$base,'--sha256',$pin,'--chess',$chess)
Invoke-AstraBuildStep python @('-B','-X','utf8','pack1221.py','--stage')
```

`restore1221.py` читает RC12 как контейнер, сверяет хеши и записывает путь к донору в `out\win1221\base.json`. Оставьте EXE на месте до конца сборки. `pack1221.py` собирает `out\win1221\release`, включая `editorial120.py`. При сборке из чистого архива данные извлекаются из донора. В рабочем дереве с RC12 сборщик может повторно использовать неизменяемые библиотеки после сверки SHA-256. Не редактируйте их прямо в каталоге выпуска.

В архиве есть `speech/prompts121.zip` с 30 короткими репликами, SHA-256 `703641cd0497a9c5ecfa9df07db39bf757a7c28812071ee496232781af359770`. При изменении этого архива сборщик прерывается. Микрофон для сборки и проверок не требуется.

## Проверки RC12.1

Запускайте команды из `windows\astra-client` после `pack1221.py --stage`. Для этого набора `--stage` выбирает `out\win1221\release`. Оставьте каталог сборки доступным до конца проверок. Используйте тот же системный Python x64, для которого установлены Pillow и Playwright. Если их ещё нет, в отдельном окружении выполните `python -m pip install Pillow playwright` и `python -m playwright install chromium`. Для установки этих зависимостей нужно подключение к сети.

### Автономные сценарии

```powershell
foreach ($script in @(
    'test_documents1221.py','test_docquality1221.py','test_docflow1221.py',
    'test_searchquality1221.py','test_photos1221.py','test_1221_cards.py'
)) { Invoke-AstraBuildStep python @('-B','-X','utf8',$script,'--stage') }
Invoke-AstraBuildStep node @('test_1221_cards.cjs','--stage')
```

- `test_documents1221.py` проверяет маршрутизацию, запрет записи файла, смену темы и экспорт. Отчёт сохраняется в `out\win1221\documents1221-stage.json`. В этом тесте используются синтетические ответы моделей.
- `test_docquality1221.py` проверяет ограничения объёма, язык, таблицы и разрывы разделов, посторонние фрагменты и материалы без прямой цитаты.
- `test_docflow1221.py` создаёт временный профиль и подставляет тестовый ответ модели и источник. Для трёх глав ожидаются одно обращение за материалами и один итоговый ответ. При сбое второй главы ожидаются 1/3 и восстановление без повторной генерации первой. Проверьте отклонение чужого манифеста, смену режима, отдельное согласие на черновик и повтор экспорта после отказа в записи.
- `test_searchquality1221.py` проверяет порядок результатов, происхождение материалов и неудачную повторную проверку. Сетевые сценарии пропускаются до указания `--live`. `test_photos1221.py` проверяет обработку запросов и ограничения доступа.
- `test_1221_cards.cjs` проверяет команды RU, UK и EN, однократную передачу `doc_id` и `manifest_id`, сохранение текста в поле ввода и блокировку устаревших кнопок. `test_1221_cards.py` открывает автономную страницу в Chromium. Проверьте журнал для 920×620, 1280×800 и 1536×864. Файл, пояснение, прогресс N/N и источники должны находиться в одном сообщении. Тест проверяет расположение статуса озвучки, завершение таймера и клики после двух последовательных сбоев экспорта. Аудио при этом не синтезируется.

### Обращения к публичным источникам

Запускайте отдельно с разрешённым доступом к сети. Проверки используют общедоступные темы и каталоги. Ключи пользователя не нужны.

```powershell
foreach ($script in @('test_documents1221.py','test_searchquality1221.py','test_photos1221.py','test_photobatch1221.py')) {
    Invoke-AstraBuildStep python @('-B','-X','utf8',$script,'--stage','--live')
}
Invoke-AstraBuildStep python @('-B','-X','utf8','test_photos1221.py','--stage','--live','--topics')
```

Проверьте `out\win1221\documents1221-stage-live.json` и число внешних ссылок в проверочном DOCX. Тест качества поиска повторяет запрос Python JSON, читает статью Wikipedia и отдельно заданную страницу MDN. При недоступности источника сохраните ошибку и время проверки. Результаты реальной генерации текста оценивайте отдельно.

Флаг `--topics` выбирает отдельную группу тем. В `out\win1221\photo-qa\index.html` проверьте соответствие фотографий запросам о подсолнухе, красной панде и воздушных шарах. Ожидается 10, 5 и 5 снимков соответственно. Сверьте авторство, лицензии, исходные ссылки и данные `checks.json`. Доступность каталога и корректность миниатюры сами по себе не подтверждают попадание в тему.

### Проверка окон Windows

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','verify1221.py')
```

Проверьте `qa.txt`, `ui122.json` и новые снимки в `out\win1221`. Осмотрите согласие, возврат из настроек, заголовок, читаемость чата, окна подтверждения, персонажа и перезапуск. Сам мастер установки оцените в одноразовой Windows VM. Старые тесты с номером 122 могут читать `out\win122\release` даже с флагом `--stage`. Фиксируйте результаты таких прогонов отдельно от RC12.1.

## Упаковка и сверка

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','pack1221.py','--pack','--setup')
$exe = 'dist\AstraOS-1.1.1-rc12.1-Windows-x64.exe'
$sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$expected = (Get-Content -LiteralPath "$exe.sha256" -Raw).Split(' ')[0]
if ($sha -ne $expected) { throw 'SHA-256 установщика не совпадает' }
Invoke-AstraBuildStep python @('-B','-X','utf8','restore1221.py','--installer',$exe,'--sha256',$sha,'--chess',$chess,'--check-only','--report','out/win1221/stream-check.json')
$check = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -PassThru -Wait
if ($check.ExitCode -ne 0) { throw "Ошибка проверки установщика $($check.ExitCode)" }
```

Итоговые файлы находятся в `dist`. `restore1221.py --check-only` проверяет встроенные компоненты, ведомость, SHA-256 и CRC ZIP с записью `out\win1221\stream-check.json`. Для повторения с чистого листа распакуйте исходники в отдельный каталог. Скрипты сохраняют предыдущие артефакты и отклоняют перезапись. Сборка другим компилятором или в другой среде может получить иной SHA-256.

`--verify` использует временный каталог. Для приёмки на отдельной VM пройдите установку с нуля, обновление поверх RC12 и отмену. Убедитесь, что сохраняются настройки, диалоги, разрешения и выбор локальной модели. Загрузка GGUF и дополнительных речевых компонентов проверяется отдельно. Перед обновлением сохраните резервную копию тестового профиля. При откате используйте копию профиля для соответствующей версии и того же пользователя Windows. Не публикуйте `base.json`, профиль и журналы с персональными данными.
