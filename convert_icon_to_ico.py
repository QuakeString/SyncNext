#!/usr/bin/env python3
"""
Helper script to convert SVG icon to ICO format for Windows.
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
except Exception as e:
    # Handle case where cairosvg is installed but Cairo library is missing (e.g., on Windows CI)
    if "cairo" in str(e).lower() or "OSError" in str(type(e).__name__):
        print("WARNING: Cairo library not available. Icon conversion requires system Cairo library.")
        print("On Windows, you may need to install Cairo or use an alternative method.")
        print("The build will continue without a custom icon.")
        sys.exit(0)  # Exit gracefully, don't fail the build
    raise

def svg_to_ico(svg_path, ico_path, sizes=None):
    """
    Convert SVG to ICO format with multiple sizes.
    
    Args:
        svg_path: Path to input SVG file
        ico_path: Path to output ICO file
        sizes: List of sizes (default: [16, 32, 48, 64, 128, 256])
    """
    if sizes is None:
        sizes = [16, 32, 48, 64, 128, 256]
    
    svg_path = Path(svg_path)
    ico_path = Path(ico_path)
    
    if not svg_path.exists():
        print(f"ERROR: SVG file not found: {svg_path}")
        return False
    
    # Create output directory if needed
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert SVG to PNG for each size, then combine into ICO
    images = []
    
    for size in sizes:
        try:
            # Convert SVG to PNG in memory
            png_data = cairosvg.svg2png(url=str(svg_path), output_width=size, output_height=size)
            
            # Open PNG from bytes
            img = Image.open(io.BytesIO(png_data))
            
            # Convert to RGBA if needed
            if img.mode != 'RGBA':
                img = img.convert('RGBA')
            
            images.append(img)
            print(f"  Generated {size}x{size} icon")
        except OSError as e:
            # Cairo library not found - exit gracefully
            if "cairo" in str(e).lower() or "library" in str(e).lower():
                print(f"WARNING: Cairo library not available: {e}")
                print("Icon conversion requires system Cairo library.")
                print("On Windows CI, this is expected. Build will continue without custom icon.")
                return False
            raise
        except Exception as e:
            print(f"  Warning: Failed to generate {size}x{size}: {e}")
            continue
    
    if not images:
        print("ERROR: Failed to generate any icon sizes")
        return False
    
    # Save as ICO
    try:
        images[0].save(
            str(ico_path),
            format='ICO',
            sizes=[(img.width, img.height) for img in images],
            append_images=images[1:] if len(images) > 1 else []
        )
        print(f"\nSUCCESS: Created {ico_path}")
        return True
    except Exception as e:
        print(f"ERROR: Failed to save ICO file: {e}")
        return False

if __name__ == '__main__':
    # Default paths
    svg_file = Path('resources/icons/SynNext.svg')
    ico_file = Path('resources/icons/SynNext.ico')
    
    # Allow command line arguments
    if len(sys.argv) > 1:
        svg_file = Path(sys.argv[1])
    if len(sys.argv) > 2:
        ico_file = Path(sys.argv[2])
    
    print(f"Converting {svg_file} to {ico_file}...")
    success = svg_to_ico(svg_file, ico_file)
    
    sys.exit(0 if success else 1)
