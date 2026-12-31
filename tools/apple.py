# SPDX-License-Identifier: GPL-3.0-or-later
"""Local macOS build. No signing until a team is supplied deliberately."""
from contextlib import contextmanager
from pathlib import Path
import os
import platform
import re
import shutil
import subprocess
import sys

from . import sources
from .local_game import inventory

ROOT = sources.ROOT
REQUIRED = ("git", "xcodebuild", "xcrun", "cmake", "ninja", "pkg-config", "make",
            "clang", "tar", "curl", "patch", "codesign", "perl", "pkgutil")


def apple_silicon():
    return platform.system() == "Darwin" and platform.machine() == "arm64"


def workspace():
    root = Path(os.environ.get("BB_WORK", ROOT.parent / "BB-iPad.local")).expanduser().resolve()
    if root.is_relative_to(ROOT) or ROOT.is_relative_to(root):
        raise ValueError("BB_WORK and the source repository must be separate.")
    if any((p / ".git").exists() for p in (root,*root.parents)):
        raise ValueError("Choose a BB_WORK path outside any Git checkout.")
    if any(c in str(root) for c in (";", ":", "$", "\\", "'", '"', "\x60")):
        raise ValueError("Choose a simple BB_WORK path for CMake and the shell toolchain.")
    if any(c.isspace() for c in str(root)):
        raise ValueError("Choose a BB_WORK path without whitespace for the native dependency builds.")
    return root


def doctor(strict=False):
    print(f"Python {platform.python_version()} / {platform.system()} / {platform.machine()}")
    print(f"{len(sources.lock())} upstream archives pinned")
    if not apple_silicon():
        print("Source and offline input checks available. iPad builds require an Apple silicon Mac with Xcode.")
        print("See docs/WINDOWS.md for using a Mac over SSH.")
        if strict:
            raise ValueError("Build stage requires native arm64 macOS.")
        return False
    missing = [tool for tool in REQUIRED if not shutil.which(tool)]
    if missing:
        raise ValueError("Missing tools: " + ", ".join(missing) + ". See the Mac build guide.")
    text = subprocess.check_output(["cmake", "--version"], text=True)
    if tuple(map(int, re.search(r"version (\d+)\.(\d+)", text).groups())) < (3,25):
        raise ValueError("Use CMake 3.25 or newer.")
    subprocess.run(["xcodebuild", "-version"], check=True)
    sdk = subprocess.check_output(["xcrun", "--sdk", "iphoneos", "--show-sdk-version"], text=True).strip()
    if int(sdk.split(".")[0]) < 26:
        raise ValueError("Install full Xcode with iPhoneOS SDK 26 or newer.")
    print(f"iPhoneOS SDK {sdk}")
    # The game can remain on a separate volume.
    w = workspace()
    parent = next(p for p in (w, *w.parents) if p.is_dir())
    print(f"{shutil.disk_usage(parent).free / 1e9:.1f} GB available on build volume")
    return True


def clean_environment(jobs):
    env = {k:v for k,v in os.environ.items() if not k.startswith(("BB_", "GH_", "GITHUB_", "DYLD_"))}
    for k in ("CPATH", "LIBRARY_PATH", "CC", "CXX", "SDKROOT", "CFLAGS", "CXXFLAGS", "LDFLAGS",
              "PYTHONOPTIMIZE", "PYTHONPATH", "CMAKE_TOOLCHAIN_FILE", "MACOSX_DEPLOYMENT_TARGET"):
        env.pop(k, None)
    if "DEVELOPER_DIR" not in env:
        env["DEVELOPER_DIR"] = subprocess.check_output(["xcode-select", "-p"], text=True).strip()
    env.update(BB_JOBS=str(jobs), BB_MINI_JOBS=str(jobs), CMAKE_BUILD_PARALLEL_LEVEL=str(jobs),
               CMAKE_POLICY_VERSION_MINIMUM="3.5", BB_MINI_CORE="ios", BB_IOS_GPU="1",
               PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    probe = subprocess.run(["xcrun", "-sdk", "iphoneos", "clang", "-target", "arm64-apple-ios26.0",
                            "-Werror", "-mtune=apple-a20", "-x", "c", "-c", "-", "-o", "/dev/null"],
                           input=b"int demo(void) {return 0;}", capture_output=True, env=env)
    env["BB_TUNE_A20"] = "1" if probe.returncode == 0 else "0"
    print("CPU tuning:", "A20" if env["BB_TUNE_A20"] == "1" else "compiler default")
    return env


@contextmanager
def exclusive(work):
    import fcntl
    marker = work / ".bb-local"
    if work.exists() and not marker.exists() and any(work.iterdir()):
        raise ValueError("BB_WORK is not an empty project workspace. Select a separate directory.")
    work.mkdir(parents=True, mode=0o700, exist_ok=True)
    if marker.is_symlink() or work.stat().st_uid != os.getuid() or (work.stat().st_mode & 0o077):
        raise ValueError("Choose a private build folder that only this account can access.")
    with marker.open("a+b") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another build in this workspace is still running.") from None
        yield


def native(dest, jobs, run):
    base = dest / sources.BASE
    tool = dest / "host/compiler"
    if not (base / "recomp/out/recomp/bbrecomp").exists():
        run("bash", "bloodborne-ios/runtime/recomp/build.sh")
    run("cmake", "-S", "host/glslang", "-B", tool, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
        "-DGLSLANG_TESTS=OFF", "-DENABLE_GLSLANG_BINARIES=ON", "-DENABLE_OPT=OFF", "-DENABLE_HLSL=OFF")
    run("cmake", "--build", tool, "--target", "glslang-standalone", "-j", jobs)
    for stage in ("deps", "gpu", "core"):
        run("bash", f"bloodborne-next/runtime/scripts/ios/mini-{stage}.sh")


def run_stage(opts):
    if opts.action == "install" and not getattr(opts,"confirm",False):
        raise ValueError("Device installation requires explicit confirmation.")
    doctor(strict=True)
    jobs = opts.jobs
    action = opts.action
    team = getattr(opts, "team", None) or os.environ.get("BB_TEAM", "")
    if action in ("sign", "install") and not re.fullmatch(r"[A-Z0-9]{10}", team):
        raise ValueError("Specify --team or BB_TEAM for your Apple development team.")
    work = workspace()
    if action in ("build", "sign", "install"):
        game, _ = inventory(opts.game)
        if any(game.is_relative_to(p) or p.is_relative_to(game) for p in (ROOT,work)):
            raise ValueError("Keep personal inputs outside the repository and the build directory.")
    with exclusive(work):
        if action == "setup" and opts.archives:
            from .portable import import_cache
            import_cache(work, opts.archives)
        tree = sources.materialize(work)
        sources.sync_sources(tree)
        env = clean_environment(jobs)
        env["RUNTIME"] = str(tree / sources.BASE)
        env["PATH"] = os.pathsep.join((str(tree / "host/compiler/StandAlone"),
                                        str(Path(sys.executable).parent), env["PATH"]))

        def run(*args):
            label = Path(str(args[0])).name
            if label == "bash" or label.startswith("python"):
                label = str(args[1])
            print("Running", label, flush=True)
            subprocess.run([str(arg) for arg in args], cwd=tree, env=env, check=True)

        if action == "setup":
            print("Pinned source workspace ready.")
            return
        if action == "simulator":
            run("bash", "mini/build.sh", "simulator", "local", jobs)
            print(tree / "mini/build-simulator/Release/BBMini.app")
            return
        native(tree, jobs, run)
        if action == "native":
            return
        if action == "test":
            for test in ("quality11.py", "sema11.py", "deadlines11.py", "abi11/verify.py", "metal11.py", "srt11.py"):
                run(sys.executable, "tests/" + test)
            for name in ("face08", "hybrid09"):
                run("xcrun","clang","-O2",f"tests/{name}.c","-o",tree/"private"/name)
                run(tree/"private"/name)
            return
        env["BB_GAME_PATH"] = str(game)
        run(sys.executable, "mini/prepare-game.py", game, "--target", "manifest")
        run(sys.executable, "mini/make-checks.py")
        run(sys.executable, "mini/prepare-game.py", game, "--target", "ios", "-j", jobs)
        run(sys.executable, "mini/tune-game.py", "ios", "--lod")
        run(sys.executable, "mini/build-504.py")
        kind = "device" if action in ("sign","install") else "unsigned"
        run("bash", "mini/build.sh", kind, team if kind=="device" else "local", jobs)
        app = tree / f"mini/build-{kind}/Release/BBMini.app"
        if action == "install":
            from .device import install
            install(work, app, game, opts.device, opts.resume)
        else:
            print("Personal build, never upload:", app)
