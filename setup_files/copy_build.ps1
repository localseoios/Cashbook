# PowerShell script to copy new build to exe_dist

# Resolve project root relative to this script's location
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir
$sourceDir = "$scriptDir\dist\Cashbook"
$sourceExe = "$sourceDir\Cashbook.exe"
$targetDir = "$projectRoot\exe_dist"
$targetExe = "$targetDir\Cashbook.exe"

Write-Host "Copying new build to exe_dist..."
Write-Host "Source: $sourceExe"
Write-Host "Target: $targetExe"

# Check if source exists
if (-not (Test-Path $sourceExe)) {
    Write-Host "ERROR: Source executable not found at $sourceExe"
    exit 1
}

# Backup old executable
if (Test-Path $targetExe) {
    $backupExe = "$targetDir\Cashbook_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').exe"
    Write-Host "Backing up old executable to: $backupExe"
    Copy-Item $targetExe $backupExe -Force
}

# Copy new executable
Write-Host "Copying new executable..."
Copy-Item $sourceExe $targetExe -Force

if (Test-Path $targetExe) {
    $fileSize = (Get-Item $targetExe).Length / 1MB
    Write-Host "SUCCESS: New executable copied successfully!"
    Write-Host "File size: $([Math]::Round($fileSize, 2)) MB"
} else {
    Write-Host "ERROR: Failed to copy executable"
    exit 1
}

# Copy entire directory-mode build output
Write-Host "`nCopying directory-mode build contents..."

if (Test-Path $sourceDir) {
    # Copy all contents from dist/Cashbook/ to exe_dist/
    Get-ChildItem -Path $sourceDir | ForEach-Object {
        $targetPath = Join-Path $targetDir $_.Name
        if ($_.PSIsContainer) {
            if (Test-Path $targetPath) {
                Remove-Item $targetPath -Recurse -Force
            }
            Copy-Item $_.FullName $targetPath -Recurse -Force
            Write-Host "Copied directory: $($_.Name)"
        } else {
            Copy-Item $_.FullName $targetPath -Force
            Write-Host "Copied file: $($_.Name)"
        }
    }
} else {
    Write-Host "WARNING: Build output directory not found at $sourceDir"
}

Write-Host "`nBuild copy completed successfully!"
Write-Host "New version is ready in: $targetDir"

