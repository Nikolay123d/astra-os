# Astra OS Aurora 1.1.1-rc11 · Windows x64

## Что входит в архив

Распакуйте `AstraOS-1.1.1-rc11-Windows-Source.zip` в новый каталог. Запустите PowerShell в `windows\astra-client`. Сохраните соседние каталоги `windows\astra-incoming` и `windows\licenses`, а также вложенные `out\win110`, `out\win113`, `vendor` и `shared`. Они содержат модель, лицензии, исходники хоста, ресурсы и музыку. В корне ZIP находится `NOTICE.md`.

Для сборки нужны Windows x64, Python 3.14 x64, Node.js и компилятор .NET Framework по пути `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`. Для проверки интерфейса нужны интерактивный рабочий стол, WebView2 Runtime, Pillow и поддержка WebGL. Для отдельного теста макета установите Playwright для Python и его Chromium. Система сборки использует жёсткие ссылки внутри рабочего тома. Выберите локальный каталог NTFS с коротким путём и запасом свободного места для исходных файлов, промежуточного каталога, EXE и временной распаковки.

Исполняемые зависимости берутся из проверенного установщика RC10. Скачайте два файла в `C:\BuildInput` или измените путь ниже.

| Файл | SHA-256 |
|---|---|
| [AstraOS-1.1.1-rc10-Windows-x64.exe](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc10/AstraOS-1.1.1-rc10-Windows-x64.exe) | `8c826b5e2f1138475fe13f762e21faa8efd3c34fb02bf50e7a49434af9fd32f2` |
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
$base = Join-Path $inputDir 'AstraOS-1.1.1-rc10-Windows-x64.exe'
$chess = Join-Path $inputDir 'AstraOS-1.1.0-Chess.zip'
$pin = '8c826b5e2f1138475fe13f762e21faa8efd3c34fb02bf50e7a49434af9fd32f2'
Invoke-AstraBuildStep python @('-B','-X','utf8','restore121.py','--installer',$base,'--sha256',$pin,'--chess',$chess)
Invoke-AstraBuildStep python @('-B','-X','utf8','pack121.py','--stage')
```

`restore121.py` читает RC10 как контейнер, сверяет хеши и записывает путь к донору в `out\win121\base.json`. Оставьте EXE на месте до конца сборки. `pack121.py` собирает `out\win121\release`, включая `editorial120.py`. При сборке из чистого архива данные извлекаются из донора. В рабочем дереве с RC10 сборщик может повторно использовать неизменяемые библиотеки после сверки SHA-256. Не редактируйте их прямо в каталоге выпуска.

В архиве есть `speech/prompts121.zip` с 30 короткими репликами, SHA-256 `703641cd0497a9c5ecfa9df07db39bf757a7c28812071ee496232781af359770`. При изменении этого архива сборщик прерывается. Микрофон для сборки и проверок не требуется.

## Проверки

В публичном ZIP доступны отдельные тесты. Внутренние инструменты передачи в GitHub, рабочие журналы и ключи провайдеров для них не нужны. Для сетевых сценариев используйте тестовый профиль без личных переписок. Тесты, обращающиеся за погодой, изображениями и материалами, требуют подключения к сети. Тесты с синтетическим ответом проверяют обработку данных. Качество реального ответа модели проверьте отдельно.

```powershell
foreach ($script in @(
    'test_clarify117.cjs','test_117_browser.js','test_119_browser.js',
    'test_119_browser_cookie.js','test_119_route_docs.cjs','test_121_ui.cjs'
)) { Invoke-AstraBuildStep node @($script) }
foreach ($script in @('test_121_browser.cjs','test_121_tts.cjs','test_121_tts_wake.cjs','test_native121.cjs','test_voice121.cjs')) {
    Invoke-AstraBuildStep node @($script,'--stage')
}
Invoke-AstraBuildStep python @('-B','-X','utf8','test_documents117.py','-v')
Invoke-AstraBuildStep python @('-B','-X','utf8','-m','unittest','test_works121.py','-v')
foreach ($script in @(
    'test_doc_export121.py','test_access121.py','test_mic121.py',
    'test_stream121.py','test_121_documents_mcp.py','test_videos121.py',
    'test_sources121.py','test_editorial121.py','test_grounding121.py','test_121_tts_cancel.py','test_121_tts_prompts.py'
)) { Invoke-AstraBuildStep python @('-B','-X','utf8',$script,'--stage') }
foreach ($script in @('test_documents121.py','test_121_context.py','test_research121.py','test_retrieve121.py')) {
    Invoke-AstraBuildStep python @('-B','-X','utf8',$script,'--stage','--live')
}
Invoke-AstraBuildStep node @('test_121_player.cjs')
Invoke-AstraBuildStep node @('test_121_browser.cjs','--stage','--dom')
Invoke-AstraBuildStep python @('-B','-X','utf8','test_121_player.py','--webview')
Invoke-AstraBuildStep python @('-B','-X','utf8','test_121_tts.py','--stage')
Invoke-AstraBuildStep python @('-B','-X','utf8','test_121_layout.py')
Invoke-AstraBuildStep python @('-B','-X','utf8','verify121.py')
```

Откройте `out\win121\qa.txt`, `ui121.json` и свежие PNG. Проверьте согласие, возврат из настроек, заголовок, читаемость чата, окна подтверждения, персонажа и перезапуск. Тест макета запускает Chromium и отдельно компилирует код установщика. Сам мастер установки оцените в одноразовой Windows VM.

## Упаковка и сверка

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','pack121.py','--pack','--setup')
$exe = 'dist\AstraOS-1.1.1-rc11-Windows-x64.exe'
$sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$expected = (Get-Content -LiteralPath "$exe.sha256" -Raw).Split(' ')[0]
if ($sha -ne $expected) { throw 'SHA-256 установщика не совпадает' }
Invoke-AstraBuildStep python @('-B','-X','utf8','restore121.py','--installer',$exe,'--sha256',$sha,'--chess',$chess,'--check-only','--report','out/win121/stream-check.json')
$check = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -PassThru -Wait
if ($check.ExitCode -ne 0) { throw "Ошибка проверки установщика $($check.ExitCode)" }
```

Итоговые файлы находятся в `dist`. `restore121.py --check-only` проверяет встроенные компоненты, ведомость, SHA-256 и CRC ZIP с записью `out\win121\stream-check.json`. Для повторения с чистого листа распакуйте исходники в отдельный каталог. Скрипты сохраняют предыдущие артефакты и отклоняют перезапись. Сборка другим компилятором или в другой среде может получить иной SHA-256.

`--verify` использует временный каталог. Для приёмки на отдельной VM пройдите установку с нуля, обновление поверх RC10 и отмену. Убедитесь, что сохраняются настройки, диалоги, разрешения и выбор локальной модели. Загрузка GGUF и дополнительных речевых компонентов проверяется отдельно. Перед обновлением сохраните резервную копию тестового профиля. При откате используйте копию профиля для соответствующей версии и того же пользователя Windows. Не публикуйте `base.json`, профиль и журналы с персональными данными.
