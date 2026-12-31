# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional Windows/macOS prefetch and private Mac cache import."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import tempfile

from . import sources


def prefetch(directory):
    target = Path(directory).expanduser()
    if target.is_symlink():
        raise ValueError("Use a dedicated folder outside the checkout.")
    target = target.resolve()
    specs = sources.lock()
    names = {item["sha256"] for item in specs.values()}
    if any((p/".git").exists() for p in (target,*target.parents)) or target.is_relative_to(sources.ROOT):
        raise ValueError("Choose a cache outside any checkout.")
    target.mkdir(parents=True,mode=0o700,exist_ok=True)
    if any(p.name not in names or p.is_symlink() or not p.is_file() for p in target.iterdir()):
        raise ValueError("Use a separate folder for verified source archives only.")
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda pair:sources.fetch(target,pair),specs.items()))
    print(f"Ready: {len(names)} verified source archives. Copy only this folder to the Mac.")


def import_cache(work, directory):
    """Import only exact locked archive names from an existing directory on the Mac."""
    src = Path(directory).expanduser().resolve(strict=True)
    cache = work/"archives"
    if cache.is_symlink() or not src.is_dir():
        raise ValueError("Invalid source cache.")
    cache.mkdir(mode=0o700,exist_ok=True)
    for name, item in sources.lock().items():
        key = item["sha256"]
        archive, existing = src/key, cache/key
        if archive.is_symlink() or not archive.is_file() or existing.is_symlink():
            raise ValueError(f"Missing or invalid archive for {name}.")
        if not existing.exists():
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                part = Path(tmp)/"import"
                shutil.copyfile(archive,part)
                if sources.sha(part)!=key:
                    raise ValueError(f"SHA-256 mismatch for {name}.")
                os.replace(part,existing)
        if sources.sha(existing)!=key:
            raise ValueError(f"Damaged local archive for {name}.")
    print("Imported verified dependencies.")
