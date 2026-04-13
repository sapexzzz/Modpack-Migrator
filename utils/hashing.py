import hashlib
import struct
from pathlib import Path


def sha1_hash(filepath: Path) -> str:
    """Compute the SHA-1 hash of a file (used by the Modrinth API)."""
    h = hashlib.sha1()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def murmur2_hash(filepath: Path) -> int:
    """Compute the MurmurHash2 hash of a file (used by the CurseForge API).

    CurseForge filters out bytes 9 (\\t), 10 (\\n), 13 (\\r), 32 (space)
    before hashing and uses seed=1.
    """
    with open(filepath, "rb") as f:
        data = f.read()

    # Filter whitespace bytes according to the CurseForge specification
    filtered = bytes(b for b in data if b not in (9, 10, 13, 32))
    return _murmur2(filtered, seed=1)


def _murmur2(data: bytes, seed: int = 1) -> int:
    """MurmurHash2 implementation (32-bit, little-endian)."""
    m = 0x5BD1E995
    r = 24
    length = len(data)
    h = (seed ^ length) & 0xFFFFFFFF

    i = 0
    while i + 4 <= length:
        k = struct.unpack_from("<I", data, i)[0]
        k = (k * m) & 0xFFFFFFFF
        k ^= k >> r
        k = (k * m) & 0xFFFFFFFF
        h = (h * m) & 0xFFFFFFFF
        h ^= k
        i += 4

    remaining = length - i
    if remaining >= 3:
        h ^= data[i + 2] << 16
    if remaining >= 2:
        h ^= data[i + 1] << 8
    if remaining >= 1:
        h ^= data[i]
        h = (h * m) & 0xFFFFFFFF

    h ^= h >> 13
    h = (h * m) & 0xFFFFFFFF
    h ^= h >> 15

    return h & 0xFFFFFFFF
