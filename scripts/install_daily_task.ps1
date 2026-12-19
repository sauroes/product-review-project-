# Run from the repository root in PowerShell.
# Registers a daily task at 8:00 AM for the current Windows user.
$ErrorActionPreference = "Stop"
$Repo = (Get-Location).Path
$Python = (Get-Command python -ErrorAction Stop).Source
$Fetcher = Join-Path $Repo "scripts\fetch_reviews.py"
if (-not (Test-Path $Fetcher)) { throw "Run this script from the project root. Fetcher not found: $Fetcher" }

$Action = New-ScheduledTaskAction -Execute $Python -Argument "`"$Fetcher`" --count 200" -WorkingDirectory $Repo
$Trigger = New-ScheduledTaskTrigger -Daily -At 8:00AM
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
Register-ScheduledTask -TaskName "GrowwReviewPulseDailyFetch" -Action $Action -Trigger $Trigger -Settings $Settings -Description "Fetch latest public Groww Google Play reviews." -Force

Write-Host "Scheduled daily review collection at 8:00 AM."
Write-Host "PC must be awake and online. To run immediately: Start-ScheduledTask -TaskName GrowwReviewPulseDailyFetch"
