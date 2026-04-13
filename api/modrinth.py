import json
import time
from typing import Optional

import requests

from config import MODRINTH_API_URL, REQUEST_TIMEOUT, MAX_RETRIES, REQUEST_DELAY, USER_AGENT

_SESSION = requests.Session()
_SESSION.headers.update({"User-Agent": USER_AGENT})


def _get(url: str, params: dict = None) -> Optional[dict]:
    """GET request with retries on error."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = _SESSION.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code == 404:
                return None
            if resp.status_code == 429:
                # Rate limited — wait and retry
                retry_after = int(resp.headers.get("X-Ratelimit-Reset", 60))
                time.sleep(retry_after)
        except requests.RequestException:
            if attempt < MAX_RETRIES:
                time.sleep(attempt * 1.5)
    return None


def get_version_by_hash(sha1: str) -> Optional[dict]:
    """Look up a mod version by its SHA-1 file hash."""
    time.sleep(REQUEST_DELAY)
    return _get(f"{MODRINTH_API_URL}/version_file/{sha1}", {"algorithm": "sha1"})


def get_project_versions(
    project_id: str, game_version: str, loader: str
) -> list[dict]:
    """Fetch all versions of a project for a given game version and loader."""
    time.sleep(REQUEST_DELAY)
    params = {
        "game_versions": json.dumps([game_version]),
        "loaders": json.dumps([loader]),
    }
    result = _get(f"{MODRINTH_API_URL}/project/{project_id}/version", params)
    return result if isinstance(result, list) else []


def get_version_info(version_id: str) -> Optional[dict]:
    """Fetch full information for a specific version."""
    time.sleep(REQUEST_DELAY)
    return _get(f"{MODRINTH_API_URL}/version/{version_id}")


def get_project_info(project_id: str) -> Optional[dict]:
    """Fetch project metadata (title, type, slug)."""
    time.sleep(REQUEST_DELAY)
    return _get(f"{MODRINTH_API_URL}/project/{project_id}")
