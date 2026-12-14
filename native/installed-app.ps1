# Shared by setup, repair and removal. Keep this entry local to the current user.
$appKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\com.open_in_brave.host'
$appFolder = Split-Path -Parent $PSScriptRoot
$appIcon = Join-Path $PSScriptRoot 'open-in-brave.ico'
$setupScript = Join-Path $PSScriptRoot 'setup.ps1'
$powershellExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$removeCommand = '"{0}" -STA -WindowStyle Minimized -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{1}" -Remove' -f $powershellExe, $setupScript

function Test-AppEntry {
    if (!(Test-Path -LiteralPath $appKey)) { return $false }
    $entry = Get-Item -LiteralPath $appKey
    if ($entry.GetValue('InstallLocation') -ne $appFolder -or $entry.SubKeyCount -ne 0) {
        throw 'The Open in Brave entry in Installed apps belongs to another installation. Remove it from its original folder first.'
    }
    return $true
}

function Register-InstalledApp {
    $extension = Get-Content -Raw -LiteralPath (Join-Path $appFolder 'extension\manifest.json') | ConvertFrom-Json
    $values = [ordered]@{
        InstallLocation = $appFolder
        DisplayVersion = $extension.version
        DisplayIcon = '"{0}",0' -f $appIcon
        UninstallString = $removeCommand
        NoModify = 1
        NoRepair = 1
        DisplayName = 'Open in Brave'
    }
    if (!(Test-AppEntry)) {
        New-Item -Path $appKey -Force | Out-Null
    }
    foreach ($pair in $values.GetEnumerator()) {
        $type = if ($pair.Value -is [int]) { 'DWord' } else { 'String' }
        New-ItemProperty -LiteralPath $appKey -Name $pair.Key -Value $pair.Value -PropertyType $type -Force | Out-Null
    }
    $entry = Get-Item -LiteralPath $appKey
    foreach ($pair in $values.GetEnumerator()) {
        if ($entry.GetValue($pair.Key) -ne $pair.Value) {
            throw "Windows could not verify $($pair.Key) in Installed apps. Run Repair from Setup.cmd."
        }
    }
}
