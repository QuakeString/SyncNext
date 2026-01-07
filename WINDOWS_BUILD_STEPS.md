# Step-by-Step Guide: Building SyncNext on Windows 11

Follow these steps to build the SyncNext application on a Windows 11 machine.

## Prerequisites Checklist

Before starting, ensure you have:
- [ ] Windows 11 (or Windows 10)
- [ ] Internet connection
- [ ] Administrator privileges (for installing Python)

---

## Step 1: Install Python

1. **Download Python**
   - Go to [https://www.python.org/downloads/](https://www.python.org/downloads/)
   - Click "Download Python 3.x.x" (latest version, 3.8 or higher)
   - Save the installer file

2. **Run the Installer**
   - Double-click the downloaded `.exe` file
   - **IMPORTANT**: Check the box "Add Python to PATH" at the bottom
   - Click "Install Now"
   - Wait for installation to complete
   - Click "Close" when done

3. **Verify Installation**
   - Press `Win + R`, type `cmd`, press Enter
   - In Command Prompt, type:
     ```bash
     python --version
     ```
   - You should see something like: `Python 3.11.x` or `Python 3.12.x`
   - If you see "Python is not recognized", Python is not in PATH - reinstall and check "Add Python to PATH"

---

## Step 2: Copy Repository to Windows Machine

1. **Copy the Repository**
   - Copy the entire `SyncNext` folder to your Windows machine
   - You can use:
     - USB drive
     - Network share
     - Git clone: `git clone <repository-url>`
     - Zip file extraction

2. **Choose a Location**
   - Recommended: `C:\Users\YourUsername\SyncNext` or `C:\Projects\SyncNext`
   - Avoid paths with spaces or special characters if possible

3. **About the `.venv` Folder**
   - ⚠️ **Important**: If you see a `.venv` folder, **ignore it** on Windows
   - It's for Linux development and won't work on Windows
   - You'll install packages separately (see Step 4)
   - The `.venv` folder won't interfere with your build

4. **Navigate to the Folder**
   - Open File Explorer
   - Navigate to the `SyncNext` folder
   - Note the full path (e.g., `C:\Users\YourUsername\SyncNext`)

---

## Step 3: Open Command Prompt in SyncNext Folder

**Method 1: Using File Explorer**
1. Open File Explorer and navigate to the `SyncNext` folder
2. Click in the address bar (or press `Ctrl + L`)
3. Type `cmd` and press Enter
4. Command Prompt will open in that folder

**Method 2: Using Command Prompt**
1. Press `Win + R`
2. Type `cmd` and press Enter
3. Navigate to the folder:
   ```bash
   cd C:\Users\YourUsername\SyncNext
   ```
   (Replace with your actual path)

---

## Step 4: Install Python Dependencies

**Important Note**: Even though the repository may contain a `.venv` folder (virtual environment), you **MUST** install packages on Windows because:
- Virtual environments are **platform-specific** (Linux `.venv` won't work on Windows)
- Windows needs Windows-compatible versions of packages
- The `.venv` folder from Linux contains Linux binaries that won't run on Windows

1. **Install Required Packages**
   - In the **Command Prompt window** (the one you opened in Step 3), make sure you're in the SyncNext folder
   - You should see a prompt like: `C:\Users\YourUsername\SyncNext>`
   - Type this command (don't type "bash" - just type the command directly):
     ```bash
     pip install -r requirements.txt
     ```
   - Press Enter
   - This will download and install Windows-compatible versions of:
     - PyQt6 (GUI framework)
     - pyzk (ZKT device library)
     - requests (HTTP library)
     - matplotlib (charting library)
     - openpyxl (Excel export)
     - pyinstaller (build tool)

2. **Wait for Installation**
   - This may take 5-10 minutes (first time)
   - Packages are downloaded from the internet (PyPI)
   - You'll see progress messages
   - Wait until you see the command prompt again

3. **Verify PyInstaller**
   - In the **same Command Prompt window** (still in the SyncNext folder), type:
     ```bash
     pyinstaller --version
     ```
   - Press Enter
   - You should see a version number (e.g., `5.13.0`)
   - **Note**: You don't need to type "bash" - just type `pyinstaller --version` directly in Command Prompt

**Note**: If you want to use a virtual environment (recommended but optional):
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
   This keeps packages isolated from your system Python.

---

## Step 5: (Optional) Convert Icon to ICO Format

The application uses an SVG icon, but Windows executables work better with `.ico` format.

**Option A: Skip (Build will work without it)**
- The build will work, but the executable may not have a custom icon
- You can skip this step if you don't need a custom icon

**Option B: Convert Icon (Recommended)**
1. **Install icon conversion tools:**
   ```bash
   pip install Pillow cairosvg
   ```

2. **Run the conversion script:**
   ```bash
   python convert_icon_to_ico.py
   ```

3. **Verify:**
   - Check that `resources\icons\SynNext.ico` was created
   - If you see an error, you can skip this step

**Option C: Use Online Converter**
1. Go to [https://convertio.co/svg-ico/](https://convertio.co/svg-ico/)
2. Upload `resources\icons\SynNext.svg`
3. Download the `.ico` file
4. Save it as `resources\icons\SynNext.ico`

---

## Step 6: Build the Executable

1. **Run the Build Script**
   - In the **same Command Prompt window** (still in SyncNext folder)
   - Make sure you see: `C:\Users\YourUsername\SyncNext>` in the prompt
   - Type this command (don't type "bash" - just type the command directly):
     ```bash
     build_windows.bat
     ```
   - Press Enter

2. **What Happens:**
   - The script will:
     - Check Python installation
     - Install/upgrade packages if needed
     - Clean previous builds
     - Build the executable using PyInstaller
   - This process takes **5-15 minutes** (first time is slower)

3. **Watch for Errors:**
   - If you see "ERROR" messages, note them down
   - Common issues:
     - Missing Python packages → Run `pip install -r requirements.txt` again
     - Missing Visual C++ Redistributable → See Troubleshooting below

4. **Wait for Completion:**
   - You'll see: "Build complete! Binary is in: dist\SyncNext.exe"
   - The script will pause - press any key to close

---

## Step 7: Test the Executable

1. **Navigate to the dist Folder**
   - In File Explorer, go to: `SyncNext\dist\`
   - You should see `SyncNext.exe`

2. **Run the Application**
   - Double-click `SyncNext.exe`
   - The application should start

3. **First Run:**
   - The application will create the database at:
     `C:\Users\YourUsername\AppData\Roaming\SyncNext\syncnext.db`
   - Configure your first device and ERPNext settings

4. **Test Features:**
   - Add a device
   - Configure ERPNext connection
   - Test device connection
   - Verify sync functionality

---

## Step 8: Distribution

### Option A: Single File Distribution
- Copy `dist\SyncNext.exe` to the target machine
- The executable is standalone (includes all dependencies)
- Size: ~50-100 MB

### Option B: Complete Distribution
- Copy the entire `dist` folder
- This ensures all DLL files are included
- More reliable for some systems

### Option C: Create an Installer (Advanced)
- Use **Inno Setup** (free): [https://jrsoftware.org/isinfo.php](https://jrsoftware.org/isinfo.php)
- Use **NSIS** (free): [https://nsis.sourceforge.io/](https://nsis.sourceforge.io/)
- Follow their documentation to create an installer

---

## Troubleshooting

### "Python is not recognized"
- **Solution**: Reinstall Python and check "Add Python to PATH"
- Or add Python manually to PATH:
  1. Find Python installation (usually `C:\Users\YourUsername\AppData\Local\Programs\Python\Python3x`)
  2. Add to PATH in System Environment Variables

### "pip is not recognized"
- **Solution**: Python was installed without pip
- Reinstall Python with "pip" option checked
- Or use: `python -m pip install -r requirements.txt`

### "Module not found" during build
- **Solution**: Install missing module:
  ```bash
  pip install <module-name>
  ```
- Or reinstall all requirements:
  ```bash
  pip install -r requirements.txt --upgrade
  ```

### "Failed to execute script" when running .exe
- **Solution**: Install Visual C++ Redistributable:
  - Download: [https://aka.ms/vs/17/release/vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe)
  - Install and restart

### Antivirus blocks the executable
- **Solution**: This is a false positive (PyInstaller executables are often flagged)
- Add an exception in your antivirus software
- Or sign the executable with a code signing certificate

### Build takes too long
- **Normal**: First build takes 10-15 minutes
- Subsequent builds are faster (5-10 minutes)
- This is normal for PyQt6 applications

### Executable is very large (50-100 MB)
- **Normal**: PyQt6 applications are large
- Includes Python runtime, PyQt6, and all dependencies
- This is expected and normal

---

## Quick Reference Commands

```bash
# Navigate to SyncNext folder
cd C:\Users\YourUsername\SyncNext

# Install dependencies
pip install -r requirements.txt

# Convert icon (optional)
python convert_icon_to_ico.py

# Build executable
build_windows.bat

# Or build manually
pyinstaller SyncNext_windows.spec
```

---

## Next Steps After Building

1. **Test thoroughly** on the build machine
2. **Test on a clean Windows machine** (without Python installed)
3. **Create backups** of the executable
4. **Document deployment** procedures for end users
5. **Consider code signing** for production distribution

---

## Support

If you encounter issues not covered here:
1. Check the `BUILD_WINDOWS.md` file for detailed information
2. Check PyInstaller documentation: [https://pyinstaller.org/](https://pyinstaller.org/)
3. Review error messages carefully - they often indicate the solution

---

**Good luck with your build!** 🚀
