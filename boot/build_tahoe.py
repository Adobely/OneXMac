"""Prepare a private OneXMac USB test from the owner's v12 IntelXe EFI.zip."""

import argparse
from copy import deepcopy
from pathlib import Path, PurePosixPath
import plistlib
import shutil
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
APPLE = "7C436110-AB2A-4BBB-A880-FE41995C9F82"
PROFILES = {
    "External-1080p": "1920x1080",
    "External-Max": "Max",
    "Internal-portrait": "1600x2560",
    "Setup-GOP": "Max",
}
MODE_TOOL = {
    "Arguments": "", "Auxiliary": False, "Comment": "Test the console GOP before macOS",
    "Enabled": True, "Flavour": "Auto", "FullNvramAccess": False, "Name": "X1 Display Modes",
    "Path": "X1Modes.efi", "RealPath": False, "TextMode": True,
}


def make_profile(source, name):
    cfg = deepcopy(source)
    if not any(k["BundlePath"] == "IntelXe.kext" and k["Enabled"] for k in cfg["Kernel"]["Add"]):
        raise ValueError("Expected the v12 IntelXe EFI, not the diagnostic picker.")
    if cfg["Misc"]["Security"]["Vault"] != "Optional":
        raise ValueError("This tool cannot regenerate a signed OpenCore vault.")
    if any(d["Enabled"] and d["Path"].lower() == "x1gopfix.efi" for d in cfg["UEFI"]["Drivers"]):
        raise ValueError("The older X1GopFix layout uses a different display path.")
    boot = cfg["Misc"]["Boot"]
    boot.update(ShowPicker=True, Timeout=0, LauncherOption="Disabled", LauncherPath="Default")
    cfg["UEFI"]["Output"].update(
        Resolution=PROFILES[name], UIScale=1, ForceResolution=False, ProvideConsoleGop=True,
        DirectGopRendering=False, TextRenderer="SystemText", ConsoleMode="", SanitiseClearScreen=True,
    )
    nvram = cfg["NVRAM"]
    variables = nvram["Add"][APPLE]
    variables["ForceDisplayRotationInEFI"] = 0
    # IntelXeFB v0.1.7 reads the HiDPI flag separately from OpenCore's UIScale.
    # A stored intelxefb-hidpi can take precedence, so request native-only modes
    # on the setup profiles too. Never erase the owner's IntelXe preferences.
    args = [a for a in variables["boot-args"].split()
            if not a.startswith("intelxefb_hidpi=") and a != "-intelxefb_noscale"]
    if name in ("Internal-portrait", "Setup-GOP"):
        args = [a for a in args if a != "-intelxefb_pipeb" and not a.startswith("nmxheads=")]
    if name == "Setup-GOP":
        # Last-resort diagnostic. The firmware may expose only the internal screen.
        if "-intelxe_nofb" not in args:
            args.append("-intelxe_nofb")
    else:
        args.extend(["intelxefb_hidpi=0", "-intelxefb_noscale"])
    variables["boot-args"] = " ".join(args)
    deletes = nvram["Delete"].setdefault(APPLE, [])
    for key in ("boot-args", "ForceDisplayRotationInEFI"):
        if key not in deletes:
            deletes.append(key)
    tools = cfg["Misc"]["Tools"]
    if any(t["Path"].lower() == "x1modes.efi" for t in tools):
        raise ValueError("Use the original EFI.zip, not an already patched copy.")
    tools.append(MODE_TOOL.copy())
    return plistlib.dumps(cfg, sort_keys=False)


def efi_members(archive):
    configs = [n for n in archive.namelist() if n.endswith("OC/config.plist") and
               not n.startswith("__MACOSX/") and n.split("/")[-2:] == ["OC", "config.plist"]]
    if len(configs) != 1:
        raise ValueError("Select an EFI-only ZIP with one OC/config.plist.")
    base = configs[0][:-len("OC/config.plist")]
    members = {}
    seen = set()
    for item in archive.infolist():
        if item.is_dir() or not item.filename.startswith(base):
            continue
        name = item.filename[len(base):]
        if not name.startswith(("BOOT/", "OC/")) or name.split("/")[-1].startswith("._"):
            continue
        path = PurePosixPath(name)
        if (".." in path.parts or ":" in name or "\\" in name or str(path) != name or
                name.casefold() in seen or (item.external_attr >> 16) & 0o170000 == 0o120000):
            raise ValueError("Unsafe or duplicate EFI member")
        seen.add(name.casefold())
        members[name] = item
    for required in ("boot/bootx64.efi", "oc/opencore.efi", "oc/drivers/openruntime.efi",
                     "oc/kexts/intelxe.kext/contents/macos/intelxe"):
        if required not in seen:
            raise ValueError(f"Missing {required}")
    if "oc/tools/x1modes.efi" in seen:
        raise ValueError("Already contains X1Modes.efi")
    return members


def add_file(archive, name, data):
    # Stable metadata for the public kit, including on Windows.
    info = ZipInfo(name)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    archive.writestr(info, data, compress_type=ZIP_DEFLATED)


def build_kit(destination):
    # Explicit allowlist: the public update never includes an owner's EFI.
    with ZipFile(destination, "w") as kit:
        for name in ("boot/build_tahoe.py", "boot/Install-LunarMac.sh", "boot/Switch-Profile.cmd",
                     "boot/OpenCore-LICENSE.txt", "probe/prebuilt/X1Modes.efi",
                     "probe/GNU-EFI-NOTICES.txt", "docs/tahoe-v12.md"):
            add_file(kit, name, (ROOT / name).read_bytes())
        add_file(kit, "README.txt", (ROOT / "docs/tahoe-v12.md").read_bytes())


def build(source, destination):
    with ZipFile(source) as archive:
        members = efi_members(archive)
        base = archive.read(members["OC/config.plist"])
        profiles = {name: make_profile(plistlib.loads(base), name) for name in PROFILES}
        with ZipFile(destination, "w", ZIP_DEFLATED) as output:
            for name, item in members.items():
                if name == "OC/config.plist":
                    output.writestr("EFI/" + name, profiles["External-1080p"])
                else:
                    with archive.open(item) as src, output.open("EFI/" + name, "w") as dst:
                        shutil.copyfileobj(src, dst)
            for name, blob in profiles.items():
                output.writestr(f"Profiles/{name}/config.plist", blob)
            output.writestr("Profiles/Original/config.plist", base)
            output.write(ROOT / "probe/prebuilt/X1Modes.efi", "EFI/OC/Tools/X1Modes.efi")
            output.write(ROOT / "probe/GNU-EFI-NOTICES.txt", "GNU-EFI-NOTICES.txt")
            install = (ROOT / "boot/Install-LunarMac.sh").read_bytes().replace(b"\r\n", b"\n")
            add_file(output, "Install-LunarMac.sh", install)
            switch = (ROOT / "boot/Switch-Profile.cmd").read_text("ascii")
            add_file(output, "Switch-Profile.cmd", switch.replace("\n", "\r\n").encode("ascii"))
            output.write(ROOT / "boot/OpenCore-LICENSE.txt", "OpenCore-LICENSE.txt")
            output.write(ROOT / "docs/tahoe-v12.md", "README.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", action="store_true", help="Create a public update kit without an EFI")
    parser.add_argument("source", type=Path, nargs="?", help="Owner's original v12 EFI.zip")
    parser.add_argument("output", type=Path, help="New ZIP file (must not exist)")
    args = parser.parse_args()
    if (args.kit and args.source) or (not args.kit and not args.source):
        parser.error("Supply either an original EFI.zip or --kit.")
    if args.output.exists():
        parser.error("Choose a new output filename.")
    with tempfile.TemporaryFile() as package:
        if args.kit:
            build_kit(package)
        else:
            build(args.source, package)
        package.seek(0)
        # Exclusive creation also works on a FAT32 USB stick without hard links.
        with args.output.open("xb") as dest:
            try:
                shutil.copyfileobj(package, dest)
                dest.flush()
            except OSError:
                dest.close()
                args.output.unlink()
                raise
    kind = "Public update kit" if args.kit else "Private EFI bundle with your platform identifiers"
    print(f"{kind}: {args.output}")


if __name__ == "__main__":
    main()
