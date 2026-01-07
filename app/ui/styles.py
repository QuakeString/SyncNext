"""
Color palette and styling for SyncNext application.
Loads stylesheet from QSS file and applies color variables.
"""
from PyQt6.QtCore import QFile, QTextStream, Qt, QRect, QRectF
from PyQt6.QtWidgets import QScrollBar, QScrollArea, QStyleOptionSlider, QStyle
from PyQt6.QtGui import QColor, QPainter, QBrush, QPen
from pathlib import Path
import os


# Color palette derived from primary color #186f74
# Light theme colors
COLORS_LIGHT = {
    'primary': '#186f74',
    'primary_dark': '#0f4d52',
    'primary_light': '#2a8f96',
    'secondary': '#1a8a91',
    'accent': '#22a8b0',
    'background': '#f5f9fa',
    'surface': '#ffffff',
    'surface_light': '#fafbfc',  # Lighter surface for elevated elements
    'text_primary': '#1a1a1a',
    'text_secondary': '#666666',
    'text_light': '#999999',
    'border': '#e0e0e0',
    'border_light': '#f0f0f0',
    'success': '#4caf50',
    'error': '#f44336',
    'warning': '#ff9800',
    'info': '#2196f3',
    # Card-specific colors for light theme
    'card_status_bg': '#d4edda',
    'card_status_border': '#c3e6cb',
    'card_status_button': '#c3e6cb',
    'card_status_button_hover': '#b1dfbb',
    'card_sync_bg': '#e2d5f1',
    'card_sync_border': '#d4c4e8',
    'card_sync_button': '#d4c4e8',
    'card_sync_button_hover': '#c4b4d8',
    'brand_card_bg': '#f3ffff',
}

# Dark theme colors
COLORS_DARK = {
    'primary': '#3daee9',  # KDE blue
    'primary_dark': '#2980b9',
    'primary_light': '#5dade2',
    'secondary': '#1a8a91',
    'accent': '#22a8b0',
    'background': '#1e2124',  # Darker background for better contrast
    'surface': '#2b2e32',  # Dark surface
    'surface_light': '#32363a',  # Lighter surface for elevated elements
    'text_primary': '#eff0f1',  # Light text
    'text_secondary': '#bdc3c7',
    'text_light': '#7f8c8d',
    'border': '#3d4144',  # Dark border
    'border_light': '#35393d',
    'success': '#27ae60',
    'error': '#da4453',
    'warning': '#f39c12',
    'info': '#3498db',
    # Card-specific colors for dark theme
    'card_status_bg': '#1e3a2e',  # Dark green for status card
    'card_status_border': '#2d5a3f',
    'card_status_button': '#2d5a3f',
    'card_status_button_hover': '#3d6a4f',
    'card_sync_bg': '#2e1e3a',  # Dark purple for sync card
    'card_sync_border': '#3d2d5a',
    'card_sync_button': '#3d2d5a',
    'card_sync_button_hover': '#4d3d6a',
    'brand_card_bg': '#1a2e3a',  # Darker, more subtle background for brand card
}

# Default to light theme
COLORS = COLORS_LIGHT


def _get_stylesheet_path(theme: str = "light") -> str:
    """
    Get path to stylesheet file.
    Uses paths relative to SyncNext directory for self-contained operation.
    
    Args:
        theme: Theme name ('light' or 'dark')
    """
    # Get SyncNext directory (parent of app directory)
    syncnext_dir = Path(__file__).parent.parent.parent
    stylesheet_name = "styles_dark.qss" if theme == "dark" else "styles.qss"
    
    # Try paths relative to SyncNext directory first (self-contained)
    stylesheet_paths = [
        syncnext_dir / "resources" / stylesheet_name,  # Primary: SyncNext/resources/
        Path.cwd() / "resources" / stylesheet_name,  # Fallback: current directory
    ]
    
    # Fallback to default styles.qss if dark not found
    if theme == "dark":
        fallback_paths = [
            syncnext_dir / "resources" / "styles.qss",
            Path.cwd() / "resources" / "styles.qss",
        ]
        stylesheet_paths.extend(fallback_paths)
    
    for path in stylesheet_paths:
        if path.exists():
            return str(path)
    
    return None


def get_stylesheet(theme: str = "light") -> str:
    """
    Load and process stylesheet from QSS file.
    Replaces CSS variables with actual color values.
    
    Args:
        theme: Theme name ('light' or 'dark')
    """
    stylesheet_path = _get_stylesheet_path(theme)
    
    if not stylesheet_path or not os.path.exists(stylesheet_path):
        # Fallback: return minimal stylesheet if file not found
        return _get_fallback_stylesheet(theme)
    
    try:
        # Select color palette based on theme
        colors = COLORS_DARK if theme == "dark" else COLORS_LIGHT
        
        # Read stylesheet file
        with open(stylesheet_path, 'r', encoding='utf-8') as f:
            stylesheet = f.read()
        
        # Replace CSS variables with actual color values
        # Note: Qt doesn't support CSS variables natively, so we replace them
        stylesheet = stylesheet.replace('var(--primary)', colors['primary'])
        stylesheet = stylesheet.replace('var(--primary-dark)', colors['primary_dark'])
        stylesheet = stylesheet.replace('var(--primary-light)', colors['primary_light'])
        stylesheet = stylesheet.replace('var(--secondary)', colors['secondary'])
        stylesheet = stylesheet.replace('var(--accent)', colors['accent'])
        stylesheet = stylesheet.replace('var(--background)', colors['background'])
        stylesheet = stylesheet.replace('var(--surface)', colors['surface'])
        stylesheet = stylesheet.replace('var(--surface-light)', colors.get('surface_light', colors['surface']))
        stylesheet = stylesheet.replace('var(--text-primary)', colors['text_primary'])
        stylesheet = stylesheet.replace('var(--text-secondary)', colors['text_secondary'])
        stylesheet = stylesheet.replace('var(--text-light)', colors['text_light'])
        stylesheet = stylesheet.replace('var(--border)', colors['border'])
        stylesheet = stylesheet.replace('var(--border-light)', colors['border_light'])
        stylesheet = stylesheet.replace('var(--success)', colors['success'])
        stylesheet = stylesheet.replace('var(--error)', colors['error'])
        stylesheet = stylesheet.replace('var(--warning)', colors['warning'])
        stylesheet = stylesheet.replace('var(--info)', colors['info'])
        
        return stylesheet
        
    except Exception as e:
        print(f"Error loading stylesheet: {e}")
        return _get_fallback_stylesheet(theme)


def _get_fallback_stylesheet(theme: str = "light") -> str:
    """Fallback stylesheet if file cannot be loaded."""
    colors = COLORS_DARK if theme == "dark" else COLORS_LIGHT
    return f"""
        QPushButton {{
            background-color: {colors['primary']};
            color: {colors['surface']};
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            min-height: 32px;
        }}
        QMainWindow {{
            background-color: {colors['background']};
            color: {colors['text_primary']};
        }}
    """


def _is_kde_environment() -> bool:
    """Check if running in KDE desktop environment."""
    import os
    import sys
    
    if sys.platform == 'win32':
        return False
    
    kde_indicators = [
        os.environ.get('XDG_CURRENT_DESKTOP', '').lower(),
        os.environ.get('DESKTOP_SESSION', '').lower(),
        os.environ.get('KDE_FULL_SESSION', ''),
    ]
    
    kde_keywords = ['kde', 'plasma']
    for indicator in kde_indicators:
        if any(keyword in indicator for keyword in kde_keywords):
            return True
    
    # Also check if KDE config directory exists
    kde_config = os.path.expanduser('~/.config/kdeglobals')
    if os.path.exists(kde_config):
        return True
    
    return False


def _is_windows() -> bool:
    """Check if running on Windows."""
    import sys
    return sys.platform == 'win32'


def detect_system_theme() -> str:
    """
    Detect system theme preference (light or dark).
    
    Returns:
        'light' or 'dark' based on system preference
    """
    import sys
    
    if sys.platform == 'win32':
        # Windows: Check registry for theme preference
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            )
            try:
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                winreg.CloseKey(key)
                return 'dark' if value == 0 else 'light'
            except FileNotFoundError:
                winreg.CloseKey(key)
        except Exception:
            pass
        return 'light'  # Default to light on Windows
    
    # Linux: Check various environment variables and config files
    # Check GTK theme
    gtk_theme = os.environ.get('GTK_THEME', '').lower()
    if 'dark' in gtk_theme:
        return 'dark'
    
    # Check GNOME settings
    try:
        import subprocess
        result = subprocess.run(
            ['gsettings', 'get', 'org.gnome.desktop.interface', 'gtk-theme'],
            capture_output=True,
            text=True,
            timeout=1
        )
        if result.returncode == 0 and 'dark' in result.stdout.lower():
            return 'dark'
    except Exception:
        pass
    
    # Check KDE color scheme
    kde_config = os.path.expanduser('~/.config/kdeglobals')
    if os.path.exists(kde_config):
        try:
            import re
            with open(kde_config, 'r') as f:
                content = f.read()
                # Look for ColorScheme=... line
                match = re.search(r'ColorScheme=([^\n]+)', content, re.IGNORECASE)
                if match:
                    scheme_name = match.group(1).strip().lower()
                    # Check if scheme name contains "dark" or is a known dark scheme
                    dark_keywords = ['dark', 'breeze dark', 'arc dark', 'adapta dark', 'materia dark', 'kairn dark']
                    if any(keyword in scheme_name for keyword in dark_keywords):
                        return 'dark'
                    # If it contains "light", it's definitely light
                    if 'light' in scheme_name:
                        return 'light'
                    # Also check for explicit dark indicators
                    if 'ColorScheme=Dark' in content or 'colorScheme=Dark' in content:
                        return 'dark'
        except Exception as e:
            # Log error for debugging
            import logging
            logging.debug(f"Error reading KDE config: {e}")
            pass
    
    # Check Xfce theme
    xfce_config = os.path.expanduser('~/.config/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml')
    if os.path.exists(xfce_config):
        try:
            with open(xfce_config, 'r') as f:
                content = f.read()
                if 'dark' in content.lower():
                    return 'dark'
        except Exception:
            pass
    
    # Default to light
    return 'light'


def apply_stylesheet(widget, theme: str = "light"):
    """
    Apply stylesheet to a widget.
    
    On KDE: Skip custom styling to respect system default style and color scheme
    On Windows: Skip custom styling to respect Windows native style and colors
    On other systems: Apply custom stylesheet
    
    Args:
        widget: Widget to apply stylesheet to
        theme: Theme name ('light' or 'dark')
    """
    # Don't apply custom stylesheet on KDE or Windows - let system handle it
    if _is_kde_environment() or _is_windows():
        return
    
    stylesheet = get_stylesheet(theme)
    widget.setStyleSheet(stylesheet)


class RoundedScrollBar(QScrollBar):
    """Custom scrollbar with rounded ends and hover effects."""
    
    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self._handle_color = QColor(192, 192, 192)  # Default gray
        self._handle_hover_color = QColor(23, 107, 112)  # #176b70 on hover
        self._is_hovered = False
        self._default_width = 5
        self._hover_width = 8
    
    def setHandleColor(self, color):
        """Set the handle color."""
        if isinstance(color, str):
            self._handle_color = QColor(color)
        else:
            self._handle_color = color
    
    def setHandleHoverColor(self, color):
        """Set the handle hover color."""
        if isinstance(color, str):
            self._handle_hover_color = QColor(color)
        else:
            self._handle_hover_color = color
    
    def enterEvent(self, event):
        """Handle mouse enter event."""
        self._is_hovered = True
        # Scrollbar area stays 12px, only handle expands (handled in paintEvent)
        self.update()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """Handle mouse leave event."""
        self._is_hovered = False
        # Scrollbar area stays 12px, only handle shrinks (handled in paintEvent)
        self.update()
        super().leaveEvent(event)
    
    def paintEvent(self, event):
        """Custom paint event to draw rounded scrollbar handle."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Get the handle rectangle
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        
        handle_rect = self.style().subControlRect(
            QStyle.ComplexControl.CC_ScrollBar, opt, 
            QStyle.SubControl.SC_ScrollBarSlider, self
        )
        
        if handle_rect.isValid():
            # Current handle width (5px normal, 8px on hover)
            current_width = self._hover_width if self._is_hovered else self._default_width
            
            # Center the handle in the 12px scrollbar area
            if self.orientation() == Qt.Orientation.Vertical:
                # Center horizontally in the 12px area
                scrollbar_area_width = 12
                x_offset = (scrollbar_area_width - current_width) / 2.0
                centered_rect = QRect(
                    int(handle_rect.x() + x_offset),
                    handle_rect.y(),
                    current_width,
                    handle_rect.height()
                )
                radius = current_width / 2.0
            else:
                # Center vertically in the 12px area
                scrollbar_area_height = 12
                y_offset = (scrollbar_area_height - current_width) / 2.0
                centered_rect = QRect(
                    handle_rect.x(),
                    int(handle_rect.y() + y_offset),
                    handle_rect.width(),
                    current_width
                )
                radius = current_width / 2.0
            
            # Use hover color if mouse is over
            color = self._handle_hover_color if self._is_hovered else self._handle_color
            
            # Draw rounded rectangle with fully rounded ends, centered
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(Qt.PenStyle.NoPen))
            # Use QRectF for better rendering with antialiasing
            painter.drawRoundedRect(QRectF(centered_rect), radius, radius)
        
        painter.end()


def apply_custom_scrollbar(widget, theme: str = "light"):
    """
    Apply custom rounded scrollbar to a widget (QScrollArea, QTextEdit, etc.).
    
    Args:
        widget: Widget to apply custom scrollbar to (must have verticalScrollBar/horizontalScrollBar methods)
        theme: Theme name ('light' or 'dark')
    """
    # Get theme-aware colors for scrollbar
    colors = COLORS_DARK if theme == "dark" else COLORS_LIGHT
    handle_color = colors.get('border', '#c0c0c0')
    handle_hover = "#176b70"  # Use specified hover color
    
    # Replace default scrollbars with custom rounded scrollbars
    # Scrollbar area is 12px, handle is 5px (centered), expands to 8px on hover
    if hasattr(widget, 'verticalScrollBar'):
        vertical_scrollbar = widget.verticalScrollBar()
        if vertical_scrollbar:
            custom_v_scrollbar = RoundedScrollBar(Qt.Orientation.Vertical, widget)
            custom_v_scrollbar.setHandleColor(handle_color)
            custom_v_scrollbar.setHandleHoverColor(handle_hover)
            custom_v_scrollbar.setFixedWidth(12)  # Scrollbar area is always 12px
            widget.setVerticalScrollBar(custom_v_scrollbar)
    
    if hasattr(widget, 'horizontalScrollBar'):
        horizontal_scrollbar = widget.horizontalScrollBar()
        if horizontal_scrollbar:
            custom_h_scrollbar = RoundedScrollBar(Qt.Orientation.Horizontal, widget)
            custom_h_scrollbar.setHandleColor(handle_color)
            custom_h_scrollbar.setHandleHoverColor(handle_hover)
            custom_h_scrollbar.setFixedHeight(12)  # Scrollbar area is always 12px
            widget.setHorizontalScrollBar(custom_h_scrollbar)
    
    # Apply minimal styling to hide default scrollbar elements
    # Scrollbar area is always 12px to accommodate hover expansion
    scrollbar_style = """
        QScrollBar:vertical {
            border: none;
            background: transparent;
            width: 12px;
            margin: 0px;
        }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
            height: 0px;
            width: 0px;
        }
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
            background: transparent;
        }
        QScrollBar:horizontal {
            border: none;
            background: transparent;
            height: 12px;
            margin: 0px;
        }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
            height: 0px;
            width: 0px;
        }
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
            background: transparent;
        }
    """
    # Append to existing stylesheet if any
    existing_style = widget.styleSheet()
    if existing_style:
        widget.setStyleSheet(existing_style + scrollbar_style)
    else:
        widget.setStyleSheet(scrollbar_style)
