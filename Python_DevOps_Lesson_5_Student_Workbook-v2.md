# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 5)

Документ содержит стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 5: Асинхронный движок на `asyncio`, `httpx.AsyncClient` и `asyncio.Semaphore`)** и тренировочные задания к Занятию 5 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 5)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-5)
   - [Установка зависимостей, структура проекта и локальный стенд `httpbin`](#установка-зависимостей-структура-проекта-и-локальный-стенд-httpbin)
   - [Заготовки модулей (`models.py`, `checkers.py`, `runner.py`, `main.py`)](#заготовки-модулей-modelspy-checkerspy-runnerpy-mainpy)
2. [Тренировочные задания к Занятию 5: Асинхронное программирование (`asyncio`)](#2-тренировочные-задания-к-занятию-5-асинхронное-программирование-asyncio)
   - [Задание 5.1. Асинхронный сканер открытых портов (`asyncio.open_connection`, `Semaphore`)](#задание-51-асинхронный-сканер-открытых-портов-asyncioopen_connection-semaphore)
   - [Задание 5.2. Агрегатор версий микросервисов (`httpx.AsyncClient`, `return_exceptions=True`)](#задание-52-агрегатор-версий-микросервисов-httpxasyncclient-return_exceptionstrue)
   - [Задание 5.3. Гонка зеркал: выбор самого быстрого репозитория (`asyncio.as_completed`)](#задание-53-гонка-зеркал-выбор-самого-быстрого-репозитория-asyncioas_completed)
   - [Задание 5.4 (Со звездочкой). Запуск блокирующего кода внутри `asyncio` (`asyncio.to_thread`)](#задание-54-со-звездочкой-запуск-блокирующего-кода-внутри-asyncio-asyncioto_thread)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 5)

### Установка зависимостей, структура проекта и локальный стенд `httpbin`
Если вы продолжаете свой репозиторий с Занятия 4, `httpx` уже установлен. Если вы развернули чистый стартовый шаблон Занятия 5, убедитесь, что библиотека добавлена в окружение:
```bash
uv add httpx
```

> **Автономная работа без интернета (опционально):** Если в аудитории нестабильный доступ к внешнему `https://httpbin.org`, используйте локальный контейнер `httpbin` (`docker run -d --name local-httpbin -p 8080:80 kennethreitz/httpbin`) и в заданиях 5.2–5.3 замените `https://httpbin.org` на `http://localhost:8080`.

```text
infra-monitor/
├── .env.example
├── configs/
│   └── targets.yaml
├── pyproject.toml
└── src/
    └── infra_monitor/
        ├── __init__.py
        ├── models.py         # Добавлены настройки max_concurrency и check_interval_sec
        ├── logger.py
        ├── exceptions.py
        ├── checkers.py       # Асинхронные HttpChecker и TcpChecker
        ├── runner.py         # Конкурентный запуск с Semaphore и фоновый планировщик
        └── main.py           # Точка входа через asyncio.run() и обработка сигналов ОС
```

---

### Заготовки модулей (`models.py`, `checkers.py`, `runner.py`, `main.py`)

#### Обновление `src/infra_monitor/models.py` (класс `AppSettings`)
```python
class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MONITOR_", env_file=".env", extra="ignore")

    app_name: str = "Infra Monitor"
    default_timeout: float = 5.0
    log_level: str = "INFO"
    max_concurrency: int = Field(default=10, ge=1, le=100)
    check_interval_sec: int = Field(default=15, ge=1)
```

#### Файл `src/infra_monitor/checkers.py`
```python
"""Асинхронные сетевые проверки HTTP (httpx.AsyncClient) и TCP (asyncio.open_connection)."""

from abc import ABC, abstractmethod
import asyncio
from datetime import datetime, timezone
import logging
import time
import httpx

from infra_monitor.models import CheckResult, TargetConfig

logger = logging.getLogger(__name__)


class BaseChecker(ABC):
    def __init__(self, target: TargetConfig) -> None:
        self.target = target

    @abstractmethod
    async def check(self) -> CheckResult:
        """Асинхронно выполняет проверку цели."""
        raise NotImplementedError


class HttpChecker(BaseChecker):
    """Асинхронный HTTP-чекер, использующий общий пул соединений httpx.AsyncClient."""

    def __init__(self, target: TargetConfig, client: httpx.AsyncClient) -> None:
        super().__init__(target)
        self.client = client

    async def check(self) -> CheckResult:
        start_time = time.perf_counter()
        checked_at = datetime.now(timezone.utc)

        # TODO 1: Выполните асинхронный запрос через await self.client.get(self.target.host, timeout=self.target.timeout)
        # 1) Замерьте latency_ms в миллисекундах.
        # 2) Сверьте response.status_code == self.target.expected_status.
        # 3) Перехватите httpx.TimeoutException и httpx.RequestError -> верните CheckResult(is_healthy=False, ...).
        pass


class TcpChecker(BaseChecker):
    """Асинхронный TCP-чекер через asyncio.open_connection."""

    async def check(self) -> CheckResult:
        checked_at = datetime.now(timezone.utc)
        if self.target.port is None:
            return CheckResult(
                target_name=self.target.name,
                is_healthy=False,
                latency_ms=0.0,
                details="Не указан порт для TCP-проверки",
                checked_at=checked_at,
            )

        start_time = time.perf_counter()
        # TODO 2: Реализуйте асинхронное TCP-подключение с таймаутом:
        # 1) Используйте conn = asyncio.open_connection(self.target.host, self.target.port)
        #    и оберните в `reader, writer = await asyncio.wait_for(conn, timeout=self.target.timeout)`
        # 2) Сразу после подключения закройте сокет:
        #    writer.close()
        #    await writer.wait_closed()
        # 3) Перехватите TimeoutError и OSError -> верните CheckResult(is_healthy=False, ...).
        pass


def create_checker(target: TargetConfig, client: httpx.AsyncClient) -> BaseChecker:
    if target.type == "http":
        return HttpChecker(target, client=client)
    if target.type == "tcp":
        return TcpChecker(target)
    raise ValueError(f"Неизвестный тип чекера: {target.type}")
```

#### Файл `src/infra_monitor/runner.py`
```python
"""Конкурентный запуск проверок с ограничением нагрузки (Semaphore) и фоновый цикл."""

import asyncio
import logging
import httpx

from infra_monitor.checkers import create_checker
from infra_monitor.models import CheckResult, TargetConfig

logger = logging.getLogger(__name__)


async def _check_with_semaphore(
    target: TargetConfig,
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
) -> CheckResult:
    """Ограничивает количество одновременных сетевых проверок с помощью семафора."""
    # TODO 3: Используйте `async with semaphore:` для создания чекера и вызова `await checker.check()`.
    pass


async def run_all_checks(
    targets: list[TargetConfig],
    max_concurrency: int = 10,
) -> list[CheckResult]:
    """Запускает проверку всех целей параллельно через asyncio.gather."""
    semaphore = asyncio.Semaphore(max_concurrency)

    # TODO 4:
    # 1) Откройте общий HTTP-клиент: `async with httpx.AsyncClient(follow_redirects=True) as client:`
    # 2) Сформируйте список корутин `tasks = [_check_with_semaphore(t, client, semaphore) for t in targets]`
    # 3) Дождитесь выполнения всех задач: `results = await asyncio.gather(*tasks)`
    # 4) Верните `list(results)`
    pass


async def run_scheduler(
    targets: list[TargetConfig],
    interval_sec: int,
    max_concurrency: int,
    stop_event: asyncio.Event,
    once: bool = False,
) -> None:
    """Периодически запускает цикл проверок до получения сигнала остановки."""
    while not stop_event.is_set():
        logger.info("=== Старт раунда проверок (%d целей) ===", len(targets))
        results = await run_all_checks(targets, max_concurrency=max_concurrency)

        for res in results:
            if res.is_healthy:
                logger.info("[OK] %s — %s (%.2f ms)", res.target_name, res.details, res.latency_ms)
            else:
                logger.warning("[FAIL] %s — %s (%.2f ms)", res.target_name, res.details, res.latency_ms)

        if once:
            break

        # TODO 5: Реализуйте «умное ожидание» следующего раунда:
        # Вместо `await asyncio.sleep(interval_sec)` используйте
        # `await asyncio.wait_for(stop_event.wait(), timeout=interval_sec)` внутри try/except TimeoutError.
        pass
```

#### Файл `src/infra_monitor/main.py`
```python
"""Точка входа CLI для асинхронного Infra Monitor (Занятие 5)."""

import argparse
import asyncio
from pathlib import Path
import signal

from infra_monitor.config_loader import load_valid_targets
from infra_monitor.logger import setup_logging
from infra_monitor.models import AppSettings
from infra_monitor.runner import run_scheduler


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Infra Monitor (Async Engine)")
    parser.add_argument("--config", type=Path, default=Path("configs/targets.yaml"))
    parser.add_argument("--tag", type=str, default=None)
    parser.add_argument("--once", action="store_true", help="Выполнить один прогон и выйти")
    return parser.parse_args()


async def async_main() -> None:
    settings = AppSettings()
    logger = setup_logging(level_name=settings.log_level)
    args = parse_args()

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
        "Запуск %s | целей: %d | конкурентность: %d | интервал: %ds",
        settings.app_name,
        len(targets),
        settings.max_concurrency,
        settings.check_interval_sec,
    )
    await run_scheduler(
        targets=targets,
        interval_sec=settings.check_interval_sec,
        max_concurrency=settings.max_concurrency,
        stop_event=stop_event,
        once=args.once,
    )
    logger.info("Сервис мониторинга корректно остановлен.")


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
# Разовый параллельный прогон
uv run python -m infra_monitor.main --once

# Фоновый режим демона (остановка по Ctrl+C)
uv run python -m infra_monitor.main
```

---

## 2. Тренировочные задания к Занятию 5: Асинхронное программирование (`asyncio`)

### Задание 5.1. Асинхронный сканер открытых портов (`asyncio.open_connection`, `Semaphore`)
**Легенда:** После настройки правил межсетевого экрана нужно быстро просканировать диапазон портов (например, с `20` по `100`) и найти открытые TCP-порты, ограничив количество одновременных подключений через `asyncio.Semaphore`.

**Что нужно сделать:**
1. Напишите корутину `check_port(host: str, port: int, semaphore: asyncio.Semaphore, timeout: float = 0.5) -> int | None`:
   * Внутри `async with semaphore:` пытается открыть соединение через `asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)`.
   * Если соединение успешно — закрывает `writer` (`writer.close(); await writer.wait_closed()`) и возвращает номер `port`.
   * При любых ошибках `(TimeoutError, OSError)` возвращает `None`.
2. Напишите корутину `scan_ports(host: str, ports: range, max_concurrency: int = 50) -> list[int]`:
   * Создает `semaphore = asyncio.Semaphore(max_concurrency)`.
   * Запускает проверку всех портов из `ports` через `asyncio.gather`.
   * Возвращает отсортированный список открытых портов (отфильтровав `None`).

---

### Задание 5.2. Агрегатор версий микросервисов (`httpx.AsyncClient`, `return_exceptions=True`)
**Легенда:** В кластере работают несколько микросервисов. Нужно опросить их параллельно и корректно обработать ситуацию, когда один из сервисов упал или не отвечает (чтобы сбой одного запроса не уронил весь `asyncio.gather`).

**Входные данные:**
```python
ENDPOINTS = {
    "auth-service": "https://httpbin.org/status/200",
    "billing-service": "https://httpbin.org/status/204",
    "broken-service": "https://non-existent-domain-12345.local",
    "slow-service": "https://httpbin.org/delay/4",
}
```

**Что нужно сделать:**
1. Напишите корутину `fetch_service_info(client: httpx.AsyncClient, name: str, url: str) -> tuple[str, int]`:
   * Делает `response = await client.get(url, timeout=2.0)` и возвращает кортеж `(name, response.status_code)`.
2. Напишите корутину `collect_cluster_versions(endpoints: dict[str, str]) -> dict[str, str]`:
   * Открывает общий `async with httpx.AsyncClient() as client:`.
   * Запускает все задачи через `asyncio.gather(*tasks, return_exceptions=True)`.
   * Собирает итоговый словарь: если результат — кортеж `(name, code)`, записывает `f"HTTP {code}"`; если результат — экземпляр `Exception`, записывает `f"ERROR: {type(res).__name__}"`.

---

### Задание 5.3. Гонка зеркал: выбор самого быстрого репозитория (`asyncio.as_completed`)
**Легенда:** В CI/CD-пайплайне нужно проверить доступность нескольких зеркал пакетов и выбрать **первое**, которое ответило статусом `200`, не дожидаясь остальных медленных серверов.

**Что нужно сделать:**
1. Напишите корутину `probe_mirror(client: httpx.AsyncClient, mirror_url: str) -> str`:
   * Делает `response = await client.get(mirror_url, timeout=3.0)`.
   * Вызывает `response.raise_for_status()` и возвращает `mirror_url`.
2. Напишите корутину `find_fastest_mirror(mirrors: list[str]) -> str | None`:
   * Создает список задач `tasks = [asyncio.create_task(probe_mirror(client, url)) for url in mirrors]`.
   * Обходит задачи по мере их завершения через `for future in asyncio.as_completed(tasks):`.
   * При первом успешном ответе отменяет оставшиеся висящие задачи (`for t in tasks: t.cancel()`) и сразу возвращает URL самого быстрого зеркала.
   * Если ни одно зеркало не ответило без ошибки — возвращает `None`.

**Входные данные для проверки:**
```python
MIRRORS = [
    "https://httpbin.org/delay/2",
    "https://httpbin.org/status/500",
    "https://httpbin.org/get",
]
```

---

### Задание 5.4 (Со звездочкой). Запуск блокирующего кода внутри `asyncio` (`asyncio.to_thread`)
**Легенда:** В асинхронном приложении иногда приходится вызывать синхронные функции (например, `shutil.disk_usage` или системные утилиты), которые блокируют Event Loop. Вынесите блокирующую работу в пул потоков через `await asyncio.to_thread(...)`.

**Что нужно сделать:**
1. Напишите обычную **синхронную** функцию `blocking_disk_audit(path: str) -> dict[str, int]`, которая имитирует тяжелую операцию (`time.sleep(1.5)`) и возвращает статистику диска через `shutil.disk_usage(path)` (`{"total_gb": ..., "free_gb": ...}`).
2. Напишите корутину `heartbeat() -> None`, которая в цикле каждые `0.4` секунды печатает `"[HEARTBEAT] Event Loop жив и не заблокирован!"`.
3. Напишите корутину `run_audit_with_heartbeat(paths: list[str]) -> list[dict[str, int]]`:
   * Запускает `heartbeat()` в фоне (`asyncio.create_task`).
   * Параллельно запускает `blocking_disk_audit` для всех путей из `paths` через `asyncio.gather(*(asyncio.to_thread(blocking_disk_audit, p) for p in paths))`.
   * В блоке `finally` отменяет задачу `heartbeat` и возвращает результаты.
