# GitHub Actions CI/CD Setup

This repository includes GitHub Actions workflows to automatically build Windows executables.

## Available Workflows

### 1. Build Windows Executable (`build-windows.yml`)

**Triggers:**
- Push to `master` or `main` branch
- Push tags starting with `v*` (e.g., `v1.0.0`)
- Pull requests to `master` or `main`
- Manual trigger (workflow_dispatch)

**What it does:**
- Runs on Windows Server 2022 (compatible with Windows 10/11)
- Installs Python 3.11
- Installs all dependencies
- Builds the executable using PyInstaller
- Uploads the executable as an artifact

**How to use:**
1. Push code to GitHub
2. Go to "Actions" tab in GitHub
3. Wait for workflow to complete
4. Download the artifact: `SyncNext-Windows-Executable`

### 2. Build Windows Release (`build-windows-release.yml`)

**Triggers:**
- Push tags matching `v*.*.*` (e.g., `v1.0.0`, `v2.3.1`)

**What it does:**
- Builds the executable
- Creates a GitHub Release
- Attaches the executable and ZIP archive to the release

**How to use:**
```bash
# Create and push a tag
git tag v1.0.0
git push origin v1.0.0
```

This will automatically:
- Build the executable
- Create a GitHub Release
- Attach the built executable

### 3. Build All Platforms (`build-all-platforms.yml`)

**Triggers:**
- Same as build-windows.yml

**What it does:**
- Builds for both Windows and Linux
- Useful for cross-platform development

## Setup Instructions

### Initial Setup

1. **Push the workflow files to GitHub**
   - The `.github/workflows/` folder should be in your repository
   - Commit and push:
     ```bash
     git add .github/workflows/
     git commit -m "Add GitHub Actions workflows"
     git push
     ```

2. **Enable GitHub Actions** (if not already enabled)
   - Go to repository Settings → Actions → General
   - Ensure "Allow all actions and reusable workflows" is selected
   - Save changes

### Using the Workflows

#### Automatic Build on Push

1. **Push your code:**
   ```bash
   git push origin main
   ```

2. **Check Actions tab:**
   - Go to GitHub repository
   - Click "Actions" tab
   - You'll see the workflow running

3. **Download artifact:**
   - Wait for workflow to complete (green checkmark)
   - Click on the workflow run
   - Scroll down to "Artifacts"
   - Download `SyncNext-Windows-Executable`

#### Manual Build

1. **Go to Actions tab**
2. **Select "Build Windows Executable" workflow**
3. **Click "Run workflow"**
4. **Select branch and click "Run workflow"**
5. **Wait for completion and download artifact**

#### Create Release Build

1. **Create a version tag:**
   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```

2. **GitHub will automatically:**
   - Build the executable
   - Create a release
   - Attach the executable

3. **Find the release:**
   - Go to "Releases" in your repository
   - Download the executable from the release

## Workflow Details

### Windows Runner

- **OS**: Windows Server 2022
- **Compatible with**: Windows 10, Windows 11
- **Python**: 3.11 (configurable)
- **Architecture**: x64

### Build Process

1. **Checkout code**
2. **Setup Python 3.11**
3. **Install dependencies** from `requirements.txt`
4. **Convert icon** (optional, continues on error)
5. **Build with PyInstaller** using `SyncNext_windows.spec`
6. **Upload artifacts**

### Artifacts

- **SyncNext-Windows-Executable**: The `.exe` file
- **SyncNext-Windows-Build-Folder**: Complete `dist/` folder (for debugging)

### Retention

- Executable artifact: **30 days**
- Build folder: **7 days**

## Customization

### Change Python Version

Edit `.github/workflows/build-windows.yml`:
```yaml
python-version: '3.11'  # Change to 3.8, 3.9, 3.10, 3.12, etc.
```

### Change Build Triggers

Edit the `on:` section:
```yaml
on:
  push:
    branches: [ master, main, develop ]  # Add more branches
  schedule:
    - cron: '0 0 * * 0'  # Weekly builds on Sunday
```

### Add Build Matrix

Build for multiple Python versions:
```yaml
strategy:
  matrix:
    python-version: ['3.9', '3.10', '3.11', '3.12']
```

### Add Code Signing

For production releases, add code signing:
```yaml
- name: Sign executable
  uses: signtool/signtool-action@v1
  with:
    certificate: ${{ secrets.WINDOWS_CERTIFICATE }}
    password: ${{ secrets.WINDOWS_CERTIFICATE_PASSWORD }}
    files: dist/SyncNext.exe
```

## Troubleshooting

### Workflow Fails

1. **Check Actions tab** for error messages
2. **Common issues:**
   - Missing dependencies → Check `requirements.txt`
   - PyInstaller errors → Check `SyncNext_windows.spec`
   - Icon conversion fails → This is non-fatal (continues)

### Artifact Not Available

- Artifacts expire after retention period
- Re-run the workflow to generate new artifacts
- For releases, artifacts are permanent

### Build Takes Too Long

- First build: ~15-20 minutes (downloads packages)
- Subsequent builds: ~10-15 minutes
- This is normal for PyQt6 applications

### Executable Doesn't Work

- Test the artifact on a clean Windows machine
- Check if Visual C++ Redistributable is needed
- Verify all dependencies are included in spec file

## Benefits of CI/CD

✅ **Automated builds** - No manual setup needed  
✅ **Consistent builds** - Same environment every time  
✅ **Version control** - Builds tied to code versions  
✅ **Easy distribution** - Download artifacts directly  
✅ **Release automation** - Automatic releases on tags  
✅ **No local setup** - Build without installing Python locally  

## Next Steps

1. **Push the workflow files** to your repository
2. **Test the workflow** by pushing code
3. **Create a release** by pushing a version tag
4. **Download and test** the built executable
5. **Distribute** to end users

---

**Note**: GitHub Actions provides 2,000 free minutes/month for private repos and unlimited for public repos.
