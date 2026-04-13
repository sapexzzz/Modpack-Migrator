from pathlib import Path

from config import COPY_ONLY_FOLDERS, SCAN_FOLDERS, SUPPORTED_EXTENSIONS


def scan_pack(pack_dir: str | Path) -> dict[str, list[Path]]:
    """Scan the pack directory and return files grouped by category.

    Returns:
        {
            "mods": [Path, ...],
            "resourcepacks": [Path, ...],
            "shaderpacks": [Path, ...],
            "config": [Path, ...],   # all files, recursively
            ...                      # other COPY_ONLY_FOLDERS
        }
    """
    pack_path = Path(pack_dir)
    results: dict[str, list[Path]] = {key: [] for key in SCAN_FOLDERS}

    # API-identified folders (.jar / .zip only)
    for category, folder_name in SCAN_FOLDERS.items():
        folder = pack_path / folder_name
        if not folder.exists():
            continue
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.suffix.lower() in SUPPORTED_EXTENSIONS:
                results[category].append(file)

    # Copy-only folders (all files, recursive)
    for folder_name in COPY_ONLY_FOLDERS:
        folder = pack_path / folder_name
        if not folder.exists():
            continue
        files = sorted(f for f in folder.rglob("*") if f.is_file())
        if files:
            results[folder_name] = files

    return results
