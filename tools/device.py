# SPDX-License-Identifier: GPL-3.0-or-later
"""Only a fresh install, or a matching unfinished transfer. No uninstall or save writes."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import secrets
import shutil
import subprocess
import tempfile
import time

from .local_game import inventory
from .sources import sha

CONTENT = "Documents/game"
RECEIPT = "Documents/bb-install-check.txt"


def check_identifier(device):
    if not re.fullmatch(r"(?:[0-9A-Fa-f]{8}-[0-9A-Fa-f]{16}|[0-9A-Fa-f]{40}|[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12})", device):
        raise ValueError("Use the unique device identifier shown by xcrun devicectl list devices.")


def free_profile_limit(stderr, data):
    # Apple's recovery suggestion can include IDs of other installed apps.
    # Classify locally and only show our own fixed, privacy-safe guidance.
    try:
        diagnostic = data.read_bytes() if data.is_file() else b""
    except OSError:
        diagnostic = b""
    text = b" ".join((stderr or b"", diagnostic)).lower()
    return (b"maximum number of installed apps using a free developer profile" in text
            or b"maximum number of apps for free development profiles" in text)


class Device:
    def __init__(self, device, bid, temp):
        check_identifier(device)
        self.id = device
        self.domain = ["--domain-type", "appDataContainer", "--domain-identifier", bid]
        self.temp = temp

    def call(self, a, b, *params, timeout=90):
        data = self.temp / "response.json"
        data.unlink(missing_ok=True)
        base = ["xcrun","devicectl","device",a,b,"--device",self.id,
                "--timeout",str(timeout),"--json-output",str(data)]
        result = subprocess.run([*base,*params], stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE, timeout=timeout+30)
        if result.returncode or not data.is_file():
            if (a, b) == ("install", "app") and free_profile_limit(result.stderr, data):
                raise RuntimeError(
                    "iPad 的免费开发签名 App 名额已满。请保留已有应用和存档，有可用名额后重试首次安装。"
                    " The iPad reached its free developer app limit. Keep existing apps and saves. "
                    "Retry the first install when a slot is available.")
            raise RuntimeError(f"devicectl {a} {b} failed. Check pairing, unlock, developer mode and free space.")
        return json.loads(data.read_bytes())["result"]

    def listing(self, path, recursive=False):
        flag = "--recurse" if recursive else "--no-recurse"
        return self.call("info", "files", *self.domain, "--subdirectory", path, flag, timeout=360)["files"]

    def content(self):
        root = next((e for e in self.listing("Documents") if e["name"]=="game"), None)
        if root is None:
            return {}
        if root["resources"]["isSymbolicLink"] or not root["resources"]["isDirectory"]:
            raise ValueError("Unexpected app content. Stopping.")
        files = {}
        for entry in self.listing(CONTENT, True):
            if entry["resources"]["isSymbolicLink"]:
                raise ValueError("Link detected on device.")
            if not entry["resources"]["isDirectory"]:
                files[entry["relativePath"]] = entry["metadata"]["size"]
        return files


def batches(sizes, existing, count=480, budget=750_000_000):
    # Never replace an unexpected or partial file. A failed transfer can be resumed
    # when the existing set is an exact subset by path and size.
    if any(name not in sizes or sizes[name]!=n for name,n in existing.items()):
        raise ValueError("Unexpected or partial content on the device. No files will be replaced.")
    batch, n = [], 0
    for key in sorted(sizes, key=lambda name:(name=="eboot.bin",name)):
        if key in existing:
            continue
        p = PurePosixPath(key)
        if p.is_absolute() or ".." in p.parts or "\\" in key or str(p)!=key or not p.parts:
            raise ValueError("Unsafe relative path")
        if batch and (len(batch)>=count or n+sizes[key]>budget):
            yield batch
            batch, n = [], 0
        batch.append(key)
        n += sizes[key]
    if batch:
        yield batch


def transfer(device, game, sizes, hashes):
    existing = device.content()
    plan = list(batches(sizes, existing))
    print(f"{len(existing)} files already present. {len(plan)} batches remaining.", flush=True)
    for n, batch in enumerate(plan, 1):
        with tempfile.TemporaryDirectory(dir=device.temp) as tmp:
            folder = Path(tmp)/"game"
            for key in batch:
                src, dst = game/key, folder/key
                if not src.is_file() or src.resolve()!=src or src.stat().st_size!=sizes[key] or sha(src)!=hashes[key]:
                    raise ValueError("Input changed during the transfer. Stopping.")
                dst.parent.mkdir(parents=True, exist_ok=True)
                try:
                    os.link(src,dst)
                except OSError:
                    shutil.copyfile(src,dst)
            device.call("copy","to",*device.domain,"--source",folder,
                        "--destination",CONTENT,"--remove-existing-content","false",timeout=1300)
        print(f"Sent batch {n}/{len(plan)}",flush=True)
    if device.content()!=sizes:
        raise RuntimeError("Device file list mismatch. Do not start the game.")


def verify(device, bid, digest):
    nonce = secrets.token_hex(16)
    env = json.dumps({"BB_VERIFY_CONTENT":"1", "BB_INSTALL_RECEIPT":nonce})
    device.call("process","launch","--environment-variables",env,bid)
    print("Keep the launcher visible. Waiting for the on-device content audit.", flush=True)
    deadline = time.monotonic()+600
    while time.monotonic()<deadline:
        time.sleep(5)
        if not any(f["name"]=="bb-install-check.txt" for f in device.listing("Documents")):
            continue
        dst=device.temp/"result.txt"
        dst.unlink(missing_ok=True)
        device.call("copy","from",*device.domain,"--source",RECEIPT,"--destination",dst)
        message=dst.read_text().split()
        if message[:1]!=[nonce]:
            continue
        if message!=[nonce,"ok",digest]:
            raise RuntimeError("The launcher rejected this build or its files. Check the iPad screen.")
        return
    raise RuntimeError("No completion receipt. The build is not verified.")


def install(work, app, game, device_id, resume=False):
    info = plistlib.loads((app/"Info.plist").read_bytes())
    bid = info["CFBundleIdentifier"]
    if not re.fullmatch(r"local\.bbipad\.source\.[A-Z0-9]{10}",bid):
        raise ValueError("Unexpected bundle ID.")
    sizes = json.loads((app/"Game.json").read_bytes())["sizes"]
    hashes = json.loads((app/"CheckFiles.json").read_bytes())
    digest = sha(app/"CheckFiles.json")
    if sizes!=inventory(game)[1] or sizes.keys()!=hashes.keys():
        raise ValueError("The local game folder no longer matches this build.")
    identity = [bid, device_id, digest, info.get("CFBundleVersion","")]
    key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    marker = work/("transfer-"+key)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        dev=Device(device_id,bid,Path(tmp))
        details=dev.call("info","details")
        hardware = details.get("properties",{}).get("hardware") or details.get("hardwareProperties",{})
        if not hardware.get("productType","").startswith("iPad"):
            raise ValueError("The selected device was not identified as an iPad.")
        def present():
            records = dev.call("info","apps","--bundle-id",bid)["apps"]
            for record in records:
                if record.get("bundleIdentifier")==bid:
                    if resume and record.get("bundleVersion") != info.get("CFBundleVersion"):
                        raise ValueError("Different build already installed. No transfer attempted.")
                    return True
            if records:
                raise ValueError("Unexpected response for installed apps.")
            return False
        if resume:
            if not present() or not marker.is_file() or marker.read_text()!=digest:
                raise ValueError("No matching interrupted transfer in this private workspace.")
        else:
            if present():
                raise ValueError("App already installed. Refusing to overwrite. See the update guide.")
            dev.call("install","app",app,timeout=540)
            if not present():
                raise RuntimeError("App installation not confirmed.")
            marker.write_text(digest)
        transfer(dev,game,sizes,hashes)
        verify(dev,bid,digest)
        marker.unlink()
        print("Installed. The launcher verified the content, local module and Metal device. Gameplay was not started.")
