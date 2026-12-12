# X1 Air 的 OpenCore 启动菜单实验

**历史诊断包**。本版在 X1 Air 真机上出现黑屏，只用于重现实验。已安装 Tahoe 的设备请查看 [v12.1 更新指南](../docs/tahoe-v12.md)。

X1 Air 的内屏原生竖置。这个包让 OpenCore 菜单和从菜单启动的探针逆时针旋转 90°，目标是让横握设备时文字正向可读。固件自身的启动菜单采用固件的方向设置。OpenCore 当前只登记了 X1 Hardware Probe，Windows 可从固件原有的 Windows Boot Manager 启动。[下载横屏菜单测试包](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-UEFI-menu.zip)

1. 更新已有的 OneXMac 测试 U 盘时，将原来的 `EFI` 文件夹备份到电脑。从新版 ZIP 里把 `EFI` 复制到 U 盘根目录并替换同名文件，保留现有 FAT32 分区。第一次制作可使用没有其他启动文件的 FAT32 备用 U 盘。确认能看到 `U盘:\EFI\BOOT\BOOTX64.EFI` 和 `U盘:\EFI\OC\config.plist`。
2. 接上键盘，重启后在固件的一次性启动菜单里选择该 U 盘的 UEFI 项。Windows 11 也可以通过按住 Shift 点击“重启”进入高级启动。如果“使用设备”列出了这个 U 盘，也可以在这里选它。若固件拒绝未签名应用，拍下报错即可。
3. 横握机器，看到 **OpenCore Boot Menu** 后选 **X1 Hardware Probe** 并按回车。检查两页文字的方向，拍下 `Console GOP`、可能出现的 `GOP handle` 和 `PCI display`。句柄编号用于区分输出，仅凭编号无法确定哪个连接内屏。若新包显示异常，可用备份还原测试 U 盘。
4. 按任意键返回 OpenCore，再选 **Shutdown**。关机后拔掉 U 盘，通过原来的 Windows Boot Manager 启动 Windows。

## 如何重建

下载上游的 `OpenCore-1.0.8-RELEASE.zip`，保留压缩格式。将它放到本项目源码根目录，在同一目录中使用 Python 3 运行以下命令。[OpenCore 1.0.8](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8)

```powershell
py -3 .\boot\build_picker.py .\OpenCore-1.0.8-RELEASE.zip .\OneXMac-UEFI-menu.zip
```

构建程序核对上游 ZIP 的 SHA-256，读取其中原版 x64 引导文件，生成新的 ZIP。输出路径需为新文件。Linux 可使用 `python3` 和相应的路径。探针来自项目内的可移动介质构建，可用 `make -C probe usb` 重建。

配置启用 `ProvideConsoleGop`、`DirectGopRendering`、`AppleEg2Info` 和 `BuiltinGraphics`。OpenCore 1.0.8 的 `ForceDisplayRotationInEFI=270` 会将画面在原生帧缓冲上逆时针旋转 90°。该包以易失变量提供此值，固件若已有同名变量则保留原值。旋转依赖可直接绘制的 GOP。[OpenCore 1.0.8 的像素映射](https://github.com/acidanthera/OpenCorePkg/blob/6fe4d15cb66596d99d8cfedce69d8fc6dad71886/Library/OcBlitLib/OcBlitLib.c#L138-L164)

配置通过同一版本的 ocvalidate。QEMU/OVMF 的 800×1280 虚拟竖屏已验证从 FAT32 USB 启动、菜单与探针均逆时针旋转、按键返回菜单。X1 Air 内屏已显示过上一版探针，强制旋转后真机黑屏。
