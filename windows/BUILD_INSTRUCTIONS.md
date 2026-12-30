# Astra OS Aurora для Windows x64 · 1.1.1-rc9

Рабочий каталог в архиве исходников — `windows/astra-client`. Нужны Windows x64, Python 3.14, Node.js, компилятор C# из .NET Framework 4 и WebView2 для проверки. Библиотеки и голосовые данные берутся из [публичной RC8](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc8). Отдельно нужен пакет AstraOS-1.1.0-Chess.zip. У сторонних компонентов свои лицензии в licenses и vendor. Большие языковые модели и GigaAM загружаются отдельно.

Скачайте EXE RC8 и шахматный пакет. Замените каталог C:\BuildInput в командах ниже на свой.

```powershell
python -B -X utf8 restore119.py --installer C:\BuildInput\AstraOS-1.1.1-rc8-Windows-x64.exe --sha256 2172d8a40d6e75623d4fab265fab85b14db091a66cef581f4277310f2e388167 --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip
python -B -X utf8 pack119.py --stage
node test_clarify117.cjs
node test_117_browser.js
node test_119_browser.js
node test_119_browser_cookie.js
node test_native119.cjs --stage
node test_voice119.cjs --stage
python -B -X utf8 test_stream119.py --stage
python -B -X utf8 test_scene119.py out/win119/release/web
python -B -X utf8 test_documents119.py --stage --live
python -B -X utf8 test_access119.py --stage
python -B -X utf8 test_mic119.py --stage
python -B -X utf8 test_research119.py --stage --live
python -B -X utf8 -m unittest test_documents117.py test_works119.py -v
python -B -X utf8 verify119.py
python -B -X utf8 pack119.py --pack --setup
$exe = 'dist\AstraOS-1.1.1-rc9-Windows-x64.exe'
$sha = (Get-FileHash $exe -Algorithm SHA256).Hash
python -B -X utf8 restore119.py --installer $exe --sha256 $sha --check-only --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip --report out\win119\stream-check.json
(Start-Process -FilePath $exe -ArgumentList '--verify' -PassThru -Wait).ExitCode
```

Проверки источников и изображений требуют сети. Тесты профиля выполняются под Windows, используют временный каталог и DPAPI. При обновлении закройте Астру. Копии профиля и ключей должны оставаться у того же пользователя Windows. Для отката сохраните резервную копию профиля и используйте EXE RC8. Не загружайте на сайт каталоги пользовательских данных, снимки личных чатов и журналы рабочих аккаунтов.
