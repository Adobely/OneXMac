# 在 Windows PowerShell 中核对 X1 Air 硬件

断开外接屏和扩展坞，在已有的 PowerShell 窗口中粘贴整个代码块，包含首行 `& {` 和最后的 `}`，然后按回车。可以从任意目录运行。命令读取当前硬件信息并在窗口中打印 JSON。

```powershell
& {
    $pci = @(Get-CimInstance Win32_PnPEntity -Filter "PNPDeviceID LIKE 'PCI%'" | ForEach-Object {
        $relevant = $_.PNPClass -in 'Display','HDC','SCSIAdapter' -or ($_.CompatibleID -match '(?:\\|&)CC_(?:01|03)')
        if ($relevant -and $_.PNPDeviceID -match '^(PCI\\VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}(?:&SUBSYS_[0-9A-F]{8})?(?:&REV_[0-9A-F]{2})?)(?:&|\\|$)') {
            [pscustomobject]@{ class = $_.PNPClass; hardware_id = $Matches[1] }
        }
    })
    $displays = @(Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorConnectionParams -Filter 'Active = TRUE' | ForEach-Object {
        $model = if ($_.InstanceName -match '^DISPLAY\\([A-Z]{3}[0-9A-F]{4})\\') { $Matches[1] }
        [pscustomobject]@{ model_id = $model; video_output_technology = $_.VideoOutputTechnology }
    })
    $disks = @(Get-Disk | ForEach-Object {
        [pscustomobject]@{ number = $_.Number; bus = [string]$_.BusType; size_GiB = [math]::Round($_.Size / 1GB); is_boot = $_.IsBoot; is_system = $_.IsSystem }
    })
    [pscustomobject]@{ pci = $pci; displays = $displays; disks = $disks } | ConvertTo-Json -Depth 4
}
```

复制结果中从第一个 `{` 到最后一个 `}` 的内容即可。如果某个查询出现红字并对应空数组，请同时说明哪一项查询失败。

`displays` 中的 `11` 表示嵌入式 DisplayPort，`5` 表示 HDMI，`2147483648` 表示 Windows 将连接归为通用内置类型。`disks` 中 `is_boot` 标记包含当前 Windows 启动分区的磁盘，`is_system` 标记包含系统引导分区的磁盘。两项可能指向同一块盘，也可能分别指向不同磁盘。磁盘号对应本次 Windows 启动时的枚举结果。[微软显示连接类型](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/d3dkmdt/ne-d3dkmdt-_d3dkmdt_video_output_technology) · [微软磁盘属性](https://learn.microsoft.com/en-us/windows-hardware/drivers/storage/msft-disk)
