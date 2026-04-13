#!/usr/bin/env python3
"""Minecraft modpack migration utility.

Usage:
    python main.py <pack_path> <target_version> [options]

Examples:
    python main.py ~/minecraft/my_pack 1.20.1
    python main.py ~/minecraft/my_pack 1.20.1 --loader fabric --output ~/minecraft/new_pack
    python main.py ~/minecraft/my_pack 1.20.1 --save-report report.json
"""

import argparse
import json
import sys
from pathlib import Path

from utils.colors import (
    BRIGHT_CYAN, BRIGHT_GREEN, BRIGHT_RED, BRIGHT_WHITE,
    BRIGHT_YELLOW, DIM, RESET, c,
)

# ---------------------------------------------------------------------------
# ASCII-art banner (Unicode block art)
# ---------------------------------------------------------------------------

_MODPACK = [
    "███╗   ███╗ ██████╗ ██████╗ ██████╗  █████╗  ██████╗██╗  ██╗",
    "████╗ ████║██╔═══██╗██╔══██╗██╔══██╗██╔══██╗██╔════╝██║ ██╔╝",
    "██╔████╔██║██║   ██║██║  ██║██████╔╝███████║██║     █████╔╝ ",
    "██║╚██╔╝██║██║   ██║██║  ██║██╔═══╝ ██╔══██║██║     ██╔═██╗ ",
    "██║ ╚═╝ ██║╚██████╔╝██████╔╝██║     ██║  ██║╚██████╗██║  ██╗",
    "╚═╝     ╚═╝ ╚═════╝ ╚═════╝ ╚═╝     ╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝",
]

_MIGRATOR = [
    "███╗   ███╗██╗ ██████╗ ██████╗  █████╗ ████████╗ ██████╗ ██████╗ ",
    "████╗ ████║██║██╔════╝ ██╔══██╗██╔══██╗╚══██╔══╝██╔═══██╗██╔══██╗",
    "██╔████╔██║██║██║  ███╗██████╔╝███████║   ██║   ██║   ██║██████╔╝ ",
    "██║╚██╔╝██║██║██║   ██║██╔══██╗██╔══██║   ██║   ██║   ██║██╔══██╗ ",
    "██║ ╚═╝ ██║██║╚██████╔╝██║  ██║██║  ██║   ██║   ╚██████╔╝██║  ██║ ",
    "╚═╝     ╚═╝╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝",
]


def _print_banner(source_path: Path, target_version: str, output_path: Path,
                  loader: str | None, log_file: Path) -> None:
    # Clear the terminal
    print("\033[H\033[2J", end="", flush=True)

    # MODPACK — bright green
    print()
    for line in _MODPACK:
        print(f"  {BRIGHT_GREEN}{line}{RESET}")

    # MIGRATOR — bright cyan
    for line in _MIGRATOR:
        print(f"  {BRIGHT_CYAN}{line}{RESET}")

    print()
    print(f"  {c(DIM, '─' * 66)}")
    print(
        f"  {c(BRIGHT_WHITE, 'Pack:     ')}"
        f"{c(BRIGHT_CYAN, str(source_path))}"
    )
    print(
        f"  {c(BRIGHT_WHITE, 'Version:  ')}"
        f"{c(DIM, '→')}  "
        f"{c(BRIGHT_YELLOW, target_version)}"
    )
    print(
        f"  {c(BRIGHT_WHITE, 'Output:   ')}"
        f"{c(BRIGHT_CYAN, str(output_path))}"
    )
    if loader:
        print(
            f"  {c(BRIGHT_WHITE, 'Loader:   ')}"
            f"  {c(BRIGHT_YELLOW, loader)}"
        )
    print(
        f"  {c(BRIGHT_WHITE, 'Log:      ')}"
        f"{c(DIM, str(log_file))}"
    )
    print(f"  {c(DIM, '─' * 66)}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mc-migrate",
        description="Automatic migration of a Minecraft modpack to a new game version.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "source",
        metavar="PACK",
        help="Path to the modpack directory (must contain mods, resourcepacks, shaderpacks).",
    )
    parser.add_argument(
        "target_version",
        metavar="VERSION",
        help="Target Minecraft version (e.g. 1.20.1).",
    )
    parser.add_argument(
        "-o", "--output",
        metavar="DIR",
        default=None,
        help="Output directory for the migrated pack (default: <PACK>_migrated_<VERSION>).",
    )
    parser.add_argument(
        "-l", "--loader",
        metavar="LOADER",
        choices=["fabric", "forge", "quilt", "neoforge"],
        default=None,
        help="Mod loader (auto-detected if not specified).",
    )
    parser.add_argument(
        "--save-report",
        metavar="FILE.json",
        default=None,
        help="Save a JSON report to a file (separate from the automatic log).",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    source_path = Path(args.source).expanduser().resolve()
    if not source_path.exists():
        print(c(BRIGHT_RED, f"Error: directory not found: {source_path}"), file=sys.stderr)
        return 1

    output_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else source_path.parent / f"{source_path.name}_migrated_{args.target_version}"
    )

    # Initialise the global log BEFORE printing the banner
    import utils.file_logger as flog
    log_file = flog.setup(output_path / "logs")

    _print_banner(source_path, args.target_version, output_path, args.loader, log_file)

    # CurseForge API key check
    import api.curseforge as cf
    if not cf.is_available():
        print(
            f"\n  {c(BRIGHT_YELLOW, '⚠  CurseForge API key not set.')}"
            f"\n  {c(DIM, 'Fallback search via CurseForge is disabled.')}"
            f"\n  {c(DIM, 'Add the key to .env (https://console.curseforge.com)')}\n"
        )
    else:
        print(
            f"\n  {c(BRIGHT_GREEN, '✔  CurseForge API key found')}"
            f"  {c(DIM, '(fallback search enabled)')}\n"
        )

    from core.migrator import migrate
    try:
        migration_logger = migrate(
            source_dir=source_path,
            target_version=args.target_version,
            output_dir=output_path,
            loader=args.loader,
        )
    except KeyboardInterrupt:
        print(f"\n{c(BRIGHT_YELLOW, 'Interrupted by user.')}")
        return 130

    # JSON report (optional, separate from the file log)
    if args.save_report:
        report_path = Path(args.save_report)
        report_data = {
            "source": str(source_path),
            "target_version": args.target_version,
            "output": str(output_path),
            "results": migration_logger.to_json(),
        }
        report_path.write_text(
            json.dumps(report_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(
            f"  {c(BRIGHT_GREEN, '📄 JSON report saved:')} "
            f"{c(BRIGHT_CYAN, str(report_path))}\n"
        )

    print(
        f"  {c(BRIGHT_GREEN, '📝 Full log:')} "
        f"{c(DIM, str(log_file))}\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
