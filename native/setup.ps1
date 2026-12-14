param([switch] $Remove)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'installed-app.ps1')
Add-Type -AssemblyName PresentationFramework
$root = Split-Path -Parent $PSScriptRoot
$window = [Windows.Markup.XamlReader]::Parse([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'setup.xaml')))
$ui = @{}
foreach ($name in 'Logo','Version','Heading','Summary','Checks','Chrome','Brave','Python',
                  'Steps','Copy','Folder','Progress','Note','Problem','Primary','Secondary') {
    $ui[$name] = $window.FindName($name)
}
$window.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([uri](Join-Path $root 'extension\icons\128.png'))
$ui.Logo.Source = $window.Icon
$ui.Folder.Text = Join-Path $root 'extension'
$ui.Version.Text = 'Version ' + (Get-Content -Raw -LiteralPath (Join-Path $root 'extension\manifest.json') | ConvertFrom-Json).version
$state = @{ Page = ''; Busy = $false }

function Test-HelperRegistration {
    $key = 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.open_in_brave.host'
    $manifest = Join-Path $PSScriptRoot 'com.open_in_brave.host.json'
    return (Test-Path -LiteralPath $key) -and
        (Get-Item -LiteralPath $key).GetValue('') -eq $manifest -and
        (Test-Path -LiteralPath $manifest -PathType Leaf) -and
        (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'launch.cmd') -PathType Leaf)
}

function Test-BrowserPath($relativePath) {
    foreach ($base in $env:ProgramW6432, $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) {
        if ($base -and (Test-Path -LiteralPath (Join-Path $base $relativePath) -PathType Leaf)) {
            return $true
        }
    }
    return $false
}

function Set-CheckResult($label, $found) {
    if ($found) {
        $label.Text = [char]0x2713 + '  Detected'
        $label.Foreground = '#087555'
    } else {
        $label.Text = 'Not detected'
        $label.Foreground = '#A63C09'
    }
}

function Show-SetupPage($page) {
    $state.Page = $page
    $ui.Checks.Visibility = $ui.Steps.Visibility = $ui.Problem.Visibility = 'Collapsed'
    $ui.Secondary.Visibility = 'Visible'
    $ui.Secondary.Content = 'Cancel'
    $ui.Note.Foreground = '#606A78'
    switch ($page) {
        { $_ -in 'Install','Repair' } {
            $ui.Heading.Text = "$page the Windows helper"
            $ui.Summary.Text = 'Setup creates two files in this folder, registers the helper with Chrome and lists Open in Brave in Windows Installed apps for your account.'
            $ui.Checks.Visibility = 'Visible'
            Set-CheckResult $ui.Chrome (Test-BrowserPath 'Google\Chrome\Application\chrome.exe')
            Set-CheckResult $ui.Brave (Test-BrowserPath 'BraveSoftware\Brave-Browser\Application\brave.exe')
            $python = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
            $version = $python.FileVersionInfo
            $supported = $version -and ([version]"$($version.ProductMajorPart).$($version.ProductMinorPart)" -ge [version]'3.10')
            Set-CheckResult $ui.Python $supported
            $ui.Note.Text = 'Keep this folder in place after setup. No administrator access is needed.'
            if (!$supported) {
                $ui.Note.Text = 'Install Python 3.10 or newer with python.exe on PATH, then reopen setup.'
            }
            $ui.Primary.Content = "$page helper"
        }
        'Remove' {
            $ui.Heading.Text = 'Remove the Windows helper?'
            $ui.Summary.Text = 'This removes the helper from Installed apps, its Chrome registration and two generated files. Your browsers and their data stay in place.'
            $ui.Note.Text = 'The Chrome extension will stop opening links in Brave.'
            $ui.Primary.Content = 'Remove helper'
        }
        { $_ -in 'Installed','Complete' } {
            $ui.Heading.Text = 'Windows setup complete'
            $ui.Summary.Text = 'The helper is ready. Finish setup in Chrome to start opening links in Brave.'
            $ui.Secondary.Visibility = 'Collapsed'
            if ($page -eq 'Installed') {
                $ui.Heading.Text = 'The helper is already installed'
                $ui.Summary.Text = 'If the extension is already in Chrome, you can close this window. Otherwise, follow these steps.'
                $ui.Secondary.Visibility = 'Visible'
                $ui.Secondary.Content = 'Repair'
            }
            $ui.Steps.Visibility = 'Visible'
            $ui.Note.Text = 'Right-click a link in Chrome and choose Open in Brave to try it out.'
            $ui.Primary.Content = 'Done'
        }
        'Removed' {
            $ui.Heading.Text = 'Helper removed'
            $ui.Summary.Text = 'To finish uninstalling, open chrome://extensions/ in Chrome and click Remove on the Open in Brave card.'
            $ui.Note.Text = 'You can now move or delete this project folder.'
            $ui.Secondary.Visibility = 'Collapsed'
            $ui.Primary.Content = 'Done'
        }
    }
}

function Set-SetupBusy($busy) {
    $state.Busy = $busy
    $ui.Primary.IsEnabled = $ui.Secondary.IsEnabled = !$busy
    $ui.Progress.Visibility = if ($busy) { 'Visible' } else { 'Collapsed' }
}

function Show-SetupError($message) {
    $ui.Heading.Text = 'Setup needs attention'
    $ui.Problem.Text = $message
    $ui.Problem.Visibility = 'Visible'
    $ui.Note.Text = 'Resolve the issue below, then try again.'
    $ui.Primary.Content = 'Try again'
}

# Run the existing scripts off the UI thread so the window keeps repainting.
$timer = [Windows.Threading.DispatcherTimer]::new()
$timer.Interval = [TimeSpan]::FromMilliseconds(100)
$timer.Add_Tick({
    if (!$state.Pending.IsCompleted) { return }
    $timer.Stop()
    try {
        $null = $state.Worker.EndInvoke($state.Pending)
        if ($state.Worker.HadErrors) { throw $state.Worker.Streams.Error[0] }
        if ($state.Page -eq 'Remove') {
            Show-SetupPage 'Removed'
        } else {
            if (!(Test-HelperRegistration)) { throw 'Chrome registration could not be verified.' }
            Show-SetupPage 'Complete'
        }
    } catch {
        Show-SetupError $_.Exception.Message
    } finally {
        $state.Worker.Dispose()
        Set-SetupBusy $false
    }
})

$ui.Primary.Add_Click({
    if ($state.Page -in 'Installed','Complete','Removed') { $window.Close(); return }
    $ui.Problem.Visibility = 'Collapsed'
    Set-SetupBusy $true
    $scriptName = if ($state.Page -eq 'Remove') { 'native\uninstall.ps1' } else { 'native\install.ps1' }
    $ui.Primary.Content = 'Working...'
    $ui.Note.Text = 'Updating the Windows helper for this account...'
    try {
        $state.Worker = [PowerShell]::Create()
        $null = $state.Worker.AddCommand((Join-Path $root $scriptName)).AddParameter('Confirm', $false)
        $state.Pending = $state.Worker.BeginInvoke()
        $timer.Start()
    } catch {
        if ($state.Worker) { $state.Worker.Dispose() }
        Set-SetupBusy $false
        Show-SetupError $_.Exception.Message
    }
})
$ui.Secondary.Add_Click({
    if ($state.Page -eq 'Installed') { Show-SetupPage 'Repair' } else { $window.Close() }
})
$ui.Copy.Add_Click({
    try {
        [Windows.Clipboard]::SetText($ui.Folder.Text)
        $ui.Copy.Content = 'Copied'
    } catch {
        $ui.Note.Text = 'Clipboard unavailable. Browse to the extension folder shown above.'
    }
})
$window.Add_Closing({ param($sender, $eventArgs) $eventArgs.Cancel = $state.Busy })

if ($MyInvocation.InvocationName -ne '.') {
    try {
        if ($Remove) { Show-SetupPage 'Remove' }
        elseif (Test-HelperRegistration) {
            if (Test-AppEntry) { Show-SetupPage 'Installed' }
            else { Show-SetupPage 'Repair' }
        }
        else { Show-SetupPage 'Install' }
    } catch {
        $ui.Summary.Text = 'Setup could not check this Windows account. Close the window and reopen it after resolving the issue.'
        $ui.Problem.Text = $_.Exception.Message
        $ui.Problem.Visibility = 'Visible'
        $ui.Heading.Text = 'Could not check the helper'
        $ui.Primary.Visibility = 'Collapsed'
        $ui.Secondary.Content = 'Close'
        $state.Page = 'Error'
    }
    $null = $window.ShowDialog()
}
