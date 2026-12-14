[CmdletBinding(SupportsShouldProcess, ConfirmImpact = 'High')]
param(
    [string] $PythonPath = 'python.exe'
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'installed-app.ps1')
# Fixed by the public key in extension/manifest.json.
$extensionId = 'kdbpfdiehmdnnlglhdjagbffabonekkb'
$hostName = 'com.open_in_brave.host'
$key = "HKCU:\Software\Google\Chrome\NativeMessagingHosts\$hostName"
$manifest = Join-Path $PSScriptRoot "$hostName.json"
$launcher = Join-Path $PSScriptRoot 'launch.cmd'
if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'host.py') -PathType Leaf)) {
    throw 'Missing native\host.py. Keep the project files together.'
}

$python = (Get-Command -Name $PythonPath -CommandType Application | Select-Object -First 1).Path
if (-not $python -or [IO.Path]::GetFileName($python) -ine 'python.exe') {
    throw 'Specify the full path to python.exe with -PythonPath.'
}
$origin = "chrome-extension://$extensionId/"
if (-not $PSCmdlet.ShouldProcess("$key and $appKey", "Write $launcher and $manifest, register $python for $origin and add Open in Brave to Installed apps")) {
    return
}

$null = Test-AppEntry
$registered = Test-Path -LiteralPath $key
if ($registered -and (Get-Item -LiteralPath $key).GetValue('') -ne $manifest) {
    throw "Another installation owns $key. Uninstall it from its original folder first."
}
& $python -I -S -c 'import sys; sys.exit(sys.version_info < (3, 10))'
if ($LASTEXITCODE -ne 0) {
    throw 'Python 3.10 or later is needed. Select it with -PythonPath.'
}

$config = [ordered]@{
    name = $hostName
    description = 'Open in Brave'
    path = $launcher
    type = 'stdio'
    allowed_origins = @($origin)
}

# Chrome starts the launcher with the URL in the stdin pipe, never on the command line.
$python = $python.Replace('%', '%%')
$commands = @(
    '@echo off'
    'setlocal DisableDelayedExpansion'
    '"%SystemRoot%\System32\chcp.com" 65001 >nul'
    ('"{0}" -I -S "%~dp0host.py"' -f $python)
)
$utf8 = [Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllLines($launcher, [string[]]$commands, $utf8)
[IO.File]::WriteAllText($manifest, ($config | ConvertTo-Json), $utf8)
if (-not $registered) {
    New-Item -Path $key -Force | Out-Null
}
Set-Item -LiteralPath $key -Value $manifest
Register-InstalledApp
Write-Host "Registered Open in Brave for $extensionId."
