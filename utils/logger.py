from dataclasses import dataclass
from enum import Enum
from typing import Optional

from utils.colors import (
    BLUE, BRIGHT_CYAN, BRIGHT_GREEN, BRIGHT_MAGENTA, BRIGHT_RED,
    BRIGHT_WHITE, BRIGHT_YELLOW, DIM, GREEN, RESET, YELLOW, c,
)


class Status(Enum):
    UPDATED = "updated"
    COPIED = "copied"
    NOT_FOUND = "not_found"
    DEPENDENCY = "dependency"


@dataclass
class FileRecord:
    filename: str
    status: Status
    source: Optional[str] = None
    old_version: Optional[str] = None
    new_version: Optional[str] = None
    note: Optional[str] = None


def _src_badge(source: Optional[str]) -> str:
    if source == "modrinth":
        return c(BRIGHT_GREEN, "[modrinth]")
    if source == "curseforge":
        return c(BRIGHT_YELLOW, "[curseforge]")
    return ""


class MigrationLogger:
    def __init__(self):
        self._records: list[FileRecord] = []

    def log_updated(self, filename: str, source: str, old_ver: str = "", new_ver: str = ""):
        self._records.append(FileRecord(filename, Status.UPDATED, source, old_ver, new_ver))

    def log_copied(self, filename: str):
        self._records.append(FileRecord(filename, Status.COPIED))

    def log_not_found(self, filename: str, note: str = ""):
        self._records.append(FileRecord(filename, Status.NOT_FOUND, note=note))

    def log_dependency(self, filename: str, source: str, version: str = ""):
        self._records.append(FileRecord(filename, Status.DEPENDENCY, source, new_version=version))

    def print_report(self, source_version: str, target_version: str, loader: str):
        updated   = [r for r in self._records if r.status == Status.UPDATED]
        copied    = [r for r in self._records if r.status == Status.COPIED]
        not_found = [r for r in self._records if r.status == Status.NOT_FOUND]
        deps      = [r for r in self._records if r.status == Status.DEPENDENCY]
        total     = len(self._records)

        sep = c(BRIGHT_CYAN, "━" * 60)
        print(f"\n{sep}")
        print(
            f"  {c(BRIGHT_WHITE, 'MIGRATION COMPLETE')}   "
            f"{c(DIM, source_version)} {c(BRIGHT_YELLOW, '→')} "
            f"{c(BRIGHT_YELLOW, target_version)}   "
            f"{c(DIM, loader)}"
        )
        print(sep)

        if updated:
            print(f"\n  {c(BRIGHT_GREEN, f'✅  Updated  ({len(updated)})')}:")
            for r in updated:
                badge = _src_badge(r.source)
                ver = (
                    f"  {c(DIM, r.old_version)} {c(BRIGHT_YELLOW, '→')} {c(GREEN, r.new_version)}"
                    if r.new_version else ""
                )
                print(f"    {c(DIM, '•')} {c(BRIGHT_WHITE, r.filename)}  {badge}{ver}")

        if deps:
            print(f"\n  {c(BRIGHT_MAGENTA, f'➕  New dependencies  ({len(deps)})')}:")
            for r in deps:
                badge = _src_badge(r.source)
                ver = f"  {c(GREEN, r.new_version)}" if r.new_version else ""
                print(f"    {c(DIM, '•')} {c(BRIGHT_WHITE, r.filename)}  {badge}{ver}")

        if copied:
            print(f"\n  {c(BLUE, f'📦  Copied unchanged  ({len(copied)})')}:")
            for r in copied:
                print(f"    {c(DIM, '•')} {c(BRIGHT_WHITE, r.filename)}")

        if not_found:
            print(f"\n  {c(BRIGHT_RED, f'❌  Not found  ({len(not_found)})')}:")
            for r in not_found:
                note = f"  {c(DIM, r.note)}" if r.note else ""
                print(f"    {c(DIM, '•')} {c(BRIGHT_WHITE, r.filename)}{note}")

        print(f"\n{sep}")
        print(
            f"  {c(BRIGHT_WHITE, 'Total:')} {c(BRIGHT_CYAN, str(total))} files  "
            f"│  {c(BRIGHT_GREEN, '✅')} {len(updated)}  "
            f"{c(BRIGHT_MAGENTA, '➕')} {len(deps)}  "
            f"{c(BLUE, '📦')} {len(copied)}  "
            f"{c(BRIGHT_RED, '❌')} {len(not_found)}"
        )
        print(f"{sep}\n")

    def to_json(self) -> list[dict]:
        return [
            {
                "filename": r.filename,
                "status": r.status.value,
                "source": r.source,
                "old_version": r.old_version,
                "new_version": r.new_version,
                "note": r.note,
            }
            for r in self._records
        ]
