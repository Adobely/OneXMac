# X1 Air 的 OpenCore 启动菜单实验

这个 U 盘用来验证 X1 Air 的固件能否启动 OpenCore，以及内屏和键盘能否在系统加载前使用。当前菜单设为手动选择，仅登记了 X1 Hardware Probe。Windows 仍可从固件原有的 Windows Boot Manager 启动。Tahoe Recovery 及已安装的 macOS 属于后续实验。[下载菜单测试包](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-UEFI-menu.zip)

1. 准备一个已有 FAT32 分区的备用 U 盘。选没有现有 EFI 启动文件的盘，解压测试包到根目录。确认能看到 `U盘:\EFI\BOOT\BOOTX64.EFI` 和 `U盘:\EFI\OC\config.plist`。
2. 接上键盘，重启后在固件的一次性启动菜单里选择该 U 盘的 UEFI 项。Windows 11 也可以通过按住 Shift 点击“重启”进入高级启动。如果“使用设备”列出了这个 U 盘，也可以在这里选它。若固件拒绝未签名应用，拍下报错即可。
3. 看到 **OpenCore Boot Menu**，选 **X1 Hardware Probe** 并按回车。拍下完整结果，尤其是 `Console GOP` 和 `PCI display`，注明用的是内屏还是外接屏。如果黑屏，记录最后看到的文字及发生在按回车之前还是之后。
4. 按任意键返回 OpenCore，再选 **Shutdown**。关机后拔掉 U 盘，通过原来的 Windows Boot Manager 启动 Windows。

## 如何重建

下载上游的 `OpenCore-1.0.8-RELEASE.zip`，保留压缩格式。将它放到本项目源码根目录，在同一目录中使用 Python 3 运行以下命令。[OpenCore 1.0.8](https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.8)

```powershell
py -3 .\boot\build_picker.py .\OpenCore-1.0.8-RELEASE.zip .\OneXMac-UEFI-menu.zip
```

构建程序核对上游 ZIP 的 SHA-256，读取其中原版 x64 引导文件，生成新的 ZIP。输出路径需为新文件。Linux 可使用 `python3` 和相应的路径。探针来自项目内的可移动介质构建，可用 `make -C probe usb` 重建。

配置关闭系统卷扫描和苹果平台身份注入，只启动指定的 EFI 工具。主板自身的 Secure Boot 决定固件是否接受 U 盘上的程序。OpenCore 已设置为显示菜单并等待选择，LauncherOption 为 Disabled。配置通过同一发行包的 ocvalidate，并在 QEMU/OVMF 实测从 FAT32 USB 启动、进入探针、按键返回菜单。X1 Air 的结果需要现场验证。
