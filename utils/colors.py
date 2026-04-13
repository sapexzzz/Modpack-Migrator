"""ANSI colour codes for terminal output (Linux / macOS)."""

RESET   = "\033[0m"
BRIGHT  = "\033[1m"
DIM     = "\033[2m"

# Standard colours
RED     = "\033[31m"
GREEN   = "\033[32m"
YELLOW  = "\033[33m"
BLUE    = "\033[34m"
MAGENTA = "\033[35m"
CYAN    = "\033[36m"
WHITE   = "\033[37m"

# Bright colours
BRIGHT_RED     = "\033[91m"
BRIGHT_GREEN   = "\033[92m"
BRIGHT_YELLOW  = "\033[93m"
BRIGHT_BLUE    = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN    = "\033[96m"
BRIGHT_WHITE   = "\033[97m"


def c(color: str, text: str) -> str:
    """Wrap text with a colour code and auto-reset."""
    return f"{color}{text}{RESET}"
