# OneXMac v12.1 · Tahoe 首次设置与 BIWIN 独立引导

适用于已经装好 Tahoe、能从 v12 U 盘进入设置助理的 X1 Air。先在 U 盘试显示，确认能完成设置后再装内置引导。**不需要重装 macOS，也不用重新格式化任何盘。**

解压后能看到 `EFI`、`Profiles` 和 `Install-LunarMac.sh` 的是专用包，可直接从第一步开始。若只有 `boot`、`probe` 和 `docs`，请先按文末方法从自己的 v12 EFI 生成专用包。

## 1. 先试外接屏

1. 在 Windows 上将能启动的 U 盘里的整个 `EFI` 文件夹备份到电脑，再把旧文件夹移出 U 盘。保留 U 盘原有分区、恢复文件及其他内容。
2. 解压专用包，把里面的全部内容复制到**原 U 盘根目录**。例如 U 盘盘符是 `E:`，应当能看到下列路径。不要套两层 EFI，也不要把这些文件放在 Windows 的 EFI 分区。
   - `E:\EFI\BOOT\BOOTx64.efi`
   - `E:\EFI\OC\config.plist`
   - `E:\Profiles\Original\config.plist`
   - `E:\Switch-Profile.cmd` 和 `E:\Install-LunarMac.sh`
3. 关机，先接好一台外接显示器和键盘。显示器若有比例选项，选“原始比例”或“点对点”，关闭电视的过扫描。用原来的方式从 U 盘启动，在 OpenCore 菜单中选已装好的 **LunarMac**。菜单会等你按 Enter。
4. 观察语言页底部是否完整。方向键选择语言，Enter 继续。若按钮仍不可见，可用 `Command + F5`（PC 键盘通常为 `Win + F5`，部分键盘还需 Fn）打开旁白。用 `Control + Option + 右方向键` 听到“继续”后，按 `Control + Option + 空格` 激活。PC 键盘的 Option 通常是 Alt。也可试 Tab、Shift + Tab 和空格。不要盲选磁盘操作。

## 2. 如果底部仍被裁掉

回到 Windows，双击 **U 盘根目录**的 `Switch-Profile.cmd`，输入下表数字。它只切换同目录下的 `EFI\OC\config.plist`，无需 PowerShell。也可以手动把对应的 `Profiles\方案名\config.plist` 复制到 `EFI\OC\` 替换同名文件。安全弹出 U 盘后重启。

| 按键 | 方案名 | 启动前请求 | 用途 |
| --- | --- | --- | --- |
| 1 | External-1080p | 1920×1080 | 默认。保留第二路显示参数，接外屏先试这个 |
| 2 | External-Max | Max | 固件没有 1080p 或仍然裁切时试。最高模式未必是外屏原生模式 |
| 3 | Internal-portrait | 1600×2560 | 拔掉外屏试内屏，取消第二路启动参数，按竖屏方向看。该尺寸需固件支持 |
| 4 | Setup-GOP | Max | 临时加 `-intelxe_nofb` 请求停用 IntelXeFB。可能只剩固件那块屏、没有加速或无画面。仅用来排查接管时的裁切，禁止用这个方案安装到内置盘 |
| 5 | Original | v12 原值 | 恢复上传时的原始配置。若仍有异常，换回先前备份的整个 EFI 文件夹 |

在 OpenCore 选择 **X1 Display Modes** 可以看到当前控制台的 `Console GOP`、尺寸、行跨度和支持的模式。N/P 翻页，数字键试显，10 秒后或按任意键尝试还原，Esc 返回。**试显不保存**。固件没有提供该模式时，配置文件无法保证切换成功。若显示 `Console GOP unavailable`，请按键返回。无需重置 NVRAM。

如果这里显示 1920×1080 而进入语言页又变方，请保留两张照片（模式页和语言页）、外屏型号、转接方式及所选方案。此时要检查 macOS 接管后的显示模式。内屏原生竖置，过去强制逆时针旋转的测试版在这台机器上黑屏，本版没有启用强制旋转。

## 3. 把验证过的 EFI 放到 BIWIN

**只选一个安装选项。** 默认建议 `--install`，保留 Windows 启动顺序。先保留能用的 U 盘和重要数据备份。若 Windows 开启了 BitLocker，变更固件启动顺序前请确认能找到自己的恢复密钥。

进入 Tahoe 后打开“终端”，运行 `ls /Volumes` 看 U 盘实际卷名。下例中 **X1USB 要替换成你看到的名字**。也可从 OpenCore 进入 macOS Recovery，打开“实用工具 → 终端”，在恢复环境以 root 运行时去掉下面的 `sudo`。如果没有看到 U 盘卷，用 `diskutil list external physical` 核对 U 盘上的 FAT 分区，再用 `diskutil mount 分区标识` 挂载该分区。

```sh
ls /Volumes
sh "/Volumes/X1USB/Install-LunarMac.sh" --check
```

检查输出应当是 `LunarMac` → APFS 物理存储 → **BIWIN Mini SSD 512GB** → 该盘的 EFI 分区。卷名忽略英文大小写。若提示找不到卷，用 `diskutil apfs list` 查看系统卷名，给每条命令末尾加上实际名称，例如 `--check "我的系统卷"`。不要选择 Data、Preboot 或 Recovery 卷。磁盘号可能会变，不要照抄 Windows 磁盘号。

确认型号和容量正确后运行一次安装命令，并按提示输入 `INSTALL-BIWIN`。

```sh
sudo sh "/Volumes/X1USB/Install-LunarMac.sh" --install
```

- 工具只使用现有的 BIWIN EFI 分区，检查内置标志、容量、型号与分区归属。用临时目录复制并比对 `EFI/OC` 和 `EFI/BOOT`，保留已有的 `EFI/APPLE`。遇到已有 Microsoft、OC、BOOT、多个同名卷或不明确的目标会停止。不要删除冲突目录，先检查并备份。工具不分区、不格式化，也不会给 2 TB Windows 盘挂载 EFI。
- **可选**：若接受 OpenCore 成为第一启动项，可在首次安装时把上述命令的 `--install` 换成 `--install-register`。只有内置副本会改用 `LauncherOption=Full`。首次仍需手动从 BIWIN 启动，之后 OpenCore 会尝试注册并置顶自己的启动项。固件是否允许取决于机器。不要在安装后再运行另一种选项。

## 4. 拔掉 U 盘验证 BIOS 切换

关机拔 U 盘，打开 UEFI 启动菜单。选 **Windows Boot Manager** 进原有 Windows。选 **UEFI OS（BIWIN）** 或对应的 BIWIN 启动项进入 OpenCore，再选 LunarMac。固件显示的名称可能与 APFS 卷名不同。

若没有 BIWIN 项，查看固件有没有 **Add New Boot Option** 或 **Boot from File**。在 **BIWIN 512 GB** 的 EFI 分区选择 `\EFI\OC\OpenCore.efi`。如可添加，命名为 `LunarMac` 并保存。也可尝试标准入口 `\EFI\BOOT\BOOTx64.efi`。不要改 Windows Boot Manager 的路径。若固件不提供这些选项，继续用备用 U 盘启动，并记录 BIOS 启动页和 `--check` 的结果。

如果本机引导出现问题，先选 Windows Boot Manager 或备用 U 盘。要撤销手动添加的固件项，只删除自己新建的 LunarMac 项。使用过自动注册时先停用内置 OpenCore 的自动注册或停止从它启动，再调整顺序。不要清空 NVRAM 或整块 EFI 分区。

## 技术说明与本地构建

- v12.1 保留 v12 的 OpenCore、IntelXe 0.1.7、ACPI、机型信息和原有安全设置。默认用 SystemText，开机请求 1920×1080，`UIScale=1` 只管启动界面。它不会指定哪个物理接口是主屏。
- 方案 1–3 设置 `intelxefb_hidpi=0 -intelxefb_noscale`，后者让兼容的 IntelXeFB 只提供原生尺寸。1、2 保留 `-intelxefb_pipeb nmxheads=1`。系统里的 IntelXeFB 版本和存储的 NVRAM 偏好会影响结果。未修改系统卷，也未替换驱动。参考 [IntelXeFB v0.1.7 模式选择](https://github.com/yusufklncc/intel-gpu-macos-driver/blob/990b650315b1727f825ab37186be9d1142c97bf7/kernel/IntelXeFB/IntelXeFB.cpp#L3603-L3654) 和 [OpenCore LauncherOption](https://github.com/acidanthera/OpenCorePkg/blob/master/Docs/Configuration.tex)。
- 公开包只含生成器、源码配套工具和操作说明。下载并解压更新包，把自己的 v12 `EFI.zip` 放到和 `boot` 同级的目录。在此目录用 Python 3.9 或更新版本执行下列命令（macOS/Linux 将 `py -3` 换成 `python3`，用正斜线）。生成结果含个人机型标识，请勿公开。

```powershell
py -3 .\boot\build_tahoe.py .\EFI.zip .\OneXMac-Tahoe-v12.1-Private.zip
```

项目源码内运行 `make -C probe build/X1Modes.efi` 可重建模式工具（x86_64 Debian/Ubuntu、GNU-EFI 3.x）。将成品复制到 `probe/prebuilt/X1Modes.efi` 后，运行 `python3 boot/build_tahoe.py --kit OneXMac-Tahoe-v12.1-Update.zip` 可生成无机器信息的公开包。配置用 OpenCore 1.0.9 的 ocvalidate 检查，模式菜单用 QEMU/OVMF 验证。虚拟固件测试不能验证 X1 Air 上的 Tahoe 设置助理、内屏横向显示或真实 BIOS 启动项。
