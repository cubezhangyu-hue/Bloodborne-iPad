#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""One entry point for offline checks, the Mac build and explicit device transfer."""
import argparse
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import unittest

if sys.version_info < (3, 11):
    sys.exit("Use Python 3.11 or newer.")
if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
    sys.exit("Build checks require Python without -O or PYTHONOPTIMIZE.")

sys.dont_write_bytecode = True
from tools import apple, device, local_game, sources

ACTIONS = {
    "setup": "prepare verified dependencies on Mac or run portable checks on other platforms",
    "simulator": "build the launcher for the iOS simulator without game files",
    "native": "build the host tools and ARM64 support libraries",
    "test": "build libraries and run Mac regression tests without game files",
    "build": "make an unsigned personal build in a private workspace",
    "sign": "make a personal build with Xcode automatic development signing",
    "install": "install a fresh build and transfer a personal folder to the selected iPad",
}


def parse(args, allow_remote=True):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    subs = parser.add_subparsers(dest="action", required=True)
    subs.add_parser("doctor", help="check this platform and the source lock")
    subs.add_parser("selftest", help="run portable offline tests")
    subs.add_parser("prefetch", help="verify and cache the dependency downloads for handoff to a Mac",
                    allow_abbrev=False).add_argument("--to",required=True)
    subs.add_parser("check", help="offline structure/version check of a local game folder",
                    allow_abbrev=False).add_argument("--game", required=True)
    for action, help_text in ACTIONS.items():
        p = subs.add_parser(action, help=help_text, allow_abbrev=False)
        p.add_argument("-j", "--jobs", type=int, default=3, choices=range(1,13), metavar="1..12")
        if action == "setup":
            p.add_argument("--archives", help="Mac path to the verified files from prefetch")
        if action in ("build","sign","install"):
            p.add_argument("--game", required=True, help="path to your own merged CUSA03023 1.09 folder")
        if action in ("sign","install"):
            p.add_argument("--team", help="Apple team ID (alternatively set BB_TEAM on the Mac)")
        if action == "install":
            p.add_argument("--device", required=True, help="exact iPad ID, never a display name")
            p.add_argument("--confirm", action="store_true", required=True,
                           help="authorize installing and copying local files to this device")
            p.add_argument("--resume", action="store_true",
                           help="resume a matching interrupted copy only, never reinstall")
    if allow_remote:
        remote = subs.add_parser("remote", help="use an existing trusted SSH alias for a Mac",
                                 allow_abbrev=False)
        remote.add_argument("--host", required=True)
        remote.add_argument("--repo", required=True, help="absolute path to the same clean Git checkout on Mac")
        remote.add_argument("command", nargs=argparse.REMAINDER, metavar="-- ACTION ...")
    opts = parser.parse_args(args)
    if opts.action == "install":
        device.check_identifier(opts.device)
    return opts


def mac_command(opts, revision):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,126}", opts.host):
        raise ValueError("Use the name of an existing trusted SSH host alias.")
    if not re.fullmatch("[a-f0-9]{40}",revision):
        raise ValueError("A checked-out Git commit is required.")
    args = opts.command
    if args[:1] == ["--"]:
        args = args[1:]
    if not args or any(any(ord(c)<32 for c in arg) for arg in [opts.repo, *args]):
        raise ValueError("Supply a supported subcommand after -- and use ordinary paths.")
    action = parse(args, allow_remote=False)
    for name in (opts.repo, getattr(action,"game","/"), getattr(action,"archives",None) or "/",
                 getattr(action,"to","/")):
        if not PurePosixPath(name).is_absolute() or "\\" in name:
            raise ValueError("Use absolute Mac paths for --repo and --game. No local files are sent.")
    # A quoted command is passed to the remote POSIX shell, never to a local shell.
    return ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "ForwardAgent=no", "-o", "ClearAllForwardings=yes", opts.host,
            'export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"; '
            f'cd {shlex.quote(opts.repo)} && '
            f'test "$(git rev-parse --verify HEAD)" = {revision} && '
            'test -z "$(git status --porcelain --untracked-files=normal)" && '
            f'exec python3 -B bb.py {shlex.join(args)}']


def selftest():
    suite = unittest.defaultTestLoader.discover(str(sources.ROOT/"tests"), pattern="test_*.py")
    if suite.countTestCases() == 0 or not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        raise RuntimeError("Portable checks did not pass.")


def main(args):
    opts = parse(args)
    if opts.action == "remote":
        rev = subprocess.check_output(["git","rev-parse","--verify","HEAD"],cwd=sources.ROOT,
                                      text=True).strip()
        subprocess.run(mac_command(opts,rev),check=True)
    elif opts.action == "doctor":
        apple.doctor()
    elif opts.action == "prefetch":
        from tools.portable import prefetch
        prefetch(opts.to)
    elif opts.action == "check":
        local_game.inventory(opts.game)
    elif opts.action == "selftest":
        selftest()
    elif opts.action == "setup" and not apple.apple_silicon():
        if opts.archives:
            raise ValueError("Use setup --archives on the Mac after copying the prefetch folder.")
        apple.doctor()
        selftest()
        print("Portable checkout ready. Continue on a Mac for the iPad build.")
    else:
        apple.run_stage(opts)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except subprocess.CalledProcessError as e:
        sys.exit(f"Stage failed (exit {e.returncode}). Review local output. For SSH check host trust, clean checkout and matching commit.")
    except subprocess.TimeoutExpired:
        sys.exit("Stage timed out. The operation is unverified.")
    except (OSError, ValueError, RuntimeError, KeyError) as e:
        sys.exit(f"Stopped: {e}")
