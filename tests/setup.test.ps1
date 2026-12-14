# Drive the actual WPF controls off screen, with temporary scripts in place of registry operations.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\native\setup.ps1')

$root = Join-Path ([IO.Path]::GetTempPath()) ("Open in Brave test " + [guid]::NewGuid())
$native = [IO.Directory]::CreateDirectory((Join-Path $root 'native'))
$install = Join-Path $native.FullName 'install.ps1'
$uninstall = Join-Path $native.FullName 'uninstall.ps1'
$success = '[CmdletBinding(SupportsShouldProcess)] param() Write-Host "Completed"'
function Test-HelperRegistration { return $true }

function Invoke-SetupButton($button) {
    $button.RaiseEvent([Windows.RoutedEventArgs]::new([Windows.Controls.Button]::ClickEvent))
}

function Wait-SetupResult {
    if (!$state.Busy -or $ui.Primary.IsEnabled -or $ui.Progress.Visibility -ne 'Visible') {
        throw 'Setup did not enter the busy state.'
    }
    $timeout = [DateTime]::Now.AddSeconds(10)
    while ($state.Busy) {
        if ([DateTime]::Now -gt $timeout) { throw 'Setup timed out.' }
        $window.Dispatcher.Invoke([Action]{}, [Windows.Threading.DispatcherPriority]::Background)
        Start-Sleep -Milliseconds 15
    }
    if (!$ui.Primary.IsEnabled -or $ui.Progress.Visibility -ne 'Collapsed') {
        throw 'Setup remained busy after completion.'
    }
}

try {
    [IO.File]::WriteAllText($install, '[CmdletBinding(SupportsShouldProcess)] param() throw "Test failure"')
    [IO.File]::WriteAllText($uninstall, $success)
    Show-SetupPage 'Install'
    Invoke-SetupButton $ui.Primary
    Wait-SetupResult
    if ($ui.Problem.Text -notlike '*Test failure*' -or $ui.Primary.Content -ne 'Try again') {
        throw "Missing retry action or error message. $($ui.Problem.Text)"
    }

    [IO.File]::WriteAllText($install, $success)
    Invoke-SetupButton $ui.Primary
    Wait-SetupResult
    if ($state.Page -ne 'Complete' -or $ui.Primary.Content -ne 'Done' -or $ui.Steps.Visibility -ne 'Visible') {
        throw "Missing completion screen. $($ui.Problem.Text)"
    }

    Show-SetupPage 'Installed'
    Invoke-SetupButton $ui.Secondary
    if ($state.Page -ne 'Repair') { throw 'Repair action missing.' }
    Invoke-SetupButton $ui.Primary
    Wait-SetupResult
    if ($state.Page -ne 'Complete') { throw 'Repair failed.' }

    Show-SetupPage 'Remove'
    Invoke-SetupButton $ui.Primary
    Wait-SetupResult
    if ($state.Page -ne 'Removed' -or $ui.Primary.Content -ne 'Done') { throw 'Removal failed.' }
    Invoke-SetupButton $ui.Primary
    Write-Output 'Passed setup error, retry, completion, repair, removal, and Done checks.'
} finally {
    [IO.File]::Delete($install)
    [IO.File]::Delete($uninstall)
    $native.Delete()
    [IO.Directory]::Delete($root)
}
