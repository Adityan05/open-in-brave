"""Double-click installer UI. Starting it never changes registration."""

import ctypes
from pathlib import Path
import sys


def alert(message):
    ctypes.windll.user32.MessageBoxW(None, str(message), "Open in Brave", 0x30)


if __name__ == "__main__":
    if sys.version_info < (3, 10):
        alert("Setup needs Python 3.10 or newer. Install Python with Tcl/Tk and reopen Setup.cmd.")
        sys.exit(1)
    # -I keeps the working directory and user packages out of imports.
    sys.path.append(str(Path(__file__).resolve().parent))
    import installer
    import host
else:
    from . import installer, host

from concurrent.futures import ThreadPoolExecutor
import os
try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:
    if __name__ == "__main__":
        alert("Python is missing Tcl/Tk. Modify your Python installation to include Tcl/Tk and IDLE, then reopen Setup.cmd.")
        sys.exit(1)
    raise


WHITE, INK, MUTED, ACCENT = "#ffffff", "#20232b", "#505969", "#c63910"
PANEL, LINE = "#f6f7f9", "#e1e4ea"


class Setup:
    def __init__(self, window, backend, remove=False):
        self.window = window
        self.backend = backend
        self.busy = False
        self.scale = window.winfo_fpixels("1i") / 96
        self.px = lambda n: round(n * self.scale)
        window.title("Open in Brave Setup")
        window.configure(bg=WHITE)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self.close)
        window.bind("<Escape>", lambda event: self.close())
        icon = backend.native / "open-in-brave.ico"
        if icon.is_file():
            window.iconbitmap(str(icon))
        header = tk.Frame(window, bg=WHITE)
        header.pack(fill="x", padx=self.px(28), pady=(self.px(25), 0))
        logo = backend.root / "extension/icons/48.png"
        if logo.is_file():
            self.logo = tk.PhotoImage(file=str(logo))
            tk.Label(header, image=self.logo, bg=WHITE).pack(side="left", padx=(0, self.px(10)))
        self.label(header, "Open in Brave", 14, bold=True).pack(side="left")
        if not remove:
            version = installer.check_package(backend.root)
            self.label(header, "Version " + version, 10, MUTED).pack(side="right")
        self.body = tk.Frame(window, bg=WHITE)
        self.body.pack(fill="x", padx=self.px(30), pady=self.px(22))
        tk.Frame(window, bg=LINE, height=1).pack(fill="x")
        self.footer = tk.Frame(window, bg=PANEL, padx=self.px(28), pady=self.px(16))
        self.footer.pack(fill="x")
        self.show("remove" if remove else backend.status())

    def label(self, parent, text, size=11, color=INK, bold=False):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                        font=("Segoe UI Semibold" if bold else "Segoe UI", size),
                        wraplength=self.px(485), justify="left", padx=0, pady=0)

    def button(self, text, action, primary=False, parent=None):
        bg = ACCENT if primary else WHITE
        fg = WHITE if primary else INK
        border = tk.Frame(parent or self.footer, bg=bg if primary else "#cbd0d8", padx=1, pady=1)
        border.pack(side="right", padx=(self.px(10), 0))
        button = tk.Button(border, text=text, command=action, bg=bg, fg=fg,
                           activebackground="#a32b09" if primary else "#edf0f5",
                           activeforeground=fg, font=("Segoe UI Semibold", 10), cursor="hand2",
                           relief="flat", bd=0, padx=self.px(18), pady=self.px(8))
        button.pack()
        return button

    def close(self):
        if not self.busy:
            self.window.destroy()

    def show(self, page, error=None):
        self.page = page
        for area in (self.body, self.footer):
            for child in area.winfo_children():
                child.destroy()
        heading, summary = {
            "install": ("Install the Windows helper", "Setup creates two files in this folder and registers Open in Brave with Chrome and Windows Installed apps for your account."),
            "repair": ("Repair the Windows helper", "Repair refreshes the Chrome registration and Windows uninstaller using this folder. Keep it in place after setup."),
            "remove": ("Remove the Windows helper?", "This removes the Chrome registration, Installed apps entry and two generated helper files. Your browser data stays in place."),
            "installed": ("The helper is already installed", "If the extension is already in Chrome, click Done. Otherwise, follow these steps."),
            "complete": ("Windows setup complete", "The helper is ready. If you still need to load the Chrome extension, follow these steps."),
            "removed": ("Helper removed", "Open chrome://extensions/ in Chrome and click Remove on the Open in Brave card to finish uninstalling."),
        }[page]
        self.label(self.body, heading, 18, bold=True).pack(fill="x")
        self.label(self.body, summary, color=MUTED).pack(fill="x", pady=(6, self.px(15)))
        if page in ("install", "repair"):
            self.checks()
            note = "Keep this folder in place. No administrator access is needed."
        elif page in ("complete", "installed"):
            self.steps()
            note = "Right-click a link in Chrome and choose Open in Brave to try it out."
        elif page == "remove":
            note = "The Chrome extension will stop opening links in Brave."
        else:
            note = "You can now move or delete the project folder."
        self.note = self.label(self.body, error or note, 10, ACCENT if error else MUTED)
        self.note.pack(fill="x", pady=(self.px(12), 0))
        if page in ("install", "repair", "remove"):
            self.primary = self.button("Try again" if error else page.title() + " helper", self.run, True)
            self.secondary = self.button("Cancel", self.close)
        else:
            self.primary = self.button("Done", self.close, True)
            if page == "installed":
                self.secondary = self.button("Repair", lambda: self.show("repair"))
        self.window.update_idletasks()
        width, height = self.px(545), self.window.winfo_reqheight()
        x = max(0, (self.window.winfo_screenwidth() - width) // 2)
        y = max(0, (self.window.winfo_screenheight() - height) // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")

    def checks(self):
        chrome = any((Path(os.environ[k]) / "Google/Chrome/Application/chrome.exe").is_file()
                     for k in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
                     if os.getenv(k))
        table = tk.Frame(self.body, bg=LINE, padx=1, pady=1)
        table.pack(fill="x")
        for i, (name, found) in enumerate((
            ("Google Chrome", chrome), ("Brave Browser", host.find_brave()),
            ("Python 3.10 or newer", self.backend.python.is_file()),
        )):
            row = tk.Frame(table, bg=WHITE, padx=self.px(14), pady=self.px(10))
            row.pack(fill="x", pady=(1 if i else 0, 0))
            self.label(row, name).pack(side="left")
            self.label(row, "\u2713  Detected" if found else "Not detected", 10,
                       "#087555" if found else ACCENT, True).pack(side="right")

    def steps(self):
        for i, text in enumerate(("Open chrome://extensions/ in Google Chrome.",
                                  "Turn on Developer mode and click Load unpacked.",
                                  "Paste the folder path below and click Select Folder."), 1):
            row = tk.Frame(self.body, bg=WHITE)
            row.pack(fill="x", pady=self.px(4))
            self.label(row, f"{i}.", color=ACCENT, bold=True).pack(side="left", padx=(0, self.px(12)))
            self.label(row, text, 10).pack(side="left")
        box = tk.Frame(self.body, bg=PANEL, padx=self.px(12), pady=self.px(10))
        box.pack(fill="x", pady=(self.px(10), 0))
        path = str(self.backend.root / "extension")

        def copy():
            try:
                self.window.clipboard_clear()
                self.window.clipboard_append(path)
                button.configure(text="Copied")
            except tk.TclError:
                self.note.configure(text="Clipboard unavailable. Browse to the folder shown above.")

        button = self.button("Copy path", copy, parent=box)
        folder = self.label(box, path, 10, MUTED)
        folder.configure(wraplength=self.px(328))
        folder.pack(side="left")

    def run(self):
        if self.busy:
            return
        self.busy = True
        self.primary.configure(text="Working...", state="disabled")
        self.secondary.configure(state="disabled")
        self.note.configure(text="Updating the Windows helper for this account...", fg=MUTED)
        progress = ttk.Progressbar(self.body, mode="indeterminate")
        progress.pack(fill="x", pady=(8, 0))
        progress.start()
        self.window.update_idletasks()
        self.window.geometry(f"{self.px(545)}x{self.window.winfo_reqheight()}")
        remove = self.page == "remove"
        pool = ThreadPoolExecutor(max_workers=1)
        task = pool.submit(self.backend.apply, remove)

        def finish():
            if not task.done():
                self.window.after(60, finish)
                return
            pool.shutdown()
            progress.stop()
            self.busy = False
            if task.exception():
                self.show(self.page, str(task.exception()))
            else:
                self.show("removed" if remove else "complete")

        self.window.after(60, finish)


def main():
    backend = installer.Installer(Path(__file__).resolve().parent.parent)
    if sys.argv[1:] == ["--check"]:
        installer.check_package(backend.root)
        print("Setup files verified. No changes made.")
        return
    remove = sys.argv[1:] == ["--remove"]
    if not remove:
        installer.check_package(backend.root)
    ctypes.windll.user32.SetProcessDPIAware()
    window = tk.Tk()
    window.withdraw()
    Setup(window, backend, remove)
    window.deiconify()
    window.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if sys.argv[1:] == ["--check"]:
            print(error, file=sys.stderr)
        else:
            alert(error)
        sys.exit(1)
