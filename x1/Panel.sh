#!/bin/bash
# Use only from an interactive Tahoe desktop, never as root.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
umask 077
fail() { echo "$*" >&2; exit 1; }
[ "$(uname -s)" = Darwin ] && [ "$(id -u)" != 0 ] || fail '请在 macOS 桌面运行，不要加 sudo。'
here=$(cd -P "$(dirname "$0")" && pwd)
tool="$here/X1Panel"
label=io.onexmac.x1air.panel
apps="$HOME/Library/Application Support/OneXMac-X1Air"
agents="$HOME/Library/LaunchAgents"
agent="$agents/$label.plist"

inspect() {
    local line
    line=$("$tool" inspect) || return 1
    read -r token angle w h pw ph <<<"$line"
    [ -n "$token" ] && [ -n "$ph" ]
}

# Only a logged-in user's session is affected. Launch once at the next login.
enable_login() {
    [ ! -e "$agent" ] && [ ! -e "$apps" ] || fail '已有配置，请先执行 bash Panel.sh off。'
    mkdir -p "$agents" "$(dirname "$apps")"
    mkdir "$apps"
    install -m 755 "$tool" "$apps/X1Panel"
    install -m 644 "$here/Panel.sh" "$apps/Panel.sh"
    local plist="$apps/login.plist"
    plutil -create xml1 "$plist"
    plutil -insert Label -string "$label" "$plist"
    plutil -insert RunAtLoad -bool YES "$plist"
    plutil -insert LimitLoadToSessionType -string Aqua "$plist"
    plutil -insert ProgramArguments -json '[]' "$plist"
    plutil -insert ProgramArguments.0 -string /bin/bash "$plist"
    plutil -insert ProgramArguments.1 -string "$apps/Panel.sh" "$plist"
    plutil -insert ProgramArguments.2 -string login "$plist"
    plutil -insert ProgramArguments.3 -string "$target" "$plist"
    plutil -insert ProgramArguments.4 -string "${original%-*}" "$plist"
    plutil -lint "$plist" >/dev/null
    mv "$plist" "$agent"
    echo '下次登录此用户后生效。可用 bash Panel.sh off 取消。'
}

case "${1:-status}" in
    off)
        if [ -f "$agent" ]; then
            [ "$(plutil -extract Label raw -o - "$agent")" = "$label" ] &&
            [ "$(plutil -extract ProgramArguments.1 raw -o - "$agent")" = "$apps/Panel.sh" ] || fail '已有其他配置，未移除。'
            launchctl bootout "gui/$(id -u)/$label" >/dev/null 2>&1 || :
            rm "$agent"
        fi
        rm -f "$apps/Panel.sh" "$apps/X1Panel" "$apps/login.plist"
        rmdir "$apps" 2>/dev/null || :
        echo '已停用登录旋转。当前方向保持不变。'
        exit 0 ;;
    login)
        case "${2:-}" in 90|270) target=$2 ;; *) exit 1 ;; esac
        sleep 6
        case " $(sysctl -n kern.bootargs) " in *" -intelxe_nofb "*|*" -intelxefb_noscale "*) exit 0 ;; esac
        inspect || exit 0
        [ "${token%-*}" = "${3:-}" ] && [ "$angle" = 0 ] && [ "$pw" = 1600 ] && [ "$ph" = 2560 ] || exit 0
        # The validated launch agent never retries on failure.
        "$tool" set "$token" "$target" ; exit $? ;;
    status|0|90|270) ;;
    *) fail '用法：bash Panel.sh [status|270|90|0|off]' ;;
esac
[ -x "$tool" ] || chmod u+x "$tool"
inspect || fail '没有识别到唯一活动内屏，或正处于镜像状态。请先关闭镜像，确认 IntelXeFB 已加载。'
echo "内屏 $token，当前方向 $angle°，显示 ${w}×${h}，像素 ${pw}×${ph}"
target=${1:-status}
[ "$target" != status ] || exit 0
if [ "$target" = 0 ]; then "$tool" set "$token" 0; exit 0; fi
[ -t 0 ] || fail '预览需要在终端交互运行。'
case " $(sysctl -n kern.bootargs) " in *" -intelxe_nofb "*|*" -intelxefb_noscale "*) fail '请换用 v13 日常 EFI，当前配置关闭了显示驱动或缩放。' ;; esac
[ "$target" != "$angle" ] || { echo '已经是这个方向。'; exit 0; }
original=$token
before=$angle
if [ "$before" = 0 ] && [ "$w" -ge "$h" ]; then fail '当前 0° 已是横屏，不自动切换。'; fi
guard=$(mktemp -d /tmp/x1panel.XXXXXXXX)
arm="$guard/armed"
mkdir "$arm"
restore() {
    if rmdir "$arm" 2>/dev/null; then
        "$tool" set "$original" "$before" || echo '未能还原，请使用系统设置的显示器面板。' >&2
    fi
    rmdir "$guard" 2>/dev/null || :
}
# Independent timeout if the foreground rotation call stalls.
( trap '' HUP INT TERM ; sleep 24 ; restore ) &
trap restore EXIT
trap 'exit 1' INT TERM HUP
echo '试转后 15 秒内输入 KEEP 保留，或 AUTO 保留并设置登录后自动旋转。直接回车或超时尝试恢复。'
"$tool" set "$original" "$target"
sleep 2
inspect || fail '未读到旋转结果。'
[ "$token" = "$original" ] && [ "$angle" = "$target" ] && [ "$w" -gt "$h" ] || fail '未确认横屏，尝试恢复。'
echo "当前内屏像素 ${pw}×${ph}，显示 ${w}×${h}，方向 $angle°"
read -r -t 15 answer || answer=
case "$answer" in
    KEEP|AUTO)
        rmdir "$arm" 2>/dev/null || fail '已超时，请重新预览。'
        rmdir "$guard" 2>/dev/null || :
        trap - EXIT
        echo '保留当前方向。'
        if [ "$answer" = AUTO ]; then
            [ "$pw" = 2560 ] && [ "$ph" = 1600 ] || fail '保留当前方向，未确认 2560×1600，未开自动旋转。'
            enable_login
        fi ;;
    *) echo '尝试恢复原方向。' ;;
esac
