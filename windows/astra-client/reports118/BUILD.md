# Astra OS Aurora для Windows x64 · 1.1.1-rc8

Рабочий каталог в архиве исходников — `windows/astra-client`. Нужны Windows x64, Python 3.14, Node.js, компилятор C# из .NET Framework 4 и WebView2 для проверки. Библиотеки и голосовые данные берутся из [публичной RC7](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7). Отдельно нужен пакет AstraOS-1.1.0-Chess.zip. У сторонних компонентов свои лицензии в licenses и vendor. Большие языковые модели и GigaAM загружаются отдельно.

Скачайте EXE RC7 и шахматный пакет. Замените каталог C:\BuildInput в командах ниже на свой.

```powershell
python -B -X utf8 restore118.py --installer C:\BuildInput\AstraOS-1.1.1-rc7-Windows-x64.exe --sha256 850c0d038cfa7ed985f26164909d97ed962682d3792437748694c9807dc1b6e0 --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip
python -B -X utf8 pack118.py --stage
node test_clarify117.cjs
node test_117_browser.js
node test_118_browser.js
node test_native118.cjs
python -B -X utf8 test_documents118.py --stage --live
python -B -X utf8 test_access118.py --stage
python -B -X utf8 test_mic118.py --stage
python -B -X utf8 test_research118.py --stage --live
python -B -X utf8 -m unittest test_documents117.py test_works117.py -v
python -B -X utf8 verify118.py
python -B -X utf8 pack118.py --pack --setup
$exe = 'dist\AstraOS-1.1.1-rc8-Windows-x64.exe'
$sha = (Get-FileHash $exe -Algorithm SHA256).Hash
python -B -X utf8 restore118.py --installer $exe --sha256 $sha --check-only --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip --report out\win118\stream-check.json
(Start-Process -FilePath $exe -ArgumentList '--verify' -PassThru -Wait).ExitCode
```

Проверки источников и изображений требуют сети. Тесты профиля выполняются под Windows, используют временный каталог и DPAPI. При обновлении закройте Астру. Копии профиля и ключей должны оставаться у того же пользователя Windows. Для отката сохраните резервную копию профиля и используйте EXE RC7. Не загружайте на сайт каталоги пользовательских данных, снимки личных чатов и журналы рабочих аккаунтов.
