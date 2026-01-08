#!/usr/bin/env python3
"""
Helper script to convert SVG icon to PNG format for Linux.
Requires: pip install Pillow cairosvg
"""

import os
import sys
import io
from pathlib import Path

try:
    from PIL import Image
    import cairosvg
except ImportError:
    print("ERROR: Required packages not installed.")
    print("Please install: pip install Pillow cairosvg")
    sys.exit(1)

def svg_to_png(svg_path, png_path, size=256):
    """
    Convert SVG to PNG format.
    
    Args:
        svg_path: Path to input SVG file
        png_path: Path to output PNG file
        size: Size of the PNG (default: 256)
    """
    svg_path = Path(svg_path)
    png_path = Path(png_path)
    
    if not svg_path.exists():
        print(f"ERROR: SVG file not found: {svg_path}")
        return False
    
    # Create output directory if needed
    png_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Convert SVG to PNG
        png_data = cairosvg.svg2png(url=str(svg_path), output_width=size, output_height=size)
        
        # Open PNG from bytes
        img = Image.open(io.BytesIO(png_data))
        
        # Convert to RGBA if needed
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # Save as PNG
        img.save(str(png_path), format='PNG')
        print(f"SUCCESS: Created {png_path} ({size}x{size})")
        return True
    except Exception as e:
        print(f"ERROR: Failed to convert SVG to PNG: {e}")
        return False

if __name__ == '__main__':
    # Default paths
    svg_file = Path('resources/icons/SynNext.svg')
    png_file = Path('resources/icons/SynNext.png')
    
    # Allow command line arguments
    if len(sys.argv) > 1:
        svg_file = Path(sys.argv[1])
    if len(sys.argv) > 2:
        png_file = Path(sys.argv[2])
    
    print(f"Converting {svg_file} to {png_file}...")
    success = svg_to_png(svg_file, png_file)
    
    sys.exit(0 if success else 1)
