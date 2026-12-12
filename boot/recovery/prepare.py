"""Stage a signed Apple recovery pair next to the launcher. Never select a disk."""
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace

import macrecovery

FOLDER = "com.apple.recovery.boot"
BOARD = "Mac-CFF7D910A743CAAF"


def prepare(root):
    if not __debug__:
        raise RuntimeError("Python assertions must be enabled for signature checks.")
    target = root / FOLDER
    if target.exists():
        print("Checking the existing folder. No files will be replaced.")
        macrecovery.verify_image(target / "BaseSystem.dmg", target / "BaseSystem.chunklist")
    else:
        print("Downloading Apple Recovery for an Intel Mac (Tahoe, latest available).")
        with tempfile.TemporaryDirectory(dir=root, prefix="incomplete-") as tmp:
            stage = Path(tmp) / "payload"
            options = SimpleNamespace(board_id=BOARD, mlb="0" * 17, os_type="latest",
                                      outdir=str(stage), basename="BaseSystem",
                                      diagnostics=False, verbose=False)
            # action_download checks the chunklist signature and every image chunk.
            if macrecovery.action_download(options) != 0:
                raise RuntimeError("Apple Recovery verification failed.")
            if target.exists():
                raise FileExistsError(target)
            stage.rename(target)
    print(f"READY - Copy the whole {FOLDER} folder to the USB root, next to EFI.")
    print(target)
    print("In OpenCore, select the USB entry ending in (dmg).")


if __name__ == "__main__":
    socket.setdefaulttimeout(90)
    try:
        prepare(Path(__file__).resolve().parents[1])
    except (Exception, KeyboardInterrupt) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}")
        sys.exit(1)
