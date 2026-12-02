# OneXMac · 在 OneXPlayer X1 Air 上原生启动 macOS Tahoe

目标是在 X1 Air 上从外置介质启动 x86_64 版 macOS Tahoe 26，先进入恢复环境，再验证安装后的桌面和图形加速。目前没有这台机器的启动记录，仓库也没有经过真机验证的 OpenCore EFI。第一步是在原装 Windows 里确认硬件，第二步是在 UEFI 下记录固件交给引导程序的显示模式。

## 已确认的真机配置

机主提供的 HWiNFO 系统摘要显示，主板为 **ONE-NETBOOK ONEXPLAYER X1Air**，CPU 为 **Core Ultra 7 258V**（4P + 4E），集显为 **Arc 140V**（8 个 Xe 核心），内存为 **32 GB**，UEFI BIOS 版本为 **2.05**。这些是 Windows 中观察到的数据。显卡的实际 PCI ID 和内屏型号尚待采集。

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

如果本机策略阻止运行脚本，可先通过设备管理器取得最关键的两项。在“显示适配器 → Intel Arc 140V → 属性 → 详细信息 → 硬件 ID”复制第一行。再在“监视器 → 内置显示器对应条目”下用相同方法复制硬件 ID。选择的属性应为“硬件 ID”，设备实例路径可能含个体标识。

## 在 UEFI 下检查固件输出

第二阶段使用 `X1Probe.efi`。它在已运行的 x64 UEFI Shell 中读取 CPUID、当前控制台的 GOP 模式和 PCI 显示控制器，屏幕显示结果后返回 Shell。它不写磁盘或更改启动项。若固件未在控制台句柄上提供 GOP，输出会标明缺失，其他检查仍会继续。

预编译包位于 `probe/prebuilt/X1Probe-x64.zip`。解压后 `X1Probe.efi` 的 SHA-256 为 `3fdf5a74a07a91dc760d8a14f60e66b77d69fbf74868387e6298ba80d7342e55`。如果自行构建，请在 x86_64 Debian/Ubuntu 上安装 `build-essential`、`binutils` 和 `gnu-efi`（3.x），从项目根目录运行以下命令。

```sh
make -C probe
```

将解压得到的 `X1Probe.efi`（或自行构建的 `probe/build/X1Probe.efi`）放到一个 FAT32 U 盘的根目录。在已有的 UEFI Shell 中输入 `map -r`，切换到 U 盘所对应的 `fsN:`（以实际数字替换 N），用 `ls` 确认看到该文件，然后输入 `X1Probe.efi` 并拍下输出。正常启动 Windows 后即可拔掉 U 盘。这个程序是未签名的 UEFI 应用，能否运行取决于当前固件策略。完成第一阶段的 Windows 采集无需进入 UEFI 或更改 BIOS。

探针已在 QEMU/OVMF 中完成两次启动测试。有虚拟显卡时读到 `1280×800 BGRX8` 和 PCI ID `1234:1111`，仅有串口时正常报告 GOP 和显示设备缺失。X1 Air 的固件输出及 Tahoe 启动情况待实测。

## 真机验证顺序

| 阶段 | 记录什么 | 可以据此确认什么 |
| --- | --- | --- |
| 1. 原装系统 | 上述 JSON，注明使用了内屏还是外接显示器，并记录连接方式 | CPU SKU、PCI 设备和固件版本，作为后续对照 |
| 2. UEFI | 在 UEFI Shell 运行本项目的 X1Probe，拍下 CPU 和当前 GOP 模式，并注明在哪块屏上看到输出 | 该次启动时固件提供了哪些显示信息。GOP 是 UEFI 的图形输出协议 |
| 3. x86_64 Tahoe 恢复环境 | 记录具体 Tahoe build、OpenCore 版本和启动介质，从启动菜单到最后可见输出按顺序拍照。进入恢复终端后记录 `uname -m` 和 `sw_vers` | 引导菜单、Darwin 内核和恢复环境是三个不同的进度点。若画面消失，最后一张照片只定位到最后可见阶段 |
| 4. 外置盘系统 | 选定外置目标盘后测试启动，在桌面记录内屏、外屏、USB 输入与目标盘情况 | 已安装系统能否启动，各外设是否可用 |
| 5. Xe2 加速 | 记录 `system_profiler SPDisplaysDataType`，用 Metal 小程序选定该 GPU，提交命令并核对读回结果 | 该 GPU 能否执行 Metal 工作负载。仅有桌面画面或设备名称还不足以判定 |

第一次测试建议保留内置盘的 Windows，从一次性启动菜单选择外置介质。有关 OpenCore 的字段含义和日志设置，按实际使用的版本查阅同一发行包中的配置手册。后续配置需要本机 ACPI、实际存储控制器和启动日志。[OpenCore 官方发行包](https://github.com/acidanthera/OpenCorePkg/releases)
