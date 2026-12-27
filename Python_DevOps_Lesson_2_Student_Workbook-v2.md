# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 2)

Документ содержит стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 2: Функции, аннотации типов, `pathlib`, YAML/JSON и CLI на `argparse`)** и тренировочные задания к Занятию 2 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Стартовый шаблон проекта `infra-monitor` (Шаг 2)](#1-стартовый-шаблон-проекта-infra-monitor-шаг-2)
   - [Установка зависимостей и структура проекта](#установка-зависимостей-и-структура-проекта)
   - [Конфигурация `configs/targets.yaml`](#конфигурация-configstargetsyaml)
   - [Заготовки модулей (`config_loader.py`, `main.py`)](#заготовки-модулей-config_loaderpy-mainpy)
2. [Тренировочные задания к Занятию 2: файлы, YAML и JSON](#2-тренировочные-задания-к-занятию-2-файлы-yaml-и-json)
   - [Задание 2.1. Конвертер манифестов: JSON в YAML](#задание-21-конвертер-манифестов-json-в-yaml)
   - [Задание 2.2. Ротация и подсчет размера логов](#задание-22-ротация-и-подсчет-размера-логов)
   - [Задание 2.3. Генератор Helm `values.yaml` (`**kwargs`, YAML)](#задание-23-генератор-helm-valuesyaml-kwargs-yaml)
   - [Задание 2.4 (Со звездочкой). Сборка единого инвентаря из директории конфигов (`Path.rglob`)](#задание-24-со-звездочкой-сборка-единого-инвентаря-из-директории-конфигов-pathrglob)
3. [Тренировочные задания к Занятию 2: создание CLI-утилит (`argparse`)](#3-тренировочные-задания-к-занятию-2-создание-cli-утилит-argparse)
   - [Задание 2.5. CLI-утилита деплоя релиза (`choices`, `store_true`)](#задание-25-cli-утилита-деплоя-релиза-choices-store_true)
   - [Задание 2.6. Утилита очистки старых бэкапов (`nargs="+"`, `action="count"`)](#задание-26-утилита-очистки-старых-бэкапов-nargs-actioncount)
   - [Задание 2.7. Взаимоисключающие параметры (`add_mutually_exclusive_group`)](#задание-27-взаимоисключающие-параметры-add_mutually_exclusive_group)
   - [Задание 2.8 (Со звездочкой). Многокомандный CLI-инструмент (`add_subparsers`)](#задание-28-со-звездочкой-многокомандный-cli-инструмент-add_subparsers)

---

## 1. Стартовый шаблон проекта `infra-monitor` (Шаг 2)

### Установка зависимостей и структура проекта

Перед началом работы установите библиотеку для работы с YAML:
```bash
uv add pyyaml
```

Обновленная структура проекта:
```text
infra-monitor/
├── configs/
│   └── targets.yaml          # Внешний конфиг целей мониторинга
├── pyproject.toml
├── README.md
└── src/
    └── infra_monitor/
        ├── __init__.py
        ├── config_loader.py  # Модуль загрузки и валидации конфига
        └── main.py           # Точка входа и CLI
```

---

### Конфигурация `configs/targets.yaml`

```yaml
targets:
  - name: "Auth API"
    url: "https://example.com"
    expected_status: 200
    timeout: 2.5
    enabled: true
    tags: ["prod", "backend", "critical"]

  - name: "Payment Gateway"
    url: "https://example.com"
    expected_status: 200
    timeout: 5.0
    enabled: true
    tags: ["prod", "finance", "critical"]

  - name: "Staging Frontend"
    url: "https://example.com"
    expected_status: 200
    timeout: 1.0
    enabled: false
    tags: ["stage", "frontend"]

  - name: "Broken Config Service"
    url: "http://internal.service"
    expected_status: 204
    timeout: -1.0
    enabled: true
    tags: ["prod", "internal"]
```

---

### Заготовки модулей (`config_loader.py`, `main.py`)

#### Файл `src/infra_monitor/config_loader.py`
```python
"""Модуль для чтения конфигурации из YAML и фильтрации целей."""

from pathlib import Path
from typing import Any
import yaml


def load_targets(config_path: Path) -> list[dict[str, Any]]:
    """
    Читает YAML-файл по пути config_path и возвращает список словарей из ключа 'targets'.
    Если файл не найден (not config_path.exists()), выбрасывает FileNotFoundError.
    """
    # TODO 1: Проверьте существование файла через config_path.exists().
    # Если файла нет — вызовите raise FileNotFoundError(f"Конфиг не найден: {config_path}")

    # TODO 2: Откройте файл через контекстный менеджер `with` в кодировке utf-8,
    # распарсите содержимое через yaml.safe_load() и верните список из ключа "targets"
    # (если ключа нет, верните пустой список []).
    pass


def filter_targets(
    targets: list[dict[str, Any]],
    tag: str | None = None,
) -> list[dict[str, Any]]:
    """
    Возвращает только активные цели (enabled == True) с корректным таймаутом (timeout > 0).
    Если передан аргумент `tag`, дополнительно оставляет только цели, содержащие этот тег.
    """
    # TODO 3: Реализуйте фильтрацию:
    # 1) target.get("enabled") is True
    # 2) target.get("timeout", 0) > 0
    # 3) Если tag задан (tag is not None), проверьте `tag in target.get("tags", [])`
    pass
```

#### Файл `src/infra_monitor/main.py`
```python
"""Точка входа CLI для Infra Monitor (Занятие 2)."""

import argparse
import json
from pathlib import Path
from typing import Any

from infra_monitor.config_loader import filter_targets, load_targets


def parse_args() -> argparse.Namespace:
    """Настройка и разбор аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description="Infra Monitor — утилита проверки конфигурации и мониторинга сервисов"
    )
    # TODO 4: Добавьте три аргумента в parser:
    # 1) "--config" (type=Path, default=Path("configs/targets.yaml"), help="Путь к YAML-конфигу")
    # 2) "--tag" (type=str, default=None, help="Фильтр по тегу сервиса")
    # 3) "--output" (type=Path, default=None, help="Путь для сохранения JSON-отчета")

    return parser.parse_args()


def save_report(report_path: Path, targets: list[dict[str, Any]]) -> None:
    """Сохраняет отфильтрованный список целей в JSON-файл."""
    # TODO 5: Создайте родительские директории, если их нет:
    # report_path.parent.mkdir(parents=True, exist_ok=True)
    # Запишите словарь {"total_ready": len(targets), "targets": targets} в файл
    # через json.dump(..., indent=2, ensure_ascii=False)
    pass


def main() -> None:
    args = parse_args()

    raw_targets = load_targets(args.config)
    ready_targets = filter_targets(raw_targets, tag=args.tag)

    print(f"Загружено целей: {len(raw_targets)} | Готово к проверке: {len(ready_targets)}")
    for target in ready_targets:
        print(f"  -> {target['name']} ({target['url']}), timeout={target['timeout']}s")

    if args.output:
        save_report(args.output, ready_targets)
        print(f"Отчет сохранен в: {args.output}")


if __name__ == "__main__":
    main()
```

#### Команды для проверки работы
```bash
uv run python -m infra_monitor.main --help
uv run python -m infra_monitor.main --tag finance --output reports/finance.json
```

---

## 2. Тренировочные задания к Занятию 2: файлы, YAML и JSON

### Задание 2.1. Конвертер манифестов: JSON в YAML
**Подготовка данных:**
```python
from pathlib import Path
import json

sample_data = {
    "cluster_name": "prod-k8s-eu",
    "region": "eu-central-1",
    "node_groups": [
        {"name": "workers", "instance_type": "c6i.large", "min_size": 2, "max_size": 10},
        {"name": "db-nodes", "instance_type": "r6i.xlarge", "min_size": 2, "max_size": 4},
    ],
    "deprecated_flag": None,
}

input_file = Path("tmp_data/cluster.json")
input_file.parent.mkdir(parents=True, exist_ok=True)
input_file.write_text(json.dumps(sample_data, indent=2), encoding="utf-8")
```
**Что нужно сделать:**
Напишите функцию `convert_json_to_yaml(json_path: Path, yaml_path: Path) -> None`:
1. Читает JSON из `json_path`.
2. Удаляет из корневого словаря все ключи, у которых значение равно `None`.
3. Создает родительскую директорию для `yaml_path` (если её нет) и сохраняет очищенный словарь в формате YAML (`yaml.safe_dump(..., sort_keys=False, allow_unicode=True)`).

---

### Задание 2.2. Ротация и подсчет размера логов
**Подготовка данных:**
```python
from pathlib import Path

log_dir = Path("tmp_logs")
log_dir.mkdir(exist_ok=True)
(log_dir / "app.log").write_text("INFO: started\n" * 500, encoding="utf-8")
(log_dir / "error.log").write_text("ERROR: timeout\n" * 100, encoding="utf-8")
(log_dir / "empty.log").touch()
(log_dir / "readme.txt").write_text("ignore me", encoding="utf-8")
```
**Что нужно сделать:**
Напишите функцию `cleanup_and_report(directory: Path) -> dict[str, int | float]`:
1. Находит только файлы с расширением `.log` (через `directory.glob("*.log")`).
2. Если размер файла (`file.stat().st_size`) равен `0` — удаляет файл (`file.unlink()`) и увеличивает счетчик удаленных.
3. Для остальных `.log` файлов суммирует их размер в байтах.
4. Возвращает словарь: `{"active_files": <кол-во>, "deleted_empty": <кол-во>, "total_size_kb": <размер в КБ, округленный до 2 знаков>}`.

---

### Задание 2.3. Генератор Helm `values.yaml` (`**kwargs`, YAML)
**Входные данные:**
```python
BASE_VALUES = {
    "replicaCount": 1,
    "image": {
        "repository": "registry.local/backend/orders",
        "tag": "latest",
    },
    "env": {
        "LOG_LEVEL": "INFO",
    },
}
```
**Что нужно сделать:**
Напишите функцию `render_helm_values(base: dict, image_tag: str, replicas: int = 2, **extra_env: str) -> str`:
1. Не мутируя исходный словарь `base` (используйте `copy.deepcopy`), обновите `replicaCount` и `image["tag"]`.
2. Добавьте все переданные пары из `extra_env` в словарь `env`.
3. Верните готовую YAML-строку (`yaml.safe_dump`).

---

### Задание 2.4 (Со звездочкой). Сборка единого инвентаря из директории конфигов (`Path.rglob`)
**Подготовка данных:**
```python
from pathlib import Path
import json
import yaml

reg = Path("services_registry")
(reg / "team_a").mkdir(parents=True, exist_ok=True)
(reg / "team_b").mkdir(parents=True, exist_ok=True)

(reg / "team_a/auth.yaml").write_text(yaml.safe_dump({"service": "auth", "owner": "team-a"}), encoding="utf-8")
(reg / "team_b/billing.json").write_text(json.dumps({"service": "billing", "owner": "team-b"}), encoding="utf-8")
```
**Что нужно сделать:**
Напишите функцию `collect_registry(root_dir: Path) -> list[dict]`:
1. Рекурсивно обойдите все файлы в `root_dir` (`root_dir.rglob("*")`).
2. Если расширение файла (`path.suffix.lower()`) равно `.json` — распарсите через `json.loads`.
3. Если расширение `.yaml` или `.yml` — распарсите через `yaml.safe_load`.
4. Остальные файлы игнорируйте. Верните общий список словарей.

---

## 3. Тренировочные задания к Занятию 2: создание CLI-утилит (`argparse`)

### Задание 2.5. CLI-утилита деплоя релиза (`choices`, `store_true`)
Напишите скрипт `deploy_cli.py`, принимающий:
1. Позиционный аргумент `service` (`str`) — имя микросервиса.
2. Обязательный флаг `-e` / `--env` с ограничением допустимых значений (`choices=["dev", "stage", "prod"]`).
3. Необязательный флаг `--replicas` (`int`, по умолчанию `1`).
4. Булев флаг `--dry-run` (`action="store_true"`).

**Проверка:**
```bash
uv run deploy_cli.py auth-api --env prod --replicas 3 --dry-run
```

---

### Задание 2.6. Утилита очистки старых бэкапов (`nargs="+"`, `action="count"`)
Напишите скрипт `clean_backups.py`, принимающий:
1. Позиционный аргумент `paths` (`nargs="+"`, `type=Path`) — один или несколько путей к директориям.
2. Флаг `--days` (`type=int`, по умолчанию `7`).
3. Флаг `-v` / `--verbose` (`action="count"`, `default=0`) — подсчет уровня детализации (`-v` -> `1`, `-vv` -> `2`).

**Проверка:**
```bash
uv run clean_backups.py /var/backups/db /var/backups/logs --days 14 -vv
```

---

### Задание 2.7. Взаимоисключающие параметры (`add_mutually_exclusive_group`)
Напишите скрипт `sync_config.py`, в котором настроены две группы параметров:
1. Необязательная взаимоисключающая группа вывода: `--quiet` (`action="store_true"`) или `--debug` (`action="store_true"`).
2. Обязательная взаимоисключающая группа (`required=True`) источника данных: `--url` (`type=str`) или `--file` (`type=Path`).

**Проверка:**
```bash
uv run sync_config.py --url https://example.com --debug
```

---

### Задание 2.8 (Со звездочкой). Многокомандный CLI-инструмент (`add_subparsers`)
Напишите прототип утилиты `vmctl.py` с двумя подкомандами (`subparsers = parser.add_subparsers(dest="command", required=True)`):
1. Подкоманда `create`: позиционный аргумент `name` (`str`), флаги `--cpu` (`int`, default `2`) и `--ram` (`int`, default `4`).
2. Подкоманда `delete`: позиционный аргумент `name` (`str`) и флаг `--force` (`action="store_true"`).

**Проверка:**
```bash
uv run vmctl.py create db-node-01 --cpu 8 --ram 32
uv run vmctl.py delete db-node-01 --force
```
