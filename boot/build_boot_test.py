"""Generate v13 USB-only comparisons from the public offline package."""
import argparse
import hashlib
import plistlib
from pathlib import Path
from zipfile import ZipFile

from build_tahoe import add_file, make_profile, ROOT
from build_x1 import WIFI, WIFI_EXE, WIFI_HASH

# Only the published test config is safe to place in this public add-on.
ORIGINAL = "c2d9eaa489a4988425f70bd75fc9d98852681c2fb3b25f951ae96644760e5145"
DAILY = "41301a82fe7a7e9e18ce2977cba18df1fdacd8d84662b33cdc69b915d156e33e"


def checked(archive, name, expected):
    blob = archive.read(name)
    if hashlib.sha256(blob).hexdigest() != expected:
        raise ValueError(f"Expected the unmodified public v13 file: {name}")
    return blob


def variants(source):
    old = checked(source, "Profiles/Original/config.plist", ORIGINAL)
    daily = plistlib.loads(checked(source, "Profiles/Daily/config.plist", DAILY))
    checked(source, f"EFI/OC/Kexts/{WIFI}/{WIFI_EXE}", WIFI_HASH)
    net = next(x for x in daily["Kernel"]["Add"] if x["BundlePath"] == WIFI)
    yield "Original", old
    for label, wireless, log in (("WiFi-Only", True, False),
                                 ("Base-Log", False, True),
                                 ("WiFi-Log", True, True)):
        cfg = plistlib.loads(old)
        if wireless:
            placeholder = next(x for x in cfg["Kernel"]["Add"] if "itlwm" in x["BundlePath"].lower())
            placeholder.update(net)
        if log:
            # Keep the USB's normal console logging, add file output only.
            cfg["Misc"]["Debug"]["Target"] |= 0x40
        yield label, plistlib.dumps(cfg, sort_keys=False)


def build(archive, dest):
    with ZipFile(archive) as source:
        profiles = list(variants(source))
    with ZipFile(dest, "x") as out:
        for label, content in profiles:
            add_file(out, f"{label}/config.plist", content)
        add_file(out, "README.txt", (ROOT / "docs/x1-exitbs.md").read_bytes())


def build_login(archive, dest):
    """Reuse the internal panel test, with the mode viewer shipped on v13 USBs."""
    with ZipFile(archive) as source:
        old = checked(source, "Profiles/Original/config.plist", ORIGINAL)
        viewer = ROOT / "probe/prebuilt/X1Modes.efi"
        checked(source, "EFI/OC/Tools/X1Modes.efi", hashlib.sha256(viewer.read_bytes()).hexdigest())
    config = make_profile(plistlib.loads(old), "Internal-portrait")
    with ZipFile(dest, "x") as out:
        add_file(out, "config.plist", config)
        add_file(out, "README.txt", (ROOT / "docs/x1-login.md").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", action="store_true", help="Build the v13 internal display test only")
    parser.add_argument("public_v13_zip", type=Path)
    parser.add_argument("new_zip", type=Path)
    opts = parser.parse_args()
    builder = build_login if opts.login else build
    builder(opts.public_v13_zip, opts.new_zip)
