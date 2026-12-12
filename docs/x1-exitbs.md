# X1 Air · v13 初次启动停在 EXITBS:START

适用于刚换公开 v13 EFI、还没安装 GPU.sh 的情况。照片里的 `[EB|LOG:EXITBS:START]` 是固件向系统交接时最后可见的一行。它可能留在屏幕上，即便系统已经继续运行。单凭这一行不能判定是内核、固件、无线驱动或显示问题。照片中常规 BootKernelExtensions.kc 的加载返回 Ok。前面的 .kc.development 查找失败不能证明系统文件损坏。

## 先恢复之前能启动的配置

1. 若画面已停住几分钟，先确认其他已连接的屏幕也没有登录画面。回 Windows，打开 **启动 U 盘根目录**的 `Switch-Profile.cmd`，按 **6**，确认看到 `Selected Original`。也可以把 U 盘的 `Profiles/Original/config.plist` 复制到同一 U 盘的 `EFI/OC/`，替换同名文件。如果 U 盘只有 EFI 目录，可用下方小包中的 Original。若曾自定义机型信息，请先备份，并优先用自己的旧 EFI。
2. 保持和之前能启动时相同的屏幕、扩展坞及键盘连接方式。关机后从固件菜单明确选择该 U 盘，在 OpenCore 中及时选 `LunarMac`。6 号恢复了原来 5 秒的菜单超时。不要选安装器、重置 NVRAM 或修改内置 EFI。
3. 如果能进入桌面，先运行 `sw_vers -productVersion` 及 `uname -r` 记录版本。先不要安装新 GPU 组件。确认一次正常启动后再单独测试 Wi-Fi。
4. 如果仍停住，优先对照原先能用的整支 U 盘。没有旧盘或原配置也停住时，可用下面的 Base-Log 收集日志。

## 可选配置包

[从 GitHub 下载 OneXMac-v13-BootTest.zip](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-v13-BootTest.zip)

这是公开版 v13 的补充配置，需要已经准备好的 v13 启动 U 盘。解压到电脑，**只取一个方案目录里的 config.plist**，覆盖 U 盘的 `EFI/OC/config.plist`。勿整包覆盖 EFI。复制后无需再运行 Switch-Profile.cmd，运行它会把测试配置替换掉。回退时重新选 6 或再复制小包中的 Original。

| 方案 | 相对 6 号的改动 | 何时使用 |
| --- | --- | --- |
| Original | 与 6 号、原始 v12 的配置文件逐字节相同 | 优先试这个，适用于 U 盘缺少切换工具的情况 |
| WiFi-Only | 仅启用 v13 随附的无线扩展，不加 -s0ixwifipm，不改变分辨率及引导参数 | 6 号能进系统，且使用 Tahoe 26.4 或更新的 26.x 时 |
| Base-Log | 仅把 Misc → Debug → Target 从 3 改成 67，增加文件日志 | 6 号仍然停住时 |
| WiFi-Log | WiFi-Only 加同样的文件日志 | 只有开启无线后才停住时 |

Wi-Fi 扩展仅在 Darwin 25.4.0–25.99.99 范围内加载。26.0–26.3.x 无法通过此配置验证 BE201。若 WiFi-Only 能进桌面，检查能否扫描并连接 Wi-Fi，暂时保持这一方案，不必切回 Daily。若它失败而 6 号反复成功，先继续用 6 号，保留失败时的日志。原 v13 的 2 号 NoWiFi 保留 Daily 的显示设置，可用来进一步对照。

日志方案只用于可写的备用 FAT32 U 盘，启动可能较慢。测试一次后回 Windows，在 U 盘根目录寻找最新的 `opencore-*.txt`，记录使用的方案和屏幕表现。日志可能只到交接前。分享前可遮掉序列号、UUID 或账号信息。没有日志时，先核对是否实际从这支 U 盘启动。

测试配置沿用公开版占位机型信息，不用于 Apple 账号登录。尚未在 X1 Air 真机证实能够排除停顿。请勿更改 BIOS 内存映射选项或清空 NVRAM 来尝试此包。
