#requires -Version 5.1
[CmdletBinding()]
param(
    [string] $OutputPath = '.\x1-hardware.json'
)

$ErrorActionPreference = 'Stop'
$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
if (Test-Path -LiteralPath $destination) {
    throw 'The report already exists. Specify a new -OutputPath.'
}
Get-Command Get-CimInstance -ErrorAction Stop | Out-Null
$warnings = [System.Collections.Generic.List[string]]::new()

function Get-InventoryRows {
    param([string] $ClassName, [string[]] $Properties, [string] $Filter, [string] $Namespace)

    $query = @{ ClassName = $ClassName; Property = $Properties; ErrorAction = 'Stop' }
    if ($Filter) { $query.Filter = $Filter }
    if ($Namespace) { $query.Namespace = $Namespace }
    try {
        $rows = @(Get-CimInstance @query)
        if ($rows.Count -eq 0) { $warnings.Add("No rows found in $ClassName.") }
        $rows
    }
    catch {
        $warnings.Add("Could not read $ClassName.")
    }
}

function Get-PciIdentity {
    param([string] $PnpId)

    # The third backslash-delimited field can identify an individual device.
    if ($PnpId -notmatch '^PCI\\(VEN_([0-9A-F]{4})&DEV_([0-9A-F]{4})(?:&[^\\]*)?)(?:\\|$)') {
        return
    }
    $hardware = $Matches[1]
    $identity = [ordered]@{
        vendor_id = $Matches[2].ToUpperInvariant()
        device_id = $Matches[3].ToUpperInvariant()
        subsystem_id = $null
        revision_id = $null
    }
    if ($hardware -match '&SUBSYS_([0-9A-F]{8})(?:&|$)') {
        $identity.subsystem_id = $Matches[1].ToUpperInvariant()
    }
    if ($hardware -match '&REV_([0-9A-F]{2})(?:&|$)') {
        $identity.revision_id = $Matches[1].ToUpperInvariant()
    }
    $identity
}

$systems = Get-InventoryRows Win32_ComputerSystem @('Manufacturer', 'Model')
$boards = Get-InventoryRows Win32_BaseBoard @('Manufacturer', 'Product', 'Version')
$firmware = Get-InventoryRows Win32_BIOS @('Manufacturer', 'SMBIOSBIOSVersion')
$processors = Get-InventoryRows Win32_Processor @('Name', 'NumberOfCores', 'NumberOfLogicalProcessors')
$video = Get-InventoryRows Win32_VideoController @('Name', 'PNPDeviceID', 'DriverVersion')
$devices = Get-InventoryRows Win32_PnPEntity @('PNPDeviceID', 'PNPClass', 'CompatibleID', 'HardwareID') "PNPDeviceID LIKE 'PCI%'"

$monitorIds = @(Get-InventoryRows WmiMonitorID @('InstanceName') 'Active = TRUE' 'root\wmi')
$connections = @(Get-InventoryRows WmiMonitorConnectionParams @('InstanceName', 'VideoOutputTechnology') 'Active = TRUE' 'root\wmi')
# Join on the instance key locally; serialize only the PnP model and connection code.
$displays = @{}
foreach ($row in ($monitorIds + $connections)) {
    $key = $row.InstanceName
    if ([string]::IsNullOrEmpty($key)) { continue }
    if (-not $displays.ContainsKey($key)) {
        $model = $null
        if ($key -match '^DISPLAY\\([A-Z]{3}[0-9A-F]{4})\\') {
            $model = $Matches[1].ToUpperInvariant()
        }
        $displays[$key] = [pscustomobject]@{ model_id = $model; video_output_technology = $null }
    }
    $technology = $row.PSObject.Properties['VideoOutputTechnology']
    if ($null -ne $technology -and $null -ne $technology.Value) {
        $displays[$key].video_output_technology = [uint32]$technology.Value
    }
}

$graphics = @(foreach ($gpu in $video) {
    $entry = Get-PciIdentity $gpu.PNPDeviceID
    if ($null -eq $entry) { continue }
    $entry.name = $gpu.Name
    $entry.driver_version = $gpu.DriverVersion
    [pscustomobject]$entry
})

$pci = @(foreach ($device in $devices) {
    $entry = Get-PciIdentity $device.PNPDeviceID
    if ($null -eq $entry) { continue }
    $entry.windows_class = $device.PNPClass
    $entry.class_code = $null
    foreach ($id in (@($device.CompatibleID) + @($device.HardwareID))) {
        if ($id -match '(?:\\|&)CC_([0-9A-F]{6})(?:&|$)') {
            $entry.class_code = $Matches[1].ToUpperInvariant()
            break
        }
    }
    [pscustomobject]$entry
})
if ($graphics.Count -eq 0) { $warnings.Add('No PCI video controller was identified.') }
if ($pci.Count -eq 0) { $warnings.Add('No PCI device was identified.') }

$report = [ordered]@{
    schema_version = 1
    system = @(foreach ($item in $systems) {
        [ordered]@{ manufacturer = $item.Manufacturer; model = $item.Model }
    })
    baseboards = @(foreach ($item in $boards) {
        [ordered]@{ manufacturer = $item.Manufacturer; product = $item.Product; version = $item.Version }
    })
    bios = @(foreach ($item in $firmware) {
        [ordered]@{ manufacturer = $item.Manufacturer; version = $item.SMBIOSBIOSVersion }
    })
    processors = @(foreach ($item in $processors) {
        [ordered]@{
            name = $item.Name
            cores = $item.NumberOfCores
            logical_processors = $item.NumberOfLogicalProcessors
        }
    })
    graphics = @($graphics | Sort-Object vendor_id, device_id)
    displays = @($displays.Values | Sort-Object model_id, video_output_technology)
    pci_devices = @($pci | Sort-Object vendor_id, device_id, subsystem_id, revision_id)
    warnings = $warnings.ToArray()
}

# File.Move also refuses a destination created by a concurrent run.
$parent = [System.IO.Path]::GetDirectoryName($destination)
$temporary = [System.IO.Path]::Combine($parent, [guid]::NewGuid().ToString('N') + '.tmp')
try {
    $json = ConvertTo-Json -InputObject $report -Depth 5
    $utf8 = [System.Text.UTF8Encoding]::new($false)
    [System.IO.File]::WriteAllText($temporary, $json + [Environment]::NewLine, $utf8)
    [System.IO.File]::Move($temporary, $destination)
}
finally {
    [System.IO.File]::Delete($temporary)
}
Write-Output "Saved $destination ($($warnings.Count) warnings)."
