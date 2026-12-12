# OneXMac v14.1 · 采集卡横屏安装

[已有 v14 用覆盖包](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-v14.1-Capture-Update.zip) · [完整引导和驱动包](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-v14.1/OneXMac-X1Air-v14.1.zip)

## 两支 U 盘

- 引导盘 A 采用原版 v14 的 FAT32 分区。先备份，Windows 下把覆盖包解压到根目录，合并文件夹并替换同名文件。保留原盘剩余文件，包括 EFI 下的驱动和已有的 com.apple.recovery.boot。切勿删除整个 EFI。自定义过机型信息时请先单独保留。完整包可用于新引导盘，需要另外保留先前可启动的 macOS 恢复介质。
- 安装盘 B 上保留原来的 InstallAssistant.pkg 和安装脚本。采集卡引导包不含 Apple 系统镜像、恢复镜像或这个 pkg。不要把 pkg 拆开或复制到 FAT32。盘 B 不需要重新格式化。

## OpenCore 没有恢复入口时

v14.1 默认显示辅助项，启用签名镜像加载。如果只看到 X1 Panel Check 和 Reset NVRAM，先在 Windows 打开引导 U 盘 A，显示隐藏文件，检查 `EFI` 旁边是否有 `com.apple.recovery.boot`。之前看到的恢复项也可能来自已抹掉的内置盘。

先从备份恢复整个目录。如果没有备份，用 [Windows 下载工具](https://raw.githubusercontent.com/Adobely/OneXMac/refs/heads/download-recovery/OneXMac-Recovery-Win64.zip) 在电脑上获取 Apple 恢复镜像。[使用步骤与来源](../boot/recovery/README.md)

目录中应有同一套 `BaseSystem.dmg` 和 `BaseSystem.chunklist`。旧备份也可能是一对 `RecoveryImage.dmg` 和 `RecoveryImage.chunklist`。保留文件原名和配对，避免放在 EFI 里面或多套一层文件夹。无需重置 NVRAM、重新格式化或更换显示配置。

## 开机前

1. 先让采集卡接收电脑开机，接通 HDMI 和转接器，再启动 X1 Air。先用 16:9。默认 InstallQHD 请求 2560×1440，恢复旧版安装用的单倍缩放参数，关闭详细启动文字和 OpenCore 的屏幕日志。第一次不要运行旧的 Switch-Profile.cmd。
2. 选择 UEFI 引导盘 A，在 OpenCore 选 A 的盘名后带 `(external) (dmg)` 的一项，也可能显示 Recovery 或 macOS Base System。单独一个 InstallAssistant.pkg 不能当作 OpenCore 启动项。
3. 若仍看不到底部或采集卡无信号，回 Windows 在 A 的根目录运行 Switch-Capture.cmd，选 2。这个选项保留 v12.1 和 v13 Setup 的 1920×1080、UIScale=1 和显示启动参数，关闭屏幕日志。它与旧的 Switch-Profile.cmd 中的 2 号不同。
4. 若采集卡软件显示完整桌面但预览画布有黑边，在接收电脑核对采集分辨率和画布比例。OBS 里选中视频采集设备，先重置变换，再按 Ctrl+F 适配画布。不要裁掉底部或拉伸。采集卡的 HDMI 输入上限可能高于 USB 输出上限，例如输入 1440p、采集只有 1080p。画布可以放大图像，无法补出信号源没有输出的像素。

## 在恢复终端安装

画面完整后按你之前验证过的方式从 B 启动安装。可以用 ls /Volumes 和 diskutil list external physical 查看卷名。若 B 仍有 UnPlugged.command 和 InstallAssistant.pkg，在终端先进入该目录，再运行 bash UnPlugged.command。若使用其他安装脚本，沿用其原命令。不要将 installer -pkg 指向恢复环境的 /。目标选择 BIWIN 512GB 上已经准备好的 LunarMac，不再抹盘。不动 2TB Windows 盘。安装重启时仍从 A 启动，优先选 macOS Installer，该项消失后选 LunarMac。保持 B 连接到安装完成。

### 可选的 macOS 显示模式预览

仅在固件菜单画面正常但进入恢复环境又变形时尝试。在图形恢复环境的终端中进入含 Screen.sh 和 X1Capture 的目录。将下方 ONEXMAC 替换为实际卷名。若恢复环境只挂载 B，可在 Windows 事先把 A 上的这两个文件一起复制到 B 的独立目录。无需更改 pkg。

```sh
ls /Volumes
cd "/Volumes/ONEXMAC"
bash Screen.sh list
```

如果识别到唯一可独立设置的外接屏，并列出 2560x1440=yes，可执行 bash Screen.sh 1440。只列出 1920x1080=yes 时用 bash Screen.sh 1080。画面正确，在 15 秒内输入 KEEP 回车，其他输入或超时会尝试恢复。只影响当前会话，重启后失效。仅使用系统列出的 1× 模式，优先 60 Hz。镜像、只有内屏、驱动缺少模式或恢复环境不允许运行时不会强制切换，直接用上面的 2 号。无需关闭系统防护。

## 进入桌面后

采集卡版沿用 v14 的 OneXMac.command 两阶段助手。用终端输入 bash 和一个空格，再把 A 根目录的 OneXMac.command 拖入并回车。首次安装 GPU 组件，成功后自动切换到相同尺寸的桌面配置。重启后在桌面再次运行，检查图形组件和 Metal，人工确认采集卡画面完整，再输入 BIWIN 迁移。采集卡方案不会要求拔掉采集卡、旋转内屏或安装登录自动旋转。安装用的临时配置不能迁移。该过程保留原有 Windows 启动文件和 BIOS 顺序。机型信息是公开占位值，请勿登录 Apple 服务。此实验 EFI 沿用 v14 的 SIP 和 AMFI 设置。

| Switch-Capture.cmd | 引导请求 | 无线 |
| --- | --- | --- |
| 1 / 2 | 安装，1440p / 1080p | 关闭 |
| 3 / 4 | 桌面，1440p / 1080p | 关闭 |
| 5 / 6 | 桌面，1440p / 1080p | Tahoe 26.4 及以上 26.x 尝试加载 BE201 |

GPU 安装后无法启动时先试 3 或 4。旧版启动仍可用 Switch-Profile.cmd 选 1，救援选 5。详细驱动和备份说明见 [v14 指南](https://github.com/Adobely/OneXMac/blob/main/docs/x1-v14.md)。

UEFI 只能向固件请求它支持的分辨率，不能保证某个物理接口接管输出。X1 Panel Check 中的 Console GOP 是启动控制台状态，和采集软件实际收到的尺寸可能不同。关闭日志只处理白字残留，能否显示全画面取决于输出模式、驱动和采集设备。若仍裁切，请记录 Console GOP、FB bytes、采集软件实际输入大小及预览四边。
