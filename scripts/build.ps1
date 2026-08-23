# --windowed prevents a visible terminal window from showing up at program startup
uv run pyinstaller `
    --name codex-windows-alerts `
    --onefile `
    --add-data ./assets/codex-color.png:codex_windows_alerts `
    --windowed `
    .\src\codex_windows_alerts\__main__.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$applicationVersion = Select-String -Path .\pyproject.toml -Pattern '^version\s*=\s*"([^"]+)"$'
$gitStatus = @(git status --porcelain)
$artifact = Get-Item .\dist\codex-windows-alerts.exe

[ordered]@{
    schemaVersion      = 1
    applicationVersion = $applicationVersion.Matches[0].Groups[1].Value
    commit             = (git rev-parse HEAD).Trim()
    repositoryDirty    = $gitStatus.Count -gt 0
    builtAtUtc         = [DateTime]::UtcNow.ToString("o")
    artifactSha256     = (Get-FileHash $artifact -Algorithm SHA256).Hash.ToLowerInvariant()
    pythonVersion      = (uv run python --version).Replace("Python ", "").Trim()
    pyinstallerVersion = (uv run pyinstaller --version).Trim()
    architecture       = [System.Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture.ToString()
} | ConvertTo-Json | Set-Content .\dist\deployment.json -Encoding utf8
