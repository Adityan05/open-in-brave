# Compatibility for an older Installed apps entry until the next repair.
param([switch] $Remove)
$launcher = if ($Remove) { 'Uninstall.cmd' } else { 'Setup.cmd' }
& (Join-Path (Split-Path -Parent $PSScriptRoot) $launcher)
