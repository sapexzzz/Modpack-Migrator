# CHANGELOG

All notable changes to this project are documented here.

---

## [1.2] — 2026-04-13

### Added
- **Config-folder scanning and copying** (`config.py`, `core/scanner.py`, `core/migrator.py`)
  - New constant `COPY_ONLY_FOLDERS` in `config.py`: `config`, `defaultconfigs`,
    `scripts`, `kubejs`, `patchouli_books`.
  - Files in these folders are scanned recursively (`rglob("*")`), without extension filtering.
  - A dedicated **"🗂 COPYING CONFIGS"** phase with its own progress bar was added to `migrator.py`.
  - Sub-folder structure is preserved (path relative to the pack root).
  - Copied configs appear in the report with the `copied` status.

### Fixed
- **Static progress bar** (`core/migrator.py`)
  - Added the `_pfix(name)` helper — trims the filename to `_POSTFIX_WIDTH=46` characters
    and pads it to a fixed width with `ljust`.
  - All three progress bars (identification, download, configs) now use `ncols=100`
    instead of `dynamic_ncols=True`, completely eliminating bar jumping.

---

## [1.1] — 2026-04-13

### Added
- **CurseForge name-based fallback** (`api/curseforge.py`, `core/migrator.py`)
  - When a mod is identified via Modrinth but has no release for the target version there,
    the script automatically searches for it on CurseForge by project name.
  - Functions: `cf.search_mods()`, `migrator._find_on_curseforge_by_name()`.
  - Tagged as `[CURSEFORGE ↩ fallback]` in the log.

- **Global file log** (`utils/file_logger.py`)
  - A `<output>/logs/migration_YYYYMMDD_HHMMSS.log` file is created on every run.
  - Records: identification, API requests, downloads, errors, dependencies.
  - Completely independent of `--save-report` (JSON report).
  - Log path is shown in the banner and at the end of the run.

- **Coloured output** (`utils/colors.py`, all modules)
  - New `utils/colors.py` module — ANSI codes with no external dependencies.
  - Each phase (scanning, identification, downloading, report) is colour-coded.
  - Mod source: green `[MODRINTH]`, yellow `[CURSEFORGE]`.
  - Statuses: ✅ green, ❌ red, 📦 blue, ➕ magenta.

- **ASCII banner** (`main.py`)
  - The header was replaced with Unicode box-drawing block art.
  - `MODPACK` in bright green, `MIGRATOR` in bright cyan.

- **Console clear on startup** (`main.py`)
  - `\033[H\033[2J` (equivalent to `clear`) is printed before the banner.

### Changed
- `utils/logger.py` — `print_report()` fully rewritten with colour support.
- `main.py` — the file log is initialised before the banner is printed;
  the CurseForge warning is now colour-coded and reports the key status.
- `core/migrator.py` — all `print()` calls replaced with colour-aware `tqdm.write()`;
  `flog.get()` calls added throughout the execution flow.

---

## [1.0] — 2026-04-13

### Initial release

- **Scanning** of `mods`, `resourcepacks`, `shaderpacks` folders by `.jar`/`.zip` extension.
- **File identification**:
  - Modrinth — SHA-1 hash via `/api/v2/version_file/{hash}`.
  - CurseForge — Murmur2 hash (bytes 9/10/13/32 filtered) via `/fingerprints`.
- **Update lookup**:
  - Modrinth first, then CurseForge (using the `project_id` from identification).
  - Strict matching on loader and target Minecraft version.
- **Download** with nested tqdm progress (overall + current file).
- **Auto-detect loader** from the statistics of identified files.
- **Dependencies**: recursive download of required Modrinth dependencies
  with cycle protection via `_visited`.
- **Edge-case handling**:
  - Resource/shader packs without a found version are copied unchanged.
  - Mods without a found version are recorded under "Not found".
- **Report**: Updated / Copied / New dependencies / Not found.
- **CLI** (`main.py`): arguments `source`, `target_version`, `--output`, `--loader`, `--save-report`.
- **Configuration** via `.env` (`CURSEFORGE_API_KEY`, `REQUEST_DELAY`, `MAX_RETRIES`).
- Structure: `api/`, `core/`, `utils/`, `config.py`, `main.py`.


---

## [1.2] — 2026-04-13

### Добавлено
- **Сканирование и копирование config-папок** (`config.py`, `core/scanner.py`, `core/migrator.py`)
  - Новая константа `COPY_ONLY_FOLDERS` в `config.py`: `config`, `defaultconfigs`,
    `scripts`, `kubejs`, `patchouli_books`.
  - Файлы из этих папок сканируются рекурсивно (`rglob("*")`), без фильтрации по расширению.
  - В `migrator.py` добавлена отдельная фаза **«📂 КОПИРОВАНИЕ КОНФИГОВ»** со своим прогрессбаром.
  - Структура подпапок сохраняется (путь относительно корня сборки).
  - Конфиги попадают в отчёт со статусом `copied`.

### Исправлено
- **Статичный прогрессбар** (`core/migrator.py`)
  - Добавлена функция `_pfix(name)` — обрезает имя до `_POSTFIX_WIDTH=46` символов
    и дополняет пробелами до фиксированной ширины (`ljust`).
  - Все три прогрессбара (идентификация, загрузка, конфиги) используют `ncols=100`
    вместо `dynamic_ncols=True`, что полностью устраняет дёрганье полоски.

---

## [1.1] — 2026-04-13

### Добавлено
- **CurseForge fallback по имени** (`api/curseforge.py`, `core/migrator.py`)
  - Если мод найден через Modrinth, но для целевой версии на Modrinth нет релиза,
    скрипт автоматически ищет его на CurseForge по названию проекта.
  - Функции: `cf.search_mods()`, `migrator._find_on_curseforge_by_name()`.
  - В логе помечается тегом `[CURSEFORGE ↩ fallback]`.

- **Глобальный файловый лог** (`utils/file_logger.py`)
  - При каждом запуске создаётся `<output>/logs/migration_YYYYMMDD_HHMMSS.log`.
  - Записывает: идентификацию, API-запросы, загрузки, ошибки, зависимости.
  - Полностью независим от `--save-report` (JSON-отчёт).
  - Путь к логу отображается в баннере и в конце работы.

- **Цветной вывод** (`utils/colors.py`, все модули)
  - Новый модуль `utils/colors.py` — ANSI-коды без внешних зависимостей.
  - Каждый этап (сканирование, идентификация, загрузка, отчёт) оформлен цветом.
  - Источник мода: зелёный `[MODRINTH]`, жёлтый `[CURSEFORGE]`.
  - Статусы: ✅ зелёный, ❌ красный, 📦 синий, ➕ пурпурный.

- **ASCII-баннер** (`main.py`)
  - Заголовок заменён на блок-арт из Unicode box-drawing символов.
  - `MODPACK` — ярко-зелёным, `MIGRATOR` — ярко-голубым.

- **Очистка консоли при запуске** (`main.py`)
  - Перед баннером выполняется `\033[H\033[2J` (аналог `clear`).

### Изменено
- `utils/logger.py` — `print_report()` полностью переписан с использованием цветов.
- `main.py` — инициализация файлового лога происходит до вывода баннера;
  CurseForge-предупреждение теперь цветное и информирует о статусе ключа.
- `core/migrator.py` — все `print()` заменены на `tqdm.write()` с цветом;
  добавлены вызовы `flog.get()` по всему потоку выполнения.

---

## [1.0] — 2026-04-13

### Начальная версия

- **Сканирование** папок `mods`, `resourcepacks`, `shaderpacks` по расширениям `.jar`/`.zip`.
- **Идентификация** файлов:
  - Modrinth — SHA-1 хеш через `/api/v2/version_file/{hash}`.
  - CurseForge — Murmur2 хеш (с фильтрацией байт 9/10/13/32) через `/fingerprints`.
- **Поиск обновлений**:
  - Сначала Modrinth, затем CurseForge (по project_id из идентификации).
  - Строгое соответствие загрузчику и целевой версии Minecraft.
- **Загрузка** с двойным tqdm-прогрессом (общий + текущий файл).
- **Авто-определение загрузчика** по статистике идентифицированных файлов.
- **Зависимости**: рекурсивная загрузка обязательных зависимостей Modrinth
  с защитой от циклических ссылок через `_visited`.
- **Обработка исключений**:
  - Ресурс/шейдер паки без найденной версии — копируются без изменений.
  - Моды без версии — записываются в "Не найдено".
- **Отчёт**: Обновлено / Скопировано / Зависимости / Не найдено.
- **CLI** (`main.py`): аргументы `source`, `target_version`, `--output`, `--loader`, `--save-report`.
- **Конфигурация** через `.env` (`CURSEFORGE_API_KEY`, `REQUEST_DELAY`, `MAX_RETRIES`).
- Структура: `api/`, `core/`, `utils/`, `config.py`, `main.py`.


Все значимые изменения в проекте документируются здесь.

---

## [1.1] — 2026-04-13

### Добавлено
- **CurseForge fallback по имени** (`api/curseforge.py`, `core/migrator.py`)
  - Если мод найден через Modrinth, но для целевой версии на Modrinth нет релиза,
    скрипт автоматически ищет его на CurseForge по названию проекта.
  - Функции: `cf.search_mods()`, `migrator._find_on_curseforge_by_name()`.
  - В логе помечается тегом `[CURSEFORGE ↩ fallback]`.

- **Глобальный файловый лог** (`utils/file_logger.py`)
  - При каждом запуске создаётся `<output>/logs/migration_YYYYMMDD_HHMMSS.log`.
  - Записывает: идентификацию, API-запросы, загрузки, ошибки, зависимости.
  - Полностью независим от `--save-report` (JSON-отчёт).
  - Путь к логу отображается в баннере и в конце работы.

- **Цветной вывод** (`utils/colors.py`, все модули)
  - Новый модуль `utils/colors.py` — ANSI-коды без внешних зависимостей.
  - Каждый этап (сканирование, идентификация, загрузка, отчёт) оформлен цветом.
  - Источник мода: зелёный `[MODRINTH]`, жёлтый `[CURSEFORGE]`.
  - Статусы: ✅ зелёный, ❌ красный, 📦 синий, ➕ пурпурный.

- **ASCII-баннер** (`main.py`)
  - Заголовок заменён на блок-арт из Unicode box-drawing символов.
  - `MODPACK` — ярко-зелёным, `MIGRATOR` — ярко-голубым.

- **Очистка консоли при запуске** (`main.py`)
  - Перед баннером выполняется `\033[H\033[2J` (аналог `clear`).

### Изменено
- `utils/logger.py` — `print_report()` полностью переписан с использованием цветов.
- `main.py` — инициализация файлового лога происходит до вывода баннера;
  CurseForge-предупреждение теперь цветное и информирует о статусе ключа.
- `core/migrator.py` — все `print()` заменены на `tqdm.write()` с цветом;
  добавлены вызовы `flog.get()` по всему потоку выполнения.

---

## [1.0] — 2026-04-13

### Начальная версия

- **Сканирование** папок `mods`, `resourcepacks`, `shaderpacks` по расширениям `.jar`/`.zip`.
- **Идентификация** файлов:
  - Modrinth — SHA-1 хеш через `/api/v2/version_file/{hash}`.
  - CurseForge — Murmur2 хеш (с фильтрацией байт 9/10/13/32) через `/fingerprints`.
- **Поиск обновлений**:
  - Сначала Modrinth, затем CurseForge (по project_id из идентификации).
  - Строгое соответствие загрузчику и целевой версии Minecraft.
- **Загрузка** с двойным tqdm-прогрессом (общий + текущий файл).
- **Авто-определение загрузчика** по статистике идентифицированных файлов.
- **Зависимости**: рекурсивная загрузка обязательных зависимостей Modrinth
  с защитой от циклических ссылок через `_visited`.
- **Обработка исключений**:
  - Ресурс/шейдер паки без найденной версии — копируются без изменений.
  - Моды без версии — записываются в "Не найдено".
- **Отчёт**: Обновлено / Скопировано / Зависимости / Не найдено.
- **CLI** (`main.py`): аргументы `source`, `target_version`, `--output`, `--loader`, `--save-report`.
- **Конфигурация** через `.env` (`CURSEFORGE_API_KEY`, `REQUEST_DELAY`, `MAX_RETRIES`).
- Структура: `api/`, `core/`, `utils/`, `config.py`, `main.py`.
