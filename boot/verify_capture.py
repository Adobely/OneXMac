"""Check that v14 + the update produces the complete v14.1 kit byte for byte."""
import argparse
from hashlib import sha256
from pathlib import Path
import plistlib
import subprocess
import tempfile
from zipfile import ZipFile

from build_tahoe import APPLE
from build_capture import V14, SIZES
from build_x1 import WIFI


def check(v14, patch, complete, validator):
    assert sha256(v14.read_bytes()).hexdigest() == V14
    with ZipFile(v14) as old, ZipFile(patch) as update, ZipFile(complete) as z:
        names = z.namelist()
        assert len(names) == len({n.casefold() for n in names})
        assert set(names) == set(old.namelist()) | set(update.namelist())
        assert {n for n in update.namelist() if n.startswith("EFI/")} == {"EFI/OC/config.plist"}
        assert not any(n.startswith("com.apple.recovery.boot") or n.endswith(".pkg") for n in names)
        hashes = {s[66:]: s[:64] for s in z.read("Kit.sha256").decode().splitlines()}
        for n in names:
            src = update if n in update.namelist() else old
            data = z.read(n)
            assert data == src.read(n), n
            if n in hashes:
                assert sha256(data).hexdigest() == hashes[n], n
        assert set(hashes) <= set(names)
        assert z.read("EFI/OC/config.plist") == z.read("Profiles/InstallQHD/config.plist")
        for n in ("OneXMac.command", "Screen.sh", "Install-LunarMac.sh", "X1Air/GPU.sh"):
            subprocess.run(["bash", "-n"], input=z.read(n), check=True)
        assert z.read("X1Capture")[:4] == bytes.fromhex("cffaedfe")
        for pos, name in enumerate(("InstallQHD", "InstallHD", "QHD", "HD", "QHDWiFi", "HDWiFi"), 1):
            assert f'=="{pos}" set "name={name}"'.encode() in z.read("Switch-Capture.cmd")
            data = z.read(f"Profiles/{name}/config.plist")
            c = plistlib.loads(data)
            assert c["Kernel"] == plistlib.loads(old.read("Profiles/" + ("Daily" if name.endswith("WiFi") else "Start") + "/config.plist"))["Kernel"]
            out = c["UEFI"]["Output"]
            assert out["Resolution"] == SIZES["QHD" if "QHD" in name else "HD"]
            assert out["UIScale"] == 1 and out["SanitiseClearScreen"] and out["IgnoreTextInGraphics"]
            assert not out["ForceResolution"] and not out["DirectGopRendering"]
            assert c["Misc"]["Debug"]["Target"] == 0 and not c["Misc"]["Debug"]["AppleDebug"]
            args = c["NVRAM"]["Add"][APPLE]["boot-args"].split()
            assert "-v" not in args and "-intelxefb_pipeb" in args and "nmxheads=1" in args
            assert "x1profile=14" + name in args
            assert ("-intelxefb_noscale" in args) == name.startswith("Install")
            assert ("intelxefb_hidpi=1" in args) != name.startswith("Install")
            assert any(k["BundlePath"] == WIFI and k["Enabled"] for k in c["Kernel"]["Add"]) == name.endswith("WiFi")
            print(name, out["Resolution"], "OK")
        with tempfile.TemporaryDirectory() as temp:
            cfg = Path(temp) / "config.plist"
            for path in names:
                if path.endswith("/config.plist"):
                    cfg.write_bytes(z.read(path))
                    subprocess.run([validator, cfg], check=True, stdout=subprocess.DEVNULL)
        print("Validated all profiles; overlay and full ZIP contents match.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("v14", "patch", "complete", "validator"):
        parser.add_argument(key, type=Path)
    opts = parser.parse_args()
    check(opts.v14, opts.patch, opts.complete, opts.validator.resolve())
