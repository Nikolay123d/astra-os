# Astra OS Windows · RC12.7

Сборка Windows ведётся из astra-client. Для публикации синхронизировать только перечисленные исходники в windows/astra-client. Данные профиля и промежуточные файлы в Git не копировать.

| Задача | Путь вызова | Контроль |
|---|---|---|
| Микрофон и рабочий стол | Client.cs → web/app.js, web/wake.js → listener.py → asr114.py, giga114.py. Экранный персонаж в scene119.py | test_wake111.py и test_127_wake* |
| Вкладки и видео | web/app.js → web/intent111.js → BrowserCommands.cs, web/intent_dom.js, browser111.py | test_117_browser_webview.py и test_127_browser* |
| Контекст диалога | client.py Client.dispatch118 → works117.produce → document_spec127.py | test_127_documents.py |
| Каскад поиска | research113.document_evidence → cascade1222 → _batch1222 → _get1224. Ключи через services125.py, searchproviders125.py | test_search_cascade125.py, test_126_search.py, test_127_serper.py |
| Проверка материала | works117._run_document → review1222.py → editorial120.py → export_gate127.py → documents117._export | test_126_quality.py, test_127_documents.py |
| Изображения | client.py → services125.create → visual_generator.py, imageproviders125.py. Карточка в web/aurora.js | test_cloudflare127.py, test_126_img_ui.py, test_127_image.py |
| Ключи и квоты | resources125.py, resourceflow125.py, shared/expert_api.py. Файлы Windows DPAPI вне дистрибутива | test_resourceflow125.py, test_llm_cascade125.py |
| Установка | restore1227.py, pack1227.py, Setup.cs, voice_setup116.py. Публикация через проверку дельты и повторное скачивание | --verify, сверка SHA-256 и тест обновления |
| Тарифы GPU | research113.py → pricing127.py → works117.py, сверка строк в review1222.py | test_127_pricing.py |
