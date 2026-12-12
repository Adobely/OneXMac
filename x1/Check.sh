#!/bin/bash
# No wireless names, addresses or platform serials.
set -u
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[ "$(uname -s)" = Darwin ] || exit 1
cd -P "$(dirname "$0")" || exit 1
echo '=== Tahoe / Darwin ==='
sw_vers -productVersion
uname -r
echo '=== 已加载的驱动 ==='
kmutil showloaded 2>/dev/null | grep -Ei 'IntelXe|NMXAccel|NMXAGDC|AirportItlwm|com.zxystd.itlwm' || :
echo '=== 显示和内屏方向 ==='
system_profiler SPDisplaysDataType 2>/dev/null | grep -Ei 'Metal|Resolution|分辨率|芯片组|Chipset|Rotation|旋转' || :
bash Panel.sh status || :
if [ -x /usr/local/bin/rotate_display ]; then echo '旧旋转工具仍在，请避免同时运行。'; fi
echo '=== Wi-Fi ==='
interface=$(networksetup -listallhardwareports 2>/dev/null | awk '/Wi-Fi|AirPort/ {wifi=1; next} wifi && /Device/ {print $2; exit}')
if [ -n "$interface" ]; then
    networksetup -getairportpower "$interface"
    ifconfig "$interface" | grep 'status:' || :
    ipconfig getifaddr "$interface" >/dev/null 2>&1 && echo '已获得 IPv4 地址。'
else
    echo '未发现 Wi-Fi 接口，检查上面的驱动和 Darwin 版本。'
fi
echo '=== PCI 设备（Intel Wi-Fi 7）==='
ioreg -r -c IOPCIDevice -l -w0 -d 1 2>/dev/null | awk '
    function show() {
      if (vendor == "<86800000>" && device ~ /^<(40a8|4077|404d|2b27)0000>$/)
        print "8086:" substr(device,4,2) substr(device,2,2)
    }
    /<class IOPCIDevice,/ {show(); vendor=""; device=""}
    /"vendor-id" =/ {vendor=$NF}
    /"device-id" =/ {device=$NF}
    END {show()}'
if [ "${1:-}" = metal ]; then
    [ -x ./mtl_smoke ] || chmod u+x ./mtl_smoke
    ./mtl_smoke
fi
