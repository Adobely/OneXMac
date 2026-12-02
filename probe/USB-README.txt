X1 Air 启动前硬件探针（x86-64 UEFI）

1. 准备一个已有 FAT32 分区的备用 U 盘。如果这个分区已有 EFI/BOOT/BOOTX64.EFI，
   请换用另一个 U 盘，以保留原有启动程序。
2. 将压缩包解压到 U 盘根目录。确认从 U 盘盘符打开 EFI，再打开 BOOT，即可看到
   BOOTX64.EFI。启动文件外面不能再套一层压缩包名称的文件夹。
3. 插上 U 盘和键盘，打开设备的一次性启动菜单，选择该 U 盘的 UEFI 启动项。
   这个构建未签名。若固件报告 Security Violation，请记录原文。
4. 看到 X1 Air UEFI preflight 后，拍下 CPU、CPUID、Console GOP、PCI display
   和 End of preflight 等输出。看到 Press any key 时再按键，可返回固件。

程序仅收集启动前的信息。它不安装系统，也不修改磁盘、启动顺序或固件变量。
