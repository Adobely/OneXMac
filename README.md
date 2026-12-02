# OneXMac · 在 OneXPlayer X1 Air 上原生启动 macOS Tahoe

目标是在 X1 Air 上保留 Windows 11，通过 UEFI 选择 Windows Boot Manager 或 OpenCore，原生启动 x86_64 版 macOS Tahoe 26。现已取得 Windows 真机硬件记录。下一次实验从独立 U 盘启动，先验证固件菜单和内屏，再推进到 Tahoe 恢复环境。尚无该机器启动 Tahoe 或运行 Xe2 Metal 的记录。

## 已确认的真机配置

机主提供的 HWiNFO 系统摘要显示，主板为 **ONE-NETBOOK ONEXPLAYER X1Air**，CPU 为 **Core Ultra 7 258V**（4P + 4E），集显为 **Arc 140V**（8 个 Xe 核心），内存为 **32 GB**，UEFI BIOS 版本为 **2.05**。以下为 Windows 本机查询结果。

| 项目 | 实测值 |
| --- | --- |
| Arc 140V | PCI `8086:64A0`，子系统 `22128086`，修订 `04` |
| 内屏 | `YHBX1P23`，硬件 ID `MONITOR\HSX0A23`。物理连接方式待核实 |
| NVMe 控制器 | `1DEE:2268`（修订 `03`）和 `1E4B:1602`（修订 `01`）。尚未将各控制器对应到具体 SSD |
| 当前 Windows 和系统启动文件 | HS-SSD-DK4000 2048G，本次为磁盘 1，约 1908 GiB，`IsBoot=True`、`IsSystem=True` |
| 另一块 SSD | BIWIN Mini SSD 512GB，本次为磁盘 0，约 477 GiB，两项均为 `False`。盘中内容及用途待机主确认 |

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

## 从 U 盘验证 OpenCore 和内屏

这台机器下一步可以直接测试 OpenCore。将菜单测试包解压到一个已有 FAT32 分区、没有 EFI 启动文件的备用 U 盘根目录。接入键盘，从固件的一次性菜单选择 U 盘，选中 **X1 Hardware Probe** 后按回车。拍下包含 `Console GOP` 和 `PCI display` 的屏幕，按任意键会返回菜单。关机后拔掉 U 盘即可从原有 Windows Boot Manager 启动。当前包只提供启动前检测。[下载 OpenCore 菜单测试包](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-UEFI-menu.zip) · [操作与构建步骤](boot/README.md)

若 OpenCore 菜单没有出现，可以用另一个 FAT32 U 盘直接启动同一探针，区分故障发生在固件加载 EFI 应用时，还是在 OpenCore 启动后。直接启动包解压后，程序位于 `EFI\BOOT\BOOTX64.EFI`。如果固件提示 `Security Violation`，记下原文即可。[直接启动探针](https://raw.githubusercontent.com/Adobely/OneXMac/main/probe/prebuilt/X1-USB-Preflight-x64.zip)

两条路径均已在 QEMU/OVMF 的虚拟 USB 设备上测试。虚拟固件提供了 `1280×800 BGRX8` 的 GOP 模式和 `1234:1111` 的虚拟显卡，按键后探针正常返回。这些数值来自虚拟机，X1 Air 实测时保留其实际输出。

若已有 x64 UEFI Shell，亦可解压 `probe/prebuilt/X1Probe-x64.zip` 后从 Shell 运行 `X1Probe.efi`。在 x86_64 Debian/Ubuntu 上安装 `build-essential`、`binutils`、`gnu-efi` 3.x 和 `zip` 后，执行 `make -C probe` 可构建 Shell 版本，执行 `make -C probe usb` 可生成直接启动包。

## 真机验证顺序

| 阶段 | 记录什么 | 可以据此确认什么 |
| --- | --- | --- |
| 1. 原装系统 | 上述 JSON，注明使用了内屏还是外接显示器，并记录连接方式 | CPU SKU、PCI 设备和固件版本，作为后续对照 |
| 2. UEFI | 从 U 盘运行 X1Probe，拍下 CPU 和当前 GOP 模式，并注明在哪块屏上看到输出 | 固件能否从可移动介质运行 x64 EFI 应用，以及内屏在此阶段是否能显示。GOP 是 UEFI 的图形输出协议 |
| 3. x86_64 Tahoe 恢复环境 | 记录具体 Tahoe build、OpenCore 版本和启动介质，从启动菜单到最后可见输出按顺序拍照。进入恢复终端后记录 `uname -m` 和 `sw_vers` | 引导菜单、Darwin 内核和恢复环境是三个不同的进度点。若画面消失，最后一张照片只定位到最后可见阶段 |
| 4. 外置盘系统 | 选定外置目标盘后测试启动，在桌面记录内屏、外屏、USB 输入与目标盘情况 | 已安装系统能否启动，各外设是否可用 |
| 5. Xe2 加速 | 记录 `system_profiler SPDisplaysDataType`，用 Metal 小程序选定该 GPU，提交命令并核对读回结果 | 该 GPU 能否执行 Metal 工作负载。仅有桌面画面或设备名称还不足以判定 |

双系统初期从固件的一次性菜单进入 U 盘，日常使用继续选 Windows Boot Manager。待 Tahoe 恢复终端能报告 `x86_64` 和实际的 26.x 构建号，再测试恢复环境是否识别网络与候选目标盘。机主确认用途和备份后，才在选定的独立目标盘安装 Tahoe，把最终验证过的 OpenCore 放在该盘自己的 EFI 系统分区。磁盘号可能随环境改变，安装前按型号、容量和分区重新识别。[OpenCore 双盘指南](https://dortania.github.io/OpenCore-Multiboot/empty/diffdisk.html) · [Intel 恢复介质说明](https://dortania.github.io/OpenCore-Install-Guide/installer-guide/windows-install.html)
