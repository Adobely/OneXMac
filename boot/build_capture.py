"""Build the full v14.1 USB and an overlay for the public v14 archive."""
from hashlib import sha256
from pathlib import Path
import argparse
import plistlib
from zipfile import ZipFile

from build_tahoe import APPLE, ROOT, add_file, make_profile

V14 = "e8c2698f8f01b06bea551fe525e5eb462c8de5c574c8d70d83a58c5507886f02"
SIZES = {"QHD": "2560x1440", "HD": "1920x1080"}


def capture(source, size, setup=False, wifi=False):
    if setup and wifi:
        raise ValueError("Keep network injection out of Setup")
    name = ("Install" if setup else "") + size + ("WiFi" if wifi else "")
    base = "Daily" if wifi else "Start"
    c = plistlib.loads(source.read(f"Profiles/{base}/config.plist"))
    # Bring back the 12.1 / 13 Setup display path while retaining the v14
    # read-only viewer and the v14 wireless/version checks on desktop.
    legacy = plistlib.loads(make_profile(plistlib.loads(
        source.read("Profiles/Original/config.plist")), "External-1080p"))
    c["UEFI"]["Output"] = legacy["UEFI"]["Output"]
    c["UEFI"]["Output"].update(Resolution=SIZES[size], IgnoreTextInGraphics=True,
                                ClearScreenOnModeSwitch=True)
    c["Misc"]["Debug"].update(AppleDebug=False, Target=0)
    nv = c["NVRAM"]["Add"][APPLE]
    args = legacy["NVRAM"]["Add"][APPLE]["boot-args"] if setup else nv["boot-args"]
    keep = [arg for arg in args.split() if arg != "-v" and not arg.startswith("x1profile=")]
    nv["boot-args"] = " ".join(keep + ["x1profile=14" + name])
    return name, plistlib.dumps(c, sort_keys=False)


def build(archive, full, patch):
    if sha256(archive.read_bytes()).hexdigest() != V14:
        raise ValueError("Use the published unmodified v14 component archive")
    with ZipFile(archive) as source:
        files = {n: source.read(n) for n in source.namelist()}
        updates = {}
        for size in SIZES:
            for setup, wifi in ((True, False), (False, False), (False, True)):
                name, cfg = capture(source, size, setup, wifi)
                updates[f"Profiles/{name}/config.plist"] = cfg
    updates["EFI/OC/config.plist"] = updates["Profiles/InstallQHD/config.plist"]
    updates["Switch-Capture.cmd"] = (ROOT / "x1/Switch-Capture.cmd").read_text().replace("\n", "\r\n").encode()
    updates["CAPTURE.txt"] = (ROOT / "docs/x1-capture.md").read_bytes()
    for name in ("OneXMac.command", "X1Capture", "Screen.sh"):
        updates[name] = (ROOT / "x1" / name).read_bytes()
    updates["X1Air/GPU.sh"] = (ROOT / "x1/GPU.sh").read_bytes()
    updates["Install-LunarMac.sh"] = (ROOT / "boot/Install-LunarMac.sh").read_bytes()
    files.update(updates)
    updates["Kit.sha256"] = "".join(
        f"{sha256(files[n]).hexdigest()}  {n}\n" for n in sorted(files)
        if n != "EFI/OC/config.plist" and n.startswith(("EFI/", "Profiles/", "X1Air/",
                  "OneXMac.command", "Install-LunarMac.sh", "X1Capture", "Screen.sh"))
    ).encode()
    updates["README.txt"] = updates["CAPTURE.txt"] + b"\n\n---\n\n" + files["README.txt"]
    files.update(updates)
    for archive_path, content in ((patch, updates), (full, files)):
        with ZipFile(archive_path, "x") as out:
            for path, data in sorted(content.items()):
                add_file(out, path, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("v14", "full", "patch"):
        parser.add_argument(arg, type=Path)
    opts = parser.parse_args()
    build(opts.v14, opts.full, opts.patch)
