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
