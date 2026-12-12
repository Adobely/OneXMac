"""Run with python3 boot/test_tahoe.py. No real EFI, disks or Mac required."""
import io
import plistlib
import unittest
from zipfile import ZipFile

from build_tahoe import APPLE, PROFILES, build, build_kit, efi_members


def fixture(extra=None, prefix="EFI/"):
    source = io.BytesIO()
    config = {
        "Kernel": {"Add": [{"BundlePath": "IntelXe.kext", "Enabled": True}]},
        "Misc": {"Boot": {}, "Security": {"Vault": "Optional"}, "Tools": []},
        "UEFI": {"Drivers": [], "Output": {}},
        "NVRAM": {"Add": {APPLE: {
            "boot-args": "-v -intelxe_allow_lnl intelxefb_hidpi=1 -intelxefb_pipeb nmxheads=1"
        }}, "Delete": {}},
        "PlatformInfo": {"Generic": {"SystemSerialNumber": "PRIVATE-TEST-ONLY"}},
    }
    with ZipFile(source, "w") as z:
        z.writestr(prefix + "OC/config.plist", plistlib.dumps(config))
        for name in ("BOOT/BOOTx64.efi", "OC/OpenCore.efi", "OC/Drivers/OpenRuntime.efi",
                     "OC/Kexts/IntelXe.kext/Contents/MacOS/IntelXe"):
            z.writestr(prefix + name, b"fixture")
        if extra:
            z.writestr(prefix + extra, b"unexpected")
    return source


class TestTahoe(unittest.TestCase):
    def test_profiles_and_rollback(self):
        for prefix in ("", "EFI/", "OneXMac/EFI/"):
            with self.subTest(prefix=prefix):
                src, dst = fixture(prefix=prefix), io.BytesIO()
                build(src, dst)
                with ZipFile(src) as original, ZipFile(dst) as out:
                    base = original.read(prefix + "OC/config.plist")
                    self.assertEqual(out.read("Profiles/Original/config.plist"), base)
                    self.assertEqual(out.read("EFI/OC/config.plist"),
                                     out.read("Profiles/External-1080p/config.plist"))
                    self.assertNotIn(b"\r", out.read("Install-LunarMac.sh"))
                    self.assertIn(b"\r\n", out.read("Switch-Profile.cmd"))
                    for name, resolution in PROFILES.items():
                        cfg = plistlib.loads(out.read(f"Profiles/{name}/config.plist"))
                        self.assertEqual(cfg["PlatformInfo"], plistlib.loads(base)["PlatformInfo"])
                        self.assertEqual(cfg["UEFI"]["Output"]["Resolution"], resolution)
                        self.assertEqual(cfg["Misc"]["Boot"]["LauncherOption"], "Disabled")
                        self.assertIn("boot-args", cfg["NVRAM"]["Delete"][APPLE])
                        self.assertIn("EFI/OC/Tools/" + cfg["Misc"]["Tools"][0]["Path"], out.namelist())
                        args = cfg["NVRAM"]["Add"][APPLE]["boot-args"].split()
                        self.assertNotIn("intelxefb_hidpi=1", args)
                        self.assertIn("-intelxe_allow_lnl", args)
                        self.assertEqual("-intelxefb_pipeb" in args, name.startswith("External-"))
                        self.assertEqual("nmxheads=1" in args, name.startswith("External-"))
                        self.assertEqual("-intelxe_nofb" in args, name == "Setup-GOP")
                        self.assertEqual("-intelxefb_noscale" in args, name != "Setup-GOP")

    def test_bad_inputs(self):
        for path in ("OC/../bad", "OC/Tools/x1modes.efi", "OC/CONFIG.plist",
                     "OC/Tools/bad:stream", "Other/OC/config.plist"):
            with self.subTest(path=path), ZipFile(fixture(path)) as z:
                with self.assertRaises(ValueError):
                    efi_members(z)

    def test_public_kit(self):
        buf = io.BytesIO()
        build_kit(buf)
        with ZipFile(buf) as kit:
            self.assertIn("boot/build_tahoe.py", kit.namelist())
            self.assertIn("probe/prebuilt/X1Modes.efi", kit.namelist())
            for name in kit.namelist():
                self.assertFalse(name.endswith(".plist") or name.startswith("EFI/"))
                self.assertNotIn(b"PRIVATE-TEST-ONLY", kit.read(name))


if __name__ == "__main__":
    unittest.main()
