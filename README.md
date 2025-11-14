# PyQt6 setup in VS Code (Windows)

This workspace is pre-configured with a Python virtual environment and PyQt6.

## What is included
- Python virtual environment at `.venv/` (Python 3.13)
- PyQt6 installed in the venv
- Auth UI app: `main.py` (Sign In / Sign Up toggle)
- VS Code Task: "Run PyQt6 App" and a debug launch config

## Run the Auth UI

- From VS Code: open the command palette and run "Tasks: Run Task" -> "Run PyQt6 App".
- Or from a terminal (PowerShell):

```powershell
# Run using the workspace venv interpreter
C:/Sia_Project/.venv/Scripts/python.exe c:/Sia_Project/main.py
```

To auto-close for a quick smoke test (CI/headless), set environment variable before launching:

```powershell
# Set once in the current session, then run
$Env:AUTO_CLOSE_MS = 2500
C:/Sia_Project/.venv/Scripts/python.exe c:/Sia_Project/main.py
```

## Verify installation only (no window)

```powershell
C:/Sia_Project/.venv/Scripts/python.exe -c "import PyQt6; from PyQt6.QtCore import QT_VERSION_STR; print('Qt', QT_VERSION_STR)"
```

## Logo asset
Place your logo file at `assets/pytune_logo.png` (PNG recommended). If absent a fallback vector-style logo is drawn.

## Troubleshooting
- If the task can't find Python, ensure the interpreter is set to the workspace venv: `C:/Sia_Project/.venv/Scripts/python.exe` (use the VS Code status bar "Python" selector).
- If import fails, reinstall: `pip install --upgrade pip PyQt6`
- If window is blank/doesn't show: ensure no stale processes; re-run after closing other Qt windows.
- For high-DPI scaling issues: set `QT_ENABLE_HIGHDPI_SCALING=1` or tweak Windows display scaling.
