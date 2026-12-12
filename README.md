# OneXMac · 在 OneXPlayer X1 Air 上原生启动 macOS Tahoe

目标是在 BIWIN Mini SSD 512GB 上运行 macOS Tahoe，保留另一块 2TB SSD 的 Windows Boot Manager。安装阶段优先用 HDMI 采集卡查看完整横屏。

## Tahoe v14.1 · 16:9 采集卡安装

**OpenCore 里找不到 Recovery 时**，先检查引导 U 盘根目录。引导与驱动包没有内置 Apple 恢复镜像。将原盘备份中的 `com.apple.recovery.boot` 放回 `EFI` 旁边。没有备份时，[下载 Windows 恢复工具](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-recovery/OneXMac-Recovery-Win64.zip)，在电脑上解压后双击 `Get-Recovery.cmd`，看到 `READY` 后把生成的整个文件夹复制过去。重启选 U 盘名后带 `(dmg)` 的一项。[详细步骤与源码](boot/recovery/) · [工具 SHA-256](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-recovery/SHA256SUMS.txt)

**[v14 覆盖更新包](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-v14.1-Capture-Update.zip)** · [完整引导与驱动包](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-v14.1/OneXMac-X1Air-v14.1.zip) · [恢复终端与采集卡设置](docs/x1-capture.md) · [完整包 SHA-256](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-v14.1/SHA256SUMS.txt)

已有原版 v14 时，备份后把更新包合并到引导 U 盘的根目录，保留原来的恢复文件。默认请求 2560×1440，关闭启动日志。用 Switch-Capture.cmd 选 2 可切回 1920×1080 安装配置。实际输出取决于固件、采集卡和驱动。另一支 U 盘的 InstallAssistant.pkg 和原来的安装命令不变。

构建和核验命令如下。先准备已发布的 v14 完整包、Python 3.10+ 和对应平台的 OpenCore 1.0.9 ocvalidate。仓库内已有 X1Capture，按需使用 Zig 0.14.1 重新编译。

```sh
zig cc -target x86_64-macos.13.0 -O2 -g0 -Wall -Wextra -Werror x1/X1Capture.c -o x1/X1Capture
python3 boot/build_capture.py OneXMac-X1Air-v14.zip full.zip patch.zip
python3 boot/verify_capture.py OneXMac-X1Air-v14.zip patch.zip full.zip /path/to/ocvalidate
```

## Tahoe v14 · 重新制作 U 盘与迁移引导

**[下载 OneXMac-X1Air-v14.zip 完整引导与驱动包](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-v14/OneXMac-X1Air-v14.zip)** · [一步一步安装和回退](docs/x1-v14.md) · [SHA-256](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-v14/SHA256SUMS.txt)

从干净的 FAT32 U 盘启动已装好的 LunarMac，首次直接选 LunarMac。1 号保留固件默认显示模式，2 号可单独试验登录前的 IntelXeFB。桌面运行 OneXMac.command 安装图形组件，重启后再次运行，检查 Metal、横屏和当前配置，确认目标盘后自动复制到 BIWIN。保留现有 Windows 引导。包内没有 macOS 系统镜像。请先阅读实验性驱动和安全设置说明。

X1 Air BIOS 2.05 的固件模式页实测 GOP #0 为 2560×1600，行跨度仅 1600 像素。v14 不再默认请求 1600×2560，也不使用早先的强制旋转。启动画面、登录窗口和桌面由不同组件绘制，当前仍待真机验证。

## Tahoe v13 · 旧版下载

**[直接下载 OneXMac-X1Air-v13.zip 完整离线包](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-v13/OneXMac-X1Air-v13.zip)** · [发布页与校验值](https://github.com/Adobely/OneXMac/releases/tag/v13)

下载完整包即可得到 EFI、6 种配置和 X1Air 图形驱动（含 payload.tar）。请保留旧启动盘。GitHub 自动生成的 Source code 和 Code → Download ZIP 仅含源码。

[Arc 140V 安装、2560×1600 内屏试转与 BE201 Wi-Fi](docs/x1-v13.md) · [专用包构建脚本](boot/build_x1.py)

v13 沿用 v12 的引导基础。Daily 恢复 IntelXeFB 所需的缩放功能，加入针对 Tahoe 26.4 及以上 26.x 的 AirportItlwm。支持预览内屏方向和用户登录后自动旋转。先在 U 盘试用，保留原引导。公开版使用通用 SMBIOS 占位值，请勿用它登录 Apple 服务。个人机型信息请仅在本地保留。

## Tahoe v12.1 初始化测试版

[下载 v12.1 更新工具](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-Tahoe-v12.1-Update.zip) · [显示方案、首次设置与 BIWIN 安装步骤](docs/tahoe-v12.md)

已有专用版的机主直接按说明更新原 U 盘。公开工具需要配合自己的 v12 IntelXe `EFI.zip`，用于保留本机标识。默认在进入 macOS 前请求 1920×1080，并限制 IntelXeFB 的缩放模式。先验证画面，再从 macOS 或恢复终端复制到 BIWIN 自己的 EFI 分区。实机显示接管和固件启动项仍需验证。

## 已确认的真机配置

机主提供的 HWiNFO 系统摘要显示，主板为 **ONE-NETBOOK ONEXPLAYER X1Air**，CPU 为 **Core Ultra 7 258V**（4P + 4E），集显为 **Arc 140V**（8 个 Xe 核心），内存为 **32 GB**，UEFI BIOS 版本为 **2.05**。以下为 Windows 本机查询结果。

| 项目 | 实测值 |
| --- | --- |
| Arc 140V | PCI `8086:64A0`，子系统 `22128086`，修订 `04` |
| 内屏 | `YHBX1P23`，硬件 ID `MONITOR\HSX0A23`。机主确认内屏原生竖置，横握时旧版探针画面需要逆时针转 90°。物理连接方式待核实 |
| NVMe 控制器 | `1DEE:2268`（修订 `03`）和 `1E4B:1602`（修订 `01`）。尚未将各控制器对应到具体 SSD |
| 当前 Windows 和系统启动文件 | HS-SSD-DK4000 2048G，本次为磁盘 1，约 1908 GiB，`IsBoot=True`、`IsSystem=True` |
| Tahoe 目标盘 | BIWIN Mini SSD 512GB，Windows 曾列为磁盘 0，约 477 GiB。机主报告系统卷名约为 `LunarMac` |

真机 UEFI 内屏照片显示 CPUID `000B06D1`（family 6、model 189、stepping 1），PCI 显示设备为 `0000:00:02.0 8086:64A0`，修订 `04`、类别 `030000`。旧探针在控制台输出句柄上未取得 GOP（Graphics Output Protocol）模式，照片没有提供固件分辨率。新版遇到这种情况时会继续枚举其他 GOP 句柄并报告可读取的模式。

壹号本公布的 X1 Air 采用 258V，Intel 的 258V 规格也列出 Arc 140V。该 SKU 和配备 130V 的 226V 均可报告设备 ID `64A0`，所以真机记录要同时保留 CPU 完整型号和显卡 PCI ID。[壹号本 X1 Air 公告](https://onexplayerstore.com/blogs/weekly-blog/onexplayer-2025-fall-launch-x1-air-sugar-1-onexgpu-lite-unveiled) · [Intel 258V 规格](https://www.intel.com/content/www/us/en/products/sku/240957/intel-core-ultra-7-processor-258v-12m-cache-up-to-4-80-ghz/specifications.html) · [Intel 226V 规格](https://www.intel.com/content/www/us/en/products/sku/240960/intel-core-ultra-5-processor-226v-8m-cache-up-to-4-50-ghz/specifications.html)

这两款核显都属于 Lunar Lake 的 Xe2 架构。WhateverXe 是一款为部分 Xe-LP 核显适配苹果驱动的 Lilu 插件。它的 Tahoe 成绩来自其他平台，上游明确将 Xe2 及更新架构列为无支持计划。覆盖 `device-id` 只能选择已经实现的驱动后端。当前最具体的图形缺口是 Xe2 在 macOS 下的显示接管及 Metal 加速。[Intel GPU 支持表](https://dgpu-docs.intel.com/overview/support-matrix/omix-support-matrix.html) · [WhateverXe 兼容范围，固定提交 9092eb4](https://github.com/b00t0x/WhateverXe/blob/9092eb48c4865df1136d5f472339ae5c8c735e5c/README.md#no-support-planned) · [上游设备选择说明](https://github.com/b00t0x/WhateverXe/blob/9092eb48c4865df1136d5f472339ae5c8c735e5c/docs/device-selection.md#advanced-override-device-id)

Tahoe 保留了若干 Intel Mac 的启动支持。Apple 的机型清单中没有 X1 Air，Lunar Lake 的 CPU、固件及外设兼容性需要分别实测。[Apple 的 Tahoe 兼容机型](https://support.apple.com/zh-cn/122867)

## 在 X1 Air 的 Windows 中采集硬件

断开外接显示器和显卡坞，让 Windows 只使用内屏。下载并解压项目，在能看到 `tools` 的文件夹中打开 Windows PowerShell 5.1 或更新版本，用普通用户权限运行以下命令。[下载项目 ZIP](https://github.com/Adobely/OneXMac/archive/refs/heads/main.zip)

```powershell
.\tools\Collect-X1Hardware.ps1 -OutputPath .\x1-hardware.json
```

把同一文件夹中生成的 `x1-hardware.json` 发回研究项目所在的聊天。它包含显示和存储控制器的 PCI ID，以及 Windows 能读到的显示器型号和输出类型。若某项为空，请保留 `warnings`，它能说明哪些数据需要补采。脚本在本地读取硬件信息，默认输出文件由 Git 忽略。再次采集请换用新文件名，如 `x1-hardware-02.json`。

`displays[].video_output_technology` 保留驱动报告的原始数值。例如，`11` 表示嵌入式 DisplayPort，`5` 表示 HDMI。驱动也可能只报告通用内置输出，这种结果仍需面板或 ACPI 资料佐证。[微软显示输出类型定义](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/d3dkmdt/ne-d3dkmdt-_d3dkmdt_video_output_technology)

该采集脚本已在 GitHub 的 Windows Server 2022 虚拟机上通过 Windows PowerShell 5.1 测试，成功读取 CPU 和 PCI 设备并生成可解析的 JSON。X1 Air 内屏的实际返回值仍需真机报告。[Windows 测试记录](https://github.com/Adobely/OneXMac/actions/runs/46814960347)

遇到 `PSSecurityException` 时，可以直接在当前 PowerShell 窗口使用 Windows 内置命令。即使当前目录已经是 `tools`，操作也相同。[查看可粘贴的只读命令](docs/windows-quick-check.md)

本机已取得上表列出的数据。要单独补充内屏连接类型，只保留内屏并执行下面一条命令。若驱动没有返回活动面板，保留查询的空结果即可。

```powershell
Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorConnectionParams -Filter 'Active = TRUE' | Select-Object VideoOutputTechnology
```

## 早期 UEFI 诊断记录

旧的逆时针 90° 菜单在这台 X1 Air 上出现黑屏，仅保留作开发对照。它只运行探针，无法启动已安装的 Tahoe。日常测试请用上方 v12.1。[旧版实验记录](boot/README.md)

单独启动探针会保留固件自身的显示方向，可用于对照 OpenCore 接管前后的输出模式。若横屏菜单显示异常，可将 U 盘的 `EFI` 还原为备份版本。[直接启动探针](https://raw.githubusercontent.com/Adobely/OneXMac/main/probe/prebuilt/X1-USB-Preflight-x64.zip) · [旧版菜单包](https://raw.githubusercontent.com/Adobely/OneXMac/26bf49bd04c603f3ac8c2308ed3966fb72e269fd/boot/prebuilt/OneXMac-UEFI-menu.zip)

横屏版已在 QEMU/OVMF 的 `800×1280` 虚拟竖屏上启动。从原始帧缓冲确认了菜单、探针结果和按键返回后的菜单均逆时针转了 90°。测试中探针读到 OpenCore 提供的 `1280×800` 逻辑模式，真机内屏的模式需另行读取。

若已有 x64 UEFI Shell，亦可解压 `probe/prebuilt/X1Probe-x64.zip` 后从 Shell 运行 `X1Probe.efi`。在 x86_64 Debian/Ubuntu 上安装 `build-essential`、`binutils`、`gnu-efi` 3.x 和 `zip` 后，执行 `make -C probe` 可构建 Shell 版本，执行 `make -C probe usb` 可生成直接启动包。

## 真机验证顺序

| 阶段 | 记录什么 | 可以据此确认什么 |
| --- | --- | --- |
| 1. 原装系统 | 上述 JSON，注明使用了内屏还是外接显示器，并记录连接方式 | CPU SKU、PCI 设备和固件版本，作为后续对照 |
| 2. UEFI | 从 U 盘运行 X1Probe，拍下 CPU 和当前 GOP 模式，并注明在哪块屏上看到输出 | 固件能否从可移动介质运行 x64 EFI 应用，以及内屏在此阶段是否能显示。GOP 是 UEFI 的图形输出协议 |
| 3. x86_64 Tahoe 恢复环境 | 记录具体 Tahoe build、OpenCore 版本和启动介质，从启动菜单到最后可见输出按顺序拍照。进入恢复终端后记录 `uname -m` 和 `sw_vers` | 引导菜单、Darwin 内核和恢复环境是三个不同的进度点。若画面消失，最后一张照片只定位到最后可见阶段 |
| 4. BIWIN 上的系统 | 在 BIOS 中选择 BIWIN 并测试启动，在桌面记录内屏、外屏、USB 输入与目标盘情况 | 已安装系统能否启动，各外设是否可用 |
| 5. Xe2 加速 | 记录 `system_profiler SPDisplaysDataType`，用 Metal 小程序选定该 GPU，提交命令并核对读回结果 | 该 GPU 能否执行 Metal 工作负载。仅有桌面画面或设备名称还不足以判定 |

当前验证重点是机主已装好的 Tahoe 首次设置和 BIWIN 独立引导。选择 Windows 时从固件直接启动 Windows Boot Manager。磁盘号可能随环境改变，安装前按型号、容量和分区重新识别。[OpenCore 双盘指南](https://dortania.github.io/OpenCore-Multiboot/empty/diffdisk.html) · [Intel 恢复介质说明](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/windows-install.html)
