# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 7)

Документ содержит стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 7: Алертинг через HTTP Webhook и тестирование на `pytest`)** и тренировочные задания к Занятию 7 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 7)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-7)
   - [Установка зависимостей и конфигурация `pytest`](#установка-зависимостей-и-конфигурация-pytest)
   - [Заготовки модулей (`alerting.py`, `runner.py`, `main.py`)](#заготовки-модулей-alertingpy-runnerpy-mainpy)
   - [Заготовки автотестов (`conftest.py`, `test_alerting.py`, `test_checkers.py`)](#заготовки-автотестов-conftestpy-test_alertingpy-test_checkerspy)
2. [Тренировочные задания к Занятию 7: Автоматизированное тестирование (`pytest`)](#2-тренировочные-задания-к-занятию-7-автоматизированное-тестирование-pytest)
   - [Задание 7.1. Параметризация тестов валидации конфига (`@pytest.mark.parametrize`, `pytest.raises`)](#задание-71-параметризация-тестов-валидации-конфига-pytestmarkparametrize-pytestraises)
   - [Задание 7.2. Тестирование загрузки YAML и переменных окружения (`tmp_path`, `monkeypatch`)](#задание-72-тестирование-загрузки-yaml-и-переменных-окружения-tmp_path-monkeypatch)
   - [Задание 7.3. Интеграционный тест репозитория БД на SQLite в памяти](#задание-73-интеграционный-тест-репозитория-бд-на-sqlite-в-памяти)
   - [Задание 7.4 (Со звездочкой). Тестирование отказоустойчивости шлюза алертов (`pytest-httpx` + `caplog`)](#задание-74-со-звездочкой-тестирование-отказоустойчивости-шлюза-алертов-pytest-httpx--caplog)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 7)

### Установка зависимостей и конфигурация `pytest`

Добавьте инструменты тестирования в группу `dev`:
```bash
uv add --dev pytest pytest-asyncio pytest-httpx
```

Обновленная структура репозитория:
```text
infra-monitor/
├── pyproject.toml            # Добавлена секция [tool.pytest.ini_options]
├── src/
│   └── infra_monitor/
│       ├── models.py         # Добавлены webhook_url и failure_threshold
│       ├── alerting.py       # AlertManager и отправка HTTP Webhook
│       ├── checkers.py
│       ├── runner.py         # Интеграция AlertManager после проверок
│       └── main.py           # Инициализация AlertManager и передача в run_scheduler
└── tests/                    # Директория с автотестами
    ├── __init__.py
    ├── conftest.py           # Общие фикстуры для тестов
    ├── test_config.py        # Тесты валидации Pydantic и загрузки YAML
    ├── test_alerting.py      # Тесты логики срабатывания алертов и вебхука
    └── test_checkers.py      # Асинхронные тесты HttpChecker с моками сети
```

Добавьте конфигурацию `pytest` в `pyproject.toml`:
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
```

Обновите класс `AppSettings` в `src/infra_monitor/models.py`:
```python
class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MONITOR_", env_file=".env", extra="ignore")

    app_name: str = "Infra Monitor"
    default_timeout: float = 5.0
    log_level: str = "INFO"
    max_concurrency: int = Field(default=10, ge=1, le=100)
    check_interval_sec: int = Field(default=15, ge=1)
    database_url: str = "sqlite+aiosqlite:///./data/monitor.db"
    webhook_url: str | None = None
    failure_threshold: int = Field(default=3, ge=1)
```

---

### Заготовки модулей (`alerting.py`, `runner.py`, `main.py`)

#### Файл `src/infra_monitor/alerting.py`
```python
"""Модуль алертинга: защита от флаппинга и отправка HTTP Webhook."""

import logging
import httpx

from infra_monitor.models import CheckResult

logger = logging.getLogger(__name__)


class AlertManager:
    """
    Отслеживает серию последовательных сбоев для каждого сервиса.
    Отправляет FIRING-алерт ровно один раз при достижении `failure_threshold`,
    и RECOVERY-уведомление, когда сервис снова становится здоровым.
    """

    def __init__(self, webhook_url: str | None, failure_threshold: int = 3) -> None:
        self.webhook_url = webhook_url
        self.failure_threshold = failure_threshold
        self._consecutive_failures: dict[str, int] = {}
        self._active_alerts: set[str] = set()

    def evaluate(self, result: CheckResult) -> str | None:
        """
        Обновляет счетчики по результату проверки и возвращает текст сообщения
        для отправки (если нужно отправить уведомление) или None.
        """
        name = result.target_name

        # TODO 1: Реализуйте логику конечного автомата:
        # Случай А: result.is_healthy is False
        #   1) Увеличьте счетчик self._consecutive_failures[name] на 1.
        #   2) Если счетчик >= self.failure_threshold И name еще нет в self._active_alerts:
        #      - добавьте name в self._active_alerts
        #      - верните строку: f"[FIRING] {name} недоступен ({self._consecutive_failures[name]} сбоев подряд): {result.details}"
        #   3) Иначе верните None (либо порог еще не достигнут, либо алерт уже отправлен).
        #
        # Случай Б: result.is_healthy is True
        #   1) Сбросьте self._consecutive_failures[name] = 0.
        #   2) Если name был в self._active_alerts:
        #      - удалите name из self._active_alerts
        #      - верните строку: f"[RECOVERY] {name} восстановил работу: {result.details}"
        #   3) Иначе верните None.
        pass

    async def process_results(self, results: list[CheckResult], client: httpx.AsyncClient) -> list[str]:
        """Обрабатывает список проверок и отправляет сформированные алерты на webhook_url."""
        sent_messages: list[str] = []

        for res in results:
            message = self.evaluate(res)
            if message is None:
                continue

            logger.warning("Алерт: %s", message)
            sent_messages.append(message)

            if self.webhook_url:
                # TODO 2: Отправьте POST-запрос через `await client.post(self.webhook_url, json={"text": message}, timeout=5.0)`
                # Оберните отправку в `try ... except httpx.RequestError as exc:` и залогируйте ошибку через `logger.error(...)`,
                # чтобы сбой шлюза уведомлений не уронил основной цикл мониторинга.
                pass

        return sent_messages
```

#### Обновление `src/infra_monitor/runner.py` (интеграция `AlertManager`)
Объект `AlertManager` создается **один раз** при запуске приложения и передается в `run_scheduler`, чтобы сохранять счетчики `_consecutive_failures` и `_active_alerts` между раундами:

```python
"""Конкурентный запуск проверок, сохранение в БД и отправка алертов."""

import asyncio
import logging
import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from infra_monitor.alerting import AlertManager
from infra_monitor.checkers import create_checker
from infra_monitor.db import save_check_results
from infra_monitor.models import CheckResult, TargetConfig

logger = logging.getLogger(__name__)


async def _check_with_semaphore(
    target: TargetConfig,
    client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore,
) -> CheckResult:
    async with semaphore:
        checker = create_checker(target, client=client)
        return await checker.check()


async def run_all_checks(
    targets: list[TargetConfig],
    max_concurrency: int = 10,
) -> list[CheckResult]:
    semaphore = asyncio.Semaphore(max_concurrency)
    async with httpx.AsyncClient(follow_redirects=True) as client:
        tasks = [_check_with_semaphore(t, client, semaphore) for t in targets]
        results = await asyncio.gather(*tasks)
        return list(results)


async def run_scheduler(
    targets: list[TargetConfig],
    interval_sec: int,
    max_concurrency: int,
    stop_event: asyncio.Event,
    session_factory: async_sessionmaker[AsyncSession],
    alert_manager: AlertManager,
    once: bool = False,
) -> None:
    """Периодически запускает проверки, пишет результаты в БД и обрабатывает алерты."""
    async with httpx.AsyncClient() as webhook_client:
        while not stop_event.is_set():
            logger.info("=== Старт раунда проверок (%d целей) ===", len(targets))
            results = await run_all_checks(targets, max_concurrency=max_concurrency)

            for res in results:
                if res.is_healthy:
                    logger.info("[OK] %s — %s (%.2f ms)", res.target_name, res.details, res.latency_ms)
                else:
                    logger.warning("[FAIL] %s — %s (%.2f ms)", res.target_name, res.details, res.latency_ms)

            await save_check_results(session_factory, results)
            await alert_manager.process_results(results, webhook_client)

            if once:
                break

            try:
                await asyncio.wait_for(stop_event.wait(), timeout=interval_sec)
            except TimeoutError:
                pass
```

#### Обновление фрагмента `src/infra_monitor/main.py`
В `async_main()` перед вызовом `run_scheduler` создайте экземпляр `AlertManager` и передайте его в планировщик:

```python
        alert_manager = AlertManager(
            webhook_url=settings.webhook_url,
            failure_threshold=settings.failure_threshold,
        )

        await run_scheduler(
            targets=targets,
            interval_sec=settings.check_interval_sec,
            max_concurrency=settings.max_concurrency,
            stop_event=stop_event,
            session_factory=session_factory,
            alert_manager=alert_manager,
            once=args.once,
        )
```

---

### Заготовки автотестов (`conftest.py`, `test_alerting.py`, `test_checkers.py`)

#### Файл `tests/conftest.py`
```python
"""Общие фикстуры pytest для тестирования Infra Monitor."""

from datetime import datetime, timezone
import pytest
from infra_monitor.models import CheckResult, TargetConfig


@pytest.fixture
def sample_http_target() -> TargetConfig:
    return TargetConfig(
        name="Test API",
        type="http",
        host="https://test.local",
        expected_status=200,
        timeout=2.0,
        enabled=True,
        tags=["prod"],
    )


@pytest.fixture
def make_result():
    """Фабрика объектов CheckResult для удобной генерации в тестах."""
    def _factory(name: str = "Test API", is_healthy: bool = True, details: str = "OK") -> CheckResult:
        return CheckResult(
            target_name=name,
            is_healthy=is_healthy,
            latency_ms=10.0,
            details=details,
            checked_at=datetime.now(timezone.utc),
        )
    return _factory
```

#### Файл `tests/test_alerting.py`
```python
import httpx
from pytest_httpx import HTTPXMock
from infra_monitor.alerting import AlertManager


def test_alert_triggers_only_after_threshold(make_result) -> None:
    manager = AlertManager(webhook_url=None, failure_threshold=3)

    # TODO 3: Проверьте, что:
    # 1) 1-й и 2-й вызовы manager.evaluate(make_result(is_healthy=False)) возвращают None.
    # 2) 3-й вызов возвращает строку, содержащую "[FIRING]".
    # 3) 4-й вызов подряд при сбое возвращает None (защита от спама).
    # 4) Последующий вызов с is_healthy=True возвращает строку, содержащую "[RECOVERY]".
    pass


async def test_webhook_sends_json_payload(httpx_mock: HTTPXMock, make_result) -> None:
    webhook_url = "https://example.local"
    httpx_mock.add_response(url=webhook_url, method="POST", status_code=200)

    # TODO 4: Создайте AlertManager(webhook_url=webhook_url, failure_threshold=1),
    # вызовите `await manager.process_results([make_result(is_healthy=False)], client)`
    # и убедитесь через `httpx_mock.get_requests()`, что был отправлен ровно 1 POST-запрос.
    pass
```

#### Файл `tests/test_checkers.py`
```python
import httpx
from pytest_httpx import HTTPXMock
from infra_monitor.checkers import HttpChecker


async def test_http_checker_success(httpx_mock: HTTPXMock, sample_http_target) -> None:
    httpx_mock.add_response(url=sample_http_target.host, status_code=200)

    async with httpx.AsyncClient() as client:
        checker = HttpChecker(sample_http_target, client=client)
        result = await checker.check()

    assert result.is_healthy is True
    assert "HTTP 200" in result.details


async def test_http_checker_timeout(httpx_mock: HTTPXMock, sample_http_target) -> None:
    # TODO 5: Настройте мок таймаута:
    # `httpx_mock.add_exception(httpx.ReadTimeout("Timeout"), url=sample_http_target.host)`
    # Выполните `await checker.check()` и проверьте, что `result.is_healthy is False`
    # и в `result.details` есть слово "Таймаут".
    pass
```

#### Команда для запуска тестов
```bash
uv run pytest -v
```

---

## 2. Тренировочные задания к Занятию 7: Автоматизированное тестирование (`pytest`)

### Задание 7.1. Параметризация тестов валидации конфига (`@pytest.mark.parametrize`, `pytest.raises`)
**Легенда:** Нужно убедиться, что Pydantic-модель `TargetConfig` надежно отсекает некорректные значения портов и таймаутов, а валидные пропускает без ошибок.

**Что нужно сделать:**
В файле `tests/test_config.py` напишите два параметризованных теста:
1. `test_target_config_valid_cases`: с помощью `@pytest.mark.parametrize("port,timeout", [(80, 0.5), (443, 5.0), (65535, 10.0), (None, 1.0)])` проверяет, что `TargetConfig(name="Svc", host="example.com", port=port, timeout=timeout)` успешно создается и сохраняет переданные значения.
2. `test_target_config_invalid_cases`: с помощью `@pytest.mark.parametrize("port,timeout", [(0, 1.0), (70000, 1.0), (80, 0.0), (80, -2.5)])` проверяет, что создание `TargetConfig` выбрасывает `pydantic.ValidationError` (`with pytest.raises(ValidationError):`).

---

### Задание 7.2. Тестирование загрузки YAML и переменных окружения (`tmp_path`, `monkeypatch`)
**Легенда:** Загрузчик конфигурации `load_valid_targets` читает файлы с диска, а `AppSettings` берет параметры из переменных окружения (`MONITOR_*`). Используйте встроенные фикстуры `tmp_path` и `monkeypatch` для изоляции тестов.

**Что нужно сделать:**
1. Напишите тест `test_load_valid_targets_filters_disabled_and_broken(tmp_path: Path)`:
   * Создает временный файл `cfg_file = tmp_path / "targets.yaml"`.
   * Записывает в него YAML с тремя целями: одна валидная (`enabled: true`), одна отключенная (`enabled: false`) и одна с невалидным `timeout: -5`.
   * Вызывает `load_valid_targets(cfg_file)` и проверяет (`assert`), что в итоговом списке осталась ровно `1` валидная цель.
2. Напишите тест `test_app_settings_from_env(monkeypatch: pytest.MonkeyPatch)`:
   * Подменяет переменные окружения через `monkeypatch.setenv("MONITOR_MAX_CONCURRENCY", "25")` и `monkeypatch.setenv("MONITOR_FAILURE_THRESHOLD", "5")`.
   * Создает экземпляр `settings = AppSettings(_env_file=None)` и проверяет, что `settings.max_concurrency == 25` и `settings.failure_threshold == 5`.

---

### Задание 7.3. Интеграционный тест репозитория БД на SQLite в памяти
**Легенда:** Запросы к базе данных (`save_check_results` и `get_recent_failures`) нужно проверять на настоящей реляционной БД в оперативной памяти (`sqlite+aiosqlite:///:memory:`).

**Что нужно сделать:**
1. Создайте асинхронную фикстуру `@pytest.fixture async def db_session_factory()`:
   * Создает движок и фабрику сессий через `create_engine_and_session("sqlite+aiosqlite:///:memory:")`.
   * Инициализирует таблицы через `await init_db(engine)`.
   * Передает `session_factory` в тест через `yield session_factory`.
   * В блоке `finally` освобождает ресурсы `await engine.dispose()`.
2. Напишите тест `async def test_save_and_fetch_recent_failures(db_session_factory, make_result)`:
   * Создает 3 результата проверок: 1 успешный (`"Service A"`, `is_healthy=True`) и 2 неудачных (`"Service B"` и `"Service C"`, `is_healthy=False`).
   * Сохраняет их через `await save_check_results(db_session_factory, results)`.
   * Запрашивает сбои через `failures = await get_recent_failures(db_session_factory, limit=10)`.
   * Проверяет, что вернулось ровно `2` записи и среди них нет `"Service A"`.

---

### Задание 7.4 (Со звездочкой). Тестирование отказоустойчивости шлюза алертов (`pytest-httpx` + `caplog`)
**Легенда:** Даже если корпоративный мессенджер (шлюз вебхуков) недоступен по сети, сервис мониторинга не должен падать — он обязан перехватить ошибку, записать её в лог уровня `ERROR` и продолжить работу.

**Что нужно сделать:**
Напишите тест `async def test_webhook_gateway_failure_does_not_crash(httpx_mock: HTTPXMock, caplog: pytest.LogCaptureFixture, make_result)`:
1. Настройте мок на URL `"https://webhook.local"`, выбрасывающий сетевую ошибку `httpx.ConnectError("Connection refused")`.
2. Создайте `manager = AlertManager(webhook_url="https://webhook.local", failure_threshold=1)`.
3. Внутри `with caplog.at_level("ERROR"):` вызовите `await manager.process_results([make_result(is_healthy=False)], client)`.
4. Убедитесь, что тест не упал с необработанным исключением, а в `caplog.text` присутствует сообщение об ошибке отправки вебхука (`"Не удалось отправить вебхук"`).
