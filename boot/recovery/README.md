# OneXMac · 补回 macOS Recovery

已有原引导盘的 com.apple.recovery.boot 备份时，直接把整个目录放回引导盘，与 EFI 同级。没有备份再用这个工具。另一支盘的 InstallAssistant.pkg 保持原样。

1. Windows 11 x64 联网，将整个 ZIP 解压到电脑上的新文件夹。电脑和引导 U 盘各预留约 2 GB 空间。不要在压缩包内运行。
2. 双击 Get-Recovery.cmd。工具使用随附的便携 Python 从 Apple 获取恢复镜像，在本地校验签名和镜像。无需安装 Python 或改 PowerShell 策略。等到出现 READY。如果中断或报错，请勿复制 incomplete- 开头的临时目录。已有同名恢复目录时只校验其中的 BaseSystem 文件，校验失败时请在新解压的目录重试。
3. 把生成的 com.apple.recovery.boot 整个文件夹复制到引导 U 盘根目录。目标盘若已有同名目录，先单独备份，避免混合不同版本的文件。保留原有 EFI、Profiles、X1Air 等。工具本身及 runtime 目录无需复制。

正确结构如下。

    EFI\BOOT\BOOTx64.efi
    EFI\OC\config.plist
    com.apple.recovery.boot\BaseSystem.dmg
    com.apple.recovery.boot\BaseSystem.chunklist

4. 安全弹出引导盘。X1 Air 从这支 U 盘的 UEFI 项启动，在 OpenCore 选带 (external) (dmg) 的盘名，也可能显示 macOS Base System 或 Recovery。需要时按空格。不要选 Reset NVRAM。进恢复环境后再使用另一支盘上的原安装命令。

此工具不选择物理磁盘、不分区、不修改引导配置。下载的是恢复环境，完整安装仍需安装介质或网络。Apple 服务器按机型返回当前可用版本，和本地 pkg 的小版本可能不同。

## 来源与构建

- OpenCorePkg 1.0.9 RELEASE 中原版 Utilities/macrecovery/macrecovery.py，使用 recovery_urls.txt 列出的 Tahoe 参数。许可见 OpenCore-LICENSE.txt。
- https://github.com/acidanthera/OpenCorePkg/releases/tag/1.0.9
- https://raw.githubusercontent.com/acidanthera/OpenCorePkg/22e1d9b6473419e65095b88fc2e8923cab4cc731/LICENSE.txt
- https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip （原版便携运行时，许可见 runtime/LICENSE.txt）

在 OneXMac 仓库根目录，使用以上三份文件构建。构建脚本校验输入，成品不含 Apple 镜像。

    python3 boot/recovery/build.py OpenCore-1.0.9-RELEASE.zip LICENSE.txt python-3.13.17-embed-amd64.zip OneXMac-Recovery-Win64.zip
