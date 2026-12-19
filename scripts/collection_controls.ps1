# Groww Review Pulse - daily collection controls
# Run these commands in PowerShell from any folder.

$TaskName = "GrowwReviewPulseDailyFetch"

function Stop-GrowwReviewCollection {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    Disable-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue | Out-Null
    Write-Host "Daily review collection paused. No future scheduled runs will start."
}

function Start-GrowwReviewCollection {
    Enable-ScheduledTask -TaskName $TaskName -ErrorAction Stop | Out-Null
    Write-Host "Daily review collection resumed. It will run at its scheduled time."
}

function Run-GrowwReviewCollectionNow {
    Start-ScheduledTask -TaskName $TaskName -ErrorAction Stop
    Write-Host "Started the scheduled review collection task."
}

function Remove-GrowwReviewSchedule {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Daily schedule removed. Existing local review data has not been deleted."
}

function Get-GrowwReviewCollectionStatus {
    Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue |
        Select-Object TaskName, State
}

Write-Host ""
Write-Host "Groww Review Pulse collection controls:"
Write-Host "Stop-GrowwReviewCollection     - pause future daily collection"
Write-Host "Start-GrowwReviewCollection    - resume daily collection"
Write-Host "Run-GrowwReviewCollectionNow   - fetch reviews immediately"
Write-Host "Get-GrowwReviewCollectionStatus - check scheduled task status"
Write-Host "Remove-GrowwReviewSchedule     - permanently remove the schedule"
