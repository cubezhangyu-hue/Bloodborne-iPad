# SPDX-License-Identifier: GPL-3.0-or-later
"""Materialize an immutable versioned source tree beside, never inside, the checkout."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
BASE = Path("bloodborne-ios/runtime")
NEXT = Path("bloodborne-next/runtime")
LOCK = ROOT / "sources.lock.json"
PATCH = ROOT / "patches/runtime-next.patch"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lock():
    items = json.loads(LOCK.read_text(encoding="utf8"))
    for name, spec in items.items():
        url = urlsplit(spec["url"])
        if not (url.scheme == "https" and url.netloc in ("codeload.github.com", "github.com")
                and not url.query and not url.fragment and re.fullmatch(r"[a-f0-9]{64}", spec["sha256"])):
            raise ValueError(f"Unexpected source descriptor for {name}")
        dest = Path(spec["destination"])
        if dest.is_absolute() or ".." in dest.parts or not dest.parts:
            raise ValueError(f"Invalid source target for {name}")
    return items


def fetch(cache, entry):
    name, spec = entry
    target = cache / spec["sha256"]
    if target.is_symlink():
        raise ValueError(f"Refusing a link for {name}")
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            partial = Path(tmp) / "archive"
            subprocess.run(["curl", "-q", "--proto", "=https", "--proto-redir", "=https",
                            "--retry", "3", "--connect-timeout", "20", "--max-time", "900",
                            "-fsSL", "--output", str(partial), spec["url"]], check=True)
            if sha(partial) != spec["sha256"]:
                raise ValueError(f"SHA-256 mismatch: {name}. Do not bypass verification.")
            partial.replace(target)
    if sha(target) != spec["sha256"]:
        raise ValueError(f"Cache mismatch for {name}. Move the bad archive aside and retry.")
    print(f"Verified {name}", flush=True)
    return target


def local_link(target, source):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_dir() and not target.is_symlink() and not any(target.iterdir()):
        target.rmdir()
    if target.exists() or target.is_symlink():
        raise ValueError(f"Unexpected existing link target {target.name}")
    target.symlink_to(os.path.relpath(source, target.parent), target_is_directory=True)


def materialize(work):
    """Complete and patch all upstream inputs before exposing the new build directory."""
    items = lock()
    cache = work / "archives"
    cache.mkdir(exist_ok=True, mode=0o700)
    if cache.is_symlink():
        raise ValueError("Archive cache must be local")
    fingerprint = hashlib.sha256()
    for p in [LOCK, PATCH, Path(__file__), *sorted((ROOT / "overlay").glob("mini-*"))]:
        fingerprint.update(bytes.fromhex(sha(p)))
    version = fingerprint.hexdigest()
    final = work / ("sources-" + version[:16])
    if final.is_symlink():
        raise ValueError("Refusing a symlink as workspace")
    if final.exists():
        if (final / ".prepared").read_text() != version:
            raise ValueError("Inconsistent build tree. Choose a fresh BB_WORK.")
        return final
    with ThreadPoolExecutor(max_workers=4) as pool:
        archives = list(pool.map(lambda item: fetch(cache, item), items.items()))
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        for spec, archive in zip(items.values(), archives):
            dest = stage / spec["destination"]
            # The source lock orders parent archives before the empty submodule directories.
            if dest.is_symlink() or not dest.resolve().is_relative_to(stage):
                raise ValueError("Invalid archive destination")
            dest.mkdir(exist_ok=True, parents=True)
            if any(dest.iterdir()):
                raise ValueError(f"Nonempty archive destination {dest.name}")
            # BSD tar: paths confined by default. Only SHA-256 pinned tarballs reach this point.
            subprocess.run(["/usr/bin/tar", "-xf", archive, "-C", dest, "--strip-components=1"], check=True)
        base, new = stage / BASE, stage / NEXT
        subprocess.run(["/usr/bin/patch", "-p1", "-F", "0", "-s", "-i", PATCH], cwd=new,
                       stdin=subprocess.DEVNULL, check=True)
        for file in (ROOT / "overlay").glob("mini-*"):
            shutil.copyfile(file, new / "scripts/ios" / file.name)
        for name in ("bbcpu", "recomp", "third_party/LibAtrac9", "deps/ios-arm64",
                     "gpu/third_party/imgui", "gpu/third_party/fsr-vulkan"):
            local_link(new / name, base / name)
        local_link(base / "out/ios-next", new / "out/ios")
        local_link(base / "recomp/deps/build/zydis", base / "deps/build/src/zydis")
        (base / "out/ios").mkdir(parents=True, exist_ok=True)
        (stage / "private").mkdir(mode=0o700)
        (stage / ".prepared").write_text(version)
        stage.rename(final)
    return final


def sync_sources(dest):
    # Copy only source files. Absolute paths and install state never go back into git.
    for subdir in ("mini", "tests"):
        src = ROOT / subdir
        for inp in src.rglob("*"):
            rel = inp.relative_to(ROOT)
            # Skip generated build directories, but keep scripts such as build-504.py.
            if any(k.startswith((".", "__pycache__")) for k in rel.parts):
                continue
            if any(k.startswith("build-") for k in rel.parts[:-1]):
                continue
            if inp.is_symlink():
                raise ValueError(f"Unexpected source link {rel}")
            if not inp.is_file() or inp.suffix in (".pyc", ".o"):
                continue
            out = dest / rel
            if not out.resolve().is_relative_to(dest / subdir) or out.is_symlink():
                raise ValueError("Unexpected output link")
            out.parent.mkdir(parents=True, exist_ok=True)
            if not out.is_file() or sha(inp) != sha(out):
                shutil.copyfile(inp, out)
