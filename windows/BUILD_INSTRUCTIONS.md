# Astra OS Aurora 1.1.1-rc10 · Windows x64

## Что входит в архив

Распакуйте `AstraOS-1.1.1-rc10-Windows-Source.zip` в новый каталог. Запустите PowerShell в `windows\astra-client`. Сохраните соседние каталоги `windows\astra-incoming` и `windows\licenses`, а также вложенные `out\win110`, `out\win113`, `vendor` и `shared`. Они содержат модель, лицензии, исходники хоста, ресурсы и музыку. В корне ZIP находится `NOTICE.md`.

Для сборки нужны Windows x64, Python 3.14 x64, Node.js и компилятор .NET Framework по пути `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`. Для проверки интерфейса нужны интерактивный рабочий стол, WebView2 Runtime, Pillow и поддержка WebGL. Для отдельного теста макета установите Playwright для Python и его Chromium. Система сборки использует жёсткие ссылки внутри рабочего тома. Выберите локальный каталог NTFS с коротким путём и запасом свободного места для исходных файлов, промежуточного каталога, EXE и временной распаковки.

Исполняемые зависимости берутся из проверенного установщика RC9. Скачайте два файла в `C:\BuildInput` или измените путь ниже.

| Файл | SHA-256 |
|---|---|
| [AstraOS-1.1.1-rc9-Windows-x64.exe](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc9/AstraOS-1.1.1-rc9-Windows-x64.exe) | `e0764916afc63ad5ab5b4ffbd3e36fbe4dbf91625e90715c29415b59f1b20815` |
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
$base = Join-Path $inputDir 'AstraOS-1.1.1-rc9-Windows-x64.exe'
$chess = Join-Path $inputDir 'AstraOS-1.1.0-Chess.zip'
$pin = 'e0764916afc63ad5ab5b4ffbd3e36fbe4dbf91625e90715c29415b59f1b20815'
Invoke-AstraBuildStep python @('-B','-X','utf8','restore120.py','--installer',$base,'--sha256',$pin,'--chess',$chess)
Invoke-AstraBuildStep python @('-B','-X','utf8','pack120.py','--stage')
```

`restore120.py` читает RC9 как контейнер, сверяет хеши и записывает путь к донору в `out\win120\base.json`. Оставьте EXE на месте до конца сборки. `pack120.py` собирает `out\win120\release`, включая `editorial120.py`. При сборке из чистого архива данные извлекаются из донора. В рабочем дереве с RC9 сборщик может повторно использовать неизменяемые библиотеки после сверки SHA-256. Не редактируйте их прямо в каталоге выпуска.

## Проверки

В публичном ZIP доступны отдельные тесты. Внутренние инструменты передачи в GitHub, рабочие журналы и ключи провайдеров для них не нужны. Для сетевых сценариев используйте тестовый профиль без личных переписок. Тесты, обращающиеся за погодой, изображениями и материалами, требуют подключения к сети. Тесты с синтетическим ответом проверяют обработку данных. Качество реального ответа модели проверьте отдельно.

```powershell
foreach ($script in @(
    'test_clarify117.cjs','test_117_browser.js','test_119_browser.js',
    'test_119_browser_cookie.js','test_119_route_docs.cjs','test_120_ui.cjs'
)) { Invoke-AstraBuildStep node @($script) }
foreach ($script in @('test_native120.cjs','test_voice120.cjs')) {
    Invoke-AstraBuildStep node @($script,'--stage')
}
Invoke-AstraBuildStep python @('-B','-X','utf8','test_documents117.py','-v')
Invoke-AstraBuildStep python @('-B','-X','utf8','-m','unittest','test_works120.py','-v')
foreach ($script in @(
    'test_doc_export120.py','test_access120.py','test_mic120.py',
    'test_stream120.py','test_120_documents_mcp.py','test_videos120.py',
    'test_sources120.py','test_editorial120.py'
)) { Invoke-AstraBuildStep python @('-B','-X','utf8',$script,'--stage') }
foreach ($script in @('test_documents120.py','test_120_context.py','test_research120.py')) {
    Invoke-AstraBuildStep python @('-B','-X','utf8',$script,'--stage','--live')
}
Invoke-AstraBuildStep python @('-B','-X','utf8','test_120_layout.py')
Invoke-AstraBuildStep python @('-B','-X','utf8','verify120.py')
```

Откройте `out\win120\qa.txt`, `ui120.json` и свежие PNG. Проверьте согласие, возврат из настроек, заголовок, читаемость чата, окна подтверждения, персонажа и перезапуск. Тест макета запускает Chromium и отдельно компилирует код установщика. Сам мастер установки оцените в одноразовой Windows VM.

## Упаковка и сверка

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','pack120.py','--pack','--setup')
$exe = 'dist\AstraOS-1.1.1-rc10-Windows-x64.exe'
$sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$expected = (Get-Content -LiteralPath "$exe.sha256" -Raw).Split(' ')[0]
if ($sha -ne $expected) { throw 'SHA-256 установщика не совпадает' }
Invoke-AstraBuildStep python @('-B','-X','utf8','restore120.py','--installer',$exe,'--sha256',$sha,'--chess',$chess,'--check-only')
$check = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -PassThru -Wait
if ($check.ExitCode -ne 0) { throw "Ошибка проверки установщика $($check.ExitCode)" }
```

Итоговые файлы находятся в `dist`. `restore120.py --check-only` проверяет встроенные компоненты, ведомость, SHA-256 и CRC ZIP с записью `out\win120\stream-check.json`. Для повторения с чистого листа распакуйте исходники в отдельный каталог. Скрипты сохраняют предыдущие артефакты и отклоняют перезапись. Сборка другим компилятором или в другой среде может получить иной SHA-256.

`--verify` использует временный каталог. Для приёмки на отдельной VM пройдите установку с нуля, обновление поверх RC9 и отмену. Убедитесь, что сохраняются настройки, диалоги, разрешения и выбор локальной модели. Загрузка GGUF и дополнительных речевых компонентов проверяется отдельно. Перед обновлением сохраните резервную копию тестового профиля. При откате используйте копию профиля для соответствующей версии и того же пользователя Windows. Не публикуйте `base.json`, профиль и журналы с персональными данными.
