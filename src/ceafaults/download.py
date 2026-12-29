"""Download the three source archives and check them against known MD5 sums."""

import hashlib
import shutil
import time
import urllib.request
from pathlib import Path

from .config import URLS


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download_all(raw_dir: Path, attempts: int = 4) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in URLS.items():
        target = raw_dir / name
        if target.exists() and md5(target) == expected:
            continue
        for attempt in range(attempts):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
                with urllib.request.urlopen(request, timeout=120) as response, open(target, "wb") as out:
                    shutil.copyfileobj(response, out)
                break
            except OSError:
                if attempt == attempts - 1:
                    raise
                time.sleep(2 ** (attempt + 1))
        if md5(target) != expected:
            raise ValueError(f"{name}: checksum mismatch, the source file may have changed")
