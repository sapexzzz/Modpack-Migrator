import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- API ---
CURSEFORGE_API_KEY: str = os.getenv("CURSEFORGE_API_KEY", "")
MODRINTH_API_URL: str = "https://api.modrinth.com/v2"
CURSEFORGE_API_URL: str = "https://api.curseforge.com/v1"
CURSEFORGE_GAME_ID: int = 432  # Minecraft

# --- Requests ---
USER_AGENT: str = "MinecraftModpackMigrator/1.0.0"
REQUEST_TIMEOUT: int = 15
MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
REQUEST_DELAY: float = float(os.getenv("REQUEST_DELAY", "0.1"))

# --- Files ---
SUPPORTED_EXTENSIONS: tuple = (".jar", ".zip")
SCAN_FOLDERS: dict = {
    "mods": "mods",
    "resourcepacks": "resourcepacks",
    "shaderpacks": "shaderpacks",
}

# Folders copied as-is without API identification
# (configs, scripts, default configs, etc.)
COPY_ONLY_FOLDERS: list[str] = [
    "config",
    "defaultconfigs",
    "scripts",
    "kubejs",
    "patchouli_books",
]
