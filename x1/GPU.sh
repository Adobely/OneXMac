#!/bin/bash
# OneXMac X1 Air v13. Only on the running Tahoe installation.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
export COPYFILE_DISABLE=1
die() { printf '停止：%s\n' "$*" >&2; exit 1; }
[ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = x86_64 ] && [ "$(uname -r | cut -d. -f1)" = 25 ] || die '请进入 Intel 版 macOS Tahoe 桌面。'
cd -P "$(dirname "$0")"
action=${1:-check}
base=/Library
backup="$base/Application Support/OneXMac-X1Air-v13"
kc="$base/KernelCollections/AuxiliaryKernelExtensions.kc"
items=(Extensions/IntelXeFB.kext Extensions/NMXAccel.kext Extensions/NMXAGDC.kext
       GPUBundles/NVMTLDriverLib.bundle GPUBundles/nvmtl GPUBundles/nvmtl-allow.txt)
case "$action" in
    check|install)
        [ -f payload.tar ] && [ -f payload.sha256 ] || die '请在完整的 X1Air 文件夹内运行。'
        digest=7fd23d55dc331c537bbb53feeaa833259af84f61457b8edac4c07c23d0e69339
        [ "$(cat payload.sha256)" = "$digest  payload.tar" ] || die '请使用随包载荷，不能混用 v12。'
        shasum -a 256 -c payload.sha256 || die '驱动包不完整，请重新解压。'
        args=" $(sysctl -n kern.bootargs) "
        case "$args" in
            *" x1profile=14InstallQHD "*|*" x1profile=14InstallHD "*) dpi=0 ;;
            *) dpi=1 ;;
        esac
        for need in -intelxe_allow_lnl "intelxefb_hidpi=$dpi" amfi_get_out_of_my_way=0x1; do
            case "$args" in *" $need "*) ;; *) die "当前 EFI 缺少 $need，请从本版正常配置启动。" ;; esac
        done
        if [ "$dpi" = 1 ]; then
            case "$args" in *" -intelxefb_noscale "*) die '当前启动配置禁止缩放。' ;; esac
        fi
        case "$args" in *" -intelxe_nofb "*|*" -intelxefb_norotate "*|*" -intelxe_off "*) die '当前启动配置禁止正常显示或旋转。' ;; esac
        loaded=$(kmutil showloaded 2>/dev/null || :)
        echo "$loaded" | grep -Ei 'io\.github\.yusufklncc\.IntelXe([[:space:](]|$)' >/dev/null || die '未检测到 EFI 注入的 IntelXe，先核对启动盘。'
        [ ! -e "$base/GPUBundles/NVMTLDriver.bundle" ] || die '检测到其他版本的 NVMTLDriver.bundle，请先核对，未覆盖。'
        [ ! -e "$backup" ] || die '已有 OneXMac 驱动备份，不能再次覆盖。先检查上次安装状态。'
        [ "$action" != check ] || { echo '预检通过，尚未安装。'; exit 0; } ;;
    rollback)
        [ -f "$backup/installed" ] || die '没有找到此工具已完成的安装记录。' ;;
    *) die '用法：bash GPU.sh check 或 sudo bash GPU.sh install / rollback' ;;
esac
[ "$(id -u)" = 0 ] || die '写入或回退需要 sudo。'
[ -d "$base/KernelCollections" ] && [ -e /System/Library/KernelCollections/BootKernelExtensions.kc ] || die '系统内核集合不可用。'
echo "操作：$action。仅更改当前 macOS 的 /Library 图形组件和 AuxKC。"
printf '输入 X1 并按回车确认：'
read -r answer
[ "$answer" = X1 ] || die '已取消。'
umask 077
work=$(mktemp -d "$base/.OneXMac.XXXXXXXX")
moved=0
saving=0
committed=0
# Keep the last complete kernel collection until a new one builds.
cleanup() {
    local rc=$? item i
    trap - EXIT INT TERM HUP
    set +e
    if [ "$committed" = 0 ] && [ "$moved" -gt 0 ]; then
        echo '生成失败，正在恢复原文件。'
        for ((i=moved-1; i>=0; i--)); do
            item=${items[i]}
            if [ -e "$base/$item" ]; then
                mv "$base/$item" "$work/rejected-$i" || { echo "请保留 $work 并检查 $item"; exit 1; }
            fi
            if [ -e "$work/old/$item" ]; then
                mv "$work/old/$item" "$base/$item" || { echo "旧文件保留在 $work/old"; exit 1; }
            fi
        done
    fi
    if [ "$saving" = 1 ] && [ "$committed" = 0 ]; then rm -rf "$backup"; fi
    if [ -e "$work/build.log" ] && [ "$rc" != 0 ]; then tail -n 35 "$work/build.log"; fi
    rm -rf "$work"
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP
mkdir -p "$work/old/Extensions" "$work/old/GPUBundles" "$work/new"
if [ "$action" = install ]; then
    echo '检查驱动与运行库…'
    cp payload.tar "$work/payload.tar"
    (cd "$work"; printf '%s  payload.tar\n' "$digest" | shasum -a 256 -c -)
    tar -xf "$work/payload.tar" -C "$work/new"
    for item in "${items[@]}"; do [ -e "$work/new/$item" ] || die "缺少 $item"; done
    [ -s "$work/new/GPUBundles/NVMTLDriverLib.bundle/Contents/MacOS/air-runtime/libLLVM.dylib" ] || die '缺少 LLVM 运行库。'
    for k in IntelXeFB NMXAccel NMXAGDC; do
        [ -s "$work/new/Extensions/$k.kext/Contents/MacOS/$k" ] || die "缺少 $k"
        plutil -lint "$work/new/Extensions/$k.kext/Contents/Info.plist" >/dev/null
    done
    for item in "${items[@]:0:4}"; do
        codesign --force --sign - "$work/new/$item"
        codesign --verify "$work/new/$item"
    done
    chown -R root:wheel "$work/new"
    chmod -R u+rwX,go+rX,go-w "$work/new"
    mkdir "$backup"
    saving=1
    mkdir -p "$backup/old/Extensions" "$backup/old/GPUBundles"
else
    ditto "$backup/old" "$work/new"
fi
if [ ! -d "$base/GPUBundles" ]; then mkdir -m 755 "$base/GPUBundles"; fi
for item in "${items[@]}"; do
    [ ! -L "$base/$item" ] || die "$item 是符号链接，未替换。"
    if [ -e "$base/$item" ]; then mv "$base/$item" "$work/old/$item"; fi
    moved=$((moved+1))
    if [ -e "$work/new/$item" ]; then mv "$work/new/$item" "$base/$item"; fi
done
if [ "$action" = install ]; then
    ditto "$work/old" "$backup/old"
    touch "$backup/installed"
fi
echo '正在重建辅助内核扩展集合，请保持供电…'
ka=(--allow-missing-kdk)
if [ -f /System/Library/Kernels/kernel ]; then ka+=(--kernel /System/Library/Kernels/kernel); fi
kmutil create -n aux --volume-root / "${ka[@]}" \
    -B /System/Library/KernelCollections/BootKernelExtensions.kc \
    -S /System/Library/KernelCollections/SystemKernelExtensions.kc \
    --repository "$base/Extensions" -A "$work/new.kc" -z >"$work/build.log" 2>&1 || die 'kmutil 构建失败。'
[ -s "$work/new.kc" ] || die '未生成新的 AuxKC。'
chmod 644 "$work/new.kc"
trap '' HUP INT TERM
mv -f "$work/new.kc" "$kc"
committed=1
trap 'exit 1' HUP INT TERM
if [ "$action" = rollback ]; then
    mv "$backup" "$work/previous"
    echo '已恢复本次安装前的组件，请重启。'
else
    echo '写入完成。若系统设置“隐私与安全性”提示批准扩展，请核对后允许。然后重启，运行 bash Check.sh。'
fi
