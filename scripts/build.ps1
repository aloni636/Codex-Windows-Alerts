# --windowed prevents a visible terminal window from showing up at program startup
uv run pyinstaller `
    --name codex-windows-alerts `
    --onefile `
    --add-data ./assets/codex-color.png:codex_windows_alerts `
    --windowed `
    .\src\codex_windows_alerts\__main__.py