[windows]
set shell := ["pwsh.exe", "-NoLogo", "-Command"]

sync:
  .\scripts\sync.ps1

test:
  uv run pytest

coverage:
  uv run pytest --cov=src/codex_windows_alerts

build:
  .\scripts\build.ps1

preview: build
  .\dist\codex-windows-alerts.exe

install: build
  .\scripts\install.ps1
  
