"""Core logic for Minecraft modpack migration."""

import shutil
from collections import Counter
from pathlib import Path
from typing import Optional

from tqdm import tqdm

import api.curseforge as cf
import api.modrinth as mr
import utils.file_logger as flog
from config import COPY_ONLY_FOLDERS, SCAN_FOLDERS
from core.downloader import download_file
from core.scanner import scan_pack
from utils.colors import (
    BLUE, DIM, GREEN, MAGENTA, RESET, YELLOW,
    BRIGHT_CYAN, BRIGHT_GREEN, BRIGHT_MAGENTA, BRIGHT_RED,
    BRIGHT_WHITE, BRIGHT_YELLOW, c,
)
from utils.hashing import murmur2_hash, sha1_hash
from utils.logger import MigrationLogger

# Fixed width for the filename field in tqdm postfix (keeps the bar from jumping)
_POSTFIX_WIDTH = 46


def _pfix(name: str) -> str:
    """Trim and pad to fixed width, then colorize."""
    return c(DIM, name[:_POSTFIX_WIDTH].ljust(_POSTFIX_WIDTH))


# ---------------------------------------------------------------------------
# Loader detection
# ---------------------------------------------------------------------------

def detect_loader(identified: list[dict]) -> str:
    """Determine the primary mod loader from identified mods."""
    counts: Counter = Counter()
    for info in identified:
        if info and info.get("source") == "modrinth":
            for loader in info.get("loaders", []):
                if loader in ("fabric", "forge", "quilt", "neoforge"):
                    counts[loader] += 1
    return counts.most_common(1)[0][0] if counts else "fabric"


# ---------------------------------------------------------------------------
# File identification
# ---------------------------------------------------------------------------

def identify_file(filepath: Path) -> Optional[dict]:
    """Try to identify a file via Modrinth, then CurseForge."""
    log = flog.get()

    # 1. Modrinth (SHA-1)
    sha1 = sha1_hash(filepath)
    info = mr.get_version_by_hash(sha1)
    if info:
        log.info(
            f"[ID:MODRINTH] {filepath.name} -> project={info.get('project_id')} "
            f"version={info.get('version_number', '?')}"
        )
        return {
            "source": "modrinth",
            "project_id": info.get("project_id"),
            "version_id": info.get("id"),
            "version_number": info.get("version_number", ""),
            "name": info.get("name", filepath.name),
            "loaders": info.get("loaders", []),
            "game_versions": info.get("game_versions", []),
        }

    # 2. CurseForge (Murmur2)
    murmur = murmur2_hash(filepath)
    match = cf.get_file_by_fingerprint(murmur)
    if match:
        file_data = match.get("file", {})
        log.info(
            f"[ID:CURSEFORGE] {filepath.name} -> modId={file_data.get('modId')} "
            f"file={file_data.get('fileName', '?')}"
        )
        return {
            "source": "curseforge",
            "project_id": file_data.get("modId"),
            "file_id": file_data.get("id"),
            "version_number": file_data.get("displayName", ""),
            "name": file_data.get("fileName", filepath.name),
            "game_versions": file_data.get("gameVersions", []),
            "loaders": [],
        }

    log.warning(f"[ID:UNKNOWN] {filepath.name} — not identified")
    return None


# ---------------------------------------------------------------------------
# Finding the updated version
# ---------------------------------------------------------------------------

def _find_on_modrinth(project_id: str, target_version: str, loader: str) -> Optional[dict]:
    versions = mr.get_project_versions(project_id, target_version, loader)
    if not versions:
        return None
    v = versions[0]
    primary = next((f for f in v.get("files", []) if f.get("primary")), None)
    if not primary:
        primary = v.get("files", [{}])[0] if v.get("files") else None
    if not primary or not primary.get("url"):
        return None
    return {
        "source": "modrinth",
        "project_id": project_id,
        "version_id": v["id"],
        "version_number": v.get("version_number", ""),
        "filename": primary["filename"],
        "url": primary["url"],
        "dependencies": v.get("dependencies", []),
    }


def _find_on_curseforge(project_id: int, target_version: str, loader: str) -> Optional[dict]:
    files = cf.get_mod_files(project_id, target_version, loader)
    if not files:
        return None
    file_data = files[0]
    download_url = file_data.get("downloadUrl")
    filename = file_data.get("fileName", "")
    if not download_url:
        if not filename:
            return None
        download_url = cf.build_download_url(file_data["id"], filename)
    return {
        "source": "curseforge",
        "project_id": project_id,
        "file_id": file_data["id"],
        "version_number": file_data.get("displayName", ""),
        "filename": filename,
        "url": download_url,
        "dependencies": [],
    }


def _find_on_curseforge_by_name(
    name: str, target_version: str, loader: str
) -> Optional[dict]:
    """Fallback search on CurseForge by mod name.

    Used when a mod is known via Modrinth but no release for the target
    version was found there.  Searches by popularity and takes the first hit.
    """
    log = flog.get()
    mods = cf.search_mods(name, target_version, loader)
    if not mods:
        log.warning(f"[CF:SEARCH] '{name}' — nothing found on CurseForge")
        return None
    mod_id = mods[0]["id"]
    log.info(f"[CF:SEARCH] '{name}' -> modId={mod_id} ({mods[0].get('name', '?')})")
    return _find_on_curseforge(mod_id, target_version, loader)


def find_updated(
    identity: dict, target_version: str, loader: str
) -> Optional[dict]:
    """Find the updated version of a file.

    Priority: Modrinth → CurseForge (direct ID) → CurseForge (name search).
    """
    log = flog.get()
    source = identity.get("source")
    project_id = identity.get("project_id")

    if not project_id:
        return None

    if source == "modrinth":
        result = _find_on_modrinth(str(project_id), target_version, loader)
        if result:
            log.info(
                f"[FOUND:MODRINTH] project={project_id} -> {result['filename']} "
                f"({result['version_number']})"
            )
            return result

        # Fallback: search on CurseForge by project name
        if cf.is_available():
            proj_info = mr.get_project_info(str(project_id))
            if proj_info:
                mod_name = proj_info.get("title", "")
                if mod_name:
                    log.info(
                        f"[FALLBACK] Modrinth found nothing for '{mod_name}' "
                        f"({target_version}/{loader}) — trying CurseForge..."
                    )
                    result = _find_on_curseforge_by_name(mod_name, target_version, loader)
                    if result:
                        log.info(
                            f"[FOUND:CF-FALLBACK] '{mod_name}' -> {result['filename']} "
                            f"({result['version_number']})"
                        )
                        result["_via_fallback"] = True
                        return result

        log.warning(
            f"[NOT FOUND] project={project_id} — no release "
            f"for {target_version}/{loader} on Modrinth or CurseForge"
        )
        return None

    if source == "curseforge":
        result = _find_on_curseforge(int(project_id), target_version, loader)
        if result:
            log.info(
                f"[FOUND:CURSEFORGE] project={project_id} -> {result['filename']} "
                f"({result['version_number']})"
            )
            return result
        log.warning(
            f"[NOT FOUND] CF project={project_id} — no release for {target_version}/{loader}"
        )
        return None

    return None


# ---------------------------------------------------------------------------
# Source label for console output
# ---------------------------------------------------------------------------

def _source_tag(source: str, via_fallback: bool = False) -> str:
    if source == "modrinth":
        return c(BRIGHT_GREEN, "[MODRINTH]")
    if via_fallback:
        return c(BRIGHT_YELLOW, "[CURSEFORGE ↩ fallback]")
    return c(BRIGHT_YELLOW, "[CURSEFORGE]")


# ---------------------------------------------------------------------------
# Dependency resolution
# ---------------------------------------------------------------------------

def resolve_dependencies(
    version_info: dict,
    known_project_ids: set,
    target_version: str,
    loader: str,
    dest_dir: Path,
    migration_logger: MigrationLogger,
    outer_bar: tqdm = None,
    _visited: set = None,
) -> None:
    """Recursively download required dependencies not present in the pack."""
    log = flog.get()
    if _visited is None:
        _visited = set()

    for dep in version_info.get("dependencies", []):
        if dep.get("dependency_type") != "required":
            continue
        dep_project_id = dep.get("project_id")
        if not dep_project_id or dep_project_id in known_project_ids or dep_project_id in _visited:
            continue

        _visited.add(dep_project_id)

        dep_identity = {"source": "modrinth", "project_id": dep_project_id}
        dep_result = find_updated(dep_identity, target_version, loader)
        if not dep_result:
            continue

        proj_info = mr.get_project_info(dep_project_id)
        dep_name = proj_info.get("title", dep_project_id) if proj_info else dep_project_id
        filename = dep_result["filename"]

        try:
            tag = _source_tag(dep_result["source"])
            tqdm.write(
                f"  {c(BRIGHT_MAGENTA, '➕ Dependency')}  {tag}  "
                f"{c(BRIGHT_WHITE, dep_name)}  "
                f"{c(DIM, dep_result['version_number'])}"
            )
            log.info(f"[DEPENDENCY] {dep_name} -> {filename} ({dep_result['url']})")
            download_file(dep_result["url"], dest_dir, filename, outer_bar)
            log.info(f"[DEPENDENCY:OK] {filename}")
            migration_logger.log_dependency(
                dep_name, dep_result["source"], dep_result["version_number"]
            )
            known_project_ids.add(dep_project_id)
            resolve_dependencies(
                dep_result, known_project_ids, target_version, loader,
                dest_dir, migration_logger, outer_bar, _visited,
            )
        except Exception as exc:
            log.error(f"[DEPENDENCY:FAIL] {dep_name}: {exc}")


# ---------------------------------------------------------------------------
# Main migration function
# ---------------------------------------------------------------------------

def migrate(
    source_dir: str | Path,
    target_version: str,
    output_dir: str | Path,
    loader: Optional[str] = None,
) -> MigrationLogger:
    """Run the modpack migration."""
    log = flog.get()
    source_path = Path(source_dir)
    output_path = Path(output_dir)
    migration_logger = MigrationLogger()

    # --- 1. Scanning ---
    tqdm.write(
        f"\n{c(BRIGHT_CYAN, '━' * 60)}"
        f"\n{c(BRIGHT_CYAN, '  📂  SCANNING')}"
        f"\n{c(BRIGHT_CYAN, '━' * 60)}"
        f"\n  {c(DIM, str(source_path))}"
    )
    log.info(f"=== Migration started: {source_path} -> {target_version} ===")

    files_by_category = scan_pack(source_path)

    # Files to identify via API
    api_cats = set(SCAN_FOLDERS.keys())   # mods, resourcepacks, shaderpacks
    copy_cats = [c_ for c_ in files_by_category if c_ not in api_cats]

    all_files = [
        (cat, f)
        for cat in api_cats
        for f in files_by_category.get(cat, [])
    ]
    copy_files = [
        (cat, f)
        for cat in copy_cats
        for f in files_by_category[cat]
    ]
    total = len(all_files)
    total_copy = len(copy_files)

    if total == 0 and total_copy == 0:
        tqdm.write(c(BRIGHT_RED, "  No files found. Check the source pack path."))
        log.warning("No files found.")
        return migration_logger

    n_mods = len(files_by_category.get("mods", []))
    n_rp   = len(files_by_category.get("resourcepacks", []))
    n_sh   = len(files_by_category.get("shaderpacks", []))
    copy_by_folder = {cat: len(files_by_category[cat]) for cat in copy_cats}
    copy_summary = "  ".join(
        f"{c(YELLOW, cat + ':')} {cnt}"
        for cat, cnt in copy_by_folder.items()
    )
    tqdm.write(
        f"  {c(BRIGHT_WHITE, 'Total:')} {c(BRIGHT_CYAN, str(total + total_copy))} files  "
        f"│  {c(GREEN, '⬜ Mods:')} {n_mods}  "
        f"│  {c(BLUE, '🖼  Resource packs:')} {n_rp}  "
        f"│  {c(MAGENTA, '🌌 Shaders:')} {n_sh}"
        + (f"  │  {copy_summary}" if copy_summary else "")
    )
    log.info(
        f"Found: {total + total_copy} files "
        f"(mods={n_mods}, resource-packs={n_rp}, shaders={n_sh}, "
        + ", ".join(f"{cat}={cnt}" for cat, cnt in copy_by_folder.items()) + ")"
    )

    # --- 2. Identification ---
    tqdm.write(
        f"\n{c(BRIGHT_CYAN, '━' * 60)}"
        f"\n{c(BRIGHT_CYAN, '  🔍  IDENTIFICATION')}"
        f"\n{c(BRIGHT_CYAN, '━' * 60)}"
    )
    identities: dict[Path, Optional[dict]] = {}
    known_project_ids: set = set()

    with tqdm(
        total=total,
        desc=f"  {c(BRIGHT_WHITE, 'Hashing')}",
        unit="file",
        dynamic_ncols=False,
        ncols=150,
    ) as pbar:
        for cat, filepath in all_files:
            pbar.set_postfix_str(_pfix(filepath.name), refresh=True)
            identity = identify_file(filepath)
            identities[filepath] = identity
            if identity and identity.get("project_id"):
                known_project_ids.add(str(identity["project_id"]))
            pbar.update(1)

    identified_count = sum(1 for v in identities.values() if v is not None)
    tqdm.write(
        f"  {c(BRIGHT_WHITE, 'Identified:')} "
        f"{c(BRIGHT_GREEN, str(identified_count))}{c(DIM, f'/{total}')}"
    )
    log.info(f"Identified: {identified_count}/{total}")

    # --- 3. Loader detection ---
    if loader is None:
        loader = detect_loader(list(identities.values()))
        tqdm.write(
            f"  {c(BRIGHT_WHITE, 'Loader:')} "
            f"{c(BRIGHT_YELLOW, loader)} {c(DIM, '(auto-detected)')}"
        )
    else:
        tqdm.write(f"  {c(BRIGHT_WHITE, 'Loader:')} {c(BRIGHT_YELLOW, loader)}")
    log.info(f"Loader: {loader}")

    # Source version
    source_versions: Counter = Counter()
    for identity in identities.values():
        if identity:
            for gv in identity.get("game_versions", []):
                source_versions[gv] += 1
    source_version = source_versions.most_common(1)[0][0] if source_versions else "?"

    # --- 4. Download ---
    tqdm.write(
        f"\n{c(BRIGHT_CYAN, '━' * 60)}"
        f"\n{c(BRIGHT_CYAN, '  ⬇   DOWNLOADING')}  "
        f"{c(BRIGHT_WHITE, source_version)} {c(DIM, '→')} {c(BRIGHT_YELLOW, target_version)}"
        f"\n{c(BRIGHT_CYAN, '━' * 60)}\n"
    )
    log.info(f"Downloading: {source_version} -> {target_version} [{loader}]")

    with tqdm(
        total=total,
        desc=f"  {c(BRIGHT_WHITE, 'Progress')}",
        unit="file",
        dynamic_ncols=False,
        ncols=100,
    ) as pbar:
        for cat, filepath in all_files:
            pbar.set_postfix_str(_pfix(filepath.name), refresh=True)
            dest_dir = output_path / cat
            identity = identities.get(filepath)

            # File could not be identified
            if not identity:
                if cat in ("resourcepacks", "shaderpacks"):
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(filepath, dest_dir / filepath.name)
                    tqdm.write(
                        f"  {c(BLUE, '📦 Copied')}  "
                        f"{c(DIM, '(unidentified)')}  "
                        f"{c(BRIGHT_WHITE, filepath.name)}"
                    )
                    log.info(f"[COPY] {filepath.name}")
                    migration_logger.log_copied(filepath.name)
                else:
                    tqdm.write(
                        f"  {c(BRIGHT_RED, '❌ Skipped')}  "
                        f"{c(DIM, '(unidentified)')}  "
                        f"{c(BRIGHT_WHITE, filepath.name)}"
                    )
                    log.warning(f"[SKIP] {filepath.name} — could not be identified")
                    migration_logger.log_not_found(filepath.name, "could not be identified")
                pbar.update(1)
                continue

            # Look up updated version
            result = find_updated(identity, target_version, loader)

            if result:
                via_fallback = result.pop("_via_fallback", False)
                tag = _source_tag(result["source"], via_fallback)
                display_name = identity.get("name", filepath.name)

                tqdm.write(
                    f"\n  {c(BRIGHT_GREEN, '⬇  Downloading')}  {tag}  "
                    f"{c(BRIGHT_WHITE, display_name[:45])}  "
                    f"{c(DIM, result['version_number'])}"
                )
                log.info(
                    f"[DOWNLOAD] {display_name} -> {result['filename']} "
                    f"(source={result['source']}, url={result['url']})"
                )

                try:
                    download_file(result["url"], dest_dir, result["filename"], pbar)
                    tqdm.write(
                        f"  {c(GREEN, '  ✔  OK')}  "
                        f"{c(DIM, result['filename'][:55])}"
                    )
                    log.info(f"[DOWNLOAD:OK] {result['filename']}")
                    migration_logger.log_updated(
                        display_name,
                        result["source"],
                        identity.get("version_number", ""),
                        result["version_number"],
                    )
                    known_project_ids.add(str(result["project_id"]))
                    if cat == "mods" and result.get("dependencies"):
                        resolve_dependencies(
                            result, known_project_ids, target_version, loader,
                            dest_dir, migration_logger, pbar,
                        )
                except Exception as exc:
                    tqdm.write(c(BRIGHT_RED, f"  ✖  Download error: {exc}"))
                    log.error(f"[DOWNLOAD:FAIL] {result['filename']}: {exc}")
                    migration_logger.log_not_found(filepath.name, f"download error: {exc}")

            else:
                if cat in ("resourcepacks", "shaderpacks"):
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(filepath, dest_dir / filepath.name)
                    tqdm.write(
                        f"  {c(BLUE, '📦 Copied')}  "
                        f"{c(DIM, f'({cat}, no new version found)')}  "
                        f"{c(BRIGHT_WHITE, filepath.name)}"
                    )
                    log.info(f"[COPY] {filepath.name} (no version for {target_version})")
                    migration_logger.log_copied(filepath.name)
                else:
                    name = identity.get("name", filepath.name)
                    tqdm.write(
                        f"  {c(BRIGHT_RED, '❌ Not found')}  "
                        f"{c(DIM, f'no version for {target_version}/{loader}')}  "
                        f"{c(BRIGHT_WHITE, name[:45])}"
                    )
                    log.warning(f"[NOT FOUND] {name} — no version for {target_version}/{loader}")
                    migration_logger.log_not_found(
                        name, f"no version for {target_version}/{loader}"
                    )

            pbar.update(1)

    # --- 5. Copy config and other folders ---
    if copy_files:
        tqdm.write(
            f"\n{c(BRIGHT_CYAN, '━' * 60)}"
            f"\n{c(BRIGHT_CYAN, '  🗂   COPYING CONFIGS')}"
            f"\n{c(BRIGHT_CYAN, '━' * 60)}\n"
        )
        log.info(f"Copying configs: {total_copy} files")
        with tqdm(
            total=total_copy,
            desc=f"  {c(BRIGHT_WHITE, 'Configs')}",
            unit="file",
            dynamic_ncols=False,
            ncols=100,
        ) as cpbar:
            for cat, filepath in copy_files:
                cpbar.set_postfix_str(_pfix(filepath.name), refresh=True)
                # Preserve folder structure relative to pack root
                rel = filepath.relative_to(source_path)
                dest = output_path / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(filepath, dest)
                log.info(f"[CONFIG:COPY] {rel}")
                migration_logger.log_copied(str(rel))
                cpbar.update(1)

    log.info("=== Migration complete ===")
    migration_logger.print_report(source_version, target_version, loader)
    return migration_logger
