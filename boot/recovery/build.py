"""Package the untouched OpenCore helper and portable Windows x64 Python."""
from hashlib import sha256
from pathlib import Path
from sys import argv
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
RUNTIME_SHA = "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"
HELPER_SHA = "3023a9b4ca79a5255d93c00f25ab5df37e6f938b729b797d9ecea56184b17aff"
LICENSE_SHA = "4ca709aac88e7b297e794f464d6557203b23a4e92e792b579bb968fef2bce4c4"


def checked(data, digest):
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Expected SHA-256 {digest}")
    return data


def build(opencore, license_file, runtime, output):
    checked(runtime.read_bytes(), RUNTIME_SHA)
    files = {"OpenCore-LICENSE.txt": checked(license_file.read_bytes(), LICENSE_SHA),
             "Get-Recovery.cmd": (HERE / "Get-Recovery.cmd").read_text().replace("\n", "\r\n").encode(),
             "runtime/prepare.py": (HERE / "prepare.py").read_bytes(),
             "README.txt": (HERE / "README.md").read_bytes()}
    with ZipFile(opencore) as oc:
        helper = oc.read("Utilities/macrecovery/macrecovery.py")
        files["runtime/macrecovery.py"] = checked(helper, HELPER_SHA)
    with ZipFile(runtime) as py:
        for name in py.namelist():
            files["runtime/" + name] = py.read(name)
    with ZipFile(output, "w") as z:
        for name, data in sorted(files.items()):
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    print(sha256(output.read_bytes()).hexdigest(), output.name)


if __name__ == "__main__":
    if len(argv) != 5:
        sys.exit("build.py OpenCore-1.0.9-RELEASE.zip LICENSE.txt python-3.13.17-embed-amd64.zip output.zip")
    build(*map(Path, argv[1:]))
