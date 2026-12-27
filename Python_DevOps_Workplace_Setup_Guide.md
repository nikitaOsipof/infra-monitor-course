# Инструкция по подготовке рабочего места: Python для DevOps-инженеров

Документ предназначен для **слушателей** и **преподавателя** программы ДПО. Выполните настройку заранее (за 1–2 дня до старта Занятия 1), чтобы на первом занятии сразу перейти к практике.

---

## Часть 1. Подготовка рабочего места слушателя

### 1. Системные требования
* **ОС:** Windows 10/11 (рекомендуется WSL2 Ubuntu 22.04/24.04), Linux (Ubuntu 22.04+, Debian, Fedora) или macOS 12+.
* **Ресурсы:** от 8 ГБ ОЗУ (рекомендуется 16 ГБ для одновременной работы IDE и Docker-контейнеров) и 10 ГБ свободного места на диске.
* **Доступ в сеть:** доступ к GitHub (или корпоративному Git-серверу курса), PyPI (`pypi.org`) и Docker Hub (`hub.docker.com`).

---

### 2. Установка базового ПО

#### Шаг 1. Система контроля версий `Git`
* **Linux (Ubuntu/Debian):**
  ```bash
  sudo apt update && sudo apt install -y git
  ```
* **macOS:**
  ```bash
  xcode-select --install
  ```
* **Windows:** скачайте и установите [Git for Windows](https://git-scm.com/download/win) (оставьте настройки по умолчанию) либо установите внутри WSL2.

Настройте имя и email (если еще не настроены):
```bash
git config --global user.name "Ваше Имя"
git config --global user.email "you@example.com"
```

---

#### Шаг 2. Менеджер пакетов и проектов `uv` + Python 3.12
На курсе мы не используем устаревшие `pip` и `virtualenv` вручную — все проекты, зависимости и версии Python управляются через **`uv`**.

* **Linux / macOS / WSL2:**
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
  *(После установки перезапустите терминал или выполните `source $HOME/.local/bin/env`).*

* **Windows (PowerShell):**
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

* **Предзагрузка интерпретатора Python 3.12:**
  ```bash
  uv python install 3.12
  ```

---

#### Шаг 3. Редактор кода (IDE) и AI-ассистент `GigaCode`
На курсе используется **JetBrains PyCharm** (версия **Community Edition** — полностью бесплатная, либо Professional) с установленным плагином **GigaCode**.

1. Скачайте и установите **PyCharm** с официального сайта JetBrains.
2. Откройте настройки плагинов: **Settings / Preferences** -> **Plugins** -> **Marketplace**.
3. Найдите и установите плагин **GigaCode**, перезапустите IDE и пройдите авторизацию.
4. **Важно:** Не устанавливайте встроенный *JetBrains AI Assistant* (кнопка *Install Plugin* на боковой панели) — он недоступен в РФ и конфликтует с горячими клавишами GigaCode. Иконку *AI Assistant* можно скрыть (правый клик -> **Hide**). Подробная инструкция находится в файле `Python_DevOps_GigaCode_PyCharm_Guide-v2.md`.
5. *(Альтернатива для привыкших к VS Code)*: допускается использование VS Code с расширениями **Python** (`ms-python.python`) и **Ruff** (`charliermarsh.ruff`).

---

#### Шаг 4. Docker и Docker Compose (понадобятся с Занятия 4 и на Занятии 8)
* **Linux (Ubuntu):** установите Docker Engine и плагин `docker-compose-plugin` по официальной инструкции Docker и добавьте своего пользователя в группу `docker`:
  ```bash
  sudo usermod -aG docker $USER
  newgrp docker
  ```
* **Windows / macOS:** установите **Docker Desktop** (для Windows убедитесь, что в настройках включен бэкенд **WSL 2**).

---

### 3. Создание учебного репозитория и чек-лист самопроверки

Перед началом Занятия 1:
1. Откройте ссылку на **репозиторий-шаблон преподавателя** на GitHub.
2. Нажмите зеленую кнопку **Use this template** -> **Create a new repository**, **обязательно** поставив галочку **Include all branches** (чтобы скопировались все ветки `lesson-01` .. `lesson-08`).
3. Склонируйте **свой** личный репозиторий и создайте рабочую ветку первого дня:
   ```bash
   git clone <URL_ВАШЕГО_РЕПОЗИТОРИЯ> infra-monitor
   cd infra-monitor
   git switch lesson-01
   git switch -c my-lesson-01
   uv sync
   ```

Выполните в терминале следующие команды и убедитесь, что все 4 пункта проходят без ошибок:

```bash
# 1. Проверка Git и веток шаблона (должны отобразиться remotes/origin/lesson-01 .. lesson-08)
git branch -a

# 2. Проверка uv и Python 3.12
uv --version && uv run python --version

# 3. Проверка Docker
docker --version && docker compose version

# 4. Проверка запуска стартового скрипта Занятия 1
uv run python -m infra_monitor.main
```

---

## Часть 2. Подготовка стенда преподавателя

### 1. Организация мастер-репозитория (Template Repository)
На курсе используется модель **Template Repository** с открытыми стартовыми ветками и без публикации эталонных решений в Git:

* **Ветка `main`:** корневой `README.md` с навигацией и справочные руководства (`Python_DevOps_Workplace_Setup_Guide-v2.md`, `Python_DevOps_Git_Cheatsheet-v3.md`, `Python_DevOps_GigaCode_PyCharm_Guide-v2.md`).
* **Ветки `lesson-01` .. `lesson-08`:** стартовые каркасы кода сквозного проекта `infra-monitor` (с секциями `TODO`), зафиксированный `uv.lock` и соответствующая рабочая тетрадь студента.
* **Эталонные решения и ключи тестов** в Git не публикуются — преподаватель хранит их локально и демонстрирует на экране вживую во время разбора.

### 2. Локальный стенд для автономных демонстраций (без интернета)
На Занятиях 4–8 проект `infra-monitor` выполняет реальные HTTP-запросы, тестирует таймауты, отправляет JSON-вебхуки и пишет данные в PostgreSQL. Чтобы демонстрации не зависели от внешних сервисов (`httpbin.org` и др.), поднимите на машине преподавателя локальные контейнеры:

```bash
# 1. Локальный аналог httpbin (эндпоинты /status/200, /status/503, /delay/5)
docker run -d --name course-httpbin -p 8080:80 kennethreitz/httpbin

# 2. Локальный приемник HTTP Webhook (печатает входящие POST-запросы в логи контейнера)
docker run -d --name course-webhook -p 8090:8080 mendhak/http-https-echo:35
```

* Для проверки вебхуков на Занятиях 7–8 укажите в `.env`:
  ```env
  MONITOR_WEBHOOK_URL="http://localhost:8090/alert"
  ```
* Посмотреть принятые алерты можно командой:
  ```bash
  docker logs -f course-webhook
  ```

### 3. Предварительное кэширование образов Docker (перед Занятием 8)
Чтобы на финальном занятии группа не ждала скачивания базовых образов при слабом Wi-Fi в аудитории, заранее выкачайте их на локальный стенд:
```bash
docker pull ghcr.io/astral-sh/uv:python3.12-bookworm-slim
docker pull python:3.12-slim-bookworm
docker pull postgres:16-alpine
```
