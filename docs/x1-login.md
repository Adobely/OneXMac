# X1 Air · Tahoe 内屏登录测试

适用于公开版 v13 启动 U 盘，已建立本地账户，6 号能显示时钟和电源菜单，内屏一侧仍有旧启动文字，看不到完整的登录区域。进入图形界面后，留在屏幕上的 EXITBS:START 不能用来判断系统仍在引导。

## 先尝试登录

将机器逆时针转 90° 方便查看，原来横握时的左边是登录页底部。关闭电源菜单，用 Tab 和 Shift + Tab 查看能否选中用户。有头像时选中自己的账户，按回车。若有可用的声音输出，可按 Command + F5 打开旁白，PC 键盘通常是 Win + F5，有些键盘还需 Fn。按 Control + Option + 左右方向键浏览控件，PC 键盘的 Option 通常是 Alt。只在看到密码框或听到旁白确认安全文本框后，输入本机账户密码。请勿分享密码。

## 仍看不到登录控件时

1. 通过右上角菜单正常关机。回 Windows，备份启动 U 盘上的 EFI 文件夹。若自定义过机型标识，保留自己的配置，本包沿用公开版占位值。
2. [下载内屏测试包](https://raw.githubusercontent.com/Adobely/OneXMac/main/boot/prebuilt/OneXMac-v13-Login.zip)，解压后只把 config.plist 覆盖到该 U 盘的 EFI\OC\config.plist。确认 U 盘已有 EFI\OC\Tools\X1Modes.efi。复制后不要运行切换脚本，否则会覆盖测试配置。
3. 只接内屏，保留键鼠和 U 盘。用 UEFI 启动这支 U 盘，在 OpenCore 里选 X1 Display Modes。拍下 Console GOP 这一行和列出的模式，包含 stride 数值。按 Esc 返回，再选择 LunarMac。若提示 Console GOP unavailable，拍下提示后按任意键返回。不要按数字键试显。
4. 查看能否看到头像和登录框。若仍无法登录，请保留模式页和完整内屏的照片，遮住账户名。如有外屏，可在 Windows 打开 U 盘的 Switch-Profile.cmd，选 4（Setup），接好外屏再开机，两块屏幕都要看。若要回退，选 6（Original），或还原自己的备份。

## 测试范围

本方案复用 v12.1 的 Internal-portrait。6 号不指定分辨率，本方案向固件请求 1600×2560，保持原生竖向，关闭引导倒计时并提供模式查看工具。固件没有该模式时不会强行创建。工具显示的是启动时的输出，进入 Tahoe 后可能变化。

保留 6 号驱动组合，移除第二路显示启动参数，暂不请求 IntelXeFB 的 HiDPI 和缩放模式。这些驱动参数只有相应组件加载后才可能生效。没有强制旋转，也没有安装显卡或无线驱动。仅用 U 盘测试。不要把临时配置复制到内置硬盘或用占位机型信息登录 Apple 服务。
