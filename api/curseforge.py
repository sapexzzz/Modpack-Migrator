import time
from typing import Optional

import requests

from config import (
    CURSEFORGE_API_KEY,
    CURSEFORGE_API_URL,
    CURSEFORGE_GAME_ID,
    MAX_RETRIES,
    REQUEST_DELAY,
    REQUEST_TIMEOUT,
    USER_AGENT,
)

# Loader type IDs in the CurseForge API
_LOADER_TYPES: dict[str, int] = {
    "forge": 1,
    "cauldron": 2,
    "liteloader": 3,
    "fabric": 4,
    "quilt": 5,
    "neoforge": 6,
}

_SESSION = requests.Session()
_SESSION.headers.update(
    {
        "User-Agent": USER_AGENT,
        "x-api-key": CURSEFORGE_API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
)


def _get(url: str, params: dict = None) -> Optional[dict]:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = _SESSION.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (401, 403):
                # Invalid API key — no point in retrying
                return None
            if resp.status_code == 404:
                return None
        except requests.RequestException:
            if attempt < MAX_RETRIES:
                time.sleep(attempt * 1.5)
    return None


def _post(url: str, payload: dict) -> Optional[dict]:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = _SESSION.post(url, json=payload, timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (401, 403):
                return None
        except requests.RequestException:
            if attempt < MAX_RETRIES:
                time.sleep(attempt * 1.5)
    return None


def is_available() -> bool:
    """Check whether a CurseForge API key is configured."""
    return bool(CURSEFORGE_API_KEY and CURSEFORGE_API_KEY != "your_curseforge_api_key_here")


def get_file_by_fingerprint(murmur: int) -> Optional[dict]:
    """Find a file by its Murmur2 fingerprint.

    Returns: dict with keys 'file' and 'latestFiles', or None.
    """
    if not is_available():
        return None
    time.sleep(REQUEST_DELAY)
    url = f"{CURSEFORGE_API_URL}/fingerprints/{CURSEFORGE_GAME_ID}"
    result = _post(url, {"fingerprints": [murmur]})
    if not result:
        return None
    matches = result.get("data", {}).get("exactMatches", [])
    return matches[0] if matches else None


def get_mod_files(mod_id: int, game_version: str, loader: str) -> list[dict]:
    """Fetch mod files for a given game version and loader."""
    if not is_available():
        return []
    time.sleep(REQUEST_DELAY)
    params = {
        "gameVersion": game_version,
        "modLoaderType": _LOADER_TYPES.get(loader.lower(), 0),
        "pageSize": 20,
        "sortField": 1,   # 1 = Featured / by date (descending)
    }
    result = _get(f"{CURSEFORGE_API_URL}/mods/{mod_id}/files", params)
    return result.get("data", []) if result else []


def get_mod_info(mod_id: int) -> Optional[dict]:
    """Fetch mod metadata by its project ID."""
    if not is_available():
        return None
    time.sleep(REQUEST_DELAY)
    result = _get(f"{CURSEFORGE_API_URL}/mods/{mod_id}")
    return result.get("data") if result else None


def search_mods(
    query: str, game_version: str, loader: str, limit: int = 5
) -> list[dict]:
    """Search for mods by name for a specific game version and loader.

    Used as a fallback when a mod was identified via Modrinth but no release
    for the target version exists there.
    """
    if not is_available():
        return []
    time.sleep(REQUEST_DELAY)
    params = {
        "gameId": CURSEFORGE_GAME_ID,
        "searchFilter": query,
        "gameVersion": game_version,
        "modLoaderType": _LOADER_TYPES.get(loader.lower(), 0),
        "pageSize": limit,
        "sortField": 2,   # 2 = Popularity
        "sortOrder": "desc",
    }
    result = _get(f"{CURSEFORGE_API_URL}/mods/search", params)
    return result.get("data", []) if result else []


def build_download_url(file_id: int, filename: str) -> str:
    """Build a CDN download URL when the API does not provide downloadUrl."""
    id_str = str(file_id)
    part1 = id_str[:-3]
    part2 = id_str[-3:]
    return f"https://mediafilez.forgecdn.net/files/{part1}/{part2}/{filename}"
