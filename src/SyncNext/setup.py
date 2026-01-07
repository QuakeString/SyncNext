"""
Setup script for SyncNext
"""
from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text() if readme_file.exists() else ""

setup(
    name="syncnext",
    version="0.1.2",
    description="Biometric Attendance Sync Tool with PyQt6 GUI",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="INVENIA SYSTEMS",
    author_email="info@inveniasystems.com",
    url="https://inveniasystems.com/",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        '': [
            'resources/icons/*.svg',
            'resources/fonts/*.ttf',
            'resources/styles*.qss',
        ],
    },
    install_requires=[
        'PyQt6>=6.6.0',
        'pyzk',
        'requests>=2.31.0',
    ],
    entry_points={
        'console_scripts': [
            'syncnext=main:main',
        ],
        'gui_scripts': [
            'syncnext-gui=main:main',
        ],
    },
    scripts=[
        'main.py',
    ],
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: End Users/Desktop',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
    ],
    python_requires='>=3.8',
)
