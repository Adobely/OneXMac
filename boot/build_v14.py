"""Build a clean X1 Air USB from the hash-pinned public offline component set."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import plistlib
import tarfile
from zipfile import ZipFile

from build_boot_test import ORIGINAL, DAILY, checked
from build_tahoe import APPLE, MODE_TOOL, ROOT, add_file
from build_x1 import WIFI, WIFI_EXE, WIFI_HASH

V13 = "c5d256b6b8ddb35d0fc2e65f6ddc836cc81e62b476cb2604447fec4ae4bc4e9f"
PAYLOAD = "7fd23d55dc331c537bbb53feeaa833259af84f61457b8edac4c07c23d0e69339"
PROFILES = ("Start", "Panel", "Daily", "Both", "Rescue", "Original", "Fit")
FB = "IntelXeFB.kext"


def config(original, wifi, name):
    if name == "Original":
        return original
    c = plistlib.loads(original)
    # The firmware renders text in landscape, despite the inconsistent live GOP geometry.
    c["Misc"]["Boot"].update(ShowPicker=True, Timeout=0, LauncherOption="Disabled")
    c["Misc"]["Tools"] = [dict(MODE_TOOL, Name="X1 Panel Check", Path="X1Layout.efi",
                                    Comment="Read GOP geometry without switching modes")]
    c["UEFI"]["Output"].update(Resolution="1200x1600" if name == "Fit" else "",
                                ForceResolution=False, DirectGopRendering=False)
    entries = c["Kernel"]["Add"]
    (xe,) = [e for e in entries if e["BundlePath"] == "IntelXe.kext" and e["Enabled"]]
    (net,) = [e for e in entries if "itlwm" in e["BundlePath"].lower()]
    net.update(wifi, Enabled=name in ("Daily", "Both"))
    args = c["NVRAM"]["Add"][APPLE]
    # Identify the tested profile in the running OS before the internal copy.
    args["boot-args"] += " x1profile=14" + name
    if name == "Rescue":
        xe["Enabled"] = False
        args["boot-args"] += " -intelxe_nofb"
    if name in ("Panel", "Both"):
        entries.insert(entries.index(xe) + 1, dict(
            xe, BundlePath=FB, ExecutablePath="Contents/MacOS/IntelXeFB",
            MinKernel="25.0.0", MaxKernel="25.99.99",
            Comment="Temporary framebuffer before desktop setup only. No Metal plugin injection."))
    return plistlib.dumps(c, sort_keys=False)


def build(archive, destination):
    if sha256(archive.read_bytes()).hexdigest() != V13:
        raise ValueError("Expected the original public v13 offline ZIP")
    with ZipFile(archive) as source:
        original = checked(source, "Profiles/Original/config.plist", ORIGINAL)
        daily = plistlib.loads(checked(source, "Profiles/Daily/config.plist", DAILY))
        (wifi,) = [k for k in daily["Kernel"]["Add"] if k["BundlePath"] == WIFI]
        checked(source, "EFI/OC/Kexts/" + WIFI + "/" + WIFI_EXE, WIFI_HASH)
        payload = checked(source, "X1Air/payload.tar", PAYLOAD)
        configs = {name: config(original, wifi, name) for name in PROFILES}
        files = {n: source.read(n) for n in source.namelist()
                 if (n.startswith("EFI/") and n not in ("EFI/OC/config.plist", "EFI/OC/Tools/X1Modes.efi"))
                 or n.startswith("Notices/") or n in ("GNU-EFI-NOTICES.txt", "OpenCore-LICENSE.txt",
                                                        "X1Air/mtl_smoke", "X1Air/payload.sha256")}
        for path in ("EFI/BOOT/BOOTx64.efi", "EFI/OC/OpenCore.efi", "EFI/OC/Drivers/OpenRuntime.efi"):
            if not files[path].startswith(b"MZ"):
                raise ValueError(f"Invalid EFI binary: {path}")
    files["X1Air/payload.tar"] = payload
    with tarfile.open(fileobj=BytesIO(payload), mode="r:") as tar:
        for part in ("Info.plist", "MacOS/IntelXeFB", "_CodeSignature/CodeResources"):
            path = FB + "/Contents/" + part
            files["EFI/OC/Kexts/" + path] = tar.extractfile("Extensions/" + path).read()
    info = plistlib.loads(files["EFI/OC/Kexts/" + FB + "/Contents/Info.plist"])
    if "0x64a08086" not in info["IOKitPersonalities"]["IntelXeFB-LNL"]["IOPCIMatch"].lower().split():
        raise ValueError("No Arc 140V match")
    files["EFI/OC/Tools/X1Layout.efi"] = (ROOT / "probe/build/X1Layout.efi").read_bytes()
    files["EFI/OC/config.plist"] = configs["Start"]
    for name, blob in configs.items():
        files[f"Profiles/{name}/config.plist"] = blob
    for name in ("GPU.sh", "Panel.sh", "Check.sh", "X1Panel", "X1Panel.c"):
        files["X1Air/" + name] = (ROOT / "x1" / name).read_bytes()
    files["OneXMac.command"] = (ROOT / "x1/OneXMac.command").read_bytes()
    files["Install-LunarMac.sh"] = (ROOT / "boot/Install-LunarMac.sh").read_bytes()
    files["Switch-Profile.cmd"] = (ROOT / "x1/Switch-v14.cmd").read_text().replace("\n", "\r\n").encode()
    files["README.txt"] = (ROOT / "docs/x1-v14.md").read_bytes()
    # Active OC config is compared to a pinned profile separately.
    files["Kit.sha256"] = "".join(
        f"{sha256(files[n]).hexdigest()}  {n}\n" for n in sorted(files)
        if n != "EFI/OC/config.plist" and n.startswith(("EFI/", "Profiles/", "X1Air/",
                                                        "OneXMac.command", "Install-LunarMac.sh"))
    ).encode()
    if len(files) != len({n.casefold() for n in files}):
        raise ValueError("Duplicate FAT path")
    with ZipFile(destination, "x") as out:
        for n, blob in sorted(files.items()):
            add_file(out, n, blob)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_v13_zip", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.public_v13_zip, args.output)
