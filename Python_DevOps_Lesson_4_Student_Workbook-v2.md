# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 4)

Документ содержит стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 4: Исключения, логирование, `httpx` и `socket`)** и тренировочные задания к Занятию 4 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 4)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-4)
   - [Установка зависимостей и локальный стенд `httpbin` (опционально)](#установка-зависимостей-и-локальный-стенд-httpbin-опционально)
   - [Конфигурация `configs/targets.yaml`](#конфигурация-configstargetsyaml)
   - [Заготовки модулей (`exceptions.py`, `logger.py`, `checkers.py`, `main.py`)](#заготовки-модулей-exceptionspy-loggerpy-checkerspy-mainpy)
2. [Тренировочные задания к Занятию 4: Сеть, исключения и логирование](#2-тренировочные-задания-к-занятию-4-сеть-исключения-и-логирование)
   - [Задание 4.1. Умный HTTP-запрос с механизмом Retry и Backoff](#задание-41-умный-http-запрос-с-механизмом-retry-и-backoff)
   - [Задание 4.2. Клиент с авторизацией и `httpx.Client`](#задание-42-клиент-с-авторизацией-и-httpxclient)
   - [Задание 4.3. Проверка баннера сервиса по TCP-сокету](#задание-43-проверка-баннера-сервиса-по-tcp-сокету)
   - [Задание 4.4 (Со звездочкой). JSON-форматтер для `logging` (подготовка логов под ELK / Loki)](#задание-44-со-звездочкой-json-форматтер-для-logging-подготовка-логов-под-elk--loki)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 4)

### Установка зависимостей и локальный стенд `httpbin` (опционально)

Добавьте в проект HTTP-клиент `httpx`:
```bash
uv add httpx
```

> **Автономная работа без интернета (опционально):** Если в аудитории нестабильный доступ к внешнему `https://httpbin.org`, поднимите локальный контейнер `httpbin` одной командой и в примерах ниже замените `https://httpbin.org` на `http://localhost:8080`:
> ```bash
> docker run -d --name local-httpbin -p 8080:80 kennethreitz/httpbin
> ```

Обновленная структура репозитория:
```text
infra-monitor/
├── .env.example
├── configs/
│   └── targets.yaml          # Реальные URL и TCP-хосты для проверки
├── pyproject.toml
└── src/
    └── infra_monitor/
        ├── __init__.py
        ├── logger.py         # Настройка логирования (консоль + файл)
        ├── exceptions.py     # Иерархия кастомных исключений проекта
        ├── models.py         # Модели с Занятия 3
        ├── checkers.py       # Реальные HttpChecker и TcpChecker
        ├── config_loader.py  # Загрузка YAML с валидацией
        └── main.py           # Точка входа CLI
```

---

### Конфигурация `configs/targets.yaml`

```yaml
targets:
  - name: "HTTPBin OK"
    type: "http"
    host: "https://httpbin.org/status/200"
    expected_status: 200
    timeout: 3.0
    enabled: true
    tags: ["prod", "external"]

  - name: "HTTPBin Slow (Timeout Test)"
    type: "http"
    host: "https://httpbin.org/delay/5"
    expected_status: 200
    timeout: 1.5
    enabled: true
    tags: ["prod", "slow"]

  - name: "Cloudflare DNS TCP"
    type: "tcp"
    host: "1.1.1.1"
    port: 53
    timeout: 2.0
    enabled: true
    tags: ["prod", "network"]

  - name: "Closed Local Port"
    type: "tcp"
    host: "127.0.0.1"
    port: 59999
    timeout: 1.0
    enabled: true
    tags: ["stage", "internal"]
```

---

### Заготовки модулей (`exceptions.py`, `logger.py`, `checkers.py`, `main.py`)

#### Файл `src/infra_monitor/exceptions.py`
```python
"""Кастомные исключения сервиса мониторинга."""


class MonitorError(Exception):
    """Базовое исключение для всех ошибок приложения."""


class ConfigLoadError(MonitorError):
    """Ошибка чтения или валидации файла конфигурации."""


class TargetCheckError(MonitorError):
    """Ошибка при выполнении сетевой проверки цели."""
```

#### Файл `src/infra_monitor/logger.py`
```python
"""Настройка централизованного логирования (консоль + ротируемый файл)."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(level_name: str = "INFO", log_file: Path | None = Path("logs/monitor.log")) -> logging.Logger:
    """
    Настраивает корневой логгер приложения 'infra_monitor'.
    Формат сообщений: '2026-12-22 15:00:00 | INFO     | infra_monitor.checkers | Сообщение'
    """
    logger = logging.getLogger("infra_monitor")
    # TODO 1: Преобразуйте строковый уровень level_name (например, "INFO" или "DEBUG")
    # в числовой уровень через getattr(logging, level_name.upper(), logging.INFO)
    # и установите его через logger.setLevel(...).

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # TODO 2: Создайте консольный обработчик console_handler = logging.StreamHandler(),
    # назначьте ему formatter и добавьте в logger через logger.addHandler(console_handler).

    # TODO 3: Если передан log_file:
    # - создайте родительскую директорию log_file.parent.mkdir(parents=True, exist_ok=True)
    # - создайте RotatingFileHandler(log_file, maxBytes=1_048_576, backupCount=3, encoding="utf-8")
    # - назначьте formatter и добавьте в logger.

    return logger
```

#### Файл `src/infra_monitor/checkers.py`
```python
"""Реальные сетевые проверки HTTP (httpx) и TCP (socket)."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import logging
import socket
import time
import httpx

from infra_monitor.models import CheckResult, TargetConfig

logger = logging.getLogger(__name__)


class BaseChecker(ABC):
    def __init__(self, target: TargetConfig) -> None:
        self.target = target

    @abstractmethod
    def check(self) -> CheckResult:
        raise NotImplementedError


class HttpChecker(BaseChecker):
    """Выполняет реальный HTTP GET запрос и сверяет код ответа."""

    def check(self) -> CheckResult:
        start_time = time.perf_counter()
        checked_at = datetime.now(timezone.utc)

        # TODO 4: Реализуйте HTTP-проверку с обработкой исключений:
        # 1) Внутри try выполните response = httpx.get(self.target.host, timeout=self.target.timeout, follow_redirects=True)
        # 2) Вычислите задержку: latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        # 3) Проверьте is_healthy = (response.status_code == self.target.expected_status)
        # 4) Перехватите httpx.TimeoutException -> верните CheckResult с is_healthy=False и details="Таймаут запроса"
        # 5) Перехватите httpx.RequestError as exc -> верните CheckResult с is_healthy=False и details=f"Сетевая ошибка: {exc}"
        pass


class TcpChecker(BaseChecker):
    """Проверяет доступность TCP-порта через socket.create_connection."""

    def check(self) -> CheckResult:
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
        # TODO 5: Реализуйте TCP-проверку через контекстный менеджер:
        # 1) Внутри try откройте соединение:
        #    with socket.create_connection((self.target.host, self.target.port), timeout=self.target.timeout):
        #        pass
        # 2) Вычислите latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        # 3) Верните CheckResult с is_healthy=True
        # 4) Перехватите TimeoutError -> верните CheckResult с is_healthy=False, details="Таймаут TCP-соединения"
        # 5) Перехватите OSError as exc -> верните CheckResult с is_healthy=False, details=f"Ошибка сокета: {exc}"
        pass


def create_checker(target: TargetConfig) -> BaseChecker:
    if target.type == "http":
        return HttpChecker(target)
    if target.type == "tcp":
        return TcpChecker(target)
    raise ValueError(f"Неизвестный тип чекера: {target.type}")
```

#### Файл `src/infra_monitor/main.py`
```python
"""Точка входа CLI для Infra Monitor (Занятие 4 — Сеть, исключения и логирование)."""

import argparse
from pathlib import Path

from infra_monitor.checkers import create_checker
from infra_monitor.config_loader import load_valid_targets
from infra_monitor.logger import setup_logging
from infra_monitor.models import AppSettings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Infra Monitor (HTTP/TCP Checks)")
    parser.add_argument("--config", type=Path, default=Path("configs/targets.yaml"))
    parser.add_argument("--tag", type=str, default=None)
    return parser.parse_args()


def main() -> None:
    settings = AppSettings()
    logger = setup_logging(level_name=settings.log_level)
    args = parse_args()

    logger.info("Запуск %s (уровень логов: %s)", settings.app_name, settings.log_level)
    targets = load_valid_targets(args.config, tag=args.tag)

    for target in targets:
        checker = create_checker(target)
        result = checker.check()
        if result.is_healthy:
            logger.info("[OK] %s — %s (%.2f ms)", result.target_name, result.details, result.latency_ms)
        else:
            logger.warning("[FAIL] %s — %s (%.2f ms)", result.target_name, result.details, result.latency_ms)


if __name__ == "__main__":
    main()
```

#### Команда для проверки работы
```bash
uv run python -m infra_monitor.main --config configs/targets.yaml
```

---

## 2. Тренировочные задания к Занятию 4: Сеть, исключения и логирование

### Задание 4.1. Умный HTTP-запрос с механизмом Retry и Backoff
**Легенда:** Микросервисы при перезапуске могут кратковременно отдавать `502`/`503` или обрывать соединение по таймауту. Нужно написать отказоустойчивую обертку для GET-запросов, выполняющую повторные попытки с экспоненциальной задержкой (`1s -> 2s -> 4s`).

**Что нужно сделать:**
1. Создайте кастомное исключение `ApiUnavailableError(Exception)`.
2. Напишите функцию `fetch_with_retry(url: str, max_retries: int = 3, base_delay: float = 1.0, timeout: float = 2.0) -> dict`:
   * В цикле от `1` до `max_retries` выполняет `httpx.get(url, timeout=timeout)`.
   * Если статус ответа `500 <= response.status_code < 600` или возникло исключение `httpx.RequestError`:
     * логирует предупреждение (`logger.warning(...)`) с номером попытки;
     * если попытки еще остались — ждет `base_delay * (2 ** (attempt - 1))` секунд (`time.sleep(...)`) и переходит к следующей попытке.
   * Если статус ответа `200` — возвращает распарсенный JSON (`response.json()`).
   * Если статус `4xx` — сразу вызывает `response.raise_for_status()` без повторных попыток.
   * Если все `max_retries` попыток исчерпаны — выбрасывает `ApiUnavailableError(f"Сервис {url} недоступен после {max_retries} попыток")`.

**Проверка:**
Протестировать на `https://httpbin.org/status/503` и `https://httpbin.org/json` (или на `http://localhost:8080/...` при запущенном локальном контейнере).

---

### Задание 4.2. Клиент с авторизацией и `httpx.Client`
**Легенда:** При регулярном опросе внутренних API (GitLab, Harbor, GitHub) открывать новое TCP/TLS-соединение на каждый запрос неэффективно. Используйте сессию `httpx.Client` с базовым URL и общими заголовками.

**Что нужно сделать:**
Напишите функцию `get_github_repos(username: str, per_page: int = 5) -> list[str]`:
1. Открывает клиент через контекстный менеджер `with httpx.Client(base_url="https://api.github.com", headers={"Accept": "application/vnd.github+json", "User-Agent": "devops-course-script"}, timeout=5.0) as client:`.
2. Выполняет запрос `client.get(f"/users/{username}/repos", params={"per_page": per_page, "sort": "updated"})`.
3. Если `response.status_code == 404` — логирует ошибку через `logger.error(...)` и возвращает пустой список `[]`.
4. Для остальных ошибок вызывает `response.raise_for_status()`.
5. Возвращает список названий репозиториев (`[repo["name"] for repo in response.json()]`).

---

### Задание 4.3. Проверка баннера сервиса по TCP-сокету
**Легенда:** Иногда нужно не просто проверить открытость порта (`22`, `6379`), а прочитать строку приветствия (banner) или отправить команду `PING\r\n` и прочитать ответ.

**Что нужно сделать:**
Напишите функцию `check_tcp_banner(host: str, port: int, payload: bytes | None = None, timeout: float = 2.0) -> str`:
1. Создает TCP-соединение через `socket.create_connection((host, port), timeout=timeout)` в контекстном менеджере `with`.
2. Если передан `payload` (например, `b"PING\r\n"`), отправляет его через `sock.sendall(payload)`.
3. Читает до `1024` байт ответа через `data = sock.recv(1024)` и декодирует в строку (`data.decode("utf-8", errors="replace").strip()`).
4. Перехватывает `(TimeoutError, OSError)` и выбрасывает собственное исключение `BannerCheckError(f"Не удалось получить ответ от {host}:{port}") from exc`.

**Проверка:**
Протестировать на `check_tcp_banner("github.com", 22)` (или на локальном SSH/Redis-порту при отсутствии интернета).

---

### Задание 4.4 (Со звездочкой). JSON-форматтер для `logging` (подготовка логов под ELK / Loki)
**Легенда:** В продакшене логи из контейнеров собираются системами Vector / Fluent Bit / Promtail в Elasticsearch или Loki, поэтому логи нужно писать в формате JSON (одна строка = один JSON-объект).

**Что нужно сделать:**
1. Создайте класс `JsonFormatter(logging.Formatter)`, унаследованный от `logging.Formatter`.
2. Переопределите метод `format(self, record: logging.LogRecord) -> str`, который собирает словарь:
   * `"timestamp"`: время события в ISO-формате (`datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()`);
   * `"level"`: `record.levelname`;
   * `"logger"`: `record.name`;
   * `"message"`: `record.getMessage()`;
   * если в `record` передано исключение (`record.exc_info`), добавьте ключ `"exception": self.formatException(record.exc_info)`.
3. Верните `json.dumps(log_entry, ensure_ascii=False)`.
4. Подключите `JsonFormatter` к `StreamHandler` и протестируйте запись обычного сообщения и ошибки внутри `except` через `logger.exception(...)`.
