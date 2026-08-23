# Script confiuration
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# Deployment configuration
$InstallDirectory = (Join-Path ([Environment]::GetFolderPath("LocalApplicationData")) "Programs\CodexWindowsAlerts")
$TaskName = "Codex Windows Alerts"

$repositoryRoot = Split-Path -Parent $PSScriptRoot
$sourceExecutable = Join-Path $repositoryRoot "dist\codex-windows-alerts.exe"
$installedExecutable = Join-Path $InstallDirectory "codex-windows-alerts.exe"
$sourceMetadata = Join-Path $repositoryRoot "dist\deployment.json"
$installedMetadata = Join-Path $InstallDirectory "deployment.json"

if (-not (Test-Path -LiteralPath $sourceExecutable -PathType Leaf)) {
    throw "Build artifact not found at '$sourceExecutable'. Run the build before installing."
}
if (-not (Test-Path -LiteralPath $sourceMetadata -PathType Leaf)) {
    throw "Deployment metadata not found at '$sourceMetadata'. Run the build before installing."
}

# Stop running scheduled application
$existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($null -ne $existingTask -and $existingTask.State -eq "Running") {
    Write-Host "Stopping scheduled task '$TaskName'..."
    Stop-ScheduledTask -TaskName $TaskName

    $stopDeadline = [DateTime]::UtcNow.AddSeconds(10)
    do {
        Start-Sleep -Milliseconds 200
        $existingTask = Get-ScheduledTask -TaskName $TaskName
    } while (
        $existingTask.State -eq "Running" -and
        [DateTime]::UtcNow -lt $stopDeadline
    )

    if ($existingTask.State -eq "Running") {
        throw "Scheduled task '$TaskName' did not stop within 10 seconds."
    }
}

# Also stop an installed copy that was launched manually instead of by the task
if (Test-Path -LiteralPath $installedExecutable -PathType Leaf) {
    $installedExecutablePath = [System.IO.Path]::GetFullPath($installedExecutable)
    $installedProcesses = Get-Process -Name "codex-windows-alerts" -ErrorAction SilentlyContinue |
    Where-Object {
        try {
            [System.IO.Path]::GetFullPath($_.Path) -eq $installedExecutablePath
        }
        catch {
            $false
        }
    }

    foreach ($process in $installedProcesses) {
        Write-Host "Stopping installed process $($process.Id)..."
        Stop-Process -Id $process.Id
        if (-not $process.WaitForExit(5000)) {
            throw "Process $($process.Id) did not stop within 5 seconds."
        }
    }
}

# Deploy the build artifact exe to install destination
New-Item -ItemType Directory -Path $InstallDirectory -Force | Out-Null
Copy-Item -LiteralPath $sourceExecutable -Destination $installedExecutable -Force
Copy-Item -LiteralPath $sourceMetadata -Destination $installedMetadata -Force

# Configure and schedule the task
$currentUser = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction `
    -Execute $installedExecutable `
    -WorkingDirectory $InstallDirectory
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $currentUser
$principal = New-ScheduledTaskPrincipal `
    -UserId $currentUser `
    -LogonType Interactive `
    -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew `
    -StartWhenAvailable

$task = New-ScheduledTask `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Starts Codex Windows Alerts when the current user signs in."

Register-ScheduledTask -TaskName $TaskName -InputObject $task -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName

Write-Host "Installed '$installedExecutable'."
Write-Host "Scheduled task '$TaskName' will run at logon and is now running."
