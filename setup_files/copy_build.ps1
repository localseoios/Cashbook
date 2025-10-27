# PowerShell script to copy new build to exe_dist

$projectRoot = "c:\Users\akash\Downloads\Cashbook"
$sourceExe = "$projectRoot\exe_dist_new\Cashbook.exe"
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

# Copy other necessary files from exe_dist_new if they exist
Write-Host "`nCopying additional files..."

$filesToCopy = @(
    "resources",
    "reports",
    "report_templates",
    "data",
    "archived_companies"
)

foreach ($item in $filesToCopy) {
    $sourcePath = "$projectRoot\exe_dist_new\$item"
    $targetPath = "$targetDir\$item"
    
    if (Test-Path $sourcePath) {
        if (Test-Path $targetPath) {
            Write-Host "Removing existing $item..."
            Remove-Item $targetPath -Recurse -Force
        }
        Write-Host "Copying $item..."
        Copy-Item $sourcePath $targetPath -Recurse -Force
    }
}

# Copy database files
$dbFiles = @("users.db", "settings.db", "admin_settings.db", "qif_patterns.db")

foreach ($dbFile in $dbFiles) {
    $sourcePath = "$projectRoot\exe_dist_new\$dbFile"
    $targetPath = "$targetDir\$dbFile"
    
    if (Test-Path $sourcePath) {
        Write-Host "Copying $dbFile..."
        Copy-Item $sourcePath $targetPath -Force
    }
}

Write-Host "`nBuild copy completed successfully!"
Write-Host "New version is ready in: $targetDir"

