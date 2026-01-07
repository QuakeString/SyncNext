#!/usr/bin/env python3
"""Quick syntax check for modified files."""
import sys
import py_compile

files_to_check = [
    'main.py',
    'app/ui/settings_widget.py',
    'app/ui/styles.py',
]

errors = []
for file in files_to_check:
    try:
        py_compile.compile(file, doraise=True)
        print(f"✓ {file} - OK")
    except py_compile.PyCompileError as e:
        errors.append(f"✗ {file} - {e}")
        print(f"✗ {file} - {e}")

if errors:
    print("\nErrors found:")
    for error in errors:
        print(f"  {error}")
    sys.exit(1)
else:
    print("\nAll files compiled successfully!")
