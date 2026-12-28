# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 6)

Документ содержит стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 6: Реляционные базы данных в Python — `SQLAlchemy 2.0` Async, драйверы `aiosqlite` / `asyncpg` и миграции `Alembic`)** и тренировочные задания к Занятию 6 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 6)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-6)
   - [Установка зависимостей и структура проекта](#установка-зависимостей-и-структура-проекта)
   - [Конфигурация окружения и `alembic/env.py`](#конфигурация-окружения-и-alembicenvpy)
   - [Заготовки модулей (`models.py`, `db.py`, `runner.py`, `main.py`)](#заготовки-модулей-modelspy-dbpy-runnerpy-mainpy)
2. [Тренировочные задания к Занятию 6: Базы данных и Alembic](#2-тренировочные-задания-к-занятию-6-базы-данных-и-alembic)
   - [Задача 6.1. Журнал деплоев (CRUD-операции в SQLAlchemy 2.0 Async)](#задача-61-журнал-деплоев-crud-операции-в-sqlalchemy-20-async)
   - [Задача 6.2. Агрегация SLA и средней задержки (`func.count`, `func.avg`, `group_by`)](#задача-62-агрегация-sla-и-средней-задержки-funccount-funcavg-group_by)
   - [Задача 6.3. Связи Один-ко-Многим (`ForeignKey`, `relationship`) и `selectinload`](#задача-63-связи-один-ко-многим-foreignkey-relationship-и-selectinload)
   - [Задача 6.4 (Со звездочкой). Массовая очистка устаревших записей (`delete`) и миграция `Alembic`](#задача-64-со-звездочкой-массовая-очистка-устаревших-записей-delete-и-миграция-alembic)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 6)

### Установка зависимостей и структура проекта

Установите асинхронный SQLAlchemy, драйверы для SQLite/PostgreSQL и инструмент миграций Alembic:
```bash
uv add "sqlalchemy[asyncio]" aiosqlite asyncpg alembic
```

Инициализируйте асинхронное окружение миграций Alembic в корне проекта:
```bash
uv run alembic init -t async alembic
```

Обновленная структура репозитория:
```text
infra-monitor/
├── .env.example              # Добавлен параметр MONITOR_DATABASE_URL
├── alembic/                  # Директория миграций Alembic
│   ├── env.py                # Асинхронная конфигурация окружения миграций
│   └── versions/             # Сгенерированные файлы миграций
├── alembic.ini
├── configs/
│   └── targets.yaml
├── pyproject.toml
└── src/
    └── infra_monitor/
        ├── __init__.py
        ├── models.py         # Добавлено поле database_url в AppSettings
        ├── db.py             # Новый модуль: AsyncEngine, ORM-модель CheckRecord и репозиторий
        ├── checkers.py
        ├── runner.py         # Сохранение результатов раунда в БД
        └── main.py           # Подключение БД при старте, закрытие пула и флаг --failures
```

---

### Конфигурация окружения и `alembic/env.py`

#### Обновление `.env.example`
```env
MONITOR_APP_NAME="Infra Monitor Prod"
MONITOR_LOG_LEVEL=INFO
MONITOR_MAX_CONCURRENCY=10
MONITOR_CHECK_INTERVAL_SEC=15
MONITOR_DATABASE_URL="sqlite+aiosqlite:///./data/monitor.db"
```

#### Настройка `alembic/env.py` (для работы с `AppSettings` и `--autogenerate`)
Замените содержимое сгенерированного `alembic/env.py` на следующий код, чтобы Alembic автоматически брал строку подключения из `.env` / `AppSettings()` и видел метаданные `Base.metadata`:

```python
"""Асинхронная конфигурация Alembic для проекта infra-monitor."""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from infra_monitor.db import Base
from infra_monitor.models import AppSettings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Подключаем метаданные ORM-моделей для работы --autogenerate
target_metadata = Base.metadata

# Подтягиваем актуальный URL из .env / переменных окружения через AppSettings
settings = AppSettings()
config.set_main_option("sqlalchemy.url", settings.database_url)


def run_migrations_offline() -> None:
    """Запуск миграций в offline-режиме (генерация SQL без подключения к БД)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,  # Важно для корректного ALTER TABLE в SQLite
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        render_as_batch=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Создание AsyncEngine и запуск миграций в online-режиме."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

---

### Заготовки модулей (`models.py`, `db.py`, `runner.py`, `main.py`)

#### Обновление `src/infra_monitor/models.py` (класс `AppSettings`)
```python
class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MONITOR_", env_file=".env", extra="ignore")

    app_name: str = "Infra Monitor"
    default_timeout: float = 5.0
    log_level: str = "INFO"
    max_concurrency: int = Field(default=10, ge=1, le=100)
    check_interval_sec: int = Field(default=15, ge=1)
    database_url: str = "sqlite+aiosqlite:///./data/monitor.db"
```

#### Файл `src/infra_monitor/db.py`
```python
"""Слой работы с базой данных: SQLAlchemy 2.0 (Async), ORM-модели и репозиторий."""

from datetime import datetime
from pathlib import Path
from sqlalchemy import Boolean, DateTime, Float, Integer, String, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from infra_monitor.models import CheckResult


class Base(DeclarativeBase):
    """Базовый класс для всех декларативных ORM-моделей."""


class CheckRecord(Base):
    """Таблица истории проверок сервисов."""

    __tablename__ = "check_records"

    # TODO 1: Опишите колонки таблицы с использованием Mapped[...] и mapped_column(...):
    # - id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # - target_name: Mapped[str] = mapped_column(String(120), index=True)
    # - is_healthy: Mapped[bool] = mapped_column(Boolean, index=True)
    # - latency_ms: Mapped[float] = mapped_column(Float)
    # - details: Mapped[str] = mapped_column(String(500))
    # - checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    pass


def create_engine_and_session(database_url: str) -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Создает асинхронный движок SQLAlchemy и фабрику сессий."""
    if database_url.startswith("sqlite"):
        db_path = database_url.split("///")[-1]
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    return engine, session_factory


async def init_db(engine: AsyncEngine) -> None:
    """Создает таблицы в БД (для быстрого старта; в продакшене используем Alembic)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def save_check_results(
    session_factory: async_sessionmaker[AsyncSession],
    results: list[CheckResult],
) -> None:
    """Сохраняет список результатов раунда проверок в БД одной транзакцией."""
    # TODO 2:
    # 1) Преобразуйте каждый объект `res` из `results` в экземпляр ORM-модели `CheckRecord(...)`.
    # 2) Откройте сессию: `async with session_factory() as session:`
    # 3) Добавьте все записи через `session.add_all(records)` и зафиксируйте транзакцию `await session.commit()`.
    pass


async def get_recent_failures(
    session_factory: async_sessionmaker[AsyncSession],
    limit: int = 10,
) -> list[CheckRecord]:
    """Возвращает последние `limit` неудачных проверок (is_healthy == False)."""
    # TODO 3:
    # 1) Составьте запрос:
    #    stmt = (
    #        select(CheckRecord)
    #        .where(CheckRecord.is_healthy.is_(False))
    #        .order_by(CheckRecord.checked_at.desc())
    #        .limit(limit)
    #    )
    # 2) Выполните запрос внутри `async with session_factory() as session:`
    #    через `result = await session.execute(stmt)` и верните `list(result.scalars().all())`.
    pass
```

#### Обновление `src/infra_monitor/runner.py`
```python
async def run_scheduler(
    targets: list[TargetConfig],
    interval_sec: int,
    max_concurrency: int,
    stop_event: asyncio.Event,
    session_factory: async_sessionmaker[AsyncSession],
    once: bool = False,
) -> None:
    """Периодически запускает цикл проверок и сохраняет результаты в БД."""
    while not stop_event.is_set():
        logger.info("=== Старт раунда проверок (%d целей) ===", len(targets))
        results = await run_all_checks(targets, max_concurrency=max_concurrency)

        for res in results:
            if res.is_healthy:
                logger.info("[OK] %s — %s (%.2f ms)", res.target_name, res.details, res.latency_ms)
            else:
                logger.warning("[FAIL] %s — %s (%.2f ms)", res.target_name, res.details, res.latency_ms)

        # TODO 4: Сохраните результаты раунда в БД через `await save_check_results(session_factory, results)`
        # и залогируйте количество сохраненных записей.

        if once:
            break

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_sec)
        except TimeoutError:
            pass
```

#### Обновление `src/infra_monitor/main.py`
```python
"""Точка входа CLI для Infra Monitor (Занятие 6 — SQLAlchemy Async + SQLite/PostgreSQL)."""

import argparse
import asyncio
from pathlib import Path
import signal

from infra_monitor.config_loader import load_valid_targets
from infra_monitor.db import (
    create_engine_and_session,
    get_recent_failures,
    init_db,
)
from infra_monitor.logger import setup_logging
from infra_monitor.models import AppSettings
from infra_monitor.runner import run_scheduler


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Infra Monitor (Async + DB)")
    parser.add_argument("--config", type=Path, default=Path("configs/targets.yaml"))
    parser.add_argument("--tag", type=str, default=None)
    parser.add_argument("--once", action="store_true", help="Выполнить один прогон и выйти")
    parser.add_argument(
        "--failures",
        type=int,
        default=None,
        metavar="N",
        help="Показать последние N сбоев из БД и завершить работу",
    )
    return parser.parse_args()


async def async_main() -> None:
    settings = AppSettings()
    logger = setup_logging(level_name=settings.log_level)
    args = parse_args()

    engine, session_factory = create_engine_and_session(settings.database_url)
    try:
        # В режиме разработки создаем таблицы автоматически;
        # при переходе на Alembic в продакшене управление схемой передается миграциям.
        await init_db(engine)

        # Режим просмотра истории сбоев из БД
        if args.failures is not None:
            failures = await get_recent_failures(session_factory, limit=args.failures)
            if not failures:
                logger.info("Сбоев в базе данных не зафиксировано.")
            else:
                logger.info("Последние %d сбоев из БД:", len(failures))
                for rec in failures:
                    logger.warning(
                        "[%s] %s — %s (%.2f ms)",
                        rec.checked_at.strftime("%Y-%m-%d %H:%M:%S"),
                        rec.target_name,
                        rec.details,
                        rec.latency_ms,
                    )
            return

        targets = load_valid_targets(args.config, tag=args.tag)
        if not targets:
            logger.warning("Список активных целей пуст. Завершение работы.")
            return

        stop_event = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop_event.set)
            except NotImplementedError:
                pass

        logger.info(
            "Запуск %s | целей: %d | БД: %s",
            settings.app_name,
            len(targets),
            settings.database_url,
        )
        await run_scheduler(
            targets=targets,
            interval_sec=settings.check_interval_sec,
            max_concurrency=settings.max_concurrency,
            stop_event=stop_event,
            session_factory=session_factory,
            once=args.once,
        )
    finally:
        await engine.dispose()
        logger.info("Соединение с БД закрыто. Сервис остановлен.")


def main() -> None:
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
```

#### Команды для проверки работы
```bash
# Выполнить один раунд проверок с записью в SQLite
uv run python -m infra_monitor.main --once

# Просмотреть последние 5 сбоев, сохраненных в базе данных
uv run python -m infra_monitor.main --failures 5
```

> **Важно при работе с Alembic:** Если до инициализации Alembic вы уже запускали `main.py` и файл `data/monitor.db` был создан через `init_db(engine)`, удалите `data/monitor.db` перед первым запуском `uv run alembic upgrade head`. Иначе Alembic сообщит об ошибке `table check_records already exists`, так как в старой БД нет служебной таблицы версий `alembic_version`.

---

## 2. Тренировочные задания к Занятию 6: Базы данных и Alembic

### Задача 6.1. Журнал деплоев (CRUD-операции в SQLAlchemy 2.0 Async)
**Легенда:** В CI/CD-платформе необходимо вести аудит всех выкаток микросервисов в окружения (`dev`, `stage`, `prod`), чтобы уметь быстро находить последний успешный релиз для отката (rollback).

**Задание:**
1. Опишите ORM-модель `Deployment(Base)` (таблица `deployments`):
   * `id: Mapped[int]` (`primary_key=True, autoincrement=True`)
   * `service_name: Mapped[str]` (`String(100), index=True`)
   * `version: Mapped[str]` (`String(50)`)
   * `environment: Mapped[str]` (`String(20)`)
   * `status: Mapped[str]` (`String(20)`) — `"success"` или `"failed"`
   * `deployed_at: Mapped[datetime]` (`DateTime(timezone=True)`)
2. Напишите корутину `record_deployment(session: AsyncSession, service_name: str, version: str, environment: str, status: str) -> Deployment`, которая создает запись, добавляет её в сессию, коммитит и возвращает объект.
3. Напишите корутину `get_last_successful_version(session: AsyncSession, service_name: str, environment: str) -> str | None`, которая находит последнюю по времени (`deployed_at.desc()`) запись со статусом `"success"` и возвращает строку `version` (или `None`, если успешных деплоев еще не было).

---

### Задача 6.2. Агрегация SLA и средней задержки (`func.count`, `func.avg`, `group_by`)
**Легенда:** Команде SRE нужен еженедельный отчет по надежности (SLA) и среднему времени ответа каждого сервиса из таблицы `check_records`.

**Задание:**
Используя модель `CheckRecord` из сквозного проекта (`target_name`, `is_healthy`, `latency_ms`), напишите асинхронную функцию:
```python
async def get_sla_report(session: AsyncSession) -> list[dict[str, str | float | int]]:
```
1. Составьте агрегирующий запрос с группировкой по `CheckRecord.target_name` (общее количество проверок, количество успешных проверок, средняя задержка).
2. Верните список словарей вида:
   `{"target": "Auth API", "total_checks": 10, "uptime_pct": 90.0, "avg_latency_ms": 42.15}`

---

### Задача 6.3. Связи Один-ко-Многим (`ForeignKey`, `relationship`) и `selectinload`
**Легенда:** В асинхронном SQLAlchemy ленивая загрузка связей вызывает ошибку `MissingGreenlet` при обращении к связанной коллекции вне активного I/O-контекста. Необходимо спроектировать связь «Кластер -> Ноды» и загрузить их одним запросом через `selectinload`.

**Задание:**
1. Опишите две связанные модели:
   * `Cluster(Base)` (`id`, `name: Mapped[str]`, `nodes: Mapped[list["ClusterNode"]] = relationship(back_populates="cluster", cascade="all, delete-orphan")`);
   * `ClusterNode(Base)` (`id`, `hostname: Mapped[str]`, `ip: Mapped[str]`, `cluster_id: Mapped[int] = mapped_column(ForeignKey("clusters.id"))`, `cluster: Mapped["Cluster"] = relationship(back_populates="nodes")`).
2. Напишите корутину `get_cluster_with_nodes(session: AsyncSession, cluster_name: str) -> Cluster | None`, которая загружает кластер вместе со всеми его нодами используя `.options(selectinload(Cluster.nodes))`.

---

### Задача 6.4 (Со звездочкой). Массовая очистка устаревших записей (`delete`) и миграция `Alembic`
**Легенда:** Таблица `check_records` растет каждую минуту. Нужно написать фоновую задачу ретеншена, которая удаляет записи старше `N` дней одним SQL-запросом `DELETE`, а также добавить новую колонку через миграцию Alembic.

**Задание:**
1. Напишите корутину `cleanup_old_records(session: AsyncSession, retention_days: int = 30) -> int`:
   * Вычисляет пороговую дату `cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)`.
   * Выполняет запрос `stmt = delete(CheckRecord).where(CheckRecord.checked_at < cutoff)`.
   * Фиксирует транзакцию (`await session.commit()`) и возвращает количество удаленных строк (`result.rowcount or 0`).
2. **Практика с CLI Alembic в проекте `infra-monitor`:**
   * Добавьте в `CheckRecord` поле `status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)`.
   * Сгенерируйте миграцию командой `uv run alembic revision --autogenerate -m "add status_code to check_records"` и примените её (`uv run alembic upgrade head`).
