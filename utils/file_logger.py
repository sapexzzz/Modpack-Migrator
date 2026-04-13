"""Global file logger — records everything that happens during migration.

A log file is created automatically on every run inside the logs/ directory
and is independent of --save-report (which generates a JSON report).
"""

import logging
from datetime import datetime
from pathlib import Path

_logger: logging.Logger | None = None
_log_file: Path | None = None
_LOG_FORMAT = "%(asctime)s [%(levelname)-8s] %(message)s"
_DATE_FORMAT = "%H:%M:%S"


def setup(log_dir: str | Path = "logs") -> Path:
    """Initialise the file logger. Returns the path to the log file."""
    global _logger, _log_file

    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    _log_file = log_dir / f"migration_{timestamp}.log"

    _logger = logging.getLogger("mc_migrator")
    _logger.setLevel(logging.DEBUG)
    # Do not add the handler twice on re-initialisation
    if not _logger.handlers:
        fh = logging.FileHandler(_log_file, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))
        _logger.addHandler(fh)

    return _log_file


def get() -> logging.Logger:
    """Return the logger, initialising it with defaults on first call."""
    global _logger
    if _logger is None:
        setup()
    return _logger  # type: ignore[return-value]


def log_path() -> Path | None:
    """Return the path to the current log file."""
    return _log_file
