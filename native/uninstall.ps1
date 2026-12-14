[CmdletBinding(SupportsShouldProcess, ConfirmImpact = 'High')]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'installed-app.ps1')
$hostName = 'com.open_in_brave.host'
$key = "HKCU:\Software\Google\Chrome\NativeMessagingHosts\$hostName"
$manifest = Join-Path $PSScriptRoot "$hostName.json"
$launcher = Join-Path $PSScriptRoot 'launch.cmd'

if (-not $PSCmdlet.ShouldProcess("$key and $appKey", "Remove Open in Brave from Chrome native messaging and Installed apps, and remove $manifest and $launcher")) {
    return
}

$listed = Test-AppEntry
if (Test-Path -LiteralPath $key) {
    $entry = Get-Item -LiteralPath $key
    if ($entry.GetValue('') -ne $manifest -or $entry.SubKeyCount -ne 0 -or $entry.ValueCount -ne 1) {
        throw "Unexpected registration at $key. Nothing was removed."
    }
    Remove-Item -LiteralPath $key
}
foreach ($file in @($manifest, $launcher)) {
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        Remove-Item -LiteralPath $file
    }
}
if ($listed) {
    Remove-Item -LiteralPath $appKey
}
Write-Host 'Open in Brave host unregistered. Remove the extension in chrome://extensions/.'
