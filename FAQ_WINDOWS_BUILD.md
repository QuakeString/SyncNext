# Frequently Asked Questions: Windows Build

## Q: The repository already has packages in `.venv` folder. Do I still need to install packages?

**A: Yes, you MUST install packages on Windows.**

### Why?

1. **Platform-Specific**: The `.venv` folder contains Linux packages (compiled for Linux)
   - Linux binaries won't run on Windows
   - Windows needs Windows-compatible versions

2. **Virtual Environments Are Not Portable**:
   - Virtual environments are tied to:
     - Operating system (Linux vs Windows)
     - Python version
     - System architecture (x86 vs x64)
   - You cannot copy a Linux `.venv` to Windows and expect it to work

3. **Package Binaries**:
   - Packages like PyQt6 contain compiled C/C++ libraries
   - These are platform-specific
   - Windows needs `.dll` files, Linux needs `.so` files

### What Happens When You Install?

When you run `pip install -r requirements.txt` on Windows:
- Pip downloads Windows-compatible versions from PyPI (Python Package Index)
- Installs them in your Windows Python environment
- These are different from the Linux packages in the repository

### Can I Skip Installation?

**No.** Even if you see a `.venv` folder in the repository:
- It's for Linux development
- It won't work on Windows
- You must install packages separately on Windows

---

## Q: Can I use the existing `.venv` folder?

**A: No, you cannot use the Linux `.venv` on Windows.**

### What to Do Instead:

**Option 1: Create a New Virtual Environment (Recommended)**
```bash
# Create Windows virtual environment
python -m venv venv_windows

# Activate it
venv_windows\Scripts\activate

# Install packages
pip install -r requirements.txt
```

**Option 2: Install Globally (Simpler)**
```bash
# Just install directly (no virtual environment)
pip install -r requirements.txt
```

**Option 3: Ignore the `.venv` Folder**
- The `.venv` folder is for Linux development
- You can ignore it on Windows
- It won't interfere with your Windows build

---

## Q: Why does installation take so long?

**A: Packages are downloaded from the internet.**

- First-time installation downloads all packages (50-200 MB)
- PyQt6 alone is ~100 MB
- Internet speed affects download time
- Subsequent installs are faster (cached)

---

## Q: Can I copy packages from another Windows machine?

**A: Not easily, and not recommended.**

### Why Not?

1. **Path Dependencies**: Packages contain absolute paths
2. **Python Version**: Must match exactly
3. **System Dependencies**: May require DLLs from system
4. **Complexity**: More error-prone than fresh install

### Better Approach:

- Use `pip download` to create a local cache
- Or use `pip install --download` (older pip versions)
- But still requires installation on target machine

---

## Q: What if I'm behind a corporate firewall?

**A: Configure pip to use a proxy or internal PyPI mirror.**

```bash
# Using proxy
pip install -r requirements.txt --proxy http://proxy.company.com:8080

# Using internal PyPI mirror
pip install -r requirements.txt -i http://internal-pypi.company.com/simple
```

---

## Q: Can I bundle packages with the executable?

**A: Yes, that's what PyInstaller does!**

- PyInstaller bundles all packages INTO the `.exe` file
- The final executable is standalone
- No need to install packages on the target machine
- This is why the executable is 50-100 MB

---

## Summary

| Question | Answer |
|----------|--------|
| Need to install packages on Windows? | **Yes, always** |
| Can use Linux `.venv` on Windows? | **No** |
| Can skip `pip install`? | **No** |
| Are packages in the repository? | Only the list (`requirements.txt`), not the actual packages |
| Where do packages come from? | Downloaded from PyPI during `pip install` |
| Do I need packages on target machine? | **No** - the `.exe` includes everything |

---

**Bottom Line**: Always run `pip install -r requirements.txt` on Windows, even if you see a `.venv` folder in the repository.
