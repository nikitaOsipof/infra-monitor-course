# Infra Monitor — Учебный репозиторий курса «Python для DevOps-инженеров»

Добро пожаловать в репозиторий сквозного проекта курса!

## Справочные руководства (в текущей ветке `main`)
* [Подготовка рабочего места (uv, Python 3.12, PyCharm, Docker)](Python_DevOps_Workplace_Setup_Guide.md)
* [Шпаргалка по работе с Git и ветками курса](Python_DevOps_Git_Cheatsheet-v3.md)
* [Памятка по работе с AI-ассистентом GigaCode в PyCharm](Python_DevOps_GigaCode_PyCharm_Guide-v2.md)

## Структура веток по занятиям
В каждой ветке **`lesson-01`** .. **`lesson-08`** находится стартовый каркас кода для соответствующего занятия и файл рабочей тетради с заданиями дня:

| Ветка | Тема занятия |
| :--- | :--- |
| `lesson-01` | Экосистема `uv`, базовый синтаксис, циклы и коллекции |
| `lesson-02` | Функции, аннотации типов, `pathlib`, YAML/JSON и CLI (`argparse`) |
| `lesson-03` | ООП, наследование, `dataclasses` и валидация через `Pydantic` |
| `lesson-04` | Исключения, логирование (`logging`), `httpx` и `socket` |
| `lesson-05` | Асинхронное программирование (`asyncio`, `Semaphore`) |
| `lesson-06` | Реляционные БД (`SQLAlchemy 2.0` Async, `aiosqlite`/`asyncpg`, `Alembic`) |
| `lesson-07` | Алертинг (HTTP Webhook) и тестирование (`pytest`, `pytest-httpx`) |
| `lesson-08` | Линтер `ruff`, упаковка в Docker с `uv`, `docker compose` и `Prefect` |

## Быстрый старт (Занятие 1)
1. Нажмите зеленую кнопку **Use this template** -> **Create a new repository**, обязательно поставив галочку **Include all branches**.
2. Склонируйте созданный личный репозиторий и перейдите к первому занятию:
   ```bash
   git clone <URL_ВАШЕГО_РЕПОЗИТОРИЯ> infra-monitor
   cd infra-monitor
   git switch lesson-01
   git switch -c my-lesson-01
   uv sync
   ```

