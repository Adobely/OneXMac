"""Build a personal OneXMac X1 Air v13 kit. See docs/x1-v13.md for inputs."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import plistlib
import subprocess
import tarfile
from zipfile import ZipFile

from build_tahoe import APPLE, ROOT, add_file, build

H3C = "97d0dd729a2f17e1ab020eb6411e8883018c8566"
ERIC = "f821a0a2d3fea46a0ed015abf73eb571115098c1"
XE_HASH = "2135f4f39cdfa47b3060b040f8fb71d19f6bd3e3fe0a74d514125bc2ec0949eb"
WIFI_HASH = "a0fdc1f298bbe171908bd44657d8924d61a816a34780705520d1213289585eab"
WIFI_SOURCE = "EFI/OC/Kexts/AirportItlwm-Tahoe-BE200.kext"
WIFI = "AirportItlwm-X1-Tahoe.kext"
WIFI_EXE = "Contents/MacOS/AirportItlwm"
LLVM = "GPUBundles/NVMTLDriverLib.bundle/Contents/MacOS/air-runtime/libLLVM.dylib"
PROFILES = ("Daily", "NoWiFi", "External", "Setup", "Rescue", "Original")


def read_git(repo, rev, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{rev}:{path}"])


def profile(base, name):
    if name in ("Original", "Setup", "Rescue"):
        return base.read("Profiles/" + {"Original": "Original", "Setup": "External-1080p",
                                        "Rescue": "Setup-GOP"}[name] + "/config.plist")
    cfg = plistlib.loads(base.read("EFI/OC/config.plist"))
    # The raw firmware surface is portrait. Rotation is done later by WindowServer.
    cfg["UEFI"]["Output"]["Resolution"] = "1920x1080" if name == "External" else "1600x2560"
    nv = cfg["NVRAM"]["Add"][APPLE]
    args = [s for s in nv["boot-args"].split() if not s.startswith(("intelxefb_hidpi=", "nmxheads="))
            and s not in ("-intelxefb_noscale", "-intelxefb_norotate", "-intelxe_nofb",
                          "-intelxefb_pipeb", "-s0ixwifipm")]
    args += ["intelxefb_hidpi=1", "-intelxefb_pipeb", "nmxheads=1"]
    wifi = name != "NoWiFi"
    if wifi:
        args.append("-s0ixwifipm")
    nv["boot-args"] = " ".join(args)
    items = cfg["Kernel"]["Add"]
    matches = [k for k in items if "itlwm" in k["BundlePath"].lower()]
    if len(matches) != 1 or matches[0]["Enabled"] or matches[0]["BundlePath"] != WIFI_SOURCE.split("/")[-1]:
        raise ValueError("Expected the X1 Air v12 EFI with just one disabled BE200 placeholder")
    matches[0].update(Enabled=wifi, Arch="x86_64", BundlePath=WIFI, ExecutablePath=WIFI_EXE,
                      PlistPath="Contents/Info.plist", MinKernel="25.4.0", MaxKernel="25.99.99",
                      Comment="Eric-AirportItlwm FIX41 / H3C RSN fix - BE201 BZ, Tahoe 26.4+")
    return plistlib.dumps(cfg, sort_keys=False)


def make_payload(h3c, release):
    root = "kexts-and-tools/Library/"
    listing = subprocess.check_output(["git", "-C", str(h3c), "ls-tree", "-r", "--name-only",
                                       H3C, root]).decode().splitlines()
    files = {n[len(root):]: read_git(h3c, H3C, n) for n in listing}
    for key in (LLVM, "GPUBundles/nvmtl-allow.txt"):
        files[key] = release.read("intel-gpu-macos-driver-0.1.7-tahoe/Library/" + key)
    for kext in ("IntelXeFB", "NMXAccel", "NMXAGDC"):
        prefix = f"Extensions/{kext}.kext/Contents/"
        info = plistlib.loads(files[prefix+"Info.plist"])
        if (info["CFBundleVersion"] != "0.1.7" or not files[prefix+"MacOS/"+kext]
                or (kext != "NMXAGDC" and "0x64a08086" not in str(info["IOKitPersonalities"]).lower())):
            raise ValueError("Wrong LNL graphics payload")
    if len(files) != 25 or len(files[LLVM]) != 145815248:
        raise ValueError("Incomplete runtime")
    blob = BytesIO()
    with tarfile.open(fileobj=blob, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path, data in sorted(files.items()):
            entry = tarfile.TarInfo(path)
            entry.mode = 0o755 if "/MacOS/" in path or path.endswith(".dylib") else 0o644
            entry.size = len(data)
            tar.addfile(entry, BytesIO(data))
    return blob.getvalue()


def package(args):
    with args.xe.open("rb") as stream:
        if sha256(stream.read()).hexdigest() != XE_HASH:
            raise ValueError("Wrong IntelXe 0.1.7 Tahoe release")
    wifi = {n: read_git(args.h3c, H3C, WIFI_SOURCE+"/"+n) for n in ("Contents/Info.plist", WIFI_EXE)}
    matches = plistlib.loads(wifi["Contents/Info.plist"])["IOKitPersonalities"]["itlwm"]["IOPCIMatch"]
    if (sha256(wifi[WIFI_EXE]).hexdigest() != WIFI_HASH or "0xa8408086" not in matches.lower().split()
            or b"iwlwifi-bz-b0-fm-c0-92.ucode" not in wifi[WIFI_EXE]):
        raise ValueError("BE201 BZ firmware or PCI match missing")
    data = BytesIO()
    build(args.efi, data)
    with ZipFile(data) as base, ZipFile(args.xe) as xe:
        xe_bin = "EFI/OC/Kexts/IntelXe.kext/Contents/MacOS/IntelXe"
        if base.read(xe_bin) != read_git(args.h3c, H3C, xe_bin):
            raise ValueError("This build needs the matching IntelXe 0.1.7 binary")
        configs = {n: profile(base, n) for n in PROFILES}
        payload = make_payload(args.h3c, xe)
        with ZipFile(args.output, "x") as out:
            def put(n, b):
                add_file(out, n, b)
            for n in base.namelist():
                if n.startswith("Profiles/") or n in ("EFI/OC/config.plist", "Switch-Profile.cmd", "README.txt"):
                    continue
                put(n, base.read(n))
            put("EFI/OC/config.plist", configs["Daily"])
            for n, cfg in configs.items():
                put(f"Profiles/{n}/config.plist", cfg)
            for n, blob in wifi.items():
                put("EFI/OC/Kexts/"+WIFI+"/"+n, blob)
            for n in ("GPU.sh", "Panel.sh", "Check.sh", "X1Panel", "X1Panel.c"):
                put("X1Air/" + n, (ROOT/"x1"/n).read_bytes())
            put("X1Air/mtl_smoke", read_git(args.h3c, H3C, "kexts-and-tools/tools/mtl_smoke"))
            put("X1Air/payload.tar", payload)
            put("X1Air/payload.sha256", (sha256(payload).hexdigest()+"  payload.tar\n").encode())
            put("Switch-Profile.cmd", (ROOT/"x1/Switch-Profile.cmd").read_text().replace("\n", "\r\n").encode())
            put("README.txt", (ROOT/"docs/x1-v13.md").read_bytes())
            put("BIWIN.txt", (ROOT/"docs/tahoe-v12.md").read_bytes())
            for n in ("LICENSE", "iwlwifi-firmware-license"):
                put("Notices/WiFi/"+n, read_git(args.eric, ERIC, n))
            for n in ("0001-wcl-iwx-multi-ssid-hidden-scan.patch",
                      "0002-net80211-fix-oui-cpp-lifetime-ub.patch"):
                put("Notices/WiFi/"+n, read_git(args.h3c, H3C, "docs/patches/"+n))
            for n in xe.namelist():
                if "/LICENSES/" in n and not n.endswith("/"):
                    put("Notices/IntelXe/"+n.split("/LICENSES/")[1], xe.read(n))
    print(f"Private X1 Air build: {args.output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for item in ("efi", "h3c", "eric", "xe", "output"):
        parser.add_argument(item, type=Path)
    package(parser.parse_args())
