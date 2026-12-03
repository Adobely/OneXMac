"""Build an x64 OpenCore menu for testing the X1 Air's UEFI boot path."""

import argparse
import hashlib
import io
from pathlib import Path
import plistlib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


RELEASE_SHA256 = "2011e8b7216ecb2645d97ea710df965947edd406846e92050b9bc4190be6d27b"
PROBE_ZIP = Path(__file__).resolve().parents[1] / "probe/prebuilt/X1-USB-Preflight-x64.zip"


def picker_config(sample):
    config = plistlib.loads(sample)
    for key in list(config):
        if key.startswith("#"):
            del config[key]
    # Drop the upstream sample's ACPI tables, example kexts and device properties.
    for section, keys in {
        "ACPI": ("Add", "Delete", "Patch"),
        "Booter": ("MmioWhitelist", "Patch"),
        "Kernel": ("Add", "Block", "Force", "Patch"),
        "UEFI": ("Drivers", "ReservedMemory"),
    }.items():
        for key in keys:
            config[section][key] = []
    for section in ("DeviceProperties", "NVRAM"):
        config[section].update(Add={}, Delete={})
    for name, value in config["Booter"]["Quirks"].items():
        if isinstance(value, bool):
            config["Booter"]["Quirks"][name] = False
    config["Kernel"]["Quirks"]["DisableLinkeditJettison"] = False
    # OpenCore interprets this as clockwise degrees. Its Add-only, volatile
    # setting leaves any rotation already stored by the firmware untouched.
    config["NVRAM"].update(
        Add={"7C436110-AB2A-4BBB-A880-FE41995C9F82": {"ForceDisplayRotationInEFI": 270}},
        WriteFlash=False,
        LegacySchema={},
    )
    config["PlatformInfo"].update(
        Automatic=False, UpdateDataHub=False, UpdateSMBIOS=False, UpdateNVRAM=False
    )
    uefi = config["UEFI"]
    uefi["APFS"]["EnableJumpstart"] = False
    uefi["Quirks"]["RequestBootVarRouting"] = False
    uefi["ProtocolOverrides"]["AppleEg2Info"] = True
    uefi["Output"].update(
        TextRenderer="BuiltinGraphics", Resolution="", ProvideConsoleGop=True, DirectGopRendering=True
    )
    misc = config["Misc"]
    misc["Debug"]["Target"] = 0
    misc["Boot"].update(ShowPicker=True, Timeout=0, LauncherOption="Disabled")
    # Lock both filesystem and device scanning without granting any scan bits.
    # Only the explicitly configured local tool should appear during preflight.
    # This diagnostic menu boots no Apple OS and supplies no Mac platform identity.
    misc["Security"].update(
        ScanPolicy=3, SecureBootModel="Disabled", Vault="Optional", ExposeSensitiveData=0
    )
    misc["Entries"] = []
    probe = misc["Tools"][0]
    probe.update(
        Enabled=True, Auxiliary=False, Name="X1 Hardware Probe", Path="X1Probe.efi",
        TextMode=True, Comment="Read-only CPU, console GOP and PCI display report", Flavour="Auto"
    )
    misc["Tools"] = [probe]
    return plistlib.dumps(config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="Official OpenCore-1.0.8-RELEASE.zip")
    parser.add_argument("output", type=Path, help="New ZIP file for this test (must not exist)")
    args = parser.parse_args()
    release_bytes = args.release.read_bytes()
    if hashlib.sha256(release_bytes).hexdigest() != RELEASE_SHA256:
        parser.error("Expected the official x64-capable OpenCore 1.0.8 RELEASE archive.")

    output = io.BytesIO()
    with ZipFile(io.BytesIO(release_bytes)) as release, ZipFile(PROBE_ZIP) as probe:
        files = {
            "EFI/BOOT/BOOTX64.EFI": release.read("X64/EFI/BOOT/BOOTx64.efi"),
            "EFI/OC/OpenCore.efi": release.read("X64/EFI/OC/OpenCore.efi"),
            "EFI/OC/config.plist": picker_config(release.read("Docs/Sample.plist")),
            "EFI/OC/Tools/X1Probe.efi": probe.read("EFI/BOOT/BOOTX64.EFI"),
            "GNU-EFI-NOTICES.txt": probe.read("GNU-EFI-NOTICES.txt"),
        }
    for name in ("OpenCore-LICENSE.txt", "README.md"):
        files[name] = Path(__file__).with_name(name).read_bytes()
    with ZipFile(output, "w") as usb:
        for name, data in files.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            usb.writestr(info, data, compress_type=ZIP_DEFLATED)
    with args.output.open("xb") as destination:
        destination.write(output.getvalue())
    print(args.output)


if __name__ == "__main__":
    main()
