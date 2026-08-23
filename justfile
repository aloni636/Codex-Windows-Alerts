[windows]
set shell := ["pwsh.exe", "-NoLogo", "-Command"]

sync:
  .\scripts\sync.ps1

build:
  .\scripts\build.ps1

preview: build
  .\dist\codex-windows-alerts.exe
  
