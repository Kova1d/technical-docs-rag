# Запуск на Windows

Нужен Python 3.12. Откройте PowerShell в папке репозитория и выполните команды.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.venv\Scripts\python.exe -m uvicorn app.main:app
```

Откройте `http://127.0.0.1:8000/docs`. В `POST /ask` нажмите **Try it out** и отправьте пример запроса.

```json
{"question":"Какая минимальная версия TLS поддерживается?"}
```

В ответе будет ссылка `/sources/gateway#net-01`. Откройте её на том же адресе `http://127.0.0.1:8000`.

## Проверка

```powershell
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m tests.benchmark
```

По умолчанию индекс пересоздаётся в памяти при запуске приложения. Для работы с отдельным Qdrant запустите его в Docker и укажите `QDRANT_URL` в том же PowerShell, из которого запускаете приложение или тест.

```powershell
docker run --rm -p 127.0.0.1:6333:6333 qdrant/qdrant:v1.20.0
```

```powershell
$env:QDRANT_URL = 'http://127.0.0.1:6333'
.venv\Scripts\python.exe -m tests.benchmark
```

## Опциональный режим LLM

Задайте `LLM_MODEL` и `LLM_API_KEY` в окружении перед запуском. `LLM_CHAT_URL` можно указать для провайдера с API Chat Completions и режимом JSON-объекта. В этом режиме вопрос и найденная цитата отправляются провайдеру. Ссылку на раздел формирует приложение по данным поиска. Успешный бенчмарк 40 из 50 относится к режиму прямых цитат.
