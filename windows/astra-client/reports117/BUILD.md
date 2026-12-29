# Astra OS Aurora для Windows x64 · 1.1.1-rc7

Рабочий каталог в архиве исходников — `windows/astra-client`. Нужны Windows x64, Python 3.14, Node.js, компилятор C# из .NET Framework 4 и WebView2 для проверки. Библиотеки и голосовые данные берутся из [публичной RC6](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc6). Отдельно нужен пакет AstraOS-1.1.0-Chess.zip. У сторонних компонентов свои лицензии в licenses и vendor. Большие языковые модели и GigaAM загружаются отдельно.

Скачайте EXE RC6 и шахматный пакет. Замените каталог C:\BuildInput в командах ниже на свой.

```powershell
python -B -X utf8 restore117.py --installer C:\BuildInput\AstraOS-1.1.1-rc6-Windows-x64.exe --sha256 eb2f2727a03dd26076071552dac940a97df3f21db216d7da315559442df31bc6 --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip
python -B -X utf8 pack117.py --stage
node test_clarify117.cjs
node test_117_browser.js
python -B -X utf8 test_mic117.py --stage
python -B -X utf8 test_research117.py --stage --live
python -B -X utf8 -m unittest test_documents117.py test_works117.py -v
python -B -X utf8 verify117.py
python -B -X utf8 pack117.py --pack --setup
$exe = 'dist\AstraOS-1.1.1-rc7-Windows-x64.exe'
$sha = (Get-FileHash $exe -Algorithm SHA256).Hash
python -B -X utf8 restore117.py --installer $exe --sha256 $sha --check-only --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip --report out\win117\stream-check.json
(Start-Process -FilePath $exe -ArgumentList '--verify' -PassThru -Wait).ExitCode
```

Проверки источников и изображений требуют сети. Тесты профиля выполняются под Windows, используют временный каталог и DPAPI. При обновлении закройте Астру. Копии профиля и ключей должны оставаться у того же пользователя Windows. Для отката сохраните резервную копию профиля и используйте EXE RC6. Не загружайте на сайт каталоги пользовательских данных, снимки личных чатов и журналы рабочих аккаунтов.
