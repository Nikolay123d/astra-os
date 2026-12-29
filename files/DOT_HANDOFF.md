# Dot · Astra OS Windows 1.1.1-rc1

Кандидат в отдельном предварительном канале. Стабильная поставка остаётся на HOLD. Сайт и Linux не изменены. Не заменять основную загрузку до согласования и закрытия проверок.

[Ветка](https://github.com/Nikolay123d/astra-os/tree/windows/1.1.1-rc1) · [Коммит](https://github.com/Nikolay123d/astra-os/commit/7f4f0b9f730195171fcffbd7010b152e9c4c05df) · [Предварительный выпуск](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1)

[Windows x64 EXE](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/AstraOS-1.1.1-rc1-Windows-x64.exe) · [Исходники](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/AstraOS-1.1.1-rc1-Windows-Source.zip) · [Журналы и тесты](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/AstraOS-1.1.1-rc1-Windows-Evidence.zip) · [SHA256SUMS](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/SHA256SUMS.txt)

355 914 747 байт. SHA-256 `d7763b6c20a370d951873953cea0dbe0efc6f731820b7bda7ebee85ae63d0045`. Подпись Authenticode отсутствует. Запуск проверялся в среде Windows 11 x64 с WebView2 и пакетом шахмат. Silero доступна для некоммерческого использования.

В клиент включены Ксения v5.5, мастер голоса, автономная маршрутизация браузерных действий, вход без модели, проверка и восстановление компонентов установки. Адаптеры Chrome и Opera используют отдельные профили. 
[Микрофон](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/wizard.png) · [Озвучка](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/speech.png) · [Чат](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/chat.png) · [Ограничения](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc1/KNOWN_LIMITATIONS.md)

До публичной рекомендации проверьте на чистой Windows, обновите профиль с 1.1.0 и проверьте восстановление, проведите 20 физических обращений, 30 минут тишины, шум, сон и возврат, 20 переключений LLM, испытания Llama 1B и Qwen3 8B и два часа работы. Полная программа в RELEASE_GATE.md. Не переносите результаты этого прогона на Linux. Файл установки не предназначен для Linux.

Дополнительно проверены установка через --verify и обновление копии 1.1.0 с временным зашифрованным профилем. Сравнение пяти WAV с версией разработчика подтвердило побайтовое совпадение. Файл Astra-Kseniya.wav — образец синтеза Silero до изменения темпа, для некоммерческого использования.
