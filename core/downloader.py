from pathlib import Path

import requests
from tqdm import tqdm


def download_file(
    url: str,
    dest_dir: Path,
    filename: str,
    outer_bar: tqdm = None,
) -> Path:
    """Download a file with a progress bar.

    Args:
        url:       Direct download URL.
        dest_dir:  Destination directory.
        filename:  Name of the file to save.
        outer_bar: Outer tqdm bar whose postfix will be updated.

    Returns:
        Path to the downloaded file.

    Raises:
        requests.HTTPError: on HTTP error.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / filename

    if outer_bar is not None:
        outer_bar.set_postfix_str(f"↓ {filename[:45]}", refresh=True)

    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))

        with (
            open(dest, "wb") as f,
            tqdm(
                total=total or None,
                unit="B",
                unit_scale=True,
                unit_divisor=1024,
                desc=f"  {filename[:40]}",
                leave=False,
                dynamic_ncols=True,
            ) as dl_bar,
        ):
            for chunk in resp.iter_content(chunk_size=65536):
                f.write(chunk)
                dl_bar.update(len(chunk))

    return dest
