# Use an in-memory registry. No Windows registration or files are changed.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\native\installed-app.ps1')
$expected = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\com.open_in_brave.host'
if ($appKey -ne $expected) { throw 'Wrong Installed apps key.' }
$version = (Get-Content -Raw -LiteralPath (Join-Path $appFolder 'extension\manifest.json') | ConvertFrom-Json).version
foreach ($path in $appIcon, $setupScript, $powershellExe) {
    if (![IO.File]::Exists($path)) { throw "Missing file $path" }
}

$fake = [pscustomobject]@{ Exists = $false; Values = @{}; SubKeyCount = 0 }
$fake | Add-Member ScriptMethod GetValue { param($name) $this.Values[$name] }
function Test-Path($LiteralPath, $PathType) { return $LiteralPath -eq $expected -and $fake.Exists }
function Get-Item($LiteralPath) {
    if ($LiteralPath -ne $expected -or !$fake.Exists) { throw 'Unexpected registry read.' }
    return $fake
}
function New-Item($Path, [switch]$Force) {
    if ($Path -ne $expected -or $fake.Exists) { throw 'Unexpected registry creation.' }
    $fake.Exists = $true
}
function New-ItemProperty($LiteralPath, $Name, $Value, $PropertyType, [switch]$Force) {
    if ($LiteralPath -ne $expected -or !$fake.Exists) { throw 'Unexpected registry write.' }
    $type = if ($Name -in 'NoModify','NoRepair') { 'DWord' } else { 'String' }
    if ($PropertyType -ne $type) { throw "Wrong type for $Name." }
    $fake.Values[$Name] = $Value
}
function Remove-Item($LiteralPath) {
    if ($LiteralPath -ne $expected) { throw "Unexpected removal of $LiteralPath" }
    $fake.Exists = $false
}

Register-InstalledApp
if ($fake.Values.DisplayName -ne 'Open in Brave' -or $fake.Values.DisplayVersion -ne $version -or
    $fake.Values.DisplayIcon -ne ('"{0}",0' -f $appIcon) -or
    !$fake.Values.UninstallString.EndsWith(('-File "{0}" -Remove' -f $setupScript))) {
    throw 'Invalid Installed apps metadata.'
}
$fake.Values.DisplayVersion = '0.0.0'
Register-InstalledApp
if ($fake.Values.DisplayVersion -ne $version) { throw 'Repair failed.' }

$uninstaller = Join-Path $PSScriptRoot '..\native\uninstall.ps1'
$fake.Values.InstallLocation = 'C:\Other Folder'
foreach ($operation in { Register-InstalledApp }, { & $uninstaller -Confirm:$false }) {
    try { & $operation; throw 'Allowed a change to a different installation.' }
    catch { if ($_.Exception.Message -notlike '*belongs to another installation*') { throw } }
}
$fake.Values.InstallLocation = $appFolder
& $uninstaller -Confirm:$false 6>$null
if ($fake.Exists) { throw 'Installed apps entry left behind.' }
Write-Output 'Passed Installed apps registration, repair, ownership and removal checks.'
