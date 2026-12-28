# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 8)

Документ содержит финальный шаблон сквозного проекта **`infra-monitor` (Шаг 8: Качество кода с `ruff`, упаковка в Docker с `uv`, `docker compose` с PostgreSQL и оркестрация на `Prefect`)** и тренировочные задания к Занятию 8 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 8)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-8)
   - [Обновленная структура проекта](#обновленная-структура-проекта)
   - [Конфигурация `ruff` и Docker-файлы (`.dockerignore`, `Dockerfile`, `docker-compose.yml`)](#конфигурация-ruff-и-docker-файлы-dockerignore-dockerfile-docker-composeyml)
   - [Заготовка оркестрации на `Prefect` (`prefect_flow.py`)](#заготовка-оркестрации-на-prefect-prefect_flowpy)
2. [Тренировочные задания к Занятию 8](#2-тренировочные-задания-к-занятию-8)
   - [Задание 8.1. Аудит и автоисправление кода через `ruff`](#задание-81-аудит-и-автоисправление-кода-через-ruff)
   - [Задание 8.2. Оптимизация кэширования слоев Docker](#задание-82-оптимизация-кэширования-слоев-docker)
   - [Задание 8.3. Проверка работы в `docker compose` с PostgreSQL](#задание-83-проверка-работы-в-docker-compose-с-postgresql)
   - [Задание 8.4 (Со звездочкой). Запуск пайплайна в `Prefect` с расписанием](#задание-84-со-звездочкой-запуск-пайплайна-в-prefect-с-расписанием)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 8)

### Обновленная структура проекта
Перед запуском контейнеров убедитесь, что вы завершили интеграцию БД и `AlertManager` в `src/infra_monitor/main.py` и `src/infra_monitor/runner.py` (из Занятий 6 и 7), чтобы `CMD ["python", "-m", "infra_monitor.main"]` запускал полный цикл мониторинга с записью в БД.

```text
infra-monitor/
├── .dockerignore             # Исключение .venv, .git, локальных БД из образа
├── Dockerfile                # Multi-stage сборка с uv
├── docker-compose.yml        # Связка infra-monitor + PostgreSQL
├── pyproject.toml            # Расширенная конфигурация ruff
├── configs/
│   └── targets.yaml
└── src/
    └── infra_monitor/
        ├── __init__.py
        ├── models.py
        ├── logger.py
        ├── exceptions.py
        ├── checkers.py
        ├── config_loader.py
        ├── db.py
        ├── alerting.py
        ├── runner.py
        ├── main.py
        └── prefect_flow.py   # Оркестрация проверок через Prefect (@task / @flow)
```

---

### Конфигурация `ruff` и Docker-файлы (`.dockerignore`, `Dockerfile`, `docker-compose.yml`)

#### Расширение `pyproject.toml` (настройка `ruff`)
```toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = [
    "E",   # pycodestyle errors
    "W",   # pycodestyle warnings
    "F",   # pyflakes (неиспользуемые импорты и переменные)
    "I",   # isort (сортировка импортов)
    "B",   # flake8-bugbear (потенциальные баги)
    "UP",  # pyupgrade (современный синтаксис Python 3.12)
]
```

#### Файл `.dockerignore`
```dockerignore
.venv/
.git/
.pytest_cache/
.ruff_cache/
__pycache__/
*.pyc
data/
logs/
.env
```

#### Файл `Dockerfile` (заготовка)
```dockerfile
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

# Оптимизация работы uv внутри контейнера
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# TODO 1: Скопируйте сначала только pyproject.toml и uv.lock в /app
# и установите ТОЛЬКО продакшен-зависимости без самого проекта:
# COPY pyproject.toml uv.lock ./
# RUN --mount=type=cache,target=/root/.cache/uv \
#     uv sync --frozen --no-install-project --no-dev

# TODO 2: Скопируйте исходный код (src/ и configs/) в /app
# и завершите установку проекта:
# COPY src/ ./src/
# COPY configs/ ./configs/
# RUN --mount=type=cache,target=/root/.cache/uv \
#     uv sync --frozen --no-dev

# Финальный легковесный образ
FROM python:3.12-slim-bookworm

WORKDIR /app

# TODO 3: Создайте системного пользователя `appuser` (без root-прав):
# RUN useradd --create-home --shell /bin/bash appuser

COPY --from=builder --chown=appuser:appuser /app /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER appuser

CMD ["python", "-m", "infra_monitor.main"]
```

#### Файл `docker-compose.yml` (заготовка)
```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: monitor
      POSTGRES_PASSWORD: monitor_secret
      POSTGRES_DB: infra_monitor
    volumes:
      - pg_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U monitor -d infra_monitor"]
      interval: 5s
      timeout: 3s
      retries: 5

  monitor:
    build: .
    # TODO 4: Добавьте `depends_on` с ожиданием готовности postgres (`condition: service_healthy`),
    # передайте переменные окружения:
    # - MONITOR_DATABASE_URL=postgresql+asyncpg://monitor:monitor_secret@postgres:5432/infra_monitor
    # - MONITOR_CHECK_INTERVAL_SEC=10
    # - MONITOR_FAILURE_THRESHOLD=2
    # и настройте `restart: unless-stopped`.

volumes:
  pg_data:
```

---

### Заготовка оркестрации на `Prefect` (`prefect_flow.py`)

Перед запуском примера с Prefect установите библиотеку:
```bash
uv add prefect
```

#### Файл `src/infra_monitor/prefect_flow.py`
```python
"""Пример перевода цикла мониторинга на оркестратор Prefect (@task и @flow)."""

import asyncio
from pathlib import Path
import httpx
from prefect import flow, get_run_logger, task

from infra_monitor.alerting import AlertManager
from infra_monitor.config_loader import load_valid_targets
from infra_monitor.db import create_engine_and_session, init_db, save_check_results
from infra_monitor.models import AppSettings, CheckResult, TargetConfig
from infra_monitor.runner import run_all_checks


@task(name="Load Targets", retries=2, retry_delay_seconds=3)
def task_load_targets(config_path: Path) -> list[TargetConfig]:
    logger = get_run_logger()
    targets = load_valid_targets(config_path)
    logger.info(f"Загружено целей: {len(targets)}")
    return targets


@task(name="Run Network Checks", retries=1, retry_delay_seconds=2)
async def task_run_checks(targets: list[TargetConfig], max_concurrency: int) -> list[CheckResult]:
    # TODO 5: Вызовите `await run_all_checks(targets, max_concurrency=max_concurrency)` и верните результат.
    pass


@task(name="Persist & Alert")
async def task_save_and_alert(results: list[CheckResult], settings: AppSettings) -> None:
    engine, session_factory = create_engine_and_session(settings.database_url)
    try:
        await init_db(engine)
        await save_check_results(session_factory, results)
        alert_manager = AlertManager(
            webhook_url=settings.webhook_url,
            failure_threshold=settings.failure_threshold,
        )
        async with httpx.AsyncClient() as client:
            await alert_manager.process_results(results, client)
    finally:
        await engine.dispose()


@flow(name="infra-monitor-pipeline", log_prints=True)
async def monitor_flow(config_path: str = "configs/targets.yaml") -> None:
    settings = AppSettings()
    targets = task_load_targets(Path(config_path))
    if not targets:
        return
    results = await task_run_checks(targets, max_concurrency=settings.max_concurrency)
    await task_save_and_alert(results, settings)


if __name__ == "__main__":
    asyncio.run(monitor_flow())
```

---

## 2. Тренировочные задания к Занятию 8

### Задание 8.1. Аудит и автоисправление кода через `ruff`
**Что нужно сделать:**
1. Добавьте в любой файл проекта неиспользуемый импорт (`import sys`), несортированные импорты и длинную строку > 100 символов.
2. Выполните `uv run ruff check .` — изучите коды ошибок (`F401`, `I001`, `E501`).
3. Исправьте их автоматически командами `uv run ruff check --fix .` и `uv run ruff format .`.

---

### Задание 8.2. Оптимизация кэширования слоев Docker
**Что нужно сделать:**
1. Допишите секции `TODO 1–3` в `Dockerfile`.
2. Соберите образ `docker build -t infra-monitor:v1 .` и замерьте время первой сборки.
3. Измените одну строку комментария в `src/infra_monitor/main.py` и пересоберите образ `docker build -t infra-monitor:v2 .`.
4. Убедитесь по логу сборки, что шаг установки зависимостей (`uv sync --frozen --no-install-project --no-dev`) взялся из кэша (`CACHED`) и не скачивал пакеты заново.

---

### Задание 8.3. Проверка работы в `docker compose` с PostgreSQL
**Что нужно сделать:**
1. Допишите секцию `TODO 4` в `docker-compose.yml`.
2. Поднимите стек командой `docker compose up -d --build`.
3. Просмотрите логи воркера (`docker compose logs -f monitor`) и убедитесь, что записи попадают в PostgreSQL, выполнив SQL-запрос внутри контейнера БД:
   ```bash
   docker compose exec postgres psql -U monitor -d infra_monitor -c "SELECT target_name, is_healthy, latency_ms FROM check_records LIMIT 5;"
   ```

---

### Задание 8.4 (Со звездочкой). Запуск пайплайна в `Prefect` с расписанием
**Что нужно сделать:**
1. Установите `uv add prefect` и допишите `TODO 5` в `src/infra_monitor/prefect_flow.py`.
2. Запустите поток командой `uv run python -m infra_monitor.prefect_flow` (или поднимите локальный сервер `uv run prefect server start` в отдельном терминале) и убедитесь, что шаги `Load Targets -> Run Network Checks -> Persist & Alert` отобразились в логах/UI.
3. Попробуйте запустить поток с периодическим расписанием через метод `.serve(name="infra-monitor-every-30s", interval=30)` вместо `asyncio.run(monitor_flow())`.
