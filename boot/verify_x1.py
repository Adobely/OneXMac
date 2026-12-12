"""Offline checks of a finished v13 ZIP. No machine IDs are printed."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import plistlib
import subprocess
import tarfile
import tempfile
from zipfile import ZipFile

from build_x1 import APPLE, LLVM, PROFILES, WIFI, WIFI_EXE, WIFI_HASH


def require(condition, why):
    if not condition:
        raise ValueError(why)


def verify(z, validator=None):
    names = z.namelist()
    require(len(names) == len({s.casefold() for s in names}), "FAT duplicate")
    require(z.testzip() is None, "Corrupt ZIP")
    require(z.read("EFI/OC/config.plist") == z.read("Profiles/Daily/config.plist"), "Wrong default")
    base = plistlib.loads(z.read("Profiles/Original/config.plist"))
    prefix = "EFI/OC/Kexts/" + WIFI + "/"
    exe = z.read(prefix + WIFI_EXE)
    info = plistlib.loads(z.read(prefix + "Contents/Info.plist"))
    matches = info["IOKitPersonalities"]["itlwm"]["IOPCIMatch"].lower().split()
    require(sha256(exe).hexdigest() == WIFI_HASH, "Wireless binary mismatch")
    require(all("0x"+pcid+"8086" in matches for pcid in ["a840", "7740", "4d40"]), "Missing PCI ID")
    for suffix in (b".pnvm", b"-92.ucode"):
        require(b"iwlwifi-bz-b0-fm-c0" + suffix in exe, "Missing hardware firmware")
    for name in PROFILES:
        data = z.read(f"Profiles/{name}/config.plist")
        cfg = plistlib.loads(data)
        require(cfg["Misc"]["Boot"]["LauncherOption"] == "Disabled", "USB must not register itself")
        for section in ("ACPI", "Booter", "DeviceProperties", "PlatformInfo"):
            require(cfg[section] == base[section], "Unexpected change: " + section)
        for category, group in (("ACPI", cfg["ACPI"]["Add"]), ("Drivers", cfg["UEFI"]["Drivers"]),
                                ("Tools", cfg["Misc"]["Tools"]), ("Kexts", cfg["Kernel"]["Add"])):
            for e in group:
                if not e["Enabled"]:
                    continue
                if category != "Kexts":
                    require("EFI/OC/"+category+"/"+e["Path"] in names, "Missing " + category)
                    continue
                for part in ("PlistPath", "ExecutablePath"):
                    if e[part]:
                        require("EFI/OC/Kexts/"+e["BundlePath"]+"/"+e[part] in names, "Missing kext file")
        net = [e for e in cfg["Kernel"]["Add"] if e["Enabled"] and "itlwm" in e["BundlePath"].lower()]
        require(len(net) == int(name in ("Daily", "External")), "Wrong Wi-Fi load policy")
        if net:
            require(net[0]["BundlePath"] == WIFI and net[0]["MinKernel"] == "25.4.0" and
                    net[0]["MaxKernel"] == "25.99.99", "Wrong Darwin range")
        args = cfg["NVRAM"]["Add"][APPLE]["boot-args"].split()
        if name in ("Daily", "NoWiFi", "External"):
            require("intelxefb_hidpi=1" in args and "-intelxefb_noscale" not in args, "Rotation unavailable")
        if name == "Rescue":
            require("-intelxe_nofb" in args, "Missing framebuffer recovery switch")
        if validator:
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"config.plist"
                path.write_bytes(data)
                subprocess.run([validator, path], check=True, stdout=subprocess.DEVNULL)
        print("OK", name)
    payload = z.read("X1Air/payload.tar")
    digest = sha256(payload).hexdigest()
    require(z.read("X1Air/payload.sha256") == (digest + "  payload.tar\n").encode(), "Bad manifest")
    require(("digest="+digest).encode() in z.read("X1Air/GPU.sh"), "Unexpected installer hash")
    with tarfile.open(fileobj=BytesIO(payload), mode="r:") as t:
        for member in t:
            require(member.isfile() and member.name.startswith(("Extensions/", "GPUBundles/"))
                    and ".." not in member.name.split("/"), "Unexpected payload entry")
        require(t.getmember(LLVM).size == 145815248, "Runtime incomplete")
        for k in ("IntelXeFB", "NMXAccel", "NMXAGDC"):
            prefix = f"Extensions/{k}.kext/Contents/"
            info = plistlib.loads(t.extractfile(prefix+"Info.plist").read())
            if k != "NMXAGDC":
                require("0x64a08086" in str(info["IOKitPersonalities"]).lower(), "Wrong GPU match")
            require(t.getmember(prefix + "MacOS/" + k).mode & 0o111, "Kext not executable")
    for name in ("X1Air/X1Panel", "X1Air/mtl_smoke"):
        require(z.read(name)[:8] == bytes.fromhex("cffaedfe07000001"), "Not x86_64 Mach-O")
    print("OK - BE201 hardware IDs and firmware, Arc 140V graphics components and X1Panel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--ocvalidate", type=Path)
    options = parser.parse_args()
    with ZipFile(options.archive) as kit:
        verify(kit, options.ocvalidate)
