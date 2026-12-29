# Astra OS Aurora для Windows x64 · 1.1.1-rc6

Рабочий каталог в архиве исходников — `windows/astra-client`. Нужны Windows x64, Python 3.14, Node.js, компилятор C# из .NET Framework 4 и WebView2 для проверки. Сборка использует проверенные библиотеки из [публичного RC5](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) и отдельный шахматный пакет. Сборка не воспроизводит все сторонние бинарники из исходного кода.

Скачайте RC5 и AstraOS-1.1.0-Chess.zip. Укажите их пути в команде ниже. Не кладите новый установщик под тем же именем. Для WebView2, голоса и движков действуют отдельные лицензии из каталогов licenses и vendor.

```powershell
python -B -X utf8 restore116.py --installer C:\BuildInput\AstraOS-1.1.1-rc5-Windows-x64.exe --sha256 6b76b30cff02718211af362e34dd750e15869b75297041bdb4463892ff27742a --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip
python -B -X utf8 pack116.py --stage
node tests116/startup.cjs
node test_intent116.js
python -B -X utf8 verify116.py
python -B -X utf8 test_frames116.py
out\win116\release\runtime\python.exe -B -I -X utf8 test_research116.py --live
python -B -X utf8 pack116.py --pack --setup
$exe = 'dist\AstraOS-1.1.1-rc6-Windows-x64.exe'
$sha = (Get-FileHash $exe -Algorithm SHA256).Hash
python -B -X utf8 restore116.py --installer $exe --sha256 $sha --check-only --chess C:\BuildInput\AstraOS-1.1.0-Chess.zip --report out\win116\stream-check.json
Start-Process -FilePath $exe -ArgumentList '--verify' -PassThru -Wait
```

Тесты GigaAM требуют отдельной загрузки в `out/win116/retest` через `asr114.Manager` с действием download, engine giga и языком ru. Передайте этот каталог как home. После готовности пакета выполните на встроенном Python из release/runtime скрипты `test_pipeline116.py`, `test_asr116.py --stage` и `test_install116.py`. Не используйте личный профиль в тестах.

Состояние и файлы весов лежат в профиле Windows отдельно от приложения. Установщик работает для текущего пользователя. При обновлении закройте клиент. Сохраните локальную резервную копию профиля в том же аккаунте Windows. Для отката используйте предыдущий проверенный EXE и резервную копию, не удаляйте каталог Profile. Не публикуйте пользовательский профиль, тестовые ключи, файлы журналов со сведениями об аккаунте и каталоги WebView2.
