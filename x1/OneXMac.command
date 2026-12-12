#!/bin/bash
# Run from the verified v14 USB on the target Tahoe desktop, without sudo.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin COPYFILE_DISABLE=1
umask 077
stop() { printf '\n已暂停。%s\n' "$*" >&2; exit 1; }
[ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = x86_64 ] &&
    [ "$(uname -r | cut -d. -f1)" = 25 ] && [ "$(id -u)" != 0 ] ||
    stop '请在 LunarMac 的 Tahoe 桌面以普通用户运行。'
[ -t 0 ] || stop '请在终端交互运行。'
cd -P "$(dirname "$0")"
case "${1:-setup}" in setup|--boot-only) action=${1:-setup} ;; *) stop '用法：bash OneXMac.command [--boot-only]' ;; esac
[ "$#" -le 1 ] || stop '参数过多。'
echo 'OneXMac v14 · 检查当前系统和启动 U 盘'
shasum -a 256 -c Kit.sha256 >/dev/null || stop '文件校验失败，请重新解压完整包。'
cfg=EFI/OC/config.plist
profile=
for p in Start Panel Daily Both Fit InstallQHD InstallHD QHD HD QHDWiFi HDWiFi; do
    if cmp -s "$cfg" "Profiles/$p/config.plist"; then profile=$p; break; fi
done
[ -n "$profile" ] || stop '请用 v14 的正常配置启动，救援配置不迁移。'
args=" $(sysctl -n kern.bootargs) "
case "$args" in *" x1profile=14$profile "*) ;; *) stop '当前启动参数与 U 盘配置不同，请确认用这支 U 盘重启。' ;; esac
echo "正在运行 $profile，Tahoe $(sw_vers -productVersion)。"
sh Install-LunarMac.sh --check-running || stop '找不到唯一匹配的 BIWIN 512GB 上的 LunarMac 系统，未写入。'
tmp=$(mktemp -d /tmp/OneXMacUI.XXXXXXXX)
stage=
cleanup() {
    [ -z "$stage" ] || rm -f "$stage"
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
if [ "$action" = setup ]; then
    loaded=$(kmutil showloaded 2>/dev/null) || stop '无法检查当前内核扩展。'
    if ! printf '%s\n' "$loaded" | grep -Eq 'com[.]nullmoth[.]NMXAccel([[:space:](]|$)'; then
        [ ! -e /Library/Extensions/NMXAccel.kext ] || stop '已有图形组件但未加载。请检查系统批准提示并从 1 号重启，不要重复安装。'
        bash X1Air/GPU.sh check || stop '图形组件预检未通过。'
        case "$profile" in
            InstallQHD|QHD|QHDWiFi) next=QHD ;;
            InstallHD|HD|HDWiFi) next=HD ;;
            *) next=Start ;;
        esac
        if [ "$(uname -r | cut -d. -f2)" -ge 4 ]; then
            if [ "$next" = Start ]; then next=Daily; else next=${next}WiFi; fi
        fi
        echo "将安装图形组件，成功后 U 盘切到 $next。此轮不写入内置 EFI。"
        [ -f "Profiles/$next/config.plist" ] || stop '缺少桌面配置，请检查完整包。'
        stage=$(mktemp EFI/OC/X1next.XXXXXXXX) || stop '需要可写的测试 U 盘。'
        cp "Profiles/$next/config.plist" "$stage"
        cmp -s "$stage" "Profiles/$next/config.plist" || stop '下一次启动配置校验失败。'
        sudo /bin/bash X1Air/GPU.sh install || stop '安装中止，未迁移引导。'
        mv -f "$stage" "$cfg" || stop "请在 Windows 切换为 $next 后再启动，不可继续使用临时显卡配置。"
        stage=
        sync
        echo "下一次用同一 U 盘的 $next 启动 LunarMac，进入桌面后再运行一次 OneXMac.command。"
        if [ "$next" = Daily ] || [ "$next" = Start ]; then
            echo '若打不开，回 Windows 用 Switch-Profile.cmd 选 1，仍异常再选 5。安装后不要再选 2 或 4。'
        else
            echo '若打不开，回 Windows 用 Switch-Capture.cmd 选 3 或 4（桌面无 Wi-Fi）。'
        fi
        exit 0
    fi
    case "$profile" in Start|Daily|QHD|HD|QHDWiFi|HDWiFi) ;; *) stop '已装 GPU，请改用桌面配置再启动，不迁移临时安装配置。' ;; esac
    printf '%s\n' "$loaded" | grep -Eq 'io[.]github[.]yusufklncc[.]IntelXeFB([[:space:](]|$)' ||
        stop '未加载 IntelXeFB。先检查驱动，未迁移引导。'
    if [[ "$profile" = Daily || "$profile" = *WiFi ]]; then
        if ! printf '%s\n' "$loaded" | grep -Eiq 'com[.]zxystd[.]AirportItlwm([[:space:](]|$)'; then
            stop '未加载无线扩展。采集卡版请用 Switch-Capture.cmd 选 3 或 4，普通版用 Switch-Profile.cmd 选 1。'
        fi
        echo '无线扩展已加载。请在系统设置中验证能否搜索并连接 Wi-Fi。'
    else
        echo '本次未启用无线扩展。'
    fi
    for tool in X1Panel mtl_smoke Panel.sh Check.sh; do
        install -m 700 "X1Air/$tool" "$tmp/$tool"
    done
    bash "$tmp/Check.sh" metal || stop 'Metal 测试未通过，未迁移引导。'
    if [[ "$profile" = QHD* || "$profile" = HD* ]]; then
        echo '采集卡配置不旋转内屏。请在预览中检查四边和菜单栏。如显示异常，取消迁移。'
    else
        line=$("$tmp/X1Panel" inspect) || stop '请只连接内屏，关闭镜像显示后重试。'
        read -r token angle width height pw ph <<<"$line"
        if [ "$width" -lt "$height" ]; then
            [ "$angle" = 0 ] || stop '内屏已有非零旋转，先检查系统显示设置。'
            echo '将预览逆时针 90°。方向正确请在预览时输入 AUTO 并回车。'
            bash "$tmp/Panel.sh" 270 || stop '旋转预览失败，未迁移引导。'
        fi
        line=$("$tmp/X1Panel" inspect) || stop '无法重新检查内屏。'
        read -r token angle width height pw ph <<<"$line"
        [ "$width" -gt "$height" ] && [ "$pw" -gt "$ph" ] ||
            stop '未确认内屏横向显示，未迁移。若需要另一方向，可先用 bash X1Air/Panel.sh 90 预览。'
        echo "已检测到横屏，像素 ${pw}×${ph}，方向 ${angle}°。"
    fi
else
    case "$profile" in Start|Daily|QHD|HD|QHDWiFi|HDWiFi) ;; *) stop '仅允许迁移验证过的桌面配置。' ;; esac
    echo '只迁移当前引导，跳过图形安装、横屏和无线验证。'
fi
echo "下一步自动把已启动的 $profile 引导复制到 BIWIN 的空闲 EFI 目录。保留 U 盘及现有 BIOS 顺序。"
printf '确认桌面正常且上方磁盘为 BIWIN 512GB，请输入 BIWIN 并回车（其余输入取消）：'
read -r answer
[ "$answer" = BIWIN ] || stop '未迁移。'
sudo /bin/sh Install-LunarMac.sh --finish || stop '请检查上面的磁盘或文件提示。保留 U 盘。'
echo '完成。关机拔掉 U 盘，首次从 UEFI 菜单选 BIWIN / UEFI OS，再选 LunarMac。'
