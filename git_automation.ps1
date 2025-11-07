<#
.SYNOPSIS
    Git Automation for RFID Reader SDK
    
.DESCRIPTION
    Detects, initializes, and manages Git repository with automatic version tracking.
    Handles version bumps, tagging, and GitHub synchronization.
    
.PARAMETER Action
    Action to perform: init, status, version-bump, push
    
.EXAMPLE
    .\git_automation.ps1 -Action init
    .\git_automation.ps1 -Action status
    .\git_automation.ps1 -Action version-bump -NewVersion "1.0.3"
#>

param(
    [Parameter(Mandatory=$false)]
    [ValidateSet("init", "status", "version-bump", "push", "auto")]
    [string]$Action = "status",
    
    [Parameter(Mandatory=$false)]
    [string]$NewVersion = "",
    
    [Parameter(Mandatory=$false)]
    [string]$GitHubUsername = "",
    
    [Parameter(Mandatory=$false)]
    [string]$RemoteURL = ""
)

# Configuration
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MainPyPath = Join-Path $ProjectRoot "src\main.py"
$ConfigPyPath = Join-Path $ProjectRoot "src\config.py"
$LauncherPath = Join-Path $ProjectRoot "launch_app.bat"

# Colors
function Write-Success { param($msg) Write-Host "[OK] $msg" -ForegroundColor Green }
function Write-Info { param($msg) Write-Host "[INFO] $msg" -ForegroundColor Cyan }
function Write-Warning { param($msg) Write-Host "[WARN] $msg" -ForegroundColor Yellow }
function Write-Error-Custom { param($msg) Write-Host "[ERROR] $msg" -ForegroundColor Red }

# Check if Git is installed
function Test-GitInstalled {
    try {
        $null = git --version
        return $true
    } catch {
        Write-Error-Custom "Git is not installed or not in PATH"
        Write-Info "Download Git from: https://git-scm.com/download/win"
        return $false
    }
}

# Check if Git repo exists
function Test-GitRepository {
    return Test-Path (Join-Path $ProjectRoot ".git")
}

# Get current version from source files
function Get-CurrentVersion {
    try {
        # Try config.py first
        if (Test-Path $ConfigPyPath) {
            $content = Get-Content $ConfigPyPath -Raw
            if ($content -match '(\d+\.\d+\.\d+)') {
                return $matches[1]
            }
        }
        
        # Try launch_app.bat
        if (Test-Path $LauncherPath) {
            $content = Get-Content $LauncherPath -Raw
            if ($content -match '(\d+\.\d+\.\d+)') {
                return $matches[1]
            }
        }
        
        return "1.0.2"  # Default
    } catch {
        Write-Warning "Could not detect version, using default: 1.0.2"
        return "1.0.2"
    }
}

# Initialize Git repository
function Initialize-GitRepository {
    Write-Info "Initializing Git repository..."
    
    Push-Location $ProjectRoot
    
    try {
        # Initialize repo
        git init
        Write-Success "Git repository initialized"
        
        # Configure Git user (required for commits)
        git config user.name "RFID SDK User"
        git config user.email "rfid-sdk@fixmount.local"
        Write-Success "Git user configured"
        
        # Set default branch to main
        git branch -M main
        Write-Success "Default branch set to main"
        
        # Add all files
        git add .
        Write-Success "Added all project files"
        
        # Get current version
        $version = Get-CurrentVersion
        
        # Create initial commit
        $commitMessage = "Initial commit - RFID Reader SDK v$version base structure"
        git commit -m $commitMessage
        Write-Success "Created initial commit"
        
        # Create initial tag
        git tag -a "v$version" -m "Base stable release with MQTT, Serial COM, and USB integration"
        Write-Success "Tagged as v$version"
        
        Write-Info "`nRepository initialized successfully!"
        Write-Info "Next steps:"
        Write-Info "  1. Create GitHub repository: RFID_FixedMount_SDK"
        Write-Info "  2. Run: .\git_automation.ps1 -Action push -RemoteURL <your-repo-url>"
        
    } catch {
        Write-Error-Custom "Failed to initialize repository: $_"
    } finally {
        Pop-Location
    }
}

# Show repository status
function Show-GitStatus {
    if (-not (Test-GitRepository)) {
        Write-Warning "No Git repository found"
        Write-Info "Run: .\git_automation.ps1 -Action init"
        return
    }
    
    Push-Location $ProjectRoot
    
    try {
        Write-Info "=== Git Repository Status ==="
        Write-Host ""
        
        # Current branch
        $branch = git branch --show-current
        Write-Info "Current Branch: $branch"
        Write-Host ""
        
        # Latest commits
        Write-Info "Latest Commits:"
        git log -5 --oneline --decorate --color
        Write-Host ""
        
        # Tags
        Write-Info "Tags:"
        $tags = git tag -l
        if ($tags) {
            $tags | ForEach-Object { Write-Host "  * $_" -ForegroundColor Yellow }
        } else {
            Write-Host "  (No tags yet)"
        }
        Write-Host ""
        
        # Remote
        Write-Info "Remote Repository:"
        $remotes = git remote -v
        if ($remotes) {
            $remotes | ForEach-Object { Write-Host "  $_" }
        } else {
            Write-Host "  (No remote configured)"
        }
        Write-Host ""
        
        # Status
        Write-Info "Working Directory Status:"
        git status --short
        Write-Host ""
        
        # Current version
        $version = Get-CurrentVersion
        Write-Info "Current Version: v$version"
        
    } catch {
        Write-Error-Custom "Failed to get status: $_"
    } finally {
        Pop-Location
    }
}

# Setup remote repository
function Set-RemoteRepository {
    param([string]$url)
    
    Push-Location $ProjectRoot
    
    try {
        # Check if remote already exists
        $existing = git remote get-url origin 2>$null
        
        if ($existing) {
            Write-Info "Remote 'origin' already exists: $existing"
            $response = Read-Host "Update remote? (y/n)"
            if ($response -eq "y") {
                git remote set-url origin $url
                Write-Success "Remote updated"
            }
        } else {
            git remote add origin $url
            Write-Success "Remote 'origin' added"
        }
        
        # Push to remote
        Write-Info "Pushing to remote..."
        git push -u origin main
        
        # Push tags
        Write-Info "Pushing tags..."
        git push origin --tags
        
        Write-Success "Repository synced with GitHub!"
        
    } catch {
        Write-Error-Custom "Failed to setup remote: $_"
    } finally {
        Pop-Location
    }
}

# Perform version bump
function Update-Version {
    param([string]$newVer)
    
    if (-not (Test-GitRepository)) {
        Write-Error-Custom "No Git repository found. Initialize first."
        return
    }
    
    Push-Location $ProjectRoot
    
    try {
        $currentVer = Get-CurrentVersion
        Write-Info "Current version: v$currentVer"
        Write-Info "New version: v$newVer"
        
        # Create release branch
        $branchName = "release/v$newVer"
        git checkout -b $branchName
        Write-Success "Created branch: $branchName"
        
        # Stage all changes
        git add -A
        
        # Check if there are changes
        $hasChanges = git diff --cached --quiet; $LASTEXITCODE -ne 0
        
        if ($hasChanges) {
            # Commit changes
            $commitMsg = "Version bump to v$newVer - includes feature updates and fixes"
            git commit -m $commitMsg
            Write-Success "Committed changes"
            
            # Create tag
            git tag -a "v$newVer" -m "Official release for v$newVer"
            Write-Success "Tagged as v$newVer"
            
            # Push branch
            git push -u origin $branchName
            Write-Success "Pushed branch to remote"
            
            # Push tag
            git push origin "v$newVer"
            Write-Success "Pushed tag to remote"
            
            # Merge to main
            git checkout main
            git merge $branchName --no-ff -m "Merge release v$newVer into main"
            Write-Success "Merged to main"
            
            # Push main
            git push origin main
            Write-Success "Pushed main to remote"
            
            Write-Success "`nVersion v$newVer released successfully!"
            
        } else {
            Write-Warning "No changes detected. Update version strings in source files first."
            git checkout main
            git branch -D $branchName
        }
        
    } catch {
        Write-Error-Custom "Failed to bump version: $_"
        git checkout main 2>$null
    } finally {
        Pop-Location
    }
}

# Auto-detect and handle version changes
function Invoke-AutoVersionUpdate {
    if (-not (Test-GitRepository)) {
        Write-Warning "No Git repository. Initializing..."
        Initialize-GitRepository
        return
    }
    
    Push-Location $ProjectRoot
    
    try {
        # Get current version
        $currentVer = Get-CurrentVersion
        
        # Get latest tag
        $latestTag = git describe --tags --abbrev=0 2>$null
        if ($latestTag) {
            $latestTag = $latestTag -replace '^v', ''
        } else {
            $latestTag = "0.0.0"
        }
        
        Write-Info "Code version: v$currentVer"
        Write-Info "Latest tag: v$latestTag"
        
        # Compare versions
        if ($currentVer -ne $latestTag) {
            Write-Warning "Version mismatch detected!"
            Write-Info "This appears to be a new version: v$currentVer"
            
            $response = Read-Host "Create new release? (y/n)"
            if ($response -eq "y") {
                Update-Version -newVer $currentVer
            }
        } else {
            Write-Success "Version is up to date"
            Show-GitStatus
        }
        
    } catch {
        Write-Error-Custom "Auto-update failed: $_"
    } finally {
        Pop-Location
    }
}

# Main execution
if (-not (Test-GitInstalled)) {
    exit 1
}

switch ($Action) {
    "init" {
        if (Test-GitRepository) {
            Write-Warning "Git repository already exists"
            Show-GitStatus
        } else {
            Initialize-GitRepository
        }
    }
    
    "status" {
        Show-GitStatus
    }
    
    "version-bump" {
        if ($NewVersion) {
            Update-Version -newVer $NewVersion
        } else {
            Write-Error-Custom "NewVersion parameter required"
            Write-Info "Example: .\git_automation.ps1 -Action version-bump -NewVersion 1.0.3"
        }
    }
    
    "push" {
        if ($RemoteURL) {
            Set-RemoteRepository -url $RemoteURL
        } else {
            Write-Error-Custom "RemoteURL parameter required"
            Write-Info "Example: .\git_automation.ps1 -Action push -RemoteURL https://github.com/user/repo.git"
        }
    }
    
    "auto" {
        Invoke-AutoVersionUpdate
    }
    
    default {
        Show-GitStatus
    }
}
