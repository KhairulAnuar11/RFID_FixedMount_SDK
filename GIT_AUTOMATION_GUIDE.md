# Git Automation Guide - RFID Reader SDK

## 📋 Overview

Comprehensive Git automation system for version control, release management, and GitHub synchronization.

**Key Features**:
- ✅ Automatic repository initialization
- ✅ Version detection from source files
- ✅ Automated release branching and tagging
- ✅ GitHub synchronization
- ✅ Professional `.gitignore` configuration

---

## 🚀 Quick Start

### 1️⃣ Initialize Repository (First Time)

```powershell
# Navigate to project directory
cd "C:\Users\Bing\Documents\Work_Khairul\Fixmount Project\RFID_SDK"

# Initialize Git repository
.\git_automation.ps1 -Action init
```

**What it does**:
- Creates `.git` repository
- Adds all project files
- Creates initial commit: "Initial commit - RFID Reader SDK v1.0.2 base structure"
- Tags as `v1.0.2`
- Sets up `.gitignore`

---

### 2️⃣ Connect to GitHub

**Step 1**: Create GitHub repository
1. Go to https://github.com/new
2. Repository name: `RFID_FixedMount_SDK`
3. Privacy: **Private** (recommended)
4. Don't initialize with README (already have files)
5. Click "Create repository"

**Step 2**: Link local repo to GitHub
```powershell
.\git_automation.ps1 -Action push -RemoteURL "https://github.com/KhairulAnuar11/RFID_FixedMount_SDK.git"
```

Replace `YOUR_USERNAME` with your GitHub username.

---

### 3️⃣ Check Repository Status

```powershell
.\git_automation.ps1 -Action status
```

**Output**:
```
ℹ️  === Git Repository Status ===

ℹ️  Current Branch: main

ℹ️  Latest Commits:
abc1234 (HEAD -> main, tag: v1.0.2) Initial commit - RFID Reader SDK v1.0.2 base structure

ℹ️  Tags:
  📌 v1.0.2

ℹ️  Remote Repository:
  origin  https://github.com/user/RFID_FixedMount_SDK.git (fetch)
  origin  https://github.com/user/RFID_FixedMount_SDK.git (push)

ℹ️  Working Directory Status:
(no changes)

ℹ️  Current Version: v1.0.2
```

---

## 🔄 Version Management

### Automatic Version Detection

The script automatically detects the current version from:
1. `src/config.py` - Line containing `version = "X.Y.Z"`
2. `launch_app.bat` - Line containing `vX.Y.Z`

### Manual Version Bump

When you're ready to release a new version:

```powershell
# Update version to 1.0.3
.\git_automation.ps1 -Action version-bump -NewVersion "1.0.3"
```

**What it does**:
1. Creates branch: `release/v1.0.3`
2. Commits all changes: "Version bump to v1.0.3 - includes feature updates and fixes"
3. Tags as `v1.0.3`
4. Pushes branch to GitHub
5. Pushes tag to GitHub
6. Merges to `main` branch
7. Pushes `main` to GitHub

---

### Auto Version Detection & Release

```powershell
# Automatically detect version changes
.\git_automation.ps1 -Action auto
```

**What it does**:
- Detects version from source files
- Compares with latest Git tag
- If version changed → prompts to create release
- If version matches → shows status

**Example**:
```
ℹ️  Code version: v1.0.3
ℹ️  Latest tag: v1.0.2
⚠️  Version mismatch detected!
ℹ️  This appears to be a new version: v1.0.3
Create new release? (y/n): y
```

---

## 📂 What Gets Tracked

### ✅ Files Included in Git

- All source code (`src/**/*.py`)
- UI files (`src/ui/**/*.ui`, `src/ui/**/*.py`)
- Configuration templates (`config/config.json`)
- Documentation (`docs/**/*.md`)
- Scripts (`*.ps1`, `*.bat`)
- Requirements (`requirements.txt`)
- README and guides

### ❌ Files Excluded (`.gitignore`)

- Python cache (`__pycache__/`, `*.pyc`)
- Virtual environments (`venv/`, `env/`)
- Database files (`*.db`, `data/*.db`)
- Log files (`*.log`, `logs/`)
- Build artifacts (`dist/`, `build/`, `*.exe`)
- IDE files (`.vscode/`, `.idea/`)
- OS files (`Thumbs.db`, `.DS_Store`)

---

## 🎯 Workflow Examples

### Scenario 1: New Feature Development

```powershell
# 1. Check current status
.\git_automation.ps1 -Action status

# 2. Make code changes...
# (Edit files, add features, fix bugs)

# 3. Update version in src/config.py
# Change: version = "1.0.3"

# 4. Commit and release
.\git_automation.ps1 -Action version-bump -NewVersion "1.0.3"
```

---

### Scenario 2: Daily Development

```bash
# Regular Git commands work normally
git add .
git commit -m "Fix MQTT connection bug"
git push

# When ready to release, use automation
.\git_automation.ps1 -Action version-bump -NewVersion "1.0.3"
```

---

### Scenario 3: Checking Version Status

```powershell
# Quick check if version needs updating
.\git_automation.ps1 -Action auto

# If versions match → everything is synced
# If mismatch → create release
```

---

## 🔧 Advanced Usage

### Custom Remote URL

```powershell
# Use SSH instead of HTTPS
.\git_automation.ps1 -Action push -RemoteURL "git@github.com:user/RFID_FixedMount_SDK.git"
```

### View All Tags

```powershell
git tag -l
# Output:
# v1.0.0
# v1.0.1
# v1.0.2
```

### View Tag Details

```powershell
git show v1.0.2
```

### Cherry-pick from Release Branch

```powershell
# Switch to specific release
git checkout release/v1.0.3

# Make hotfix
git cherry-pick <commit-hash>

# Merge back
git checkout main
git merge release/v1.0.3
```

---

## 📊 Git Branching Strategy

### Main Branch (`main`)
- **Purpose**: Stable production-ready code
- **Protected**: Should only receive merges from release branches
- **Always deployable**: Every commit is a release

### Release Branches (`release/vX.Y.Z`)
- **Purpose**: Prepare specific version for release
- **Naming**: `release/v1.0.3`, `release/v1.1.0`
- **Lifecycle**: Created → Tagged → Merged → Deleted
- **Contains**: Version bump, final fixes, release notes

### Feature Branches (Optional)
```powershell
# Create feature branch manually
git checkout -b feature/mqtt-reconnect

# Work on feature...
git commit -m "Add MQTT auto-reconnect"

# Merge to main
git checkout main
git merge feature/mqtt-reconnect
git push
```

---

## 🏷️ Version Tagging Convention

### Semantic Versioning: `vX.Y.Z`

- **X (Major)**: Breaking changes (v2.0.0)
- **Y (Minor)**: New features, backward compatible (v1.1.0)
- **Z (Patch)**: Bug fixes, backward compatible (v1.0.3)

### Tag Format

```bash
# Lightweight tag (not recommended)
git tag v1.0.3

# Annotated tag (recommended - includes message)
git tag -a v1.0.3 -m "Official release for v1.0.3"
```

Our automation uses **annotated tags** with descriptive messages.

---

## 🐛 Troubleshooting

### Error: "Git is not installed"

**Solution**:
```powershell
# Download and install Git for Windows
# https://git-scm.com/download/win

# Verify installation
git --version
```

---

### Error: "Remote repository not found"

**Possible causes**:
1. GitHub repository doesn't exist yet
2. Wrong repository URL
3. Authentication issue

**Solution**:
```powershell
# Check current remote
git remote -v

# Update remote URL
git remote set-url origin https://github.com/user/correct-repo.git

# Test connection
git ls-remote origin
```

---

### Error: "Permission denied (publickey)"

**Solution for SSH**:
```powershell
# Generate SSH key
ssh-keygen -t ed25519 -C "your_email@example.com"

# Add to GitHub
# Copy: C:\Users\Bing\.ssh\id_ed25519.pub
# Paste at: https://github.com/settings/keys
```

**Or use HTTPS instead**:
```powershell
.\git_automation.ps1 -Action push -RemoteURL "https://github.com/user/repo.git"
```

---

### Warning: "No changes detected"

**Cause**: No file modifications since last commit

**Solution**:
1. Make changes to files
2. Update version string in source
3. Run automation again

---

### Merge Conflict

**If version bump merge fails**:
```powershell
# Check conflict
git status

# Resolve conflicts in editor
# Edit conflicting files

# Mark as resolved
git add <file>

# Complete merge
git commit

# Push changes
git push
```

---

## 📝 Best Practices

### ✅ DO:
- ✅ Update version in `src/config.py` **before** running automation
- ✅ Use `.\git_automation.ps1 -Action auto` regularly
- ✅ Write descriptive commit messages
- ✅ Tag every release with automation
- ✅ Keep `.gitignore` updated
- ✅ Test before releasing

### ❌ DON'T:
- ❌ Manually edit `.git` folder
- ❌ Commit database files (`*.db`)
- ❌ Commit IDE settings (`.vscode/`)
- ❌ Push broken code to `main`
- ❌ Delete tags (they're permanent references)
- ❌ Force push (`git push -f`) unless absolutely necessary

---

## 🔐 GitHub Authentication

### HTTPS (Easier for Windows)

**First time push**:
```
Username: your_github_username
Password: [use Personal Access Token, not password]
```

**Generate Token**:
1. GitHub → Settings → Developer settings → Personal access tokens
2. Generate new token (classic)
3. Select scopes: `repo` (full control)
4. Copy token (save it - you can't see it again!)
5. Use token as password when prompted

### SSH (More Secure)

```powershell
# Generate key
ssh-keygen -t ed25519 -C "your_email@example.com"

# Add to GitHub
cat ~/.ssh/id_ed25519.pub | clip  # Copies to clipboard

# Add at: https://github.com/settings/keys
```

---

## 📦 Release Checklist

Before running `version-bump`:

- [ ] All features completed and tested
- [ ] All tests passing
- [ ] Documentation updated
- [ ] Version number updated in source files
- [ ] `CHANGELOG.md` updated (if exists)
- [ ] No uncommitted changes
- [ ] Code reviewed (if team project)

After running `version-bump`:

- [ ] Verify tag created: `git tag -l`
- [ ] Verify push to GitHub
- [ ] Check GitHub Releases page
- [ ] Test deployed version
- [ ] Notify team (if applicable)

---

## 🎓 Learning Git

**Essential Commands**:
```bash
git status          # Check what changed
git log             # View commit history
git diff            # See file changes
git branch          # List branches
git checkout main   # Switch to main branch
git pull            # Get latest changes
git push            # Send changes to GitHub
```

**Resources**:
- Official Git docs: https://git-scm.com/doc
- GitHub guides: https://guides.github.com/
- Interactive tutorial: https://learngitbranching.js.org/

---

## 🆘 Support

**Script Issues**:
```powershell
# Run with verbose output
.\git_automation.ps1 -Action status -Verbose
```

**Git Issues**:
```powershell
# Check Git configuration
git config --list

# Reset to last commit (careful!)
git reset --hard HEAD
```

---

**Last Updated**: January 2025  
**Script Version**: 1.0  
**Automation File**: `git_automation.ps1`
