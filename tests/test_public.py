# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline tests for the public entry points. All data here is synthetic."""
import contextlib
import io
import json
import os
from pathlib import Path
import plistlib
import shlex
import struct
import tempfile
import unittest
from unittest.mock import patch, Mock

import bb
from tools import apple, device, local_game, sources


def fixture_sfo(title=b"CUSA03023", version=b"01.09"):
    keys = b"TITLE_ID\0APP_VER\0"
    fields = bytearray()
    data = bytearray()
    for offset, value in [(0,title),(9,version)]:
        value += b"\0"
        fields.extend(struct.pack("<HHIII",offset,0x204,len(value),len(value),len(data)))
        data.extend(value)
    base = 20+len(fields)
    return struct.pack("<4sIIII",b"\0PSF",0x101,base,base+len(keys),2) + fields + keys + data


class Inputs(unittest.TestCase):
    def test_sfo_version_and_region(self):
        self.assertEqual(local_game.metadata(fixture_sfo()), ("CUSA03023","01.09"))
        for data in [b"",fixture_sfo(b"OTHER"),fixture_sfo(version=b"01.00"),fixture_sfo()[:-2],
                     fixture_sfo().replace(b"APP_VER",b"MOD_VER")]:
            with self.assertRaises(ValueError):
                local_game.metadata(data)

    def test_input_filter(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for name in ("savedata", "sce_sys/a.sav", "dvdroot_ps4/other/a.pem",
                         "dvdroot_ps4/other/a.mobileprovision", "dvdroot_ps4/incorrect/data"):
                file = root / name
                file.parent.mkdir(parents=True,exist_ok=True)
                file.touch()
                with self.assertRaisesRegex(ValueError, "private content"):
                    local_game.inventory(root)
                file.unlink()

    def test_missing_files_and_links(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            with self.assertRaises(ValueError):
                local_game.inventory(root)
            if os.name != "nt":
                (root/"eboot.bin").symlink_to("missing")
                with self.assertRaisesRegex(ValueError, "Links"):
                    local_game.inventory(root)

    def test_lock_and_cache(self):
        items = sources.lock()
        self.assertEqual(len({spec["destination"] for spec in items.values()}),len(items))
        self.assertIn("renderer",items)
        self.assertIn("translator",items)
        with tempfile.TemporaryDirectory() as t:
            cache = Path(t)
            spec = items["renderer"]
            (cache/spec["sha256"]).write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "Cache mismatch"):
                sources.fetch(cache,("renderer",spec))

    def test_separate_workspace(self):
        for root in [sources.ROOT,sources.ROOT/"scratch",sources.ROOT.parent]:
            with patch.dict(os.environ,BB_WORK=str(root)):
                with self.assertRaises(ValueError):
                    apple.workspace()

    def test_windows_does_not_build(self):
        with patch("platform.system",return_value="Windows"), patch("subprocess.run") as run:
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                bb.main(["native"])
            run.assert_not_called()


class Controller(unittest.TestCase):
    def remote(self,*args,host="build-mac"):
        command = bb.parse(["remote","--host="+host,"--repo","/Projects/BB iPad","--",*args])
        return bb.mac_command(command,"a"*40)

    def test_quoting(self):
        path = "/Games/O'Reilly & $(ignored)"
        argv = self.remote("build","--game",path)
        self.assertEqual(argv[0],"ssh")
        self.assertIn("StrictHostKeyChecking=yes",argv)
        self.assertIn("ForwardAgent=no",argv)
        self.assertIn("a"*40, argv[-1])
        self.assertEqual(shlex.split(argv[-1].split("exec python3 -B bb.py ")[-1]),["build","--game",path])

    def test_reject_local_paths_and_injection(self):
        with self.assertRaises(ValueError):
            self.remote("build","--game","D:\\Game")
        for host in ["-oProxyCommand=example", "not a host", "host\nname"]:
            with self.assertRaises(ValueError):
                self.remote("doctor",host=host)
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            self.remote("remote","--repo","/elsewhere")

    def test_installer_needs_exact_target_and_consent(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            bb.parse(["install","--device","iPad","--game","folder"])
        with self.assertRaises(ValueError):
            bb.parse(["install","--device","iPad","--game","folder","--confirm"])
        with self.assertRaises(ValueError):
            device.check_identifier("--foo")

    def test_signing_slot_diagnostic_never_shows_other_app_ids(self):
        message = "Maximum number of installed apps using a free developer profile"
        with tempfile.TemporaryDirectory() as tmp, patch.object(device.subprocess, "run") as run:
            dev = device.Device("0"*40, "test.app", Path(tmp))
            for stderr, detail in ((message, ""), ("", message), ("", "Generic signing failure")):
                def refused(command, **kwargs):
                    path = Path(command[command.index("--json-output")+1])
                    path.write_text(json.dumps({"error": {"description": detail + " private.app.id"}}))
                    return Mock(returncode=1, stderr=(stderr + " private.app.id").encode())
                run.side_effect = refused
                with self.assertRaises(RuntimeError) as error:
                    dev.call("install", "app", "Example.app")
                text = str(error.exception)
                self.assertNotIn("private.app.id", text)
                if message in (stderr, detail):
                    self.assertIn("free developer app limit", text)
                    self.assertIn("名额已满", text)
                else:
                    self.assertIn("devicectl install app failed", text)
            self.assertEqual(run.call_count, 3)

    def test_batches_resume_and_boot_last(self):
        sizes={"eboot.bin":1,"sce_sys/example":2,"dvdroot_ps4/other/item":2}
        batches = list(device.batches(sizes,{"sce_sys/example":2},budget=2))
        self.assertEqual(batches,[["dvdroot_ps4/other/item"],["eboot.bin"]])
        for found in [{"unexpected":3},{"sce_sys/example":1}]:
            with self.assertRaises(ValueError):
                list(device.batches(sizes,found))
        for key in ("../path","dir/../bad","dir//nested","/absolute","back\\slash",""):
            with self.assertRaises(ValueError):
                list(device.batches({key:1},{}))

    def test_transfer_and_verification(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            dev = Mock(temp=root)
            f = root/"game"/"eboot.bin"
            f.parent.mkdir()
            f.write_bytes(b"sample")
            sizes = {"eboot.bin":6}
            def copy(*args,**kwargs):
                self.assertEqual(args[:2],("copy","to"))
                self.assertEqual(args[args.index("--destination")+1],"Documents/game")
                self.assertEqual(args[args.index("--remove-existing-content")+1],"false")
                self.assertEqual((args[args.index("--source")+1]/"eboot.bin").read_bytes(),b"sample")
            dev.domain = []
            dev.call.side_effect = copy
            dev.content.side_effect = [{},sizes,{}]
            with contextlib.redirect_stdout(io.StringIO()):
                device.transfer(dev, f.parent, sizes, {"eboot.bin":sources.sha(f)})
                with self.assertRaises(ValueError):
                    device.transfer(dev, f.parent, sizes, {"eboot.bin":"0"*64})
            self.assertEqual(dev.call.call_count,1)
            self.assertEqual(f.read_bytes(),b"sample")

    def test_receipt_bound_to_this_install(self):
        with tempfile.TemporaryDirectory() as t, patch.object(device.time,"sleep"):
            dev = Mock(temp=Path(t))
            dev.domain = []
            dev.listing.return_value = [{"name":"bb-install-check.txt"}]
            for verdict in ["ok correct", "failed correct", "ok wrong"]:
                nonce = []
                def dispatch(*a,**kwargs):
                    if a[:2] == ("process","launch"):
                        nonce.append(json.loads(a[a.index("--environment-variables")+1])["BB_INSTALL_RECEIPT"])
                    elif a[:2] == ("copy","from"):
                        a[a.index("--destination")+1].write_text(nonce[0]+" "+verdict)
                    else:
                        self.fail("Unexpected device action")
                dev.call.side_effect = dispatch
                with contextlib.redirect_stdout(io.StringIO()):
                    if verdict=="ok correct":
                        device.verify(dev,"sample","correct")
                    else:
                        with self.assertRaises(RuntimeError):
                            device.verify(dev,"sample","correct")

    def test_never_overwrite_or_resume_unrelated_app(self):
        with tempfile.TemporaryDirectory() as t, patch.object(device,"Device") as cls, \
                patch.object(device,"inventory",return_value=(None,{})):
            root = Path(t)
            bid="local.bbipad.source."+"A"*10
            (root/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":bid}))
            (root/"Game.json").write_text('{"sizes":{}}')
            (root/"CheckFiles.json").write_text("{}")
            for resume in (False,True):
                cls.return_value.call.reset_mock()
                cls.return_value.call.side_effect = [
                    {"hardwareProperties":{"productType":"iPad"}},
                    {"apps":[{"bundleIdentifier":bid}]},
                ]
                with self.assertRaises(ValueError):
                    device.install(root,root,root,"example",resume)
                self.assertEqual([item.args[:2] for item in cls.return_value.call.call_args_list],
                                 [("info","details"),("info","apps")])


class InstallationAndHandoff(unittest.TestCase):
    def test_personal_build_scripts_reach_the_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            sources.sync_sources(work)
            for name in ("prepare-game.py", "make-checks.py", "tune-game.py",
                         "build-504.py", "build.sh"):
                source = sources.ROOT / "mini" / name
                staged = work / "mini" / name
                self.assertTrue(staged.is_file(), name)
                self.assertEqual(sources.sha(staged), sources.sha(source))

    def test_sync_skips_build_directories_and_private_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "checkout"
            work = Path(tmp).resolve() / "work"
            for name in ("mini/build-504.py", "mini/build-device/Release/app",
                         "mini/.env", "mini/.hidden/secret", "mini/__pycache__/data",
                         "tests/nested/build-simulator/log", "tests/sample.o", "tests/cache.pyc"):
                item = root / name
                item.parent.mkdir(exist_ok=True, parents=True)
                item.write_bytes(b"sample")
            with patch.object(sources, "ROOT", root):
                sources.sync_sources(work)
            self.assertEqual([p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file()],
                             ["mini/build-504.py"])

    def test_import_rejects_bad_digest_then_reuses_good_source(self):
        import hashlib
        from tools import portable
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)/"work"
            work.mkdir()
            folder = Path(tmp)/"prefetch"
            folder.mkdir()
            payload = b"pinned sample"
            sha = hashlib.sha256(payload).hexdigest()
            with patch.object(sources,"lock",return_value={"a":{"sha256":sha}}):
                (folder/sha).write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    portable.import_cache(work,folder)
                self.assertFalse((work/"archives"/sha).exists())
                (folder/sha).write_bytes(payload)
                with contextlib.redirect_stdout(io.StringIO()):
                    portable.prefetch(folder)
                    portable.import_cache(work,folder)
                self.assertEqual((work/"archives"/sha).read_bytes(),payload)
                (folder/"personal-notes").touch()
                with self.assertRaises(ValueError):
                    portable.prefetch(folder)

    def test_setup_on_windows_has_no_process_or_network_dependency(self):
        with patch("platform.system",return_value="Windows"), patch("subprocess.run") as run, \
                patch.object(bb,"selftest") as tests, patch.object(sources,"fetch") as fetch, \
                contextlib.redirect_stdout(io.StringIO()):
            bb.main(["setup"])
            tests.assert_called_once()
            run.assert_not_called()
            fetch.assert_not_called()

    def test_invalid_mac_transfer_target(self):
        cmd = bb.parse(["remote","--host","mac","--repo","/tmp/checkout",
                        "--","setup","--archives","relative-cache"])
        with self.assertRaises(ValueError):
            bb.mac_command(cmd,"a"*40)
        with self.assertRaises(ValueError):
            bb.mac_command(cmd,"HEAD")

    def test_no_pairing_or_signing_without_consent(self):
        from types import SimpleNamespace
        with patch("subprocess.run") as call, self.assertRaises(ValueError):
            apple.run_stage(SimpleNamespace(action="install",confirm=False))
        call.assert_not_called()
        with patch.object(apple,"doctor"), patch.dict(os.environ,BB_TEAM=""), \
                patch("subprocess.run") as call, self.assertRaises(ValueError):
            bb.main(["sign","--game","fixture"])
        call.assert_not_called()

    def test_positive_resume_requires_same_workspace_and_version(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(device,"Device") as cls, \
                patch.object(device,"inventory",return_value=(None,{})), \
                patch.object(device,"transfer") as send, patch.object(device,"verify") as verify, \
                contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            bid = "local.bbipad.source."+"B"*10
            (root/"Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier":bid,"CFBundleVersion":"11"}))
            (root/"Game.json").write_text('{"sizes":{}}')
            (root/"CheckFiles.json").write_text("{}")
            ipad = {"properties":{"hardware":{"productType":"iPad"}}}
            phone = {"properties":{"hardware":{"productType":"iPhone"}}}
            apps = {"apps":[{"bundleIdentifier":bid,"bundleVersion":"11"}]}
            different = {"apps":[{"bundleIdentifier":bid,"bundleVersion":"12"}]}
            calls = cls.return_value.call
            calls.side_effect = [phone]
            with self.assertRaises(ValueError):
                device.install(root,root,root,"target")
            self.assertEqual(calls.call_count,1)
            send.assert_not_called()
            calls.reset_mock()
            calls.side_effect = [ipad, {"apps":[]}, {}, apps]
            send.side_effect = RuntimeError("synthetic interruption")
            with self.assertRaises(RuntimeError):
                device.install(root,root,root,"target")
            self.assertEqual([c.args[:2] for c in calls.call_args_list],
                             [("info","details"),("info","apps"),("install","app"),("info","apps")])
            self.assertEqual(len(list(root.glob("transfer-*"))),1)
            verify.assert_not_called()
            send.side_effect = None
            for target, app_list in [("target", different), ("other", apps)]:
                calls.side_effect = [ipad,app_list]
                with self.assertRaises(ValueError):
                    device.install(root,root,root,target,resume=True)
            calls.reset_mock()
            calls.side_effect = [ipad,apps]
            device.install(root,root,root,"target",resume=True)
            self.assertEqual([c.args[:2] for c in calls.call_args_list],[("info","details"),("info","apps")])
            verify.assert_called_once()
            self.assertFalse(list(root.glob("transfer-*")))

    def test_guarded_asset_and_archive_review(self):
        from tools import audit
        self.assertTrue(audit.check("mini/Moon.png",b"new artwork"))
        self.assertTrue(audit.check("private/data.bin",b"arbitrary"))
        self.assertTrue(audit.check("tools/demo.py",b"\0"))
        self.assertTrue(audit.check("docs/demo.md",b"gh"+b"p_"+b"a"*32))
        for name in audit.ART:
            self.assertFalse(audit.check(name,(sources.ROOT/name).read_bytes()))
