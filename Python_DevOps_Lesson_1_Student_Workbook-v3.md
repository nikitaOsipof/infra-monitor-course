# Рабочая тетрадь студента: Python для DevOps-инженеров (Занятие 1)

Документ содержит шпаргалку по `uv`, стартовый шаблон сквозного проекта **`infra-monitor` (Шаг 1: Экосистема, базовый синтаксис, циклы и коллекции)** и тренировочные задания к Занятию 1 (без готовых ответов — для самостоятельной работы).

---

## Содержание
1. [Шпаргалка по менеджеру проектов `uv`](#1-шпаргалка-по-менеджеру-проектов-uv)
   - [Установка и проверка](#установка-и-проверка)
   - [Управление версиями Python и проектом](#управление-версиями-python-и-проектом)
2. [Стартовый шаблон проекта `infra-monitor` (Шаг 1)](#2-стартовый-шаблон-проекта-infra-monitor-шаг-1)
   - [Инициализация и структура проекта](#инициализация-и-структура-проекта)
   - [Конфигурация проекта (`pyproject.toml`, `.python-version`, `.gitignore`)](#конфигурация-проекта-pyprojecttoml-python-version-gitignore)
   - [Заготовка модуля `src/infra_monitor/main.py`](#заготовка-модуля-srcinfra_monitormainpy)
3. [Тренировочные задания к Занятию 1](#3-тренировочные-задания-к-занятию-1)
   - [Задание 1.0 (Разминка). Генератор корпоративного логина](#задание-10-разминка-генератор-корпоративного-логина)
   - [Задание 1.1. Парсинг access-логов Nginx и поиск ошибок `5xx`](#задание-11-парсинг-access-логов-nginx-и-поиск-ошибок-5xx)
   - [Задание 1.2. Сверка инвентаря серверов: CMDB vs Мониторинг](#задание-12-сверка-инвентаря-серверов-cmdb-vs-мониторинг)
   - [Задание 1.3. Анализ метрик подов Kubernetes](#задание-13-анализ-метрик-подов-kubernetes)
   - [Задание 1.4 (Со звездочкой). Слияние базового и окруженческого конфигов](#задание-14-со-звездочкой-слияние-базового-и-окруженческого-конфигов)

---

## 1. Шпаргалка по менеджеру проектов `uv`

**`uv`** — сверхбыстрый менеджер пакетов и проектов для Python (написан на Rust), заменяющий связку `pyenv` + `venv` + `pip` + `poetry` + `pipx`.

### Установка и проверка
* **Linux / macOS:**
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
* **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
* **Проверка и обновление:**
  ```bash
  uv --version
  uv self update
  ```

### Управление версиями Python и проектом
| Действие | Команда |
| :--- | :--- |
| Установить Python 3.12 | `uv python install 3.12` |
| Закрепить версию Python в проекте | `uv python pin 3.12` |
| Инициализировать новый проект (src-layout) | `uv init --package infra-monitor` |
| Добавить рабочую библиотеку | `uv add pyyaml` |
| Добавить библиотеку для разработки/тестов | `uv add --dev pytest ruff` |
| Удалить библиотеку | `uv remove pyyaml` |
| Развернуть окружение строго по `uv.lock` (CI/CD) | `uv sync --frozen` |
| Развернуть окружение без dev-зависимостей (Prod) | `uv sync --frozen --no-dev` |
| Запустить модуль внутри окружения проекта | `uv run python -m infra_monitor.main` |
| Запустить утилиту без установки в систему | `uvx ruff check .` |

> **Правило Git:** Файл `uv.lock` **обязательно** коммитится в репозиторий. Папка `.venv/` в репозиторий **не добавляется**.

---

## 2. Стартовый шаблон проекта `infra-monitor` (Шаг 1)

### Инициализация и структура проекта

Создайте проект со структурой `src-layout`:
```bash
uv init --package infra-monitor
cd infra-monitor
uv python pin 3.12
uv add --dev ruff
```

Структура директорий:
```text
infra-monitor/
├── .gitignore
├── .python-version
├── pyproject.toml
├── README.md
└── src/
    └── infra_monitor/
        ├── __init__.py
        └── main.py
```

---

### Конфигурация проекта (`pyproject.toml`, `.python-version`, `.gitignore`)

#### Файл `pyproject.toml`
> **Важно:** Секция `[build-system]` необходима для того, чтобы Python видел пакет `infra_monitor` из директории `src/` при запуске через `uv run python -m infra_monitor.main`.

```toml
[project]
name = "infra-monitor"
version = "0.1.0"
description = "Асинхронный сервис мониторинга инфраструктуры (учебный проект)"
readme = "README.md"
requires-python = ">=3.12"
dependencies = []

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[dependency-groups]
dev = [
    "ruff>=0.8.0",
]

[tool.ruff]
line-length = 88
target-version = "py312"
```

#### Файл `.python-version`
```text
3.12
```

#### Файл `.gitignore`
```gitignore
# Python & uv
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.ruff_cache/

# Локальные секреты и БД
.env
*.db
*.sqlite3
```

---

### Заготовка модуля `src/infra_monitor/main.py`

> **Важно:** На Занятии 1 код пишется линейно (без объявления функций `def`).

```python
"""
Занятие 1: Базовый синтаксис, условия, циклы и структуры данных.
Скрипт-прототип сервиса мониторинга.
"""

TARGETS = [
    {
        "name": "Auth API",
        "url": "https://example.com",
        "expected_status": 200,
        "timeout": 2.5,
        "enabled": True,
        "tags": ["prod", "backend", "critical"],
    },
    {
        "name": "Payment Gateway",
        "url": "https://example.com",
        "expected_status": 200,
        "timeout": 5.0,
        "enabled": True,
        "tags": ["prod", "finance", "critical"],
    },
    {
        "name": "Staging Frontend",
        "url": "https://example.com",
        "expected_status": 200,
        "timeout": 1.0,
        "enabled": False,
        "tags": ["stage", "frontend"],
    },
    {
        "name": "Broken Config Service",
        "url": "http://internal.service",
        "expected_status": 204,
        "timeout": -1.0,  # Ошибка в конфиге: отрицательный таймаут
        "enabled": True,
        "tags": ["prod", "internal"],
    },
]

print("=== Запуск прототипа Infra Monitor ===\n")

# TODO 1: Создайте список `active_targets`, куда попадут только словари
# с ключом "enabled" == True.
active_targets = []

print(f"Всего целей в конфиге: {len(TARGETS)}")
print(f"Активных целей: {len(active_targets)}\n")

# TODO 2: Соберите все уникальные теги из активных целей в множество `unique_tags`.
unique_tags = set()

print(f"Уникальные теги активных сервисов: {sorted(unique_tags)}\n")

# TODO 3: Пройдитесь циклом `for` по `active_targets`.
# - Если timeout <= 0, выведите предупреждение: "[WARN] Некорректный таймаут для <name>" и пропустите цель (continue).
# - Для валидных целей выведите: "[OK] Готов к проверке: <name> -> <url> (ожидаем код <expected_status>)"
for target in active_targets:
    pass
```

#### Команда для проверки работы
```bash
uv run python -m infra_monitor.main
```

---

## 3. Тренировочные задания к Занятию 1

### Задание 1.0 (Разминка). Генератор корпоративного логина
**Легенда:** При онбординге нового сотрудника в корпоративные системы (GitLab, Jira, VPN) скрипт автоматизации должен сформировать стандартизированную учетную запись на основе введенных имени и фамилии.

**Что нужно сделать:**
1. Предложите пользователю ввести имя и фамилию одной строкой через `input()` (например: `"иван петров"` или `"  аННа смирнова  "`).
2. Преобразуйте введенные данные к титульному регистру (`.strip().title()` — первые символы каждого слова в верхнем регистре, остальные в нижнем).
3. Разбейте строку по пробелу (`.split()`) и создайте логин на основе преобразованных данных: **четыре буквы фамилии** + **первая буква имени** в нижнем регистре (`.lower()`).
4. Выведите полученный результат строго в следующем формате: `Фамилия Имя: логин` (например: `Петров Иван: петри`).

---

### Задание 1.1. Парсинг access-логов Nginx и поиск ошибок `5xx`
**Входные данные:**
```python
RAW_LOGS = [
    '192.168.1.10 - - [21/Dec/2026:10:00:01] "GET /api/v1/users HTTP/1.1" 200 1024',
    '10.0.0.5 - - [21/Dec/2026:10:00:02] "POST /api/v1/login HTTP/1.1" 401 128',
    '192.168.1.15 - - [21/Dec/2026:10:00:03] "GET /api/v1/orders HTTP/1.1" 502 512',
    '192.168.1.10 - - [21/Dec/2026:10:00:04] "GET /api/v1/users HTTP/1.1" 200 1024',
    '10.0.0.8 - - [21/Dec/2026:10:00:05] "POST /api/v1/pay HTTP/1.1" 504 0',
    '192.168.1.15 - - [21/Dec/2026:10:00:06] "GET /api/v1/orders HTTP/1.1" 502 512',
]
```
**Что нужно сделать:**
1. Пройти циклом по `RAW_LOGS` и разбить каждую строку с помощью `.split()`.
2. Извлечь IP-адрес (первый элемент) и HTTP-статус (предпоследний элемент, привести к типу `int`).
3. Собрать словарь `status_counts`, где ключ — код ответа (например, `200`), а значение — сколько раз он встретился.
4. Собрать в множество `failed_ips` уникальные IP-адреса, получившие статус `>= 500`.

---

### Задание 1.2. Сверка инвентаря серверов: CMDB vs Мониторинг
**Входные данные:**
```python
cmdb_hosts = [
    "web-01.prod", "web-02.prod", "db-01.prod",
    "redis-01.prod", "worker-01.prod", "web-01.prod"
]

monitoring_hosts = [
    "web-01.prod", "db-01.prod", "old-cache-01.prod", "test-vm.stage"
]
```
**Что нужно сделать:**
1. Перевести оба списка в множества (`set`).
2. Найти хосты, которые есть в CMDB, но **отсутствуют** в мониторинге (`missing_in_mon`).
3. Найти хосты, которые есть в мониторинге, но **отсутствуют** в CMDB (`untracked_in_cmdb`).
4. Найти хосты, которые присутствуют в **обеих** системах (`synced_hosts`).

---

### Задание 1.3. Анализ метрик подов Kubernetes
**Входные данные:**
```python
POD_METRICS = [
    {"pod": "auth-7f8b9", "namespace": "prod", "cpu_pct": 45.2, "mem_mb": 512, "mem_limit_mb": 1024},
    {"pod": "billing-2c4d1", "namespace": "prod", "cpu_pct": 92.5, "mem_mb": 1950, "mem_limit_mb": 2048},
    {"pod": "analytics-9a1b2", "namespace": "stage", "cpu_pct": 88.0, "mem_mb": 3900, "mem_limit_mb": 4096},
    {"pod": "gateway-5e6f7", "namespace": "prod", "cpu_pct": 15.0, "mem_mb": 480, "mem_limit_mb": 512},
]
```
**Что нужно сделать:**
1. Обойти список `POD_METRICS`.
2. Игнорировать поды, у которых `namespace != "prod"` (использовать `continue`).
3. Вычислить процент занятой памяти: `(mem_mb / mem_limit_mb) * 100`.
4. Если `cpu_pct > 85` **ИЛИ** занято более `90%` памяти — вывести алерт:
   `[ALERT] prod/<pod>: CPU <cpu_pct>%, RAM <mem_pct:.1f>%`

---

### Задание 1.4 (Со звездочкой). Слияние базового и окруженческого конфигов
**Входные данные:**
```python
default_config = {
    "replicas": 1,
    "log_level": "DEBUG",
    "timeout": 5,
    "retries": 3,
}

prod_overrides = {
    "replicas": 4,
    "log_level": "WARNING",
}
```
**Что нужно сделать:**
1. Создать копию `default_config` в переменную `final_config` (метод `.copy()`).
2. Обновить `final_config` значениями из `prod_overrides`.
3. Сформировать список кортежей `changes` вида `(ключ, старое_значение, новое_значение)` только для тех параметров, которые изменились.
