"""
Sidebar component for main window navigation.
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QSizePolicy, QLabel, QGraphicsDropShadowEffect)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase, QIcon, QColor
from pathlib import Path


class Sidebar(QWidget):
    """Sidebar with navigation items."""
    
    # Signal emitted when a navigation item is clicked
    item_clicked = pyqtSignal(str)  # item_id
    
    # Signal emitted when about icon is clicked
    about_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        """Initialize sidebar."""
        super().__init__(parent)
        
        # Let sidebar expand to fill its container
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Make sure sidebar is visible
        self.setVisible(True)
        
        # Load Material Icons font
        self.material_font = self._load_material_icons()
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        self.setObjectName("sidebar")
        # Main layout - minimal margins since parent panel has padding
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Inner container widget (the "plane" with elevated dock effect)
        self.container = QWidget()
        self.container.setObjectName("sidebarContainer")
        # Make container expand to fill available space
        self.container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Apply styling directly (not relying on QSS which may be skipped on KDE/Windows)
        # Theme will be applied via _update_brand_card_style and main window
        self.container.setAutoFillBackground(True)
        # Initial style will be updated by theme system
        
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(8, 8, 8, 15)  # Top padding same as side padding (8px)
        layout.setSpacing(4)  # Tight spacing between items
        
        # Brand card with logo and text
        self.brand_card = QWidget()
        self.brand_card.setObjectName("brandCard")
        self.brand_card.setStyleSheet("""
            QWidget#brandCard {
                background-color: #f3ffff;
                border-radius: 8px;
            }
        """)
        brand_card_layout = QVBoxLayout(self.brand_card)
        # Reduced padding to make icon larger
        brand_card_layout.setContentsMargins(8, 8, 8, 8)
        brand_card_layout.setSpacing(4)
        brand_card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Brand logo - store reference for responsive behavior
        self.brand_logo = self._create_brand_logo()
        if self.brand_logo:
            brand_card_layout.addWidget(self.brand_logo)
        
        # App name below logo
        self.app_name_label = QLabel("SyncNext")
        self.app_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.app_name_label.setObjectName("appNameLabel")
        self.app_name_label.setStyleSheet("""
            QLabel#appNameLabel {
                background-color: transparent;
                font-size: 20px;
                font-weight: bold;
            }
        """)
        brand_card_layout.addWidget(self.app_name_label)
        
        layout.addWidget(self.brand_card)
        layout.addSpacing(10)  # Space between brand card and nav items
        
        # Navigation items
        self.nav_items = {}
        nav_items_data = [
            ('overview', 'Overview', '📊'),
            ('employees', 'Employees', '👥'),
            ('attendance', 'Attendance', '📅'),
            ('sync_status', 'Sync Status', '🔄'),
        ]
        
        for idx, (item_id, label, icon) in enumerate(nav_items_data):
            nav_item = self._create_nav_item(item_id, label, icon, idx)
            self.nav_items[item_id] = nav_item
            layout.addWidget(nav_item)
        
        # Set first item (overview) as active by default
        if nav_items_data:
            self.set_active_item(nav_items_data[0][0])
        
        layout.addStretch()
        
        # Bottom container for Settings and About icons
        self.bottom_container = QWidget()
        self.bottom_row = QHBoxLayout(self.bottom_container)
        self.bottom_row.setContentsMargins(0, 0, 0, 0)
        self.bottom_row.setSpacing(8)
        
        # About icon button (added first for vertical mode - will be on top)
        self.about_btn = self._create_about_icon_button()
        self.bottom_row.addWidget(self.about_btn)
        
        # Settings icon button (added second - will be below about in vertical mode)
        self.settings_btn = self._create_settings_icon_button()
        self.bottom_row.addWidget(self.settings_btn)
        
        layout.addWidget(self.bottom_container)
        
        # Add container to main layout - make it expand to fill space
        main_layout.addWidget(self.container, 1)  # Stretch factor 1 to fill available space
    
    def _update_brand_card_style(self):
        """Update brand card style based on current theme."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        from ..core.database import Database
        import os
        
        # Try to get theme from database if available
        is_dark_theme = False
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    is_dark_theme = (system_theme == 'dark')
                    colors = COLORS_DARK if is_dark_theme else COLORS_LIGHT
                elif theme_mode == 'dark':
                    is_dark_theme = True
                    colors = COLORS_DARK
                else:
                    colors = COLORS_LIGHT
            else:
                # Default to system theme
                system_theme = detect_system_theme()
                is_dark_theme = (system_theme == 'dark')
                colors = COLORS_DARK if is_dark_theme else COLORS_LIGHT
        except Exception:
            # Fallback to system theme
            system_theme = detect_system_theme()
            is_dark_theme = (system_theme == 'dark')
            colors = COLORS_DARK if is_dark_theme else COLORS_LIGHT
        
        # Use white for app name in dark mode for better visibility, text_primary in light mode
        app_name_color = '#99bece' if is_dark_theme else colors['text_primary']
        
        self.brand_card.setStyleSheet(f"""
            QWidget#brandCard {{
                background-color: {colors.get('brand_card_bg', colors['surface_light'])};
                border-radius: 8px;
            }}
            QWidget#brandCard QLabel {{
                background-color: transparent;
                color: {colors['text_primary']};
            }}
            QWidget#brandCard QLabel#appNameLabel {{
                background-color: transparent;
                color: {app_name_color};
                font-size: 20px;
                font-weight: bold;
            }}
        """)
        
        # Update sidebar container if it exists
        if hasattr(self, 'container'):
            self.container.setStyleSheet(f"""
                QWidget#sidebarContainer {{
                    background-color: {colors['surface_light']};
                    border: 1px solid {colors['border']};
                    border-radius: 12px;
                }}
            """)
    
    def _create_brand_logo(self) -> QLabel:
        """Create brand logo label."""
        # Get SyncNext directory (parent of app directory)
        syncnext_dir = Path(__file__).parent.parent.parent
        icon_paths = [
            syncnext_dir / "resources" / "icons" / "SynNext.svg",  # Primary: SyncNext/resources/icons/
            Path.cwd() / "resources" / "icons" / "SynNext.svg",  # Fallback: current directory
        ]
        
        for icon_path in icon_paths:
            if icon_path.exists():
                logo_label = QLabel()
                pixmap = QIcon(str(icon_path)).pixmap(56, 56)  # Increased from 48x48 to 56x56
                logo_label.setPixmap(pixmap)
                logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                # Add padding to prevent shadow clipping (especially at bottom)
                logo_label.setStyleSheet("""
                    background-color: transparent;
                    padding: 4px 4px 8px 4px;
                """)
                
                # Add light shadow effect
                shadow = QGraphicsDropShadowEffect()
                shadow.setBlurRadius(12)
                shadow.setXOffset(0)
                shadow.setYOffset(3)
                shadow.setColor(QColor(0, 0, 0, 80))  # More prominent shadow with higher opacity
                logo_label.setGraphicsEffect(shadow)
                
                return logo_label
        
        return None
    
    def _load_material_icons(self) -> QFont:
        """Load Material Icons font."""
        # Get SyncNext directory (parent of app directory)
        syncnext_dir = Path(__file__).parent.parent.parent
        font_paths = [
            syncnext_dir / "resources" / "fonts" / "MaterialIcons-Regular.ttf",  # Primary: SyncNext/resources/fonts/
            Path.cwd() / "resources" / "fonts" / "MaterialIcons-Regular.ttf",  # Fallback: current directory
        ]
        
        for path in font_paths:
            if path.exists():
                font_id = QFontDatabase.addApplicationFont(str(path))
                if font_id != -1:
                    families = QFontDatabase.applicationFontFamilies(font_id)
                    if families:
                        font = QFont(families[0])
                        font.setPixelSize(24)
                        return font
        
        # Fallback: return None if font not found
        return None
    
    def _create_nav_item(self, item_id: str, label: str, icon: str, index: int = 0) -> QPushButton:
        """Create a navigation item button with separate icon and text blocks."""
        # Material Icons Unicode codepoints mapping
        material_icons_map = {
            'overview': '\ue871',      # dashboard
            'employees': '\ue7ef',     # people
            'attendance': '\ue935',     # event
            'sync_status': '\ue863',    # sync
            'settings': '\ue8b8',       # settings
        }
        
        # Use Material Icon if font is loaded, otherwise fallback to emoji
        if self.material_font and item_id in material_icons_map:
            icon_char = material_icons_map[item_id]
            use_material = True
        else:
            icon_char = icon
            use_material = False
        
        # Container button
        btn = QPushButton()
        btn.setObjectName(f"navItem_{item_id}")
        btn.setCheckable(True)
        btn.setProperty("item_id", item_id)
        btn.setProperty("label", label)
        btn.setProperty("icon", icon_char)
        
        # Set minimum height for touch target
        btn.setMinimumHeight(40)
        
        # Create horizontal layout inside button
        btn_layout = QHBoxLayout(btn)
        btn_layout.setContentsMargins(12, 8, 12, 8)
        btn_layout.setSpacing(10)
        
        # Store layout reference for responsive adjustments
        btn._btn_layout = btn_layout
        
        # Icon block
        icon_label = QLabel(icon_char)
        icon_label.setObjectName(f"navIcon_{item_id}")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Apply Material Icons font if available
        if use_material and self.material_font:
            icon_label.setFont(self.material_font)
            icon_label.setStyleSheet("""
                QLabel {
                    background-color: transparent;
                    border: none;
                    padding: 0px;
                    color: #666666;
                }
            """)
        else:
            # Fallback to emoji styling
            icon_label.setStyleSheet("""
                QLabel {
                    font-size: 24px;
                    background-color: transparent;
                    border: none;
                    padding: 0px;
                }
            """)
        
        btn_layout.addWidget(icon_label)
        
        # Text block
        text_label = QLabel(label)
        text_label.setObjectName(f"navText_{item_id}")
        text_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # Initial color will be updated by set_active_item, but set a reasonable default
        # This will be overridden when theme is applied
        text_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                background-color: transparent;
                border: none;
                padding: 0px;
                color: #666666;
            }
        """)
        btn_layout.addWidget(text_label)
        
        # Store stretch reference for responsive adjustments
        stretch_item = btn_layout.addStretch()
        btn._stretch_item = stretch_item
        
        # Apply button styling - will be updated dynamically based on theme
        btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
                text-align: left;
            }
            QPushButton:hover {
                background-color: rgba(0, 0, 0, 0.05);
            }
        """)
        
        # Store references for dynamic styling
        btn._icon_label = icon_label
        btn._text_label = text_label
        
        # Connect click signal
        btn.clicked.connect(lambda checked, id=item_id: self._on_item_clicked(id))
        
        return btn
    
    def _create_settings_icon_button(self) -> QPushButton:
        """Create settings icon button for bottom of sidebar."""
        btn = QPushButton()
        btn.setObjectName("settingsIconButton")
        btn.setCheckable(True)
        btn.setFixedHeight(40)
        btn.setToolTip("Settings")
        btn.setStyleSheet("""
            QPushButton#settingsIconButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
            }
            QPushButton#settingsIconButton:hover {
                background-color: rgba(0, 0, 0, 0.05);
            }
            QPushButton#settingsIconButton:checked {
                background-color: #186f74;
            }
        """)
        
        # Load Material Icons font for settings icon
        if self.material_font:
            icon_label = QLabel('\ue8b8')  # settings icon
            icon_label.setObjectName("settingsIconLabel")
            icon_label.setFont(self.material_font)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_label.setStyleSheet("background-color: transparent; font-size: 24px; color: #666666;")
            btn_layout = QHBoxLayout(btn)
            btn_layout.setContentsMargins(12, 8, 12, 8)
            btn_layout.addWidget(icon_label)
            btn._icon_label = icon_label  # Store reference for styling
        else:
            btn.setText("⚙️")
            btn.setStyleSheet(btn.styleSheet() + " font-size: 24px;")
        
        btn.clicked.connect(lambda: self._on_settings_clicked())
        return btn
    
    def _on_settings_clicked(self):
        """Handle settings button click."""
        # Get current theme
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        from ..core.database import Database
        import os
        
        is_dark_theme = False
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    is_dark_theme = (system_theme == 'dark')
                elif theme_mode == 'dark':
                    is_dark_theme = True
        except Exception:
            system_theme = detect_system_theme()
            is_dark_theme = (system_theme == 'dark')
        
        # Selected colors: light mode uses teal, dark mode uses white
        selected_text_color = '#186f74' if not is_dark_theme else 'white'
        selected_bg_color = '#e1f4f0'  # Same for both light and dark mode
        border_style = '1px solid #f0f0f0'  # Same for both light and dark mode
        
        # Deselect all navigation items
        self._deselect_all_nav_items()
        # Check the settings button
        self.settings_btn.setChecked(True)
        # Update settings button background and icon color
        self.settings_btn.setStyleSheet(f"""
            QPushButton#settingsIconButton {{
                background-color: transparent;
                border: none;
                border-radius: 6px;
            }}
            QPushButton#settingsIconButton:hover {{
                background-color: rgba(0, 0, 0, 0.05);
            }}
            QPushButton#settingsIconButton:checked {{
                background-color: {selected_bg_color};
                border: {border_style};
            }}
        """)
        if hasattr(self.settings_btn, '_icon_label'):
            self.settings_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {selected_text_color};")
        # Emit signal
        self.item_clicked.emit('settings')
    
    def _deselect_all_nav_items(self):
        """Deselect all navigation items and update their colors."""
        # Get current theme colors
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        from ..core.database import Database
        import os
        
        # Determine theme
        is_dark_theme = False
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    is_dark_theme = (system_theme == 'dark')
                elif theme_mode == 'dark':
                    is_dark_theme = True
        except Exception:
            system_theme = detect_system_theme()
            is_dark_theme = (system_theme == 'dark')
        
        # Unselected color should match icon color
        unselected_color = '#bdc3c7' if is_dark_theme else '#666666'
        
        # Uncheck all navigation items
        for nav_id, nav_item in self.nav_items.items():
            nav_item.setChecked(False)
            
            # Reset button background
            nav_item.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                    text-align: left;
                }
                QPushButton:hover {
                    background-color: rgba(0, 0, 0, 0.05);
                }
            """)
            
            # Update text color
            if hasattr(nav_item, '_text_label'):
                nav_item._text_label.setStyleSheet(f"""
                    QLabel {{
                        font-size: 13px;
                        background-color: transparent;
                        border: none;
                        padding: 0px;
                        color: {unselected_color};
                    }}
                """)
            
            # Update icon color
            if hasattr(nav_item, '_icon_label') and self.material_font:
                nav_item._icon_label.setStyleSheet(f"""
                    QLabel {{
                        background-color: transparent;
                        border: none;
                        padding: 0px;
                        color: {unselected_color};
                    }}
                """)
        
        # Also deselect settings button
        if hasattr(self, 'settings_btn'):
            self.settings_btn.setChecked(False)
            self.settings_btn.setStyleSheet("""
                QPushButton#settingsIconButton {
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                }
                QPushButton#settingsIconButton:hover {
                    background-color: rgba(0, 0, 0, 0.05);
                }
            """)
            if hasattr(self.settings_btn, '_icon_label'):
                self.settings_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
        
        # Update about button icon color to match
        if hasattr(self, 'about_btn') and hasattr(self.about_btn, '_icon_label'):
            self.about_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
    
    def _create_about_icon_button(self) -> QPushButton:
        """Create about icon button for bottom of sidebar."""
        # Get current theme for initial color
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        from ..core.database import Database
        import os
        
        is_dark_theme = False
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    is_dark_theme = (system_theme == 'dark')
                elif theme_mode == 'dark':
                    is_dark_theme = True
        except Exception:
            system_theme = detect_system_theme()
            is_dark_theme = (system_theme == 'dark')
        
        # Unselected color should match settings icon
        unselected_color = '#bdc3c7' if is_dark_theme else '#666666'
        
        btn = QPushButton()
        btn.setObjectName("aboutIconButton")
        btn.setFixedHeight(40)
        btn.setToolTip("About")
        btn.setStyleSheet("""
            QPushButton#aboutIconButton {
                background-color: transparent;
                border: none;
                border-radius: 6px;
            }
            QPushButton#aboutIconButton:hover {
                background-color: rgba(0, 0, 0, 0.05);
            }
        """)
        
        # Load Material Icons font for about icon
        if self.material_font:
            icon_label = QLabel('\ue88e')  # info icon
            icon_label.setObjectName("aboutIconLabel")
            icon_label.setFont(self.material_font)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
            btn_layout = QHBoxLayout(btn)
            btn_layout.setContentsMargins(12, 8, 12, 8)
            btn_layout.addWidget(icon_label)
            btn._icon_label = icon_label  # Store reference for styling
        else:
            btn.setText("ℹ️")
            btn.setStyleSheet(btn.styleSheet() + " font-size: 24px;")
        
        btn.clicked.connect(lambda: self.about_clicked.emit())
        return btn
    
    def _on_item_clicked(self, item_id: str):
        """Handle navigation item click."""
        # Deselect settings button first
        if hasattr(self, 'settings_btn'):
            self.settings_btn.setChecked(False)
            # Get theme for unselected color
            from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
            from ..core.database import Database
            import os
            is_dark_theme = False
            try:
                db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
                if os.path.exists(db_path):
                    db = Database(db_path)
                    theme_mode = db.get_config('theme_mode', 'auto')
                    if theme_mode == 'auto':
                        system_theme = detect_system_theme()
                        is_dark_theme = (system_theme == 'dark')
                    elif theme_mode == 'dark':
                        is_dark_theme = True
            except Exception:
                system_theme = detect_system_theme()
                is_dark_theme = (system_theme == 'dark')
            unselected_color = '#bdc3c7' if is_dark_theme else '#666666'
            if hasattr(self.settings_btn, '_icon_label'):
                self.settings_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
            # Update about button icon color to match
            if hasattr(self, 'about_btn') and hasattr(self.about_btn, '_icon_label'):
                self.about_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
        
        # Get current theme colors
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        from ..core.database import Database
        import os
        
        # Determine theme
        is_dark_theme = False
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    is_dark_theme = (system_theme == 'dark')
                elif theme_mode == 'dark':
                    is_dark_theme = True
        except Exception:
            system_theme = detect_system_theme()
            is_dark_theme = (system_theme == 'dark')
        
        # Unselected color should match icon color - use lighter gray for dark mode, darker for light mode
        unselected_color = '#bdc3c7' if is_dark_theme else '#666666'  # Match icon color
        # Selected colors: light mode uses teal, dark mode uses white
        selected_text_color = '#186f74' if not is_dark_theme else 'white'
        selected_bg_color = '#e1f4f0' if not is_dark_theme else '#186f74'
        border_style = '1px solid #f0f0f0' if not is_dark_theme else 'none'
        
        # Uncheck all items and update text/icon colors
        for nav_id, nav_item in self.nav_items.items():
            is_checked = nav_id == item_id
            nav_item.setChecked(is_checked)
            
            # Update button background color
            nav_item.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: rgba(0, 0, 0, 0.05);
                }}
                QPushButton:checked {{
                    background-color: {selected_bg_color};
                    border: {border_style};
                }}
            """)
            
            # Update text color based on checked state
            if hasattr(nav_item, '_text_label'):
                if is_checked:
                    nav_item._text_label.setStyleSheet(f"""
                        QLabel {{
                            font-size: 13px;
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {selected_text_color};
                        }}
                    """)
                else:
                    nav_item._text_label.setStyleSheet(f"""
                        QLabel {{
                            font-size: 13px;
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {unselected_color};
                        }}
                    """)
            
            # Update icon color based on checked state (for Material Icons)
            if hasattr(nav_item, '_icon_label') and self.material_font:
                if is_checked:
                    nav_item._icon_label.setStyleSheet(f"""
                        QLabel {{
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {selected_text_color};
                        }}
                    """)
                else:
                    nav_item._icon_label.setStyleSheet(f"""
                        QLabel {{
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {unselected_color};
                        }}
                    """)
        
        # Emit signal
        self.item_clicked.emit(item_id)
    
    
    def set_active_item(self, item_id: str):
        """Set active navigation item."""
        # Deselect settings button if a nav item is being set as active
        if hasattr(self, 'settings_btn'):
            self.settings_btn.setChecked(False)
            # Get theme for unselected color
            from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
            from ..core.database import Database
            import os
            is_dark_theme = False
            try:
                db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
                if os.path.exists(db_path):
                    db = Database(db_path)
                    theme_mode = db.get_config('theme_mode', 'auto')
                    if theme_mode == 'auto':
                        system_theme = detect_system_theme()
                        is_dark_theme = (system_theme == 'dark')
                    elif theme_mode == 'dark':
                        is_dark_theme = True
            except Exception:
                system_theme = detect_system_theme()
                is_dark_theme = (system_theme == 'dark')
            unselected_color = '#bdc3c7' if is_dark_theme else '#666666'
            if hasattr(self.settings_btn, '_icon_label'):
                self.settings_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
            # Update about button icon color to match
            if hasattr(self, 'about_btn') and hasattr(self.about_btn, '_icon_label'):
                self.about_btn._icon_label.setStyleSheet(f"background-color: transparent; font-size: 24px; color: {unselected_color};")
        
        # Get current theme colors
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        from ..core.database import Database
        import os
        
        # Determine theme
        is_dark_theme = False
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    is_dark_theme = (system_theme == 'dark')
                elif theme_mode == 'dark':
                    is_dark_theme = True
        except Exception:
            system_theme = detect_system_theme()
            is_dark_theme = (system_theme == 'dark')
        
        # Unselected color should match icon color - use lighter gray for dark mode, darker for light mode
        unselected_color = '#bdc3c7' if is_dark_theme else '#666666'  # Match icon color
        # Selected colors: light mode uses teal, dark mode uses white
        selected_text_color = '#186f74' if not is_dark_theme else 'white'
        selected_bg_color = '#e1f4f0' if not is_dark_theme else '#186f74'
        border_style = '1px solid #f0f0f0' if not is_dark_theme else 'none'
        
        for nav_id, nav_item in self.nav_items.items():
            is_checked = nav_id == item_id
            nav_item.setChecked(is_checked)
            
            # Update button background color
            nav_item.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                    text-align: left;
                }}
                QPushButton:hover {{
                    background-color: rgba(0, 0, 0, 0.05);
                }}
                QPushButton:checked {{
                    background-color: {selected_bg_color};
                    border: {border_style};
                }}
            """)
            
            # Update text color based on checked state
            if hasattr(nav_item, '_text_label'):
                if is_checked:
                    nav_item._text_label.setStyleSheet(f"""
                        QLabel {{
                            font-size: 13px;
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {selected_text_color};
                        }}
                    """)
                else:
                    nav_item._text_label.setStyleSheet(f"""
                        QLabel {{
                            font-size: 13px;
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {unselected_color};
                        }}
                    """)
            
            # Update icon color based on checked state (for Material Icons)
            if hasattr(nav_item, '_icon_label') and self.material_font:
                if is_checked:
                    nav_item._icon_label.setStyleSheet(f"""
                        QLabel {{
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {selected_text_color};
                        }}
                    """)
                else:
                    nav_item._icon_label.setStyleSheet(f"""
                        QLabel {{
                            background-color: transparent;
                            border: none;
                            padding: 0px;
                            color: {unselected_color};
                        }}
                    """)
