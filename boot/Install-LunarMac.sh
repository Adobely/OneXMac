#!/bin/sh
# Run from macOS Recovery or with sudo in macOS. Source is this USB's tested EFI.
set -eu
export LC_ALL=C COPYFILE_DISABLE=1
die() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
action=${1:---check}
volume=${2:-LunarMac}
case "$action" in
    --check|--install|--install-register|--check-running|--finish) ;;
    *) die 'Usage: sh Install-LunarMac.sh [--check|--install|--install-register|--check-running|--finish] [APFS volume name]' ;;
esac
[ "$#" -le 2 ] && [ -n "$volume" ] || die 'Supply one APFS system volume name.'
[ "$(uname -s)" = Darwin ] || die 'Run on macOS or in macOS Recovery.'
src=$(CDPATH= cd -P "$(dirname "$0")" && pwd)/EFI
for file in BOOT/BOOTx64.efi OC/OpenCore.efi OC/config.plist OC/Drivers/OpenRuntime.efi OC/Kexts/IntelXe.kext/Contents/MacOS/IntelXe; do
    [ -s "$src/$file" ] || die "Missing $src/$file"
done
get() { plutil -extract "$2" raw -o - "$1" 2>/dev/null; }
config=$src/OC/config.plist
plutil -lint "$config" >/dev/null || die 'Invalid source config.plist.'
[ "$(get "$config" Misc.Boot.LauncherOption)" = Disabled ] || die 'Start from the USB profile.'
umask 077
work=$(mktemp -d /tmp/OneXMac.XXXXXXXX)
work=$(cd -P "$work" && pwd)
mounted=
stage=
cleanup() {
    if [ -n "$stage" ] && [ -d "$stage" ]; then rm -rf "$stage"; fi
    if [ -n "$mounted" ]; then diskutil unmount "$mounted" >/dev/null || echo "Please eject $mounted."; fi
    # Never recursively remove a directory that could contain a mounted filesystem.
    rm -f "$work"/*.plist
    rmdir "$work/esp" "$work" 2>/dev/null || :
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# Map the named APFS volume through its physical store, never by disk number.
apfs=$work/apfs.plist
diskutil apfs list -plist > "$apfs"
i=0
match=
while get "$apfs" "Containers.$i.ContainerReference" >/dev/null; do
    j=0
    while get "$apfs" "Containers.$i.Volumes.$j.DeviceIdentifier" >/dev/null; do
        name=$(get "$apfs" "Containers.$i.Volumes.$j.Name" || :)
        if [ "$(printf %s "$name" | tr '[:upper:]' '[:lower:]')" = "$(printf %s "$volume" | tr '[:upper:]' '[:lower:]')" ]; then
            [ -z "$match" ] || die 'Multiple volumes have that name.'
            match=Containers.$i
            system_volume=$match.Volumes.$j
        fi
        j=$((j+1))
    done
    i=$((i+1))
done
[ -n "$match" ] || die "Cannot find APFS volume $volume. Check diskutil apfs list."
case "$action" in
    --check-running|--finish)
        [ "$volume" = LunarMac ] || die 'Automatic install requires LunarMac.'
        diskutil info -plist / > "$work/root.plist"
        running=$(get "$work/root.plist" APFSContainerReference || get "$work/root.plist" ParentWholeDisk)
        [ "$running" = "$(get "$apfs" "$match.ContainerReference")" ] &&
            [ "$(get "$apfs" "$system_volume.Roles.0")" = System ] &&
            [ "$(get "$work/root.plist" VolumeName | tr '[:upper:]' '[:lower:]')" = lunarmac ] ||
            die 'Boot the LunarMac System volume, not Recovery or another installation.'
        ;;
esac
if get "$apfs" "$match.PhysicalStores.1.DeviceIdentifier" >/dev/null; then
    die 'Multi-disk APFS containers are unsupported.'
fi
store=$(get "$apfs" "$match.PhysicalStores.0.DeviceIdentifier") || die 'Missing APFS store.'
diskutil info -plist "$store" > "$work/store.plist"
disk=$(get "$work/store.plist" ParentWholeDisk)
diskutil info -plist "$disk" > "$work/disk.plist"
media=$(get "$work/disk.plist" MediaName)
size=$(get "$work/disk.plist" TotalSize || get "$work/disk.plist" Size || get "$work/disk.plist" DiskSize)
printf 'APFS %s -> %s -> %s (%s, %s bytes)\n' "$volume" "$store" "$disk" "$media" "$size"
[ "$(get "$work/disk.plist" Internal)" = true ] || die 'Target must be internal.'
case "$(printf %s "$media" | tr '[:lower:]' '[:upper:]')" in
    *BIWIN*) ;;
    *) die 'The physical disk does not identify as BIWIN.' ;;
esac
[ "$size" -ge 490000000000 ] && [ "$size" -le 535000000000 ] || die 'Expected the 512 GB disk.'
diskutil list -plist "$disk" > "$work/list.plist"
[ "$(get "$work/list.plist" AllDisksAndPartitions.0.DeviceIdentifier)" = "$disk" ] || die 'Disk list mismatch.'
esp=
i=0
while part=$(get "$work/list.plist" "AllDisksAndPartitions.0.Partitions.$i.DeviceIdentifier"); do
    if [ "$(get "$work/list.plist" "AllDisksAndPartitions.0.Partitions.$i.Content" || :)" = EFI ]; then
        [ -z "$esp" ] || die 'Multiple EFI partitions.'
        esp=$part
    fi
    i=$((i+1))
done
[ -n "$esp" ] || die 'No existing EFI system partition on BIWIN.'
diskutil info -plist "$esp" > "$work/part.plist"
[ "$(get "$work/part.plist" ParentWholeDisk)" = "$disk" ] || die 'EFI disk mismatch.'
[ "$(get "$work/part.plist" Content)" = EFI ] || die 'Not an EFI partition.'
printf 'BIWIN EFI = %s. Source = %s\n' "$esp" "$src"
if [ "$action" = --check ] || [ "$action" = --check-running ]; then
    echo 'Disk mapping only. No changes made.'
    exit 0
fi
bootargs=$(get "$config" NVRAM.Add.7C436110-AB2A-4BBB-A880-FE41995C9F82.boot-args)
case " $bootargs " in
    *" -intelxe_nofb "*) die 'Setup-GOP is temporary. Test a normal profile before installing.' ;;
    *" x1profile=14Panel "*|*" x1profile=14Both "*|*" x1profile=14Fit "*|*" x1profile=14InstallQHD "*|*" x1profile=14InstallHD "*)
        die 'Temporary USB profile. Reboot with Start or Daily first.' ;;
esac
if [ "$action" = --finish ]; then
    kit=${src%/EFI}
    active=" $(sysctl -n kern.bootargs) "
    case "$active" in
        *" x1profile=14Start "*) tested=Start ;;
        *" x1profile=14Daily "*) tested=Daily ;;
        *" x1profile=14QHD "*) tested=QHD ;;
        *" x1profile=14HD "*) tested=HD ;;
        *" x1profile=14QHDWiFi "*) tested=QHDWiFi ;;
        *" x1profile=14HDWiFi "*) tested=HDWiFi ;;
        *) die 'The running system did not boot a final v14 profile.' ;;
    esac
    cmp -s "$config" "$kit/Profiles/$tested/config.plist" || die 'USB and running profile differ.'
    (cd "$kit" && shasum -a 256 -c Kit.sha256 >/dev/null) || die 'Kit verification failed.'
fi
[ "$(id -u)" = 0 ] || die 'Use Recovery Terminal or sudo.'
[ -z "$(get "$work/part.plist" MountPoint || :)" ] || die "Unmount $esp before installing."
if [ "$action" = --install-register ]; then
    [ "$(get "$config" UEFI.Quirks.RequestBootVarRouting)" = true ] || die 'Boot variable routing is required.'
    echo 'The internal OpenCore will register itself FIRST in firmware when launched.'
fi
if [ "$action" != --finish ]; then
    printf 'Type INSTALL-BIWIN to copy the tested EFI to %s: ' "$esp"
    read -r answer
    [ "$answer" = INSTALL-BIWIN ] || die 'Cancelled.'
fi
# Recheck hardware after the confirmation prompt, before mounting anything.
diskutil info -plist "$disk" > "$work/confirmed.plist"
[ "$(get "$work/confirmed.plist" MediaName)" = "$media" ] &&
    [ "$(get "$work/confirmed.plist" TotalSize || get "$work/confirmed.plist" Size || get "$work/confirmed.plist" DiskSize)" = "$size" ] &&
    [ "$(get "$work/confirmed.plist" Internal)" = true ] || die 'Physical disk changed.'
diskutil info -plist "$esp" > "$work/confirmed-part.plist"
[ "$(get "$work/confirmed-part.plist" Content)" = EFI ] &&
    [ "$(get "$work/confirmed-part.plist" ParentWholeDisk)" = "$disk" ] &&
    [ "$(get "$work/confirmed-part.plist" DiskUUID || :)" = "$(get "$work/part.plist" DiskUUID || :)" ] &&
    [ -z "$(get "$work/confirmed-part.plist" MountPoint || :)" ] || die 'EFI changed or already mounted.'
mkdir "$work/esp"
diskutil mount -mountPoint "$work/esp" "$esp"
mounted=$esp
diskutil info -plist "$esp" > "$work/mounted.plist"
actual=$(get "$work/mounted.plist" MountPoint)
[ -n "$actual" ] && [ "$(cd -P "$actual" && pwd)" = "$work/esp" ] || die 'Unexpected mount point.'
[ "$(get "$work/mounted.plist" ParentWholeDisk)" = "$disk" ] || die 'Disk changed.'
[ "$(get "$work/mounted.plist" Content)" = EFI ] || die 'Target partition changed.'
[ "$(get "$work/mounted.plist" DeviceIdentifier)" = "$esp" ] || die 'Wrong device mounted.'
[ "$(get "$work/mounted.plist" DiskUUID || :)" = "$(get "$work/part.plist" DiskUUID || :)" ] || die 'Mounted EFI identifier changed.'
dest=$work/esp/EFI
[ ! -e "$dest/Microsoft" ] || die 'Windows boot files detected.'
[ ! -e "$dest/OC" ] && [ ! -e "$dest/BOOT" ] || die 'Existing OC or BOOT found. No replacements made.'
mkdir -p "$dest"
stage=$(mktemp -d "$dest/X1stage.XXXXXXXX")
cp -R "$src/OC" "$src/BOOT" "$stage/"
diff -qr "$src/OC" "$stage/OC" && diff -qr "$src/BOOT" "$stage/BOOT" || die 'Copy verification failed.'
if [ "$action" = --finish ]; then
    cmp -s "$stage/OC/config.plist" "$kit/Profiles/$tested/config.plist" || die 'Staged profile mismatch.'
fi
if [ "$action" = --install-register ]; then
    plutil -replace Misc.Boot.LauncherOption -string Full "$stage/OC/config.plist"
    plutil -convert xml1 "$stage/OC/config.plist"
    [ "$(get "$stage/OC/config.plist" Misc.Boot.LauncherOption)" = Full ] || die 'Registration option not saved.'
fi
[ ! -e "$dest/OC" ] && [ ! -e "$dest/BOOT" ] || die 'Target changed during copy.'
mv "$stage/OC" "$dest/OC"
if ! mv "$stage/BOOT" "$dest/BOOT"; then
    mv "$dest/OC" "$stage/OC" || die 'Copy interrupted. Inspect EFI/OC before retrying.'
    die 'Could not publish the boot directory.'
fi
sync
echo 'Installed. Shut down, remove the USB and choose BIWIN / UEFI OS in firmware.'
echo 'Manual boot path: EFI/OC/OpenCore.efi'
