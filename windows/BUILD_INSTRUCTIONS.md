# Astra OS Aurora 1.1.1-rc12.3 · Windows x64

## Что входит в архив

Распакуйте `AstraOS-1.1.1-rc12.3-Windows-Source.zip` в новый каталог. Запустите PowerShell в `windows\astra-client`. Сохраните соседние каталоги `windows\astra-incoming` и `windows\licenses`, а также вложенные `out\win110`, `out\win113`, `vendor` и `shared`. Они содержат модель, лицензии, исходники хоста, ресурсы и музыку. В корне ZIP находится `NOTICE.md`.

Для сборки нужны Windows x64, Python 3.14 x64, Node.js и компилятор .NET Framework по пути `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`. Для проверки интерфейса нужны интерактивный рабочий стол, WebView2 Runtime, Pillow и поддержка WebGL. Для отдельного теста макета установите Playwright для Python и его Chromium. Система сборки использует жёсткие ссылки внутри рабочего тома. Выберите локальный каталог NTFS с коротким путём и запасом свободного места для исходных файлов, промежуточного каталога, EXE и временной распаковки.

Исполняемые зависимости берутся из проверенного установщика RC12.2. Скачайте два файла в `C:\BuildInput` или измените путь ниже.

| Файл | SHA-256 |
|---|---|
| [AstraOS-1.1.1-rc12.2-Windows-x64.exe](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.2/AstraOS-1.1.1-rc12.2-Windows-x64.exe) | `4c3240ab3390f6579b1811d8e06b5662f1f91dc5a10c18a64b1ceb9b297ae5a7` |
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
$base = Join-Path $inputDir 'AstraOS-1.1.1-rc12.2-Windows-x64.exe'
$chess = Join-Path $inputDir 'AstraOS-1.1.0-Chess.zip'
$pin = '4c3240ab3390f6579b1811d8e06b5662f1f91dc5a10c18a64b1ceb9b297ae5a7'
Invoke-AstraBuildStep python @('-B','-X','utf8','restore1223.py','--installer',$base,'--sha256',$pin,'--chess',$chess)
Invoke-AstraBuildStep python @('-B','-X','utf8','pack1223.py','--stage')
```

`restore1223.py` читает RC12.2 как контейнер, сверяет хеши и записывает путь к донору в `out\win1223\base.json`. Оставьте EXE на месте до конца сборки. `pack1223.py` собирает `out\win1223\release`, включая `editorial120.py`. При сборке из чистого архива данные извлекаются из донора. В рабочем дереве с RC12.2 сборщик может повторно использовать неизменяемые библиотеки после сверки SHA-256. Не редактируйте их прямо в каталоге выпуска.

В архиве есть `speech/prompts121.zip` с 30 короткими репликами, SHA-256 `703641cd0497a9c5ecfa9df07db39bf757a7c28812071ee496232781af359770`. При изменении этого архива сборщик прерывается. Микрофон для сборки и проверок не требуется.

## Проверки RC12.3

Сначала проверьте набор без ключей в собранном каталоге.

```powershell
foreach ($test in 'test_chatsearch1223.py','test_intents1223.py','test_grounding1223.py','test_review1222.py','test_evidence1222.py','test_pipeline1222.py','test_search1222.py','test_1222_cards.py','test_docflow1221.py','test_documents1221.py','test_122_documents_mcp.py') {
    Invoke-AstraBuildStep python @('-B','-X','utf8',$test,'--stage')
}
Invoke-AstraBuildStep node @('test_1222_ui.cjs','--stage')
```

Команда `python -B -X utf8 test_search1222.py --stage --live` отдельно отправляет публичные темы поисковым службам. Проверка генерации через модель требует её настройки в отдельном профиле. Убедитесь, что в карточке источников у сохранённых материалов осталась исходная дата. При отключённых в тесте источниках и доступной модели ожидайте один документ с отметкой об отсутствии внешней проверки. Отключение доступа к интернету в настройках проверяется отдельно.

### Проверка окон Windows

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','verify1223.py')
```

Проверьте `qa.txt`, `ui122.json` и новые снимки в `out\win1223`. Осмотрите согласие, возврат из настроек, заголовок, читаемость чата, окна подтверждения, персонажа и перезапуск. Сам мастер установки оцените в одноразовой Windows VM. Старые тесты с номером 122 могут читать `out\win122\release` даже с флагом `--stage`. Фиксируйте результаты таких прогонов отдельно от RC12.3.

## Упаковка и сверка

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','pack1223.py','--pack','--setup')
$exe = 'dist\AstraOS-1.1.1-rc12.3-Windows-x64.exe'
$sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$expected = (Get-Content -LiteralPath "$exe.sha256" -Raw).Split(' ')[0]
if ($sha -ne $expected) { throw 'SHA-256 установщика не совпадает' }
Invoke-AstraBuildStep python @('-B','-X','utf8','restore1223.py','--installer',$exe,'--sha256',$sha,'--chess',$chess,'--check-only','--report','out/win1223/stream-check.json')
$check = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -PassThru -Wait
if ($check.ExitCode -ne 0) { throw "Ошибка проверки установщика $($check.ExitCode)" }
```

Итоговые файлы находятся в `dist`. `restore1223.py --check-only` проверяет встроенные компоненты, ведомость, SHA-256 и CRC ZIP с записью `out\win1223\stream-check.json`. Для повторения с чистого листа распакуйте исходники в отдельный каталог. Скрипты сохраняют предыдущие артефакты и отклоняют перезапись. Сборка другим компилятором или в другой среде может получить иной SHA-256.

`--verify` использует временный каталог. Для приёмки на отдельной VM пройдите установку с нуля, обновление поверх RC12.2 и отмену. Убедитесь, что сохраняются настройки, диалоги, разрешения и выбор локальной модели. Загрузка GGUF и дополнительных речевых компонентов проверяется отдельно. Перед обновлением сохраните резервную копию тестового профиля. При откате используйте копию профиля для соответствующей версии и того же пользователя Windows. Не публикуйте `base.json`, профиль и журналы с персональными данными.
