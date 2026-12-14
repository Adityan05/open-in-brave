[![Download for Windows](https://img.shields.io/badge/Download_for_Windows-0078D4?style=for-the-badge&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0wIDBoMTF2MTFIMHpNMTMgMGgxMXYxMUgxM3pNMCAxM2gxMXYxMUgwek0xMyAxM2gxMXYxMUgxM3oiLz48L3N2Zz4=)](https://github.com/Adityan05/open-in-brave/archive/refs/tags/v1.1.0.zip)

# <img src="extension/icons/48.png" width="34" alt=""> Open in Brave

Open any web link or your current Chrome page directly in Brave on Windows with a simple right-click. Full URLs, query parameters, and existing video timestamps are preserved.

<p align="center">
  <img src="docs/screenshots/process.gif" width="850" alt="Demonstration of opening a YouTube link from Chrome in Brave using the right-click menu">
</p>

**Want to try it?** Once installed, right-click [this totally harmless link](https://www.youtube.com/watch?v=dQw4w9WgXcQ) and select **Open in Brave**.

---

[Install](#install) · [Usage](#use-open-in-brave) · [Troubleshooting](#troubleshooting) · [Technical details](#technical-details) · [Uninstall](#uninstall)

## Install

Setup has two parts. First, install the Windows helper that starts Brave. Then, load the extension that adds the right-click commands to Chrome. **You can do both without opening a terminal or using an administrator account.**

### Before you start

On Windows 11, install [Google Chrome](https://www.google.com/chrome/), [Brave Stable](https://brave.com/download/) and [Python 3.10 or newer](https://www.python.org/downloads/windows/). Include **Tcl/Tk and IDLE** in the Python installation. Setup looks for `python.exe` on PATH and can also use the `py` launcher. No additional Python packages are needed.

**Upgrading from the PowerShell installer?** Update the files in the same project folder. Run **Setup.cmd → Repair helper** once to update Windows Installed apps. Leave the existing Chrome extension enabled. If the original helper lives in another permanent folder, uninstall it there before moving.

The installer now uses Python and Tkinter. The screenshots show the earlier Windows interface. The steps and button names are the same.

<details>
<summary>Optional · Check Python and Tkinter</summary>

Open Command Prompt and run these commands.

```bat
python --version
python -m tkinter
```

Look for Python 3.10 or later and a small Tk window. Close that window. If you use the Python launcher, substitute `py -3` for `python`. If neither works, check the Python installation and reopen Command Prompt.

</details>

### 1. Download the project and open Setup

> [!IMPORTANT]
> **Extract the whole ZIP before opening Setup.** Windows may run a file opened inside a ZIP from a temporary folder. Chrome needs a stable path to the helper every time you open a link.

1. On GitHub, choose **Code → Download ZIP**.
2. In File Explorer, right-click the downloaded ZIP, choose **Extract All**, and select a permanent folder you control, such as a folder under Documents.
3. Close the ZIP window. In the extracted copy, open the folder containing `extension`, `native`, `Setup.cmd` and `Uninstall.cmd`.

Double-click **Setup.cmd**. If Windows hides file extensions, look for **Setup** just above **Uninstall**. A console window may appear briefly while the installer opens.

<img src="docs/screenshots/01-project-folder.png" width="720" alt="Extracted project in File Explorer with Setup directly above Uninstall.">

**Keep this folder in place.** Chrome loads the extension from it, and the helper runs from the same project folder.

<details>
<summary>Optional · Verify the files and start setup from a terminal</summary>

Open a terminal in the extracted project folder. The first command checks the package without writing files or changing the registry. The second opens the same window as double-clicking **Setup**.

```bat
python -I -S -B native\setup.py --check
.\Setup.cmd
```

</details>

### 2. Install the Windows helper

Check that **Google Chrome**, **Brave Browser**, and **Python 3.10 or newer** each show **Detected**. If anything is missing, see [Troubleshooting](#troubleshooting). Click **Install helper**.

<img src="docs/screenshots/02-install-helper.png" width="560" alt="Setup detects Chrome, Brave and Python and offers the Install helper button.">

The button changes to **Working…** while setup registers the helper for your Windows account. This can finish quickly. Wait for the completion screen.

<img src="docs/screenshots/03-install-progress.png" width="560" alt="A progress bar and disabled Working button show that setup is updating the helper.">

### 3. Copy the extension folder path

When you see **Windows setup complete**, click **Copy path**. Leave this window open so you can copy the path again if needed. Your path will depend on where you extracted the project.

<img src="docs/screenshots/04-copy-path.png" width="560" alt="Windows setup complete with Copy path beside the extension folder and Done below.">

### 4. Enable Developer mode in Chrome

Open Google Chrome. Press **Ctrl + L**, type `chrome://extensions/` and press **Enter**. Turn on **Developer mode** in the upper-right corner.

<img src="docs/screenshots/05-developer-mode.jpeg" width="900" alt="Arrow pointing to the Developer mode switch at the top right of Chrome’s Extensions page.">

### 5. Click Load unpacked

With Developer mode on, click **Load unpacked** in the upper-left corner.

<img src="docs/screenshots/06-load-unpacked.jpeg" width="900" alt="Arrow pointing to Load unpacked at the top left of Chrome’s Extensions page.">

### 6. Select the extension folder

Click the **Folder** field, press **Ctrl + V** to paste the path from step 3, then click **Select Folder**. You can also browse to the [extension](extension/) subfolder yourself. Choose the folder containing `manifest.json`.

<img src="docs/screenshots/07-select-extension.jpeg" width="780" alt="Arrow pointing to the Folder field with a path ending in extension, above Select Folder.">

### 7. Confirm the extension is enabled

Look for **Open in Brave** on Chrome’s Extensions page and make sure its switch is on. Return to the setup window and click **Done**. You can now use the right-click menu without reopening setup.

## Use Open in Brave

| To open | Right-click in Chrome | Choose |
| --- | --- | --- |
| A link destination | An HTTP or HTTPS link | **Open in Brave** |
| The page you're viewing | An empty area of a web page | **Open current page in Brave** |

<img src="docs/screenshots/08-open-link.png" width="720" alt="Chrome’s link menu with Open in Brave directly below Copy link address.">

**Try it here.** In Chrome, right-click [this sample link](https://example.org/?t=90&part=1&part=2#t=1m30s) and choose **Open in Brave**. Compare Brave’s address bar with the URL below. To test the page command, open the same URL in Chrome, right-click an empty area and choose **Open current page in Brave**.

```text
https://example.org/?t=90&part=1&part=2#t=1m30s
```

The extension preserves repeated parameters, their order, percent escapes and fragments. A video link must already include its timestamp. The extension can't read the player's current playback position. Sites can redirect or change the address after opening.

## Troubleshooting

### Setup was opened inside a ZIP

Close the archive and [extract the complete project](#install). Open **Setup.cmd** in the extracted folder. If a previous attempt registered a temporary path, review the message and choose **Repair helper**. If there is no registration, choose **Install helper**. To remove an old temporary registration instead, open **Uninstall.cmd** in the new extracted folder and confirm removal. Setup never deletes files from the old temporary path.

If you already loaded the Chrome extension from a temporary location, remove its card at `chrome://extensions/` and load the permanent `extension` folder again.

### An earlier installer reported a PowerShell signature error

The current **Setup.cmd** and **Uninstall.cmd** launch Python directly. If you still see an error mentioning `setup.ps1`, check that you opened the updated launcher. An older entry in Windows Settings may still refer to PowerShell until you complete **Repair helper**. To remove it instead, use the current **Uninstall.cmd** from the original folder. Setup leaves Windows security settings unchanged.

### Other issues

An **!** on the extension icon means the last request failed. Hover over the pinned icon for details, or open **Errors** on the extension card at `chrome://extensions/`. The badge clears after a successful request.

| What you see | What to do |
| --- | --- |
| Setup can't find a browser or Python | Check the prerequisites above. Brave should be installed in its standard location. Reopen **Setup.cmd** after installing missing software. |
| Windows asks which app should open a file | Close the prompt. Use **Setup.cmd** or **Uninstall.cmd** in the project folder. The scripts inside `native` are for the installer. |
| Chrome can't load the extension | Extract the entire ZIP and select the `extension` folder containing `manifest.json`. If you used the older version that asked for an extension ID, remove its Chrome card before loading this version. |
| The right-click option is missing | Check that the extension is enabled. Try a regular HTTP or HTTPS page or link. Chrome settings, local files and email links are unsupported. |
| Chrome can't reach the helper | Reopen **Setup.cmd**. Choose **Repair → Repair helper**, or **Repair helper** if it appears directly. If setup offers **Install helper**, install it first. |
| Open in Brave is missing from Installed apps | Reopen **Setup.cmd** and click **Repair helper** to register an older installation. Keep the existing Chrome extension. |
| A very long link won't open | Windows limits process command length. The helper reports a launch failure if the URL is too long to pass to Brave. |

## Technical details

<details>
<summary>Permissions, privacy and Windows registration</summary>

The Manifest V3 extension uses [contextMenus](https://developer.chrome.com/docs/extensions/reference/api/contextMenus) and [nativeMessaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging). Chrome starts the local Python host for each menu click. The host checks the URL and passes it to Brave as a single argument. The URL reaches Python over standard input and never enters the batch command.

The extension has no background server, telemetry, URL log or external API. Brave uses its own browser session. Chrome cookies and logins stay in Chrome. Treat URLs containing tokens as sensitive because they appear on Brave's process command line.

The helper looks for `BraveSoftware\Brave-Browser\Application\brave.exe` under `%ProgramW6432%`, `%ProgramFiles%`, `%ProgramFiles(x86)%` and `%LOCALAPPDATA%`.

Setup uses Python's built-in `winreg` module and creates `native\launch.cmd` and `native\com.open_in_brave.host.json`. The first registry key below tells Chrome where to find the host manifest. The second adds the helper to Windows Installed apps with a Python uninstall command. Both apply only to your account. If you move or upgrade Python, run **Setup.cmd** again to repair the interpreter paths.

```text
HKCU\Software\Google\Chrome\NativeMessagingHosts\com.open_in_brave.host
HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\com.open_in_brave.host
```

</details>

<details>
<summary>Run the automated tests</summary>

Run these commands from the project folder on Windows. The extension tests require Node.js 20 or newer. Node.js is only needed for testing.

```bat
python -B -m unittest discover -s tests -v
node --test tests/extension.test.js
```

The tests simulate browser launches, check the manifest and icons, and exercise the Python host with an invalid request. Windows tests cover isolated ZIP launches, temporary registrations, off-screen setup controls and registry operations simulated in memory.

</details>

## Uninstall

### 1. Remove the Windows helper

In the original project folder, double-click **Uninstall.cmd** or run `.\Uninstall.cmd` from a terminal in that folder. You can also [start from Windows Settings](#uninstall-from-windows-settings).

Click **Remove helper** to remove the two generated files and both registry entries. Your browser data stays in place.

<img src="docs/screenshots/09-remove-helper.png" width="560" alt="Uninstall confirmation with Cancel and Remove helper buttons.">

### 2. Remove the Chrome extension

When **Helper removed** appears, click **Done**. Open `chrome://extensions/`, find **Open in Brave**, click **Remove** and confirm.

<img src="docs/screenshots/10-helper-removed.png" width="560" alt="Helper removed screen with a reminder to remove the Chrome extension and a Done button.">

You can now delete the project folder. To move it, complete both removal steps, move the folder and repeat [installation](#install) from its new location.

### Uninstall from Windows Settings

As an alternative to opening **Uninstall.cmd**, press **Win + I** and go to **Apps → Installed apps**. Find **Open in Brave**, click **…** on the right and choose **Uninstall**. Confirm the Windows prompt, then follow the same two removal steps above. The Chrome extension is managed separately in Chrome.

<img src="docs/screenshots/11-installed-apps.png" width="900" alt="Open in Brave in Windows Settings under Apps and Installed apps, with a three-dot menu on the right.">
