# Astra OS Aurora 1.1.1-rc12.7 · Windows x64

## Что входит в архив

Скачайте `AstraOS-1.1.1-rc12.7-Windows-Source.zip` и `SHA256SUMS.txt` со [страницы предварительного выпуска](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc12.7). Проверьте SHA-256 архива по строке с его точным именем. Распакуйте архив в новый каталог. Запустите PowerShell в `windows\astra-client`. Сохраните соседние каталоги `windows\astra-incoming` и `windows\licenses`, а также вложенные `out\win110`, `out\win113`, `vendor` и `shared`. Они содержат модель, лицензии, исходники хоста, ресурсы и музыку. В корне ZIP находится `NOTICE.md`.

Для сборки нужны Windows x64, Python 3.14 x64, Node.js и компилятор .NET Framework из системного каталога `Microsoft.NET\Framework64\v4.0.30319` (`csc.exe`). Для проверки интерфейса нужны интерактивный рабочий стол, WebView2 Runtime, Pillow и поддержка WebGL. Для отдельного теста макета установите Playwright для Python и его Chromium. Для автономных тестов изображений нужен Pillow. При повторном использовании библиотек сборщик может создавать жёсткие ссылки внутри рабочего тома. Выберите локальный каталог NTFS с коротким путём и запасом свободного места для исходных файлов, промежуточного каталога, EXE и временной распаковки.

Исполняемые зависимости берутся из проверенного установщика RC12.3. В корне распакованного архива рядом с `windows` создайте каталог `inputs` и скачайте в него оба файла из таблицы.

| Файл | SHA-256 |
|---|---|
| [AstraOS-1.1.1-rc12.3-Windows-x64.exe](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.3/AstraOS-1.1.1-rc12.3-Windows-x64.exe) | `f8eadb51b70f4c6f11e762cf5856fc08364c84ac309cbf5bfd09592a98b7e822` |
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
$inputDir = Join-Path (Get-Location) '..\..\inputs'
$base = Join-Path $inputDir 'AstraOS-1.1.1-rc12.3-Windows-x64.exe'
$chess = Join-Path $inputDir 'AstraOS-1.1.0-Chess.zip'
$pin = 'f8eadb51b70f4c6f11e762cf5856fc08364c84ac309cbf5bfd09592a98b7e822'
Invoke-AstraBuildStep python @('-B','-X','utf8','restore1227.py','--installer',$base,'--sha256',$pin,'--chess',$chess)
Invoke-AstraBuildStep python @('-B','-X','utf8','pack1227.py','--stage')
```

`restore1227.py` читает RC12.3 как контейнер, сверяет хеши и записывает путь к донору в `out\win1227\base.json`. Оставьте EXE на месте до конца сборки. `pack1227.py` собирает `out\win1227\release`, включая `NativeButton125.cs` в составе приложения и модули каскада ресурсов. При сборке из чистого архива данные извлекаются из донора. В рабочем дереве с RC12.3 сборщик может повторно использовать неизменяемые библиотеки после сверки SHA-256. Не редактируйте их прямо в каталоге выпуска.

В архиве есть `speech/prompts121.zip` с 30 короткими репликами, SHA-256 `703641cd0497a9c5ecfa9df07db39bf757a7c28812071ee496232781af359770`. При изменении этого архива сборщик прерывается. Микрофон для сборки и проверок не требуется.

## Проверки RC12.7

Сначала проверьте импорты в подготовленном каталоге встроенным Python. Затем в каталоге исходников выполните автономные тесты с тестовыми данными. Для них не нужны личные ключи или профили.

```powershell
Push-Location '.\out\win1227\release'
try {
    Invoke-AstraBuildStep '.\runtime\python.exe' @('-B','-I','-X','utf8','-c','import client, resources125, resourceflow125, services125, searchproviders125, imageproviders125, works117, expert_api, document_spec127, export_gate127, pricing127')
} finally {
    Pop-Location
}
foreach ($test in 'test_126_pipeline.py','test_126_quality.py','test_126_search.py','test_126_img.py','test_126_img_ui.py','test_llm_cascade125.py','test_search_cascade125.py','test_services125.py','test_resourceflow125.py') {
    Invoke-AstraBuildStep python @('-B','-X','utf8',$test)
}
```

Автономные тесты проверяют обработку ответов сервисов. Фактическая доступность моделей, авторизация и квоты зависят от провайдера и аккаунта. При тестировании отдельного пакета убедитесь, что путь теста указывает именно на `out\win1227\release`. Скрипты предыдущих выпусков могут использовать другой каталог даже с флагом `--stage`.

На отдельной Windows VM проверьте первое открытие, выбор модели, управление ключами, повтор запроса после замены ключа, чат и перезапуск. Проверьте отказ от доступа к микрофону и интернету, отдельное окно браузера, подтверждение кликов и сохранение профиля. Проверку физического микрофона проводите отдельно с разрешения владельца.

## Дополнительные проверки RC12.7

Эти сценарии выполняют отдельно от сборки. Проверьте наличие тестовых данных и движков в своей среде. Одного архива исходников для всех сценариев может быть недостаточно.

- Документы, изображения и тарифы проверяют скрипты `test_127_documents.py`, `test_127_image.py` и `test_127_pricing.py`. Автономные проверки не подтверждают доступ к коммерческим API. Для запросов к провайдерам нужны свои ключи и доступная квота. В RC12.7 генерацию изображений отдельно проверили через Cloudflare Workers AI.
- Для проверки голосовой активации `python -B -X utf8 test_127_wake.py --audio` нужны `test_compare114.py`, записи Microsoft Irina (PCM16, моно, 16 кГц) из `tests112/wake/fixtures`, Vosk и его речевая модель. В тесте получили восемь активаций на синтезированной речи. Испытание микрофона проводят отдельно.
- Разбор команд проверяет `node test_127_browser.cjs`. Для `python -B -X utf8 test_127_browser.py --webview` нужны интерактивный рабочий стол, WebView2 Runtime, FFmpeg с libvpx, тестовый модуль `test_webview111.py` и его исходники хоста и библиотеки WebView2 в `out\win110`. Локальный стенд имитирует страницу поиска и воспроизводит настоящий ролик WebM. Ожидаемые результаты включают отказы при неоднозначном выборе и блокировках.
- Только если разрешён выход в интернет, добавьте к `--webview` параметр `--public`. Он проверяет выдачу Google по запросу «фильмы ужасов». Этот сценарий не проверяет воспроизведение на сторонних сайтах.

## Упаковка и сверка

```powershell
Invoke-AstraBuildStep python @('-B','-X','utf8','pack1227.py','--pack','--setup')
$exe = 'dist\AstraOS-1.1.1-rc12.7-Windows-x64.exe'
$sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$expected = (Get-Content -LiteralPath "$exe.sha256" -Raw).Split(' ')[0]
if ($sha -ne $expected) { throw 'SHA-256 установщика не совпадает' }
Invoke-AstraBuildStep python @('-B','-X','utf8','restore1227.py','--installer',$exe,'--sha256',$sha,'--chess',$chess,'--check-only','--report','out/win1227/stream-check.json')
$check = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -PassThru -Wait
if ($check.ExitCode -ne 0) { throw "Ошибка проверки установщика $($check.ExitCode)" }
```

Итоговые файлы находятся в `dist`. Установщик не подписан. Сверка SHA-256 помогает обнаружить изменение файла и не удостоверяет личность издателя. `restore1227.py --check-only` проверяет встроенные компоненты, ведомость, SHA-256 и CRC ZIP с записью `out\win1227\stream-check.json`. Для повторения с чистого листа распакуйте исходники в отдельный каталог. Скрипты сохраняют предыдущие артефакты и отклоняют перезапись. Сборка другим компилятором или в другой среде может получить иной SHA-256.

`--verify` использует временный каталог. Для приёмки на отдельной VM пройдите установку с нуля, обновление поверх RC12.3 и отмену. Убедитесь, что сохраняются настройки, диалоги, разрешения и выбор локальной модели. Загрузка GGUF и дополнительных речевых компонентов проверяется отдельно. Перед обновлением сохраните резервную копию тестового профиля. При откате используйте копию профиля для соответствующей версии и того же пользователя Windows. Не публикуйте `base.json`, профиль и журналы с персональными данными.
