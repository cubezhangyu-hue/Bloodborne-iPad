#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the exact Git index or a commit tree. No upload, no remote API."""
import argparse
import hashlib
import re
from pathlib import Path, PurePosixPath
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOGO = "806148f22e699b67dc2cb41170e190dbbcc528e622393142c98332bedd4221a5"
ART = {
    "mini/Moon.png": LOGO,
    "mini/Brand.xcassets/AppIcon.appiconset/AppIcon.png": LOGO,
    "mini/Typography/MenuHan.ttf": "b058f13e3bd8baed9f0e47c6e8df9ef4870421c74af95aebf28c51ceb581f3c3",
}
EXACT = frozenset({
    ".gitattributes", ".gitignore", "LICENSE", "bb.py", "sources.lock.json",
    "patches/runtime-next.patch", "mini/CMakeLists.txt", "mini/AppInfo.plist",
    "mini/increased.entitlements", "mini/Typography/FontOrigin.txt", "mini/Typography/OFL.txt",
    "mini/Brand.xcassets/Contents.json", "mini/Brand.xcassets/AppIcon.appiconset/Contents.json",
    "licenses/GPL-2.0.txt",
})
TYPES = {
    ".": {".md"}, "docs": {".md"}, "licenses": {".md"},
    "mini": {".c",".h",".m",".py",".sh",".swift"},
    "overlay": {".sh",".py",".S",".inc"}, "tools": {".py"},
    "tests": {".c",".mm",".py"}, "tests/abi11": {".S",".c",".py"},
}
PRIVATE = {
    "local home or volume": r"(?i)(?:/(?:Users|Volumes|home)/[^ /\n]+|[a-z]:\\Users\\[^\\\n]+)",
    "private network": r"(?i)(?:smb|afp)://|(?<![\d.])(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b",
    "device": r"(?i)\b[0-9a-f]{8}-(?:[0-9a-f]{16}|[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\b",
    "credential": r"(?i)(?:gh[pousr]_\w{16,}|github_pat_\w{18,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|https?://[^/\s]+:[^/\s]+@)",
    "signing team": r'\b(?:DEVELOPMENT_TEAM|BB_TEAM|TeamIdentifier)\s*[:=]\s*["\x27]?[A-Z0-9]{10}\b',
    "email": r"(?i)[a-z0-9_.+-]+@[a-z0-9-]+\.[a-z]{2,}\b",
    "local transfer output": r"(?:^|/)(?:Documents/game/|private/build-ios/gen/)[^\"' \n]*\.(?:dcx|prx|bin|c|elf)\b",
}


def check(name, data):
    path = PurePosixPath(name)
    if name in ART:
        return [] if hashlib.sha256(data).hexdigest() == ART[name] else ["unreviewed asset"]
    if name not in EXACT and path.suffix not in TYPES.get(str(path.parent),set()):
        return ["unapproved file type or directory"]
    if len(data)>1_000_000 or b"\0" in data or b"\r" in data:
        return ["large, binary or non-LF file"]
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        return ["not UTF-8"]
    return [kind for kind, pattern in PRIVATE.items() if re.search(pattern,text)]


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head",action="store_true",help="check the last commit instead of the index")
    opts = parser.parse_args()
    tree = "HEAD" if opts.head else git("write-tree").decode().strip()
    files = {}
    count = 0
    for item in git("ls-tree","-rz","--full-tree",tree).split(b"\0"):
        if not item:
            continue
        meta, name = item.decode().split("\t",1)
        mode, kind, oid = meta.split()
        if mode not in ("100644","100755") or kind!="blob":
            raise SystemExit("Only regular files may be published.")
        files[name] = oid
        errors = check(name, git("cat-file","blob",oid))
        if errors:
            print(name + " – " + ", ".join(errors))
            count += 1
    required = set(ART) | {"LICENSE","NOTICE.md","mini/Typography/OFL.txt","README.md",
                          "README.en.md","bb.py","sources.lock.json","AGENTS.md"}
    if required - set(files):
        raise SystemExit("Missing required documents, code, artwork or licenses.")
    if count:
        raise SystemExit(f"Review {count} flagged paths before publication.")
    print(f"Checked {len(files)} Git blobs, including {len(ART)} reviewed assets. Review the diff separately.")


if __name__ == "__main__":
    main()
