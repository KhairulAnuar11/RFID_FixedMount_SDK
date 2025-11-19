# Git Automation - Quick Reference Card

## ✅ Repository Setup Complete!

**Status**: Git repository initialized and ready  
**Current Version**: v1.0.2  
**Branch**: main  
**Tag**: v1.0.2

---

## 🚀 Quick Commands

### Check Status
```powershell
.\git_automation.ps1 -Action status
```

### Connect to GitHub
```powershell
# 1. Create repo on GitHub: https://github.com/new
#    Name: RFID_FixedMount_SDK
#    Type: Private

# 2. Link and push
.\git_automation.ps1 -Action push -RemoteURL "https://github.com/YOUR_USERNAME/RFID_FixedMount_SDK.git"
```

### Version Bump (Manual)
```powershell
# Update version in src/config.py first, then:
.\git_automation.ps1 -Action version-bump -NewVersion "1.0.3"
```

### Auto Version Check
```powershell
.\git_automation.ps1 -Action auto
```

---

## 📦 What's Tracked

✅ **Included**:
- All source code (`.py`)
- UI files (`.ui`)
- Configuration templates
- Documentation (`.md`)
- Scripts (`.ps1`, `.bat`)
- Requirements

❌ **Excluded** (`.gitignore`):
- `__pycache__/`
- `*.db` (database files)
- `*.log` (log files)
- `.vscode/`, `.idea/` (IDE)
- `dist/`, `build/` (builds)

---

## 🔄 Typical Workflow

### Daily Development
```powershell
# Make changes to code...

# Commit changes
git add .
git commit -m "Your commit message"
git push
```

### Release New Version
```powershell
# 1. Update version in src/config.py
# Example: version = "1.0.3"

# 2. Run automation
.\git_automation.ps1 -Action version-bump -NewVersion "1.0.3"

# Done! Automation handles:
# - Create release branch
# - Commit changes
# - Create tag
# - Merge to main
# - Push everything
```

---

## 🏷️ Version Tags

Current tags:
- `v1.0.2` - Initial commit with base structure

When you bump version:
- Creates new tag: `vX.Y.Z`
- Annotated with message
- Pushed to GitHub automatically

---

## 🆘 Common Issues

### "Permission denied" when pushing
```powershell
# Use Personal Access Token, not password
# Generate at: https://github.com/settings/tokens
```

### Check if Git is working
```powershell
git --version
git status
```

### Reset if something goes wrong
```powershell
# Careful - this undoes uncommitted changes!
git reset --hard HEAD
```

---

## 📚 Full Documentation

See `GIT_AUTOMATION_GUIDE.md` for complete documentation.

---

**Quick Reference - RFID Reader SDK Git Automation**  
**Version**: 1.0 | **Date**: January 2025
