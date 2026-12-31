# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only, offline preflight. Safe on Windows before a Mac is available."""
from pathlib import Path
import os
import stat
import struct

GAME_ID, GAME_VERSION = "CUSA03023", "01.09"
CORE = ("eboot.bin", "sce_module/libc.prx", "sce_module/libSceFios2.prx", "sce_sys/param.sfo")
TOP = {"sce_sys", "sce_module", "dvdroot_ps4", "eboot.bin", "sce_discmap.plt", "sce_discmap_patch.plt"}
CONTENT = set("action chr event facegen map menu movie msg mtd obj other param paramdef parts remo script sfx shader sound".split())
PRIVATE = {".sav", ".zip", ".7z", ".rar", ".p8", ".p12", ".mobileprovision", ".key", ".pem", ".ipa",
           ".log", ".env", ".sqlite", ".dmp", ".bak", ".doc", ".docx", ".xls", ".xlsx", ".pdf", ".exe", ".dll"}


def metadata(data):
    if len(data) < 20 or len(data) > 1048576:
        raise ValueError("Invalid param.sfo length")
    magic, _, names, values, count = struct.unpack_from("<4sIIII", data)
    if magic != b"\0PSF" or not 20 + count*16 <= names < values <= len(data):
        raise ValueError("Invalid SFO header")
    result = {}
    for i in range(count):
        off, fmt, size, cap, start = struct.unpack_from("<HHIII", data, 20 + i*16)
        key = data[names+off:data.index(b"\0", names+off, values)]
        if size > cap or values + start + size > len(data):
            raise ValueError("Invalid SFO field")
        if key in (b"TITLE_ID", b"APP_VER"):
            if key in result or fmt != 0x204:
                raise ValueError("Invalid SFO text field")
            result[key] = data[values+start:values+start+size].rstrip(b"\0").decode("ascii")
    if result.get(b"TITLE_ID") != GAME_ID or result.get(b"APP_VER") != GAME_VERSION:
        raise ValueError("This release supports the CUSA03023 folder with update 1.09 already merged.")
    return GAME_ID, GAME_VERSION


def linklike(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def inventory(folder):
    folder = Path(folder).expanduser()
    if not folder.is_dir() or linklike(folder.lstat()):
        raise ValueError("Choose the actual game directory, not an archive, link or junction.")
    root = folder.resolve()
    total = 0
    seen = set()
    sizes = {}
    pending = [root]
    while pending:
        path = pending.pop()
        with os.scandir(path) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                if linklike(info):
                    raise ValueError("Links and junctions cannot be included in the game directory.")
                if entry.name.startswith("."):
                    if stat.S_ISDIR(info.st_mode):
                        raise ValueError("Remove unrelated hidden folders from the local game copy.")
                    continue
                rel = Path(entry.path).relative_to(root)
                key, parts = rel.as_posix(), rel.parts
                if (parts[0] not in TOP or (parts[0] == "dvdroot_ps4" and len(parts)>1 and parts[1] not in CONTENT)
                        or rel.suffix.lower() in PRIVATE or key.casefold() in seen or
                        any(ch in key for ch in ("\n", "\r", "\\", ":"))):
                    raise ValueError("Unexpected, duplicate or private content. Choose a clean, unmodified game tree.")
                seen.add(key.casefold())
                if stat.S_ISDIR(info.st_mode):
                    pending.append(Path(entry.path))
                elif stat.S_ISREG(info.st_mode):
                    total += info.st_size
                    sizes[key] = info.st_size
                else:
                    raise ValueError("Only ordinary files and directories are supported.")
    if not all(sizes.get(key, 0)>0 for key in CORE):
        raise ValueError("Select the folder containing eboot.bin, sce_sys, sce_module and dvdroot_ps4.")
    with (root / "sce_sys/param.sfo").open("rb") as stream:
        metadata(stream.read(1048577))
    if not any(k.startswith("dvdroot_ps4/shader/") and k.endswith(".dcx") for k in sizes):
        raise ValueError("Missing shader files")
    if len(sizes)<=22000 or total<=25_000_000_000:
        raise ValueError("The content directory appears incomplete.")
    print(f"{GAME_ID} / 1.09 · {len(sizes):,} files · {total/1e9:.2f} GB · structure only", flush=True)
    return root, sizes
