# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 3)

Документ содержит стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 3: ООП, `dataclasses` и `Pydantic`)** и тренировочные задания к Занятию 3 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 3)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-3)
   - [Установка зависимостей и структура проекта](#установка-зависимостей-и-структура-проекта)
   - [Файлы конфигурации (`.env.example` и `configs/targets.yaml`)](#файлы-конфигурации-envexample-и-configstargetsyaml)
   - [Заготовки модулей (`models.py`, `checkers.py`, `config_loader.py`, `main.py`)](#заготовки-модулей-modelspy-checkerspy-config_loaderpy-mainpy)
2. [Тренировочные задания к Занятию 3: ООП и Pydantic](#2-тренировочные-задания-к-занятию-3-ооп-и-pydantic)
   - [Задание 3.1. Управление состоянием сервера и `@property`](#задание-31-управление-состоянием-сервера-и-property)
   - [Задание 3.2. Иерархия экспортеров метрик (Наследование и `ABC`)](#задание-32-иерархия-экспортеров-метрик-наследование-и-abc)
   - [Задание 3.3. Валидация правил Firewall с помощью `Pydantic`](#задание-33-валидация-правил-firewall-с-помощью-pydantic)
   - [Задание 3.4 (Со звездочкой). Парсинг вложенного ответа Kubernetes API и настройки (`BaseSettings` + `SecretStr`)](#задание-34-со-звездочкой-парсинг-вложенного-ответа-kubernetes-api-и-настройки-basesettings--secretstr)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 3)

### Установка зависимостей и структура проекта

Перед началом работы добавьте в проект `pydantic` и `pydantic-settings`:
```bash
uv add pydantic pydantic-settings
```

Обновленная структура репозитория:
```text
infra-monitor/
├── .env.example              # Пример переменных окружения (скопируйте в .env)
├── configs/
│   └── targets.yaml          # Конфигурация целей мониторинга (http и tcp)
├── pyproject.toml
└── src/
    └── infra_monitor/
        ├── __init__.py
        ├── models.py         # Pydantic-модели конфига, настройки и dataclass результата
        ├── checkers.py       # Иерархия классов BaseChecker, HttpChecker, TcpChecker
        ├── config_loader.py  # Загрузка YAML и валидация через Pydantic
        └── main.py           # Точка входа CLI
```

---

### Файлы конфигурации (`.env.example` и `configs/targets.yaml`)

#### Файл `.env.example`
```env
MONITOR_APP_NAME="Infra Monitor Prod"
MONITOR_DEFAULT_TIMEOUT=3.0
MONITOR_LOG_LEVEL=INFO
```

#### Файл `configs/targets.yaml`
```yaml
targets:
  - name: "Auth API"
    type: "http"
    host: "https://example.com"
    expected_status: 200
    timeout: 2.5
    enabled: true
    tags: ["prod", "backend", "critical"]

  - name: "Primary PostgreSQL"
    type: "tcp"
    host: "db-prod.internal"
    port: 5432
    timeout: 1.5
    enabled: true
    tags: ["prod", "database"]

  - name: "Staging Frontend"
    type: "http"
    host: "https://example.com"
    expected_status: 200
    timeout: 1.0
    enabled: false
    tags: ["stage", "frontend"]

  - name: "Broken Config Service"
    type: "http"
    host: "http://internal.service"
    timeout: -1.0
    enabled: true
    tags: ["prod", "internal"]
```

---

### Заготовки модулей (`models.py`, `checkers.py`, `config_loader.py`, `main.py`)

#### Файл `src/infra_monitor/models.py`
```python
"""Модели данных, валидация конфигурации (Pydantic) и настройки окружения."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Глобальные настройки приложения из переменных окружения или файла .env."""

    model_config = SettingsConfigDict(env_prefix="MONITOR_", env_file=".env", extra="ignore")

    app_name: str = "Infra Monitor"
    default_timeout: float = 5.0
    log_level: str = "INFO"


class TargetConfig(BaseModel):
    """Модель одной цели мониторинга с автоматической валидацией полей."""

    # TODO 1: Опишите поля модели TargetConfig с аннотациями типов и ограничениями Field:
    # - name: str (непустая строка, Field(min_length=1))
    # - type: Literal["http", "tcp"] = "http"
    # - host: str
    # - port: int | None = Field(default=None, ge=1, le=65535)
    # - expected_status: int = Field(default=200, ge=100, le=599)
    # - timeout: float = Field(default=3.0, gt=0)  # Строго больше нуля!
    # - enabled: bool = True
    # - tags: list[str] = Field(default_factory=list)
    pass


class MonitorConfig(BaseModel):
    """Корневая модель всего файла targets.yaml."""

    targets: list[TargetConfig] = Field(default_factory=list)


@dataclass
class CheckResult:
    """Результат выполнения одной проверки (внутренний объект передачи данных)."""

    target_name: str
    is_healthy: bool
    latency_ms: float
    details: str
    checked_at: datetime
```

#### Файл `src/infra_monitor/checkers.py`
```python
"""Классы-чекеры для различных протоколов (ООП, наследование, полиморфизм)."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from infra_monitor.models import CheckResult, TargetConfig


class BaseChecker(ABC):
    """Абстрактный базовый класс для всех типов проверок."""

    def __init__(self, target: TargetConfig) -> None:
        self.target = target

    @abstractmethod
    def check(self) -> CheckResult:
        """Выполняет проверку и возвращает объект CheckResult."""
        raise NotImplementedError


class HttpChecker(BaseChecker):
    """Чекер для HTTP/HTTPS эндпоинтов."""

    def check(self) -> CheckResult:
        # TODO 2: Реализуйте заглушку проверки HTTP-сервиса.
        # Верните CheckResult со значениями:
        # target_name=self.target.name, is_healthy=True, latency_ms=12.5,
        # details=f"Simulated HTTP {self.target.expected_status} from {self.target.host}",
        # checked_at=datetime.now(timezone.utc)
        pass


class TcpChecker(BaseChecker):
    """Чекер для проверки доступности TCP-порта."""

    def check(self) -> CheckResult:
        # TODO 3: Проверьте, что у self.target задан port (если port is None, верните is_healthy=False).
        # Иначе верните CheckResult с is_healthy=True и details=f"Simulated TCP connect to {self.target.host}:{self.target.port}"
        pass


def create_checker(target: TargetConfig) -> BaseChecker:
    """Фабричная функция: возвращает нужный экземпляр чекера по полю target.type."""
    # TODO 4: Если target.type == "http" -> вернуть HttpChecker(target),
    # если "tcp" -> TcpChecker(target), иначе выбросить ValueError.
    pass
```

#### Файл `src/infra_monitor/config_loader.py`
```python
"""Загрузка YAML-конфига и валидация через Pydantic."""

from pathlib import Path
import yaml
from pydantic import ValidationError
from infra_monitor.models import TargetConfig


def load_valid_targets(config_path: Path, tag: str | None = None) -> list[TargetConfig]:
    """
    Читает YAML, валидирует список целей через TargetConfig.
    Невалидные записи логирует в консоль и пропускает, не роняя весь скрипт.
    """
    if not config_path.exists():
        raise FileNotFoundError(f"Конфиг не найден: {config_path}")

    with config_path.open(encoding="utf-8") as f:
        raw_data = yaml.safe_load(f) or {}

    valid_targets: list[TargetConfig] = []
    for item in raw_data.get("targets", []):
        try:
            # TODO 5: Создайте экземпляр TargetConfig(**item).
            # Проверьте target.enabled и фильтрацию по `tag` (если tag задан).
            # Добавьте валидный объект в valid_targets.
            pass
        except ValidationError as exc:
            print(f"[CONFIG ERROR] Пропуск цели '{item.get('name', 'unknown')}': {exc.errors()[0]['msg']}")

    return valid_targets
```

#### Файл `src/infra_monitor/main.py`
```python
"""Точка входа CLI для Infra Monitor (Занятие 3 — ООП и Pydantic)."""

import argparse
from pathlib import Path
from infra_monitor.checkers import create_checker
from infra_monitor.config_loader import load_valid_targets
from infra_monitor.models import AppSettings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Infra Monitor (OOP + Pydantic)")
    parser.add_argument("--config", type=Path, default=Path("configs/targets.yaml"))
    parser.add_argument("--tag", type=str, default=None)
    return parser.parse_args()


def main() -> None:
    settings = AppSettings()
    args = parse_args()

    print(f"=== {settings.app_name} (log_level={settings.log_level}) ===")
    targets = load_valid_targets(args.config, tag=args.tag)

    for target in targets:
        checker = create_checker(target)
        result = checker.check()
        status_label = "OK" if result.is_healthy else "FAIL"
        print(f"[{status_label}] {result.target_name}: {result.details} ({result.latency_ms} ms)")


if __name__ == "__main__":
    main()
```

#### Команда для проверки работы
```bash
uv run python -m infra_monitor.main --config configs/targets.yaml
```

---

## 2. Тренировочные задания к Занятию 3: ООП и Pydantic

### Задание 3.1. Управление состоянием сервера и `@property`
**Легенда:** В системе управления парком серверов нужно описать сущность `ServerNode`, которая отслеживает текущую нагрузку, лимит памяти и автоматически определяет, готов ли сервер принимать новый трафик.

**Что нужно сделать:**
Реализуйте класс `ServerNode`:
1. Конструктор `__init__(self, hostname: str, ip: str, max_ram_gb: int)`:
   * сохраняет публичные атрибуты `hostname`, `ip`, `max_ram_gb`;
   * устанавливает защищенные атрибуты `_used_ram_gb: float = 0.0` и `_maintenance: bool = False`.
2. Метод `allocate_ram(self, gb: float) -> None`:
   * увеличивает `_used_ram_gb` на `gb`, но если сумма превышает `max_ram_gb`, выбрасывает `ValueError("Недостаточно памяти")`.
3. Методы `enable_maintenance(self) -> None` и `disable_maintenance(self) -> None`, переключающие `_maintenance`.
4. Вычисляемое свойство `@property def free_ram_gb(self) -> float` — возвращает остаток свободной памяти.
5. Вычисляемое свойство `@property def is_ready(self) -> bool` — возвращает `True`, если сервер **не** в режиме обслуживания (`not _maintenance`) и свободной памяти больше `1.0` ГБ.
6. Магический метод `__str__(self) -> str`, возвращающий строку вида:
   `web-01 (10.0.0.1) | RAM: 6.0/16 GB | Ready: True`

---

### Задание 3.2. Иерархия экспортеров метрик (Наследование и `ABC`)
**Легенда:** Сервис сбора метрик должен уметь выгружать собранные показатели в разные форматы: в консоль (для локальной отладки) и в формат Prometheus Textfile Collector (для `node_exporter`).

**Входные данные:**
```python
from dataclasses import dataclass


@dataclass
class MetricPoint:
    name: str
    value: float
    labels: dict[str, str]
```

**Что нужно сделать:**
1. Создайте абстрактный базовый класс `BaseExporter(ABC)` с абстрактным методом `export(self, metrics: list[MetricPoint]) -> str`.
2. Реализуйте класс `ConsoleExporter(BaseExporter)`, который форматирует каждую метрику в строку вида:
   `[METRIC] <name> <labels> = <value>` (через перенос строки `
`).
3. Реализуйте класс `PrometheusExporter(BaseExporter)`, который форматирует метрики по стандарту Prometheus:
   `<name>{key1="val1",key2="val2"} <value>` (если словарь `labels` пустой, скобки `{}` не выводятся).

---

### Задание 3.3. Валидация правил Firewall с помощью `Pydantic`
**Легенда:** Разработчики присылают заявки на открытие портов в виде словарей/YAML. Нужно провалидировать конфиг правил межсетевого экрана так, чтобы никто случайно не открыл весь интернет (`0.0.0.0/0`) на административные порты (`22`, `3389`, `5432`).

**Входные данные для проверки:**
```python
RAW_RULES = [
    {"name": "allow-https", "protocol": "tcp", "port": 443, "cidr": "0.0.0.0/0", "action": "allow"},
    {"name": "allow-ssh-office", "protocol": "tcp", "port": 22, "cidr": "10.20.0.0/16", "action": "allow"},
    {"name": "dangerous-ssh", "protocol": "tcp", "port": 22, "cidr": "0.0.0.0/0", "action": "allow"},
    {"name": "bad-port", "protocol": "udp", "port": 70000, "cidr": "192.168.1.0/24", "action": "deny"},
]
```

**Что нужно сделать:**
Создайте Pydantic-модель `FirewallRule(BaseModel)`:
1. Поля:
   * `name: str` (`min_length=3`)
   * `protocol: Literal["tcp", "udp"]`
   * `port: int` (`ge=1, le=65535`)
   * `cidr: str` (проверьте через `ipaddress.ip_network(v, strict=False)` внутри `@field_validator("cidr")`, что строка является корректной подсетью)
   * `action: Literal["allow", "deny"] = "allow"`
2. Добавьте `@model_validator(mode="after")`: если `action == "allow"`, `cidr == "0.0.0.0/0"` и `port in {22, 3389, 5432}` — выбрасывайте `ValueError("Запрещено открывать критичный порт для 0.0.0.0/0")`.
3. Прогоните список `RAW_RULES` через модель в блоке `try / except ValidationError`, выводя валидные правила и причины отклонения невалидных.

---

### Задание 3.4 (Со звездочкой). Парсинг вложенного ответа Kubernetes API и настройки (`BaseSettings` + `SecretStr`)
**Легенда:** Вы получаете JSON-ответ от Kubernetes API со списком подов. Нужно распарсить только нужные поля (игнорируя лишние метаданные K8s) с помощью вложенных моделей Pydantic и загрузить токен доступа к кластеру через `pydantic-settings` с маскировкой секрета (`SecretStr`).

**Входные данные:**
```python
K8S_PODS_JSON = """
{
  "apiVersion": "v1",
  "kind": "PodList",
  "items": [
    {
      "metadata": {"name": "api-gateway-55f9d", "namespace": "prod", "uid": "123-abc"},
      "spec": {"nodeName": "worker-01"},
      "status": {"phase": "Running", "podIP": "10.244.1.15"}
    },
    {
      "metadata": {"name": "worker-job-99a1b", "namespace": "prod", "uid": "456-def"},
      "spec": {"nodeName": "worker-02"},
      "status": {"phase": "Failed", "podIP": null}
    }
  ]
}
"""
```

**Что нужно сделать:**
1. Создайте класс настроек `K8sClientSettings(BaseSettings)` с префиксом `K8S_`:
   * `api_url: str = "https://kubernetes.default.svc"`
   * `token: SecretStr = SecretStr("default-dev-token")`
2. Создайте вложенные Pydantic-модели (`PodMetadata`, `PodStatus`, `PodItem`, `PodListResponse`), которые извлекают:
   * из `metadata` -> `name: str`, `namespace: str`;
   * из `status` -> `phase: str`, `pod_ip: str | None = Field(default=None, alias="podIP")`.
3. Распарсите строку `K8S_PODS_JSON` методом `PodListResponse.model_validate_json(K8S_PODS_JSON)`.
4. Выведите настройки (убедившись, что `token` при печати скрыт как `**********`) и список подов в формате `<namespace>/<name> -> <phase> (<pod_ip>)`.
