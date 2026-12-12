"""Verify an offline v14 USB ZIP without using hardware or a real EFI partition."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import plistlib
import subprocess
import tarfile
import tempfile
from zipfile import ZipFile

from build_tahoe import APPLE
from build_v14 import FB, ORIGINAL, PAYLOAD, PROFILES, WIFI, WIFI_EXE, WIFI_HASH


def verify(z, validator):
    names = z.namelist()
    assert len(names) == len({n.casefold() for n in names}) and z.testzip() is None
    assert all(not n.startswith("/") and ".." not in n.split("/") for n in names)
    for name in ("BOOT/BOOTx64.efi", "OC/OpenCore.efi", "OC/Tools/X1Layout.efi", "OC/Drivers/OpenRuntime.efi"):
        assert z.read("EFI/" + name).startswith(b"MZ")
    assert "EFI/OC/Tools/X1Modes.efi" not in names
    hashes = {line[66:]: line[:64] for line in z.read("Kit.sha256").decode().splitlines()}
    assert all(n in hashes for n in names if n.startswith(("EFI/", "Profiles/", "X1Air/"))
               and n != "EFI/OC/config.plist")
    for name, digest in hashes.items():
        assert sha256(z.read(name)).hexdigest() == digest, name
    assert hashes["X1Air/payload.tar"] == PAYLOAD
    assert hashes["EFI/OC/Kexts/" + WIFI + "/" + WIFI_EXE] == WIFI_HASH
    with tarfile.open(fileobj=BytesIO(z.read("X1Air/payload.tar")), mode="r:") as tar:
        for name in names:
            if name.startswith("EFI/OC/Kexts/" + FB + "/"):
                assert z.read(name) == tar.extractfile("Extensions/" + name[len("EFI/OC/Kexts/"):]).read()
    assert z.read("EFI/OC/config.plist") == z.read("Profiles/Start/config.plist")
    original = z.read("Profiles/Original/config.plist")
    assert sha256(original).hexdigest() == ORIGINAL
    base = plistlib.loads(original)
    for idx, name in enumerate(PROFILES, 1):
        raw = z.read("Profiles/" + name + "/config.plist")
        assert f'=="{idx}" set "name={name}"'.encode() in z.read("Switch-Profile.cmd")
        c = plistlib.loads(raw)
        assert all(c[key] == base[key] for key in ("ACPI", "PlatformInfo", "Booter", "DeviceProperties"))
        assert c["Misc"]["Boot"]["LauncherOption"] == "Disabled"
        output = c["UEFI"]["Output"]
        assert output["Resolution"] == ("1200x1600" if name == "Fit" else "")
        assert not output["ForceResolution"] and not output["DirectGopRendering"]
        args = c["NVRAM"]["Add"][APPLE]["boot-args"].split()
        assert "-s0ixwifipm" not in args
        if name != "Original":
            assert c["Misc"]["Boot"]["Timeout"] == 0 and "x1profile=14" + name in args
            assert [t["Path"] for t in c["Misc"]["Tools"] if t["Enabled"]] == ["X1Layout.efi"]
        for category, group in (("ACPI", c["ACPI"]["Add"]), ("Tools", c["Misc"]["Tools"]),
                                ("Drivers", c["UEFI"]["Drivers"])):
            for item in group:
                if item["Enabled"]:
                    assert f'EFI/OC/{category}/{item["Path"]}' in names
        enabled = [k for k in c["Kernel"]["Add"] if k["Enabled"]]
        order = [k["BundlePath"] for k in enabled]
        assert ("IntelXe.kext" in order) == (name != "Rescue")
        assert (FB in order) == (name in ("Panel", "Both"))
        if FB in order:
            assert order.index(FB) == order.index("IntelXe.kext") + 1
        assert (WIFI in order) == (name in ("Daily", "Both"))
        assert not any(s.startswith("NMX") for s in order)
        for k in enabled:
            for field in ("ExecutablePath", "PlistPath"):
                if k[field]:
                    assert f'EFI/OC/Kexts/{k["BundlePath"]}/{k[field]}' in names
            if k["BundlePath"] == WIFI:
                assert (k["MinKernel"], k["MaxKernel"]) == ("25.4.0", "25.99.99")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.plist"
            path.write_bytes(raw)
            subprocess.run([validator, path], check=True, stdout=subprocess.DEVNULL)
        print(idx, name, "OK")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions for verification")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("ocvalidate", type=Path)
    opts = parser.parse_args()
    with ZipFile(opts.zip) as z:
        verify(z, opts.ocvalidate.resolve())
