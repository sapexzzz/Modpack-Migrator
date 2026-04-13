# Modpack Migrator

A Python CLI tool for automatic migration of Minecraft modpacks to a new game version.

It scans your existing pack, identifies every file via the **Modrinth** and **CurseForge** APIs,
downloads the matching release for the target version, and copies config folders as-is.

---

## Features

- **Dual-API identification** — SHA-1 (Modrinth) → Murmur2 (CurseForge)
- **CurseForge fallback** — if a mod has no Modrinth release for the target version,
  the tool searches CurseForge by project name automatically
- **Dependency resolution** — required mod dependencies are downloaded recursively
- **Config folder copy** — `config`, `defaultconfigs`, `scripts`, `kubejs`,
  `patchouli_books` are copied verbatim, preserving sub-folder structure
- **Auto-detect loader** — deduced from the statistics of identified mods;
  override with `--loader`
- **Coloured terminal output** — phases, statuses and sources are colour-coded with ANSI
- **ASCII banner** — Unicode box-drawing block art on startup
- **Global file log** — written to `<output>/logs/migration_YYYYMMDD_HHMMSS.log`
  on every run, independent of `--save-report`
- **Optional JSON report** — machine-readable summary via `--save-report`

---

## Requirements

- Python 3.12+
- `requests >= 2.31.0`
- `tqdm >= 4.66.0`
- `python-dotenv >= 1.0.0`

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Configuration

Copy `.env.example` to `.env` and fill in your keys:

```ini
# Required for CurseForge fallback search (get your key at https://console.curseforge.com)
CURSEFORGE_API_KEY=your_key_here

# Optional tuning
REQUEST_DELAY=0.3        # seconds between API requests (default: 0.3)
MAX_RETRIES=3            # number of retries on request error (default: 3)
```

The tool works without a CurseForge key, but the fallback search will be disabled.

---

## Usage

```
python main.py <pack_path> <target_version> [options]
```

### Arguments

| Argument           | Description |
|--------------------|-------------|
| `PACK`             | Path to the source modpack directory |
| `VERSION`          | Target Minecraft version (e.g. `1.20.1`) |
| `-o`, `--output`   | Output directory (default: `<PACK>_migrated_<VERSION>`) |
| `-l`, `--loader`   | Mod loader: `fabric`, `forge`, `quilt`, `neoforge` (auto-detected if omitted) |
| `--save-report`    | Save a JSON report to the specified file |

### Examples

```bash
# Minimal — auto-detect loader, default output path
python main.py ~/minecraft/my_pack 1.20.1

# Specify loader and output directory
python main.py ~/minecraft/my_pack 1.21.1 --loader fabric --output ~/minecraft/new_pack

# Save a JSON report alongside migration
python main.py ~/minecraft/my_pack 1.20.1 --save-report migration_report.json
```

---

## Project structure

```
python_modpack_migration/
├── api/
│   ├── modrinth.py        # Modrinth REST client (SHA-1 lookup, versions)
│   └── curseforge.py      # CurseForge REST client (Murmur2, name search)
├── core/
│   ├── scanner.py         # Scans SCAN_FOLDERS and COPY_ONLY_FOLDERS
│   ├── downloader.py      # Downloads a file with nested tqdm progress
│   └── migrator.py        # Main migration pipeline
├── utils/
│   ├── colors.py          # ANSI colour codes + c() helper
│   ├── hashing.py         # SHA-1 and Murmur2 (CurseForge-spec) hashing
│   ├── file_logger.py     # Global file logger (setup / get / log_path)
│   └── logger.py          # MigrationLogger — records results + print_report()
├── config.py              # Constants, .env loading
├── main.py                # CLI entry point
├── requirements.txt
├── .env.example
├── CHANGELOG.md
└── CHANGELOG_RU.md
```

---

## How it works

1. **Scanning** — collects `.jar`/`.zip` files from `mods`, `resourcepacks`, `shaderpacks`,
   and all files recursively from `COPY_ONLY_FOLDERS`.
2. **Identification** — computes SHA-1 and Murmur2 hashes, queries Modrinth then CurseForge.
3. **Loader detection** — counts loader tags on identified mods; picks the majority.
4. **Downloading** — for each identified file, fetches the correct release for
   `(target_version, loader)`. Priority: Modrinth → CurseForge → CurseForge name search.
   - Resource/shader packs without a new version are copied unchanged.
   - Mods without a new version are recorded as *Not found*.
5. **Config copy** — files from `COPY_ONLY_FOLDERS` are copied to the output,
   preserving relative paths.
6. **Report** — coloured summary printed to the terminal; optional JSON report saved to disk.

---

## API key links

- **CurseForge** — <https://console.curseforge.com>
- **Modrinth** — no key required (public API)

---

## License

MIT
