"""
Main dashboard window for SyncNext application with sidebar navigation.
"""
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QProgressBar, QGroupBox, QGridLayout,
                             QStackedWidget, QScrollArea, QDialog, QTextEdit, QSizePolicy,
                             QCheckBox, QComboBox, QDateEdit, QFileDialog, QMessageBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QObject, QByteArray, QDate, QEvent
from PyQt6.QtGui import QFont, QIcon, QPixmap, QFontDatabase, QScreen
from PyQt6.QtWidgets import QApplication
from datetime import datetime, timedelta
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.dates as mdates
from pathlib import Path
from ..core.database import Database
from ..core.device_manager import DeviceManager
from ..core.health_monitor import HealthMonitor
from .styles import apply_stylesheet, COLORS, apply_custom_scrollbar, detect_system_theme
from .sidebar import Sidebar
from .cards import StatusCard, AutoSyncCard
from .settings_widget import SettingsWidget

# Matplotlib imports
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.dates as mdates


class AttendanceChartWidget(QWidget):
    """Widget displaying attendance chart with date range selectors."""
    
    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.bar_data = []  # Store bar data for hover tooltips
        self.bar_rects = []  # Store bar rectangles for hover detection
        self.annotation = None  # Store annotation for tooltip
        self.header_layout = None  # Store header layout for responsive changes
        self.controls_container = None  # Store controls container
        self._setup_ui()
        self._load_chart_data()
        # Install event filter to detect width changes
        self.installEventFilter(self)
    
    def _setup_ui(self):
        """Setup UI components."""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setSpacing(15)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Title label
        self.title_label = QLabel("Attendance Overview")
        self.title_label.setProperty("class", "chart-title")
        self.title_label.setStyleSheet("font-size: 16px; font-weight: 600;")
        
        # Controls container for date range selector
        self.controls_container = QWidget()
        self.controls_layout = QHBoxLayout(self.controls_container)
        self.controls_layout.setContentsMargins(0, 0, 0, 0)
        self.controls_layout.setSpacing(10)
        
        # Add stretch first to push widgets to the right
        self.controls_layout.addStretch()
        
        # Date range selector
        self.range_combo = QComboBox()
        self.range_combo.addItem("Present Month", "present")
        self.range_combo.addItem("Last Month", "last")
        self.range_combo.addItem("Custom Duration", "custom")
        self.range_combo.currentIndexChanged.connect(self._on_range_changed)
        self.controls_layout.addWidget(self.range_combo)
        
        # Custom date range widgets (hidden by default)
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate().addMonths(-1))
        self.start_date_edit.dateChanged.connect(self._on_custom_date_changed)
        self.start_date_edit.setVisible(False)
        self.controls_layout.addWidget(self.start_date_edit)
        
        self.date_separator = QLabel("to")
        self.date_separator.setVisible(False)
        self.controls_layout.addWidget(self.date_separator)
        
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate())
        self.end_date_edit.dateChanged.connect(self._on_custom_date_changed)
        self.end_date_edit.setVisible(False)
        self.controls_layout.addWidget(self.end_date_edit)
        
        # Load saved range selection and dates
        saved_range = self.db.get_config('attendance_chart_range', 'last')
        saved_start = self.db.get_config('attendance_chart_start_date')
        saved_end = self.db.get_config('attendance_chart_end_date')
        
        # Load saved start date
        if saved_start:
            start_date = QDate.fromString(saved_start, 'yyyy-MM-dd')
            if start_date.isValid():
                self.start_date_edit.setDate(start_date)
        
        # Load saved end date
        if saved_end:
            end_date = QDate.fromString(saved_end, 'yyyy-MM-dd')
            if end_date.isValid():
                self.end_date_edit.setDate(end_date)
        
        # Set saved range selection (block signals to avoid triggering load)
        self.range_combo.blockSignals(True)
        if saved_range == "present":
            self.range_combo.setCurrentIndex(0)
        elif saved_range == "last":
            self.range_combo.setCurrentIndex(1)
        elif saved_range == "custom":
            self.range_combo.setCurrentIndex(2)
            self.start_date_edit.setVisible(True)
            self.date_separator.setVisible(True)
            self.end_date_edit.setVisible(True)
        else:
            self.range_combo.setCurrentIndex(1)  # Default to last month
        self.range_combo.blockSignals(False)
        
        # Add title and controls to layout (will be repositioned by _update_layout)
        self.main_layout.addWidget(self.title_label)
        self.main_layout.addWidget(self.controls_container)
        
        # Legend below heading
        legend_layout = QHBoxLayout()
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_layout.setSpacing(15)
        
        # Present legend item
        present_label = QLabel("Present")
        present_label.setStyleSheet("color: #4CAF50; font-size: 13px;")
        legend_layout.addWidget(present_label)
        
        # Present color indicator
        present_indicator = QWidget()
        present_indicator.setFixedSize(16, 16)
        present_indicator.setStyleSheet("background-color: #4CAF50; border-radius: 3px;")
        legend_layout.addWidget(present_indicator)
        
        # Absent legend item
        absent_label = QLabel("Absent")
        absent_label.setStyleSheet("color: #F44336; font-size: 13px;")
        legend_layout.addWidget(absent_label)
        
        # Absent color indicator
        absent_indicator = QWidget()
        absent_indicator.setFixedSize(16, 16)
        absent_indicator.setStyleSheet("background-color: #F44336; border-radius: 3px;")
        legend_layout.addWidget(absent_indicator)
        
        legend_layout.addStretch()
        
        self.main_layout.addLayout(legend_layout)
        
        # Add spacing between legend and chart
        self.main_layout.addSpacing(10)
        
        # Chart canvas - adaptive height to ensure axes are visible
        self.figure = Figure(figsize=(10, 6), facecolor='none')  # Transparent background
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("background-color: transparent;")  # Make canvas transparent
        # Allow chart to shrink but maintain minimum height for x-axis markers
        self.canvas.setMinimumHeight(250)  # Reduced minimum, but bottom padding ensures x-axis visibility
        # Connect mouse motion event for hover tooltips
        self.canvas.mpl_connect('motion_notify_event', self._on_hover)
        self.main_layout.addWidget(self.canvas)
        
        # Update layout based on current width
        QTimer.singleShot(0, self._update_layout)
    
    def _on_range_changed(self, index):
        """Handle date range selection change."""
        range_type = self.range_combo.currentData()
        
        # Save selected range type
        self.db.set_config('attendance_chart_range', range_type)
        
        if range_type == "custom":
            self.start_date_edit.setVisible(True)
            self.date_separator.setVisible(True)
            self.end_date_edit.setVisible(True)
        else:
            self.start_date_edit.setVisible(False)
            self.date_separator.setVisible(False)
            self.end_date_edit.setVisible(False)
        
        self._load_chart_data()
    
    def _on_custom_date_changed(self):
        """Handle custom date range change."""
        if self.range_combo.currentData() == "custom":
            # Save custom date range
            start_date = self.start_date_edit.date()
            end_date = self.end_date_edit.date()
            self.db.set_config('attendance_chart_start_date', start_date.toString('yyyy-MM-dd'))
            self.db.set_config('attendance_chart_end_date', end_date.toString('yyyy-MM-dd'))
            self._load_chart_data()
    
    def resizeEvent(self, event):
        """Handle widget resize to update layout responsively."""
        super().resizeEvent(event)
        self._update_layout()
    
    def eventFilter(self, obj, event):
        """Handle resize events to update layout responsively."""
        if event.type() == QEvent.Type.Resize:
            self._update_layout()
        return super().eventFilter(obj, event)
    
    def _update_layout(self):
        """Update layout based on widget width - move controls below title when width < 500px."""
        if not hasattr(self, 'title_label') or not hasattr(self, 'controls_container'):
            return
        
        width = self.width()
        
        # Find current positions of title and controls
        title_index = -1
        controls_index = -1
        header_widget = None
        header_index = -1
        
        for i in range(self.main_layout.count()):
            item = self.main_layout.itemAt(i)
            if item:
                widget = item.widget()
                if widget == self.title_label:
                    title_index = i
                elif widget == self.controls_container:
                    controls_index = i
                elif widget and hasattr(widget, 'objectName') and widget.objectName() == 'headerWidget':
                    header_widget = widget
                    header_index = i
        
        if width < 500:
            # Narrow layout: title first, then controls below
            # Remove header widget if it exists
            if header_widget:
                header_layout = header_widget.layout()
                if header_layout:
                    # Extract title and controls from header
                    for i in range(header_layout.count()):
                        item = header_layout.itemAt(i)
                        if item and item.widget():
                            w = item.widget()
                            if w == self.title_label or w == self.controls_container:
                                header_layout.removeWidget(w)
                self.main_layout.removeWidget(header_widget)
                header_widget.deleteLater()
            
            # Ensure title is first
            if title_index != 0:
                if title_index > 0:
                    self.main_layout.removeWidget(self.title_label)
                self.main_layout.insertWidget(0, self.title_label)
            
            # Ensure controls are second (right after title)
            if controls_index != 1:
                if controls_index > 0:
                    self.main_layout.removeWidget(self.controls_container)
                self.main_layout.insertWidget(1, self.controls_container)
        else:
            # Wide layout: create horizontal header with title and controls side by side
            if not header_widget:
                # Create header widget
                header_widget = QWidget()
                header_widget.setObjectName('headerWidget')
                header_layout = QHBoxLayout(header_widget)
                header_layout.setContentsMargins(0, 0, 0, 0)
                header_layout.addWidget(self.title_label)
                header_layout.addStretch()
                header_layout.addWidget(self.controls_container)
                
                # Remove title and controls from main layout if they're there
                if title_index >= 0:
                    self.main_layout.removeWidget(self.title_label)
                if controls_index >= 0:
                    self.main_layout.removeWidget(self.controls_container)
                
                # Insert header at position 0
                self.main_layout.insertWidget(0, header_widget)
            else:
                # Header already exists, ensure title and controls are in it
                header_layout = header_widget.layout()
                if header_layout:
                    # Check if title and controls are already in header
                    title_in_header = False
                    controls_in_header = False
                    for i in range(header_layout.count()):
                        item = header_layout.itemAt(i)
                        if item and item.widget():
                            if item.widget() == self.title_label:
                                title_in_header = True
                            elif item.widget() == self.controls_container:
                                controls_in_header = True
                    
                    if not title_in_header:
                        if title_index >= 0:
                            self.main_layout.removeWidget(self.title_label)
                        header_layout.insertWidget(0, self.title_label)
                    
                    if not controls_in_header:
                        if controls_index >= 0:
                            self.main_layout.removeWidget(self.controls_container)
                        header_layout.addWidget(self.controls_container)
    
    def _get_date_range(self):
        """Get start and end dates based on selected range."""
        range_type = self.range_combo.currentData()
        today = datetime.now()
        
        if range_type == "present":
            # Current month
            start_date = datetime(today.year, today.month, 1)
            end_date = today
        elif range_type == "last":
            # Last month
            first_day_this_month = datetime(today.year, today.month, 1)
            last_day_last_month = first_day_this_month - timedelta(days=1)
            start_date = datetime(last_day_last_month.year, last_day_last_month.month, 1)
            end_date = last_day_last_month.replace(hour=23, minute=59, second=59)
        else:  # custom
            start_qdate = self.start_date_edit.date()
            end_qdate = self.end_date_edit.date()
            start_date = datetime(start_qdate.year(), start_qdate.month(), start_qdate.day())
            end_date = datetime(end_qdate.year(), end_qdate.month(), end_qdate.day(), 23, 59, 59)
        
        return start_date, end_date
    
    def _load_chart_data(self):
        """Load and display chart data."""
        start_date, end_date = self._get_date_range()
        
        # Get all employees
        employees = self.db.get_employees()
        total_employees = len(employees)
        
        if total_employees == 0:
            # No employees, show empty chart
            self._update_chart([], [], [])
            return
        
        # Get attendance logs for the date range
        # Note: We show all attendance logs regardless of sync status
        # Sync status only indicates if data was sent to ERPNext, not if employee was present
        attendance_logs = self.db.get_attendance_logs(
            start_date=start_date,
            end_date=end_date
            # No sync_status filter - show all attendance records
        )
        
        # Group by date and calculate present/absent
        employee_dates = {}  # Track which employees were present on which dates
        
        for log in attendance_logs:
            try:
                log_timestamp = log['timestamp']
                if isinstance(log_timestamp, str):
                    log_date = datetime.fromisoformat(log_timestamp).date()
                else:
                    log_date = log_timestamp.date() if hasattr(log_timestamp, 'date') else datetime.fromtimestamp(log_timestamp).date()
                
                user_id = log['user_id']
                
                if log_date not in employee_dates:
                    employee_dates[log_date] = set()
                
                # Mark employee as present on this date
                employee_dates[log_date].add(user_id)
            except Exception as e:
                continue
        
        # Generate all dates in range
        dates = []
        current_date = start_date.date()
        end_date_only = end_date.date()
        
        while current_date <= end_date_only:
            dates.append(current_date)
            current_date += timedelta(days=1)
        
        # Calculate present/absent for each date
        present_counts = []
        absent_counts = []
        
        for date in dates:
            present = len(employee_dates.get(date, set()))
            absent = total_employees - present
            present_counts.append(present)
            absent_counts.append(absent)
        
        # Store bar data for hover tooltips
        self.bar_data = list(zip(dates, present_counts, absent_counts))
        
        # Update chart
        self._update_chart(dates, present_counts, absent_counts)
    
    def _update_chart(self, dates, present_counts, absent_counts):
        """Update the chart with new data."""
        # Clear previous annotation
        if self.annotation:
            self.annotation.remove()
            self.annotation = None
        
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_facecolor('none')  # Transparent axes background
        
        if not dates:
            ax.text(0.5, 0.5, 'No data available', 
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=14)
            ax.set_xlabel('')  # Remove x-axis label
            ax.set_title('')  # Remove chart title
            # Legend removed - now displayed in UI above chart
            self.canvas.draw()
            return
        
        # Convert dates to matplotlib format
        mdates_list = [mdates.date2num(date) for date in dates]
        
        # Calculate adaptive bar width based on number of days
        # On small screens, reduce gap but maintain minimum visibility
        if len(dates) <= 7:
            width = 0.6  # Wider bars for few days
        elif len(dates) <= 30:
            width = 0.4  # Medium width
        else:
            width = 0.3  # Narrower bars for many days
        
        # Create stacked bar chart
        # Draw bars with higher z-order so they appear above grid lines
        ax.bar(mdates_list, present_counts, width, label='Present', color='#daefd9', alpha=1.0, zorder=3, edgecolor='#4caf50', linewidth=1)
        ax.bar(mdates_list, absent_counts, width, bottom=present_counts, label='Absent', color='#fed8d8', alpha=1.0, zorder=3, edgecolor='#ff6a6a', linewidth=1)
        
        # Format x-axis dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
        
        # Calculate optimal interval based on number of days and available width
        # Estimate available width (rough calculation)
        num_dates = len(dates)
        
        # Calculate interval to show dates with reasonable spacing
        # Aim for approximately 8-12 date labels visible at once
        if num_dates <= 3:
            interval = 1  # Show all dates
        elif num_dates <= 14:
            interval = 2  # Show every other date
        elif num_dates <= 30:
            interval = max(2, num_dates // 8)  # Show approximately 8 dates
        elif num_dates <= 60:
            interval = max(3, num_dates // 10)  # Show approximately 10 dates
        else:
            interval = max(5, num_dates // 12)  # Show approximately 12 dates
        
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=interval))
        # Keep dates horizontal, small, and faint grey
        ax.tick_params(axis='x', rotation=0, labelsize=9, colors='#999999')
        # Apply same styling to y-axis markers
        ax.tick_params(axis='y', labelsize=9, colors='#999999')
        
        # Remove outer border by making all spines invisible
        for spine in ax.spines.values():
            spine.set_visible(False)
        
        # Labels and title
        ax.set_xlabel('')  # Remove x-axis label
        ax.set_title('')  # Remove chart title
        # Legend removed - now displayed in UI above chart
        # Set grid with lower z-order so bars appear above it
        ax.grid(True, alpha=0.3, axis='y', zorder=0)
        
        # Adjust layout to ensure both axes are always visible
        self.figure.tight_layout()
        # Set padding - ensure y-axis labels (left) and x-axis date markers (bottom) are always visible
        # Chart can shrink in height, but bottom padding must be maintained for x-axis markers
        self.figure.subplots_adjust(
            top=0.98,  # Reduced top spacing - allows chart to use more vertical space
            bottom=0.15,  # Reduced bottom padding while keeping x-axis date markers visible
            left=0.08,    # Sufficient left padding for y-axis markers
            right=0.95
        )
        
        # Store bar rectangles for hover detection
        self.bar_rects = []
        for i, (date, present, absent) in enumerate(zip(dates, present_counts, absent_counts)):
            date_num = mdates_list[i]
            # Store rectangle info: (x_center, y_bottom, width, total_height, date, present, absent)
            self.bar_rects.append({
                'x_center': date_num,
                'x_left': date_num - width/2,
                'x_right': date_num + width/2,
                'y_bottom': 0,
                'y_top': present + absent,
                'date': date,
                'present': present,
                'absent': absent
            })
        
        # Refresh canvas
        self.canvas.draw()
    
    def _on_hover(self, event):
        """Handle mouse hover event to show tooltip."""
        if event.inaxes is None or not hasattr(self, 'bar_rects'):
            # Remove annotation if mouse leaves chart area
            if self.annotation:
                self.annotation.remove()
                self.annotation = None
            self.canvas.draw_idle()
            return
        
        # Check if mouse is over any bar
        mouse_x = event.xdata
        mouse_y = event.ydata
        
        if mouse_x is None or mouse_y is None:
            if self.annotation:
                self.annotation.remove()
                self.annotation = None
            self.canvas.draw_idle()
            return
        
        # Find which bar the mouse is over
        hovered_bar = None
        for bar_rect in self.bar_rects:
            if (bar_rect['x_left'] <= mouse_x <= bar_rect['x_right'] and
                bar_rect['y_bottom'] <= mouse_y <= bar_rect['y_top']):
                hovered_bar = bar_rect
                break
        
        # Remove existing annotation
        if self.annotation:
            self.annotation.remove()
            self.annotation = None
        
        # Create new annotation if hovering over a bar
        if hovered_bar:
            ax = event.inaxes
            date_str = hovered_bar['date'].strftime('%Y-%m-%d')
            tooltip_text = f"Date: {date_str}\nPresent: {hovered_bar['present']}\nAbsent: {hovered_bar['absent']}"
            
            # Use mouse position instead of bar center
            x_pos = mouse_x
            y_pos = mouse_y
            
            # Get axes limits to determine which side has more space
            xlim = ax.get_xlim()
            x_range = xlim[1] - xlim[0]
            
            # Calculate position relative to chart center
            x_center_ratio = (x_pos - xlim[0]) / x_range if x_range > 0 else 0.5
            
            # Position tooltip to left or right of mouse pointer
            # If mouse is on right side of chart, show tooltip on left
            # If mouse is on left side of chart, show tooltip on right
            if x_center_ratio > 0.5:  # Mouse is on right side
                offset_x = -10  # Position closer to the left of mouse
                ha = 'right'
            else:  # Mouse is on left side
                offset_x = 10  # Position closer to the right of mouse
                ha = 'left'
            
            # Center vertically on mouse position
            offset_y = 0
            va = 'center'
            
            self.annotation = ax.annotate(
                tooltip_text,
                xy=(x_pos, y_pos),
                xytext=(offset_x, offset_y),
                textcoords='offset points',
                bbox=dict(
                    boxstyle='round,pad=0.5', 
                    facecolor='yellow', 
                    edgecolor='yellow', 
                    linewidth=1,  # 1px border
                    alpha=0.8  # 10% transparent (50% opacity)
                ),
                fontsize=10,
                color='#34375b',  # White text color
                zorder=10,
                ha=ha,
                va=va,
                clip_on=False  # Allow tooltip to extend beyond chart boundaries
            )
            self.canvas.draw_idle()
        else:
            self.canvas.draw_idle()


class DataRefreshWorker(QObject):
    """Worker to fetch data from devices in background thread."""
    
    # Signals
    employees_fetched = pyqtSignal(list)  # list of employee dicts
    progress = pyqtSignal(str)  # status message
    finished = pyqtSignal()
    
    def __init__(self, db: Database, device_manager: DeviceManager):
        super().__init__()
        self.db = db
        self.device_manager = device_manager
    
    def fetch_employees(self):
        """Fetch employees from all devices."""
        try:
            devices = self.db.get_all_devices()
            all_users = []
            
            for device in devices:
                ip = device.get('ip')
                port = device.get('port', 4370)
                device_id = device.get('id')
                
                self.progress.emit(f"Fetching from {device_id}...")
                
                try:
                    users = self.device_manager.get_users(ip, port)
                    for user in users:
                        user_data = {
                            'user_id': user['user_id'],
                            'device_id': device_id,
                            'name': user.get('name'),
                            'uid': user.get('uid'),
                            'last_seen': datetime.now()
                        }
                        all_users.append(user_data)
                        # Save to DB
                        self.db.upsert_employee(user_data)
                except Exception as e:
                    self.progress.emit(f"Error from {device_id}: {e}")
            
            self.employees_fetched.emit(all_users)
            
        except Exception as e:
            self.progress.emit(f"Error: {e}")
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    """Main dashboard window with sidebar navigation."""
    
    # Signals
    sync_now_requested = pyqtSignal()
    
    def __init__(self, db: Database, health_monitor: HealthMonitor, parent=None):
        """
        Initialize main window.
        
        Args:
            db: Database instance
            health_monitor: Health monitor instance
            parent: Parent widget
        """
        super().__init__(parent)
        self.db = db
        self.health_monitor = health_monitor
        self.device_manager = DeviceManager()
        self._sidebar_collapsed = False  # Track sidebar collapse state
        self.setWindowTitle("SyncNext - Biometric Attendance Sync")
        self.setMinimumSize(400, 500)
        # Window is resizable by default (setMinimumSize only sets minimum, not fixed size)
        # Don't apply stylesheet here - it will be applied after theme is determined
        self._setup_ui()
        self._setup_timers()
        
        # Connect signals to save geometry when window changes
        self._setup_geometry_saving()
        
        # Restore window geometry after window is shown (ensures proper restoration)
        # Schedule initial data refresh after window is shown (non-blocking)
        # This prevents blocking the application startup
        QTimer.singleShot(100, self._restore_window_geometry)
        QTimer.singleShot(100, lambda: self._handle_responsive_sidebar())  # Check responsive state after geometry restore
        QTimer.singleShot(500, self._initial_refresh)
    
    def _setup_ui(self):
        """Setup UI components with unified layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main horizontal layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # ===== LEFT SIDE - Sidebar =====
        self.left_container = QWidget()
        self.left_container.setFixedWidth(220)
        
        left_layout = QVBoxLayout(self.left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        
        # Sidebar
        self.sidebar = Sidebar(self)
        self.sidebar.item_clicked.connect(self._on_nav_item_clicked)
        self.sidebar.about_clicked.connect(self._show_about_dialog)
        left_layout.addWidget(self.sidebar, 1)  # Stretch to fill remaining space
        
        main_layout.addWidget(self.left_container)
        
        # ===== RIGHT SIDE - Status/Auto Sync Cards + Content =====
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        
        # Cards row (Status and Auto Sync cards)
        cards_widget = self._create_cards_row()
        right_layout.addWidget(cards_widget)
        
        # Content area
        content_widget = QWidget()
        content_widget.setObjectName("contentArea")
        content_widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Theme will be applied via _update_content_theme
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(5, 5, 5, 5)
        content_layout.setSpacing(20)
        
        # Content stack (for different pages)
        self.content_stack = QStackedWidget()
        content_layout.addWidget(self.content_stack)
        
        # Create content pages
        self._create_content_pages()
        
        # Store content widget reference for theme updates
        self.content_area_widget = content_widget
        
        # Apply theme to content area
        self._update_content_theme()
        
        right_layout.addWidget(content_widget, 1)  # Stretch to fill remaining space
        
        main_layout.addWidget(right_container, 1)  # Right side takes remaining space
        
        # Set initial page
        self.sidebar.set_active_item('overview')
        self._on_nav_item_clicked('overview')
    
    def _create_cards_row(self) -> QWidget:
        """Create cards row with Status Card, Auto Sync Card, and About button."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Get current theme colors
        from .styles import COLORS_LIGHT, COLORS_DARK
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            from .styles import detect_system_theme
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        # Status Card
        self.status_card = StatusCard(self.health_monitor, self.db)
        self.status_card.setAutoFillBackground(True)
        self.status_card.setStyleSheet(f"""
            QWidget#statusCard {{
                background-color: {colors['card_status_bg']};
                border: 1px solid {colors['card_status_border']};
                border-radius: 12px;
            }}
            QWidget#statusCard QLabel {{
                background-color: transparent;
                color: {colors['text_primary']};
            }}
            QWidget#statusCard QPushButton {{
                background-color: {colors['card_status_button']};
                border: 1px solid {colors['card_status_border']};
                border-radius: 4px;
                padding: 8px;
                color: {colors['text_primary']};
            }}
            QWidget#statusCard QPushButton:hover {{
                background-color: {colors['card_status_button_hover']};
            }}
        """)
        layout.addWidget(self.status_card, 1)
        
        # Auto Sync Card
        self.auto_sync_card = AutoSyncCard()
        self.auto_sync_card.setAutoFillBackground(True)
        self.auto_sync_card.setStyleSheet(f"""
            QWidget#autoSyncCard {{
                background-color: {colors['card_sync_bg']};
                border: 1px solid {colors['card_sync_border']};
                border-radius: 12px;
            }}
            QWidget#autoSyncCard QLabel {{
                background-color: transparent;
                color: {colors['text_primary']};
            }}
            QWidget#autoSyncCard QPushButton {{
                background-color: {colors['card_sync_button']};
                border: 1px solid {colors['card_sync_border']};
                border-radius: 4px;
                padding: 8px;
                color: {colors['text_primary']};
            }}
            QWidget#autoSyncCard QPushButton:hover {{
                background-color: {colors['card_sync_button_hover']};
            }}
        """)
        self.auto_sync_card.sync_now_btn.clicked.connect(self.sync_now_requested.emit)
        layout.addWidget(self.auto_sync_card, 1)
        
        # Store colors reference for theme updates
        self._current_colors = colors
        
        return widget
    
    def _create_branding_area(self) -> QWidget:
        """Create branding area with icon and app name."""
        widget = QWidget()
        widget.setObjectName("brandingArea")
        widget.setStyleSheet("""
            QWidget#brandingArea {
                background-color: #f5f0e1;
                border: 1px solid #e8e0c8;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Icon
        icon_path = self._get_icon_path()
        if icon_path:
            icon_label = QLabel()
            pixmap = QIcon(icon_path).pixmap(48, 48)
            icon_label.setPixmap(pixmap)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(icon_label)
        
        # App name
        app_name_label = QLabel("SyncNext")
        app_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_name_label.setProperty("class", "brandingText")
        app_name_label.setStyleSheet("background-color: transparent;")
        font = QFont()
        font.setBold(True)
        font.setPointSize(14)
        app_name_label.setFont(font)
        layout.addWidget(app_name_label)
        
        return widget
    
    def _get_icon_path(self) -> str:
        """Get path to application icon."""
        from pathlib import Path
        # Get SyncNext directory (parent of app directory)
        syncnext_dir = Path(__file__).parent.parent.parent
        icon_paths = [
            syncnext_dir / "resources" / "icons" / "SynNext.svg",  # Primary: SyncNext/resources/icons/
            Path.cwd() / "resources" / "icons" / "SynNext.svg",  # Fallback: current directory
        ]
        
        for path in icon_paths:
            if path.exists():
                return str(path)
        
        return None
    
    def _create_content_pages(self):
        """Create content pages for different navigation items."""
        # Overview page
        overview_page = self._create_overview_page()
        self.content_stack.addWidget(overview_page)
        
        # Employees page
        employees_page = self._create_employees_page()
        self.content_stack.addWidget(employees_page)
        
        # Attendance Status page
        attendance_page = self._create_attendance_page()
        self.content_stack.addWidget(attendance_page)
        
        # Sync Status page
        sync_status_page = self._create_sync_status_page()
        self.content_stack.addWidget(sync_status_page)
        
        # Settings page
        self.settings_widget = SettingsWidget(self.db)
        self.settings_widget.settings_saved.connect(self._on_settings_saved)
        self.content_stack.addWidget(self.settings_widget)
    
    def _create_overview_page(self) -> QWidget:
        """Create overview page."""
        widget = QWidget()
        # Make widget theme-aware
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Create horizontal layout for chart (half of content area)
        chart_container = QWidget()
        chart_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        chart_container.setMaximumWidth(1200)  # Limit maximum width
        chart_layout = QVBoxLayout(chart_container)
        chart_layout.setContentsMargins(0, 0, 0, 0)
        chart_layout.setSpacing(10)
        
        # Create attendance chart widget
        self.attendance_chart = AttendanceChartWidget(self.db)
        self.attendance_chart.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        chart_layout.addWidget(self.attendance_chart)
        
        # Add chart container to main layout with stretch factor of 1 (half the space)
        # The remaining space will be filled by the stretch at the bottom
        layout.addWidget(chart_container, stretch=1)
        
        layout.addStretch(stretch=1)  # Equal stretch to balance the chart
        
        return widget
    
    def _apply_content_theme(self, widget: QWidget):
        """Apply theme-aware styling to content widgets."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        widget.setStyleSheet(f"""
            QWidget {{
                background-color: {colors['background']};
                color: {colors['text_primary']};
            }}
            QLabel[class="heading"] {{
                color: {colors['text_primary']};
                font-size: 18px;
                font-weight: 600;
            }}
        """)
    
    def _create_employees_page(self) -> QWidget:
        """Create employees page."""
        widget = QWidget()
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Employees")
        title.setProperty("class", "heading")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        refresh_btn = QPushButton("Refresh from Device")
        refresh_btn.clicked.connect(self._refresh_employees)
        header_layout.addWidget(refresh_btn)
        layout.addLayout(header_layout)
        
        # Employee Table
        self.employee_table = QTableWidget()
        self.employee_table.setColumnCount(5)
        self.employee_table.setHorizontalHeaderLabels([
            "Name", "User ID", "Device", "Last Seen", "Sync"
        ])
        # Set columns to resize to contents
        header = self.employee_table.horizontalHeader()
        # All columns resize to content to show full text
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # Name
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # User ID
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # Device
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Last Seen
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)  # Sync
        self.employee_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.employee_table.setAlternatingRowColors(True)
        self._apply_custom_scrollbar_to_widget(self.employee_table)
        layout.addWidget(self.employee_table)
        
        return widget
    
    def _create_attendance_page(self) -> QWidget:
        """Create attendance status page."""
        widget = QWidget()
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        self.attendance_page_layout = QVBoxLayout(widget)
        self.attendance_page_layout.setSpacing(15)
        self.attendance_page_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title label
        self.attendance_title_label = QLabel("Attendance")
        self.attendance_title_label.setProperty("class", "heading")
        
        # Controls container for date range selector
        self.attendance_controls_container = QWidget()
        self.attendance_controls_layout = QHBoxLayout(self.attendance_controls_container)
        self.attendance_controls_layout.setContentsMargins(0, 0, 0, 0)
        self.attendance_controls_layout.setSpacing(10)
        
        # Add stretch first to push widgets to the right
        self.attendance_controls_layout.addStretch()
        
        # Date range selector
        self.attendance_range_combo = QComboBox()
        self.attendance_range_combo.addItem("This Month", "present")
        self.attendance_range_combo.addItem("Last Month", "last")
        self.attendance_range_combo.addItem("Custom", "custom")
        self.attendance_range_combo.currentIndexChanged.connect(self._on_attendance_range_changed)
        self.attendance_controls_layout.addWidget(self.attendance_range_combo)
        
        # Custom date range widgets (hidden by default)
        self.attendance_start_date_edit = QDateEdit()
        self.attendance_start_date_edit.setCalendarPopup(True)
        self.attendance_start_date_edit.setDate(QDate.currentDate().addMonths(-1))
        self.attendance_start_date_edit.dateChanged.connect(self._on_attendance_custom_date_changed)
        self.attendance_start_date_edit.setVisible(False)
        self.attendance_controls_layout.addWidget(self.attendance_start_date_edit)
        
        self.attendance_date_separator = QLabel("to")
        self.attendance_date_separator.setVisible(False)
        self.attendance_controls_layout.addWidget(self.attendance_date_separator)
        
        self.attendance_end_date_edit = QDateEdit()
        self.attendance_end_date_edit.setCalendarPopup(True)
        self.attendance_end_date_edit.setDate(QDate.currentDate())
        self.attendance_end_date_edit.dateChanged.connect(self._on_attendance_custom_date_changed)
        self.attendance_end_date_edit.setVisible(False)
        self.attendance_controls_layout.addWidget(self.attendance_end_date_edit)
        
        # Export button (will be moved to detail view row on small screens)
        self.attendance_export_btn = QPushButton("Export")
        self.attendance_export_btn.clicked.connect(self._export_attendance_to_excel)
        self.attendance_controls_layout.addWidget(self.attendance_export_btn)
        
        # Add title and controls to layout (will be repositioned by _update_attendance_layout)
        self.attendance_page_layout.addWidget(self.attendance_title_label)
        self.attendance_page_layout.addWidget(self.attendance_controls_container)
        
        # Load saved range selection and dates (default to 'present' to show current month including today)
        saved_range = self.db.get_config('attendance_page_range', 'present')
        saved_start = self.db.get_config('attendance_page_start_date')
        saved_end = self.db.get_config('attendance_page_end_date')
        
        # Load saved start date
        if saved_start:
            start_date = QDate.fromString(saved_start, 'yyyy-MM-dd')
            if start_date.isValid():
                self.attendance_start_date_edit.setDate(start_date)
        
        # Load saved end date
        if saved_end:
            end_date = QDate.fromString(saved_end, 'yyyy-MM-dd')
            if end_date.isValid():
                self.attendance_end_date_edit.setDate(end_date)
        
        # Set saved range selection (block signals to avoid triggering load)
        self.attendance_range_combo.blockSignals(True)
        if saved_range == "present":
            self.attendance_range_combo.setCurrentIndex(0)
        elif saved_range == "last":
            self.attendance_range_combo.setCurrentIndex(1)
        elif saved_range == "custom":
            self.attendance_range_combo.setCurrentIndex(2)
            self.attendance_start_date_edit.setVisible(True)
            self.attendance_date_separator.setVisible(True)
            self.attendance_end_date_edit.setVisible(True)
        else:
            self.attendance_range_combo.setCurrentIndex(0)  # Default to this month (includes today)
        self.attendance_range_combo.blockSignals(False)
        
        # Detail view checkbox and export button container
        self.attendance_detail_view_container = QWidget()
        self.attendance_detail_view_layout = QHBoxLayout(self.attendance_detail_view_container)
        self.attendance_detail_view_layout.setContentsMargins(0, 0, 0, 0)
        self.attendance_detail_view_layout.setSpacing(10)
        self.attendance_detail_view_checkbox = QCheckBox("Detail view")
        self.attendance_detail_view_checkbox.stateChanged.connect(self._on_attendance_detail_view_changed)
        # Load saved detail view preference
        saved_detail_view = self.db.get_config('attendance_detail_view', 'false')
        self.attendance_detail_view_checkbox.setChecked(saved_detail_view == 'true')
        self.attendance_detail_view_layout.addWidget(self.attendance_detail_view_checkbox)
        self.attendance_detail_view_layout.addStretch()
        # Export button will be added here on small screens
        self.attendance_page_layout.addWidget(self.attendance_detail_view_container)
        
        # Attendance Table
        self.attendance_table = QTableWidget()
        # Column count will be set dynamically based on date range
        self.attendance_table.setAlternatingRowColors(True)
        # Apply custom scrollbar
        self._apply_custom_scrollbar_to_widget(self.attendance_table)
        self.attendance_page_layout.addWidget(self.attendance_table)
        
        # Update layout based on current width
        QTimer.singleShot(0, self._update_attendance_layout)
        
        # Install event filter to detect width changes
        widget.installEventFilter(self)
        
        return widget
    
    def _create_sync_status_page(self) -> QWidget:
        """Create sync status page."""
        widget = QWidget()
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Sync Status")
        title.setProperty("class", "heading")
        layout.addWidget(title)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Sync Status Table
        self.sync_table = QTableWidget()
        self.sync_table.setColumnCount(5)
        self.sync_table.setHorizontalHeaderLabels([
            "Device", "Last Pull", "Last Push", "Last Success", "Status"
        ])
        # Apply custom scrollbar
        self._apply_custom_scrollbar_to_widget(self.sync_table)
        # Set columns to resize to contents
        header = self.sync_table.horizontalHeader()
        # All columns resize to content
        for col in range(5):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.sync_table.setAlternatingRowColors(True)
        layout.addWidget(self.sync_table)
        
        return widget
    
    def _on_nav_item_clicked(self, item_id: str):
        """Handle navigation item click."""
        page_map = {
            'overview': 0,
            'employees': 1,
            'attendance': 2,
            'sync_status': 3,
            'settings': 4,
        }
        
        if item_id in page_map:
            self.content_stack.setCurrentIndex(page_map[item_id])
    
    def _show_about_dialog(self):
        """Show About dialog with application information."""
        dialog = QDialog(self)
        dialog.setWindowTitle("About SyncNext")
        dialog.setModal(True)
        dialog.setFixedSize(450, 500)
        
        layout = QVBoxLayout(dialog)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Logo
        icon_path = self._get_icon_path()
        if icon_path:
            logo_label = QLabel()
            pixmap = QIcon(icon_path).pixmap(64, 64)
            logo_label.setPixmap(pixmap)
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(logo_label)
        
        # Software Name
        name_label = QLabel("SyncNext")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setBold(True)
        font.setPointSize(18)
        name_label.setFont(font)
        layout.addWidget(name_label)
        
        # Version
        version_label = QLabel("Version 0.1.2")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet("color: #666;")
        layout.addWidget(version_label)
        
        # Separator
        separator = QWidget()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #ddd;")
        layout.addWidget(separator)
        
        # Information
        info_text = """
        <p style="line-height: 1.6;">
        <b>Company:</b> INVENIA SYSTEMS<br>
        <b>Website:</b> <a href="https://inveniasystems.com/">https://inveniasystems.com/</a><br>
        <b>Phone:</b> +91 33659 81805
        </p>
        <p style="line-height: 1.6; margin-top: 10px;">
        A modern PyQt6 application for syncing biometric attendance data 
        from ZKT devices to ERPNext.
        </p>
        """
        info_label = QLabel(info_text)
        info_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        info_label.setWordWrap(True)
        info_label.setOpenExternalLinks(True)
        info_label.setStyleSheet("""
            QLabel {
                background-color: transparent;
                padding: 10px;
            }
            QLabel a {
                color: #186f74;
                text-decoration: none;
            }
            QLabel a:hover {
                text-decoration: underline;
            }
        """)
        layout.addWidget(info_label)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #186f74;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 10px 30px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #155a5f;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignCenter)
        
        dialog.exec()
    
    def _restore_window_geometry(self):
        """Restore window geometry (size and position) from database or set default based on screen size."""
        # Try to restore saved geometry (includes both size and position)
        saved_geometry = self.db.get_config('window_geometry')
        saved_state = self.db.get_config('window_state')
        
        if saved_geometry:
            try:
                geometry_bytes = QByteArray.fromBase64(saved_geometry.encode())
                if self.restoreGeometry(geometry_bytes):
                    # Geometry restored successfully (includes size and position)
                    # If we have a saved maximized state, restore it
                    if saved_state:
                        state_bytes = QByteArray.fromBase64(saved_state.encode())
                        self.restoreState(state_bytes)
                    return
            except Exception as e:
                print(f"Failed to restore geometry: {e}")
                pass  # If restore fails, use default
        
        # No saved geometry or restore failed - set default based on screen size
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            # Default to 80% of screen width and height, but at least minimum size
            default_width = max(900, int(screen_geometry.width() * 0.8))
            default_height = max(600, int(screen_geometry.height() * 0.8))
            
            # Center the window on screen
            x = screen_geometry.x() + (screen_geometry.width() - default_width) // 2
            y = screen_geometry.y() + (screen_geometry.height() - default_height) // 2
            
            # Use setGeometry to set both position and size
            self.setGeometry(x, y, default_width, default_height)
        else:
            # Fallback if no screen available
            self.resize(900, 600)
    
    def _setup_geometry_saving(self):
        """Setup signals to save window geometry when it changes."""
        # Save geometry when window is resized or moved
        self._geometry_timer = QTimer()
        self._geometry_timer.setSingleShot(True)
        self._geometry_timer.timeout.connect(self._save_window_geometry)
        
        # Connect to resize and move events via event filter
        self.installEventFilter(self)
    
    def eventFilter(self, obj, event):
        """Event filter to detect window geometry changes."""
        if obj == self:
            if event.type() == QEvent.Type.Resize:
                # Handle responsive sidebar collapse/expand
                self._handle_responsive_sidebar()
                # Debounce saves - wait 500ms after last change
                self._geometry_timer.stop()
                self._geometry_timer.start(500)
                # Update attendance page layout if it exists
                if hasattr(self, 'attendance_page_layout'):
                    self._update_attendance_layout()
        elif hasattr(obj, 'layout') and hasattr(self, 'attendance_page_layout') and obj.layout() == self.attendance_page_layout:
            # Handle resize events for attendance page widget
            if event.type() == QEvent.Type.Resize:
                self._update_attendance_layout()
            elif event.type() in (QEvent.Type.Move, QEvent.Type.WindowStateChange):
                # Debounce saves - wait 500ms after last change
                self._geometry_timer.stop()
                self._geometry_timer.start(500)
        return super().eventFilter(obj, event)
    
    def _handle_responsive_sidebar(self):
        """Handle sidebar collapse/expand based on window width."""
        window_width = self.width()
        if window_width <= 600:
            # Collapse: show only icons
            self._collapse_sidebar()
        else:
            # Expand: show icons and text
            self._expand_sidebar()
    
    def _collapse_sidebar(self):
        """Collapse sidebar to show only icons."""
        if self._sidebar_collapsed:
            return  # Already collapsed
        
        self._sidebar_collapsed = True
        
        # Set left panel width to icon-only width
        self.left_container.setFixedWidth(60)  # Increased from 80 to 130 (80 + 50)
        # Adjust container layout margins to match top and side padding in icon-only mode
        if hasattr(self.sidebar, 'container'):
            container_layout = self.sidebar.container.layout()
            if container_layout:
                # Ensure top padding matches side padding (both 8px) - no extra spacing needed
                container_layout.setContentsMargins(8, 8, 8, 15)  # Left, Top, Right, Bottom
                # Remove spacing after brand card (index 1) if it exists
                if container_layout.count() > 1:
                    item = container_layout.itemAt(1)
                    if item and item.spacerItem():
                        container_layout.removeItem(item)
        # Hide brand card, logo, and app name completely in icon-only mode
        if hasattr(self.sidebar, 'brand_card'):
            self.sidebar.brand_card.setVisible(False)
        if hasattr(self.sidebar, 'app_name_label'):
            self.sidebar.app_name_label.setVisible(False)
        if hasattr(self.sidebar, 'brand_logo') and self.sidebar.brand_logo:
            self.sidebar.brand_logo.setVisible(False)
        # Hide text in navigation items and adjust layout
        for nav_item in self.sidebar.nav_items.values():
            if hasattr(nav_item, '_text_label'):
                nav_item._text_label.setVisible(False)
            # Remove stretch and adjust margins to center icon
            if hasattr(nav_item, '_btn_layout') and hasattr(nav_item, '_stretch_item'):
                nav_item._btn_layout.removeItem(nav_item._stretch_item)
                # Remove horizontal margins completely to center icon
                nav_item._btn_layout.setContentsMargins(0, 8, 0, 8)
                nav_item._btn_layout.setSpacing(0)  # Remove spacing between icon and text (text is hidden)
                # Find and expand icon label to fill available space
                for i in range(nav_item._btn_layout.count()):
                    item = nav_item._btn_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        obj_name = widget.objectName() if hasattr(widget, 'objectName') else ''
                        if 'navIcon' in obj_name:
                            # Make icon label expand to fill space and center its content
                            nav_item._btn_layout.setStretchFactor(widget, 1)
                            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
                            break
                # Center the entire layout content
                nav_item._btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Change bottom buttons to vertical layout
        if hasattr(self.sidebar, 'bottom_container') and hasattr(self.sidebar, 'settings_btn') and hasattr(self.sidebar, 'about_btn'):
            self._switch_bottom_layout(vertical=True)
    
    def _expand_sidebar(self):
        """Expand sidebar to show icons and text."""
        if not self._sidebar_collapsed:
            return  # Already expanded
        
        self._sidebar_collapsed = False
        
        # Set left panel width to full width
        self.left_container.setFixedWidth(220)
        # Restore brand card, logo, and app name
        if hasattr(self.sidebar, 'brand_card'):
            self.sidebar.brand_card.setVisible(True)
            # Restore the card background
            self.sidebar.brand_card.setStyleSheet("""
                QWidget#brandCard {
                    background-color: #f3ffff;
                    border-radius: 8px;
                }
            """)
            # Restore padding to brand card layout
            brand_card_layout = self.sidebar.brand_card.layout()
            if brand_card_layout:
                brand_card_layout.setContentsMargins(8, 8, 8, 8)  # Restore reduced padding
        if hasattr(self.sidebar, 'app_name_label'):
            self.sidebar.app_name_label.setVisible(True)
        if hasattr(self.sidebar, 'brand_logo') and self.sidebar.brand_logo:
            self.sidebar.brand_logo.setVisible(True)
        # Show text in navigation items and restore layout
        for nav_item in self.sidebar.nav_items.values():
            if hasattr(nav_item, '_text_label'):
                nav_item._text_label.setVisible(True)
            # Restore stretch and reset alignment
            if hasattr(nav_item, '_btn_layout') and hasattr(nav_item, '_stretch_item'):
                # Check if stretch is already added
                if nav_item._btn_layout.indexOf(nav_item._stretch_item) == -1:
                    nav_item._btn_layout.addItem(nav_item._stretch_item)
                # Restore original margins and spacing
                nav_item._btn_layout.setContentsMargins(12, 8, 12, 8)
                nav_item._btn_layout.setSpacing(10)  # Restore spacing between icon and text
                # Remove stretch factor from icon label
                for i in range(nav_item._btn_layout.count()):
                    item = nav_item._btn_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        obj_name = widget.objectName() if hasattr(widget, 'objectName') else ''
                        if 'navIcon' in obj_name:
                            nav_item._btn_layout.setStretchFactor(widget, 0)
                            break
                nav_item._btn_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # Change bottom buttons back to horizontal layout
        if hasattr(self.sidebar, 'bottom_container') and hasattr(self.sidebar, 'settings_btn') and hasattr(self.sidebar, 'about_btn'):
            self._switch_bottom_layout(vertical=False)
    
    def _switch_bottom_layout(self, vertical: bool):
        """Switch bottom buttons layout between horizontal and vertical."""
        if not hasattr(self.sidebar, 'bottom_container'):
            return
        
        # Store button references
        settings_btn = self.sidebar.settings_btn
        about_btn = self.sidebar.about_btn
        
        # Get current layout
        old_layout = self.sidebar.bottom_container.layout()
        
        # Check if we need to change
        if vertical and isinstance(old_layout, QVBoxLayout):
            return  # Already vertical
        if not vertical and isinstance(old_layout, QHBoxLayout):
            return  # Already horizontal
        
        # Instead of replacing layout, recreate the container widget
        # This is safer than trying to replace layouts
        container_parent = self.sidebar.bottom_container.parent()
        if container_parent:
            parent_layout = container_parent.layout()
            if parent_layout:
                # Find and remove old container from parent layout
                for i in range(parent_layout.count()):
                    item = parent_layout.itemAt(i)
                    if item and item.widget() == self.sidebar.bottom_container:
                        parent_layout.removeWidget(self.sidebar.bottom_container)
                        break
                
                # Delete old container
                self.sidebar.bottom_container.setParent(None)
                self.sidebar.bottom_container.deleteLater()
                
                # Create new container with appropriate layout
                self.sidebar.bottom_container = QWidget()
                if vertical:
                    self.sidebar.bottom_row = QVBoxLayout(self.sidebar.bottom_container)
                else:
                    self.sidebar.bottom_row = QHBoxLayout(self.sidebar.bottom_container)
                
                self.sidebar.bottom_row.setContentsMargins(0, 0, 0, 0)
                self.sidebar.bottom_row.setSpacing(8)
                # In vertical mode: about on top, settings below
                self.sidebar.bottom_row.addWidget(about_btn)
                self.sidebar.bottom_row.addWidget(settings_btn)
                
                # Add new container back to parent layout
                parent_layout.addWidget(self.sidebar.bottom_container)
    
    def _save_window_geometry(self):
        """Save current window geometry (size and position) and state to database."""
        # Only save if window is not minimized
        if not self.isMinimized():
            # Save geometry (includes both size and position)
            geometry_bytes = self.saveGeometry()
            if geometry_bytes:
                geometry_base64 = geometry_bytes.toBase64().data().decode()
                self.db.set_config('window_geometry', geometry_base64)
            
            # Save state (maximized, minimized, etc.)
            state_bytes = self.saveState()
            if state_bytes:
                state_base64 = state_bytes.toBase64().data().decode()
                self.db.set_config('window_state', state_base64)
    
    def closeEvent(self, event):
        """Override close event to save geometry before closing."""
        # Save geometry before closing
        self._save_window_geometry()
        # Call parent closeEvent (which may be overridden in main.py)
        super().closeEvent(event)
    
    def _on_settings_saved(self):
        """Handle settings saved."""
        # Refresh data after settings are saved
        self._refresh_data()
        # Update card colors and content theme if theme changed
        self._update_cards_colors()
        self._update_content_theme()
    
    def _update_cards_colors(self):
        """Update card colors based on current theme."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        # Update status card
        if hasattr(self, 'status_card'):
            self.status_card.setStyleSheet(f"""
                QWidget#statusCard {{
                    background-color: {colors['card_status_bg']};
                    border: 1px solid {colors['card_status_border']};
                    border-radius: 12px;
                }}
                QWidget#statusCard QLabel {{
                    background-color: transparent;
                    color: {colors['text_primary']};
                }}
                QWidget#statusCard QPushButton {{
                    background-color: {colors['card_status_button']};
                    border: 1px solid {colors['card_status_border']};
                    border-radius: 4px;
                    padding: 8px;
                    color: {colors['text_primary']};
                }}
                QWidget#statusCard QPushButton:hover {{
                    background-color: {colors['card_status_button_hover']};
                }}
            """)
        
        # Update auto sync card
        if hasattr(self, 'auto_sync_card'):
            self.auto_sync_card.setStyleSheet(f"""
                QWidget#autoSyncCard {{
                    background-color: {colors['card_sync_bg']};
                    border: 1px solid {colors['card_sync_border']};
                    border-radius: 12px;
                }}
                QWidget#autoSyncCard QLabel {{
                    background-color: transparent;
                    color: {colors['text_primary']};
                }}
                QWidget#autoSyncCard QPushButton {{
                    background-color: {colors['card_sync_button']};
                    border: 1px solid {colors['card_sync_border']};
                    border-radius: 4px;
                    padding: 8px;
                    color: {colors['text_primary']};
                }}
                QWidget#autoSyncCard QPushButton:hover {{
                    background-color: {colors['card_sync_button_hover']};
                }}
            """)
        
        # Update sidebar brand card
        if hasattr(self, 'sidebar') and hasattr(self.sidebar, '_update_brand_card_style'):
            self.sidebar._update_brand_card_style()
        
        # Update content area theme
        self._update_content_theme()
    
    def _update_content_theme(self):
        """Update content area and all pages with theme colors."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        # Update content area background
        if hasattr(self, 'content_area_widget'):
            self.content_area_widget.setStyleSheet(f"""
                QWidget#contentArea {{
                    background-color: {colors['background']};
                    border-radius: 12px;
                }}
            """)
        
        # Update content stack and all pages
        if hasattr(self, 'content_stack'):
            self.content_stack.setStyleSheet(f"""
                QStackedWidget {{
                    background-color: {colors['background']};
                }}
            """)
            
            # Apply to all pages in the stack
            for i in range(self.content_stack.count()):
                page = self.content_stack.widget(i)
                if page:
                    page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                    page.setStyleSheet(f"""
                        QWidget {{
                            background-color: {colors['background']};
                            color: {colors['text_primary']};
                        }}
                        QLabel[class="heading"] {{
                            color: {colors['text_primary']};
                            font-size: 18px;
                            font-weight: 600;
                        }}
                    """)
        
        # Update sidebar container
        if hasattr(self, 'sidebar') and hasattr(self.sidebar, 'container'):
            self.sidebar.container.setStyleSheet(f"""
                QWidget#sidebarContainer {{
                    background-color: {colors['surface_light']};
                    border: 1px solid {colors['border']};
                    border-radius: 12px;
                }}
            """)
    
    def _setup_timers(self):
        """Setup refresh timers."""
        # Refresh data every 1 hour (employees don't change frequently)
        # Attendance and sync status are updated by background service
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self._refresh_data)
        self.refresh_timer.start(3600000)  # 1 hour (3600 seconds)
        
        # Refresh health every 30 seconds
        self.health_timer = QTimer()
        self.health_timer.timeout.connect(self._refresh_health)
        self.health_timer.start(30000)  # 30 seconds
    
    def _initial_refresh(self):
        """Initial data refresh after window is shown (non-blocking)."""
        # Update display from cached database data first (instant)
        self._update_employee_display()
        self._refresh_attendance()
        self._refresh_sync_status()
        
        # Then trigger async refresh from devices in background
        self._refresh_employees()
        
        # Trigger async health check
        if hasattr(self, 'status_card'):
            self.status_card.refresh()
    
    def _refresh_data(self):
        """Refresh all data displays."""
        # Only refresh employees periodically (they don't change often)
        # Attendance and sync status are updated by background service in real-time
        self._refresh_employees()
        # Refresh attendance and sync status from database (no device connection needed)
        self._refresh_attendance()
        self._refresh_sync_status()
        self._refresh_health()
        if hasattr(self, 'status_card'):
            self.status_card.update_status()
    
    def _refresh_employees(self):
        """Refresh employees from devices (async) and display."""
        if hasattr(self, '_refresh_thread') and self._refresh_thread and self._refresh_thread.isRunning():
            return  # Already refreshing
        
        # Show loading state
        self.employee_table.setRowCount(1)
        self.employee_table.setItem(0, 0, QTableWidgetItem("Loading..."))
        self.employee_table.setItem(0, 1, QTableWidgetItem(""))
        self.employee_table.setItem(0, 2, QTableWidgetItem(""))
        self.employee_table.setItem(0, 3, QTableWidgetItem(""))
        
        # Create worker and thread
        self._refresh_thread = QThread()
        self._refresh_worker = DataRefreshWorker(self.db, self.device_manager)
        self._refresh_worker.moveToThread(self._refresh_thread)
        
        # Connect signals
        self._refresh_thread.started.connect(self._refresh_worker.fetch_employees)
        self._refresh_worker.employees_fetched.connect(self._on_employees_fetched)
        self._refresh_worker.progress.connect(lambda msg: print(f"Refresh: {msg}"))
        self._refresh_worker.finished.connect(self._on_refresh_complete)
        
        # Start thread
        self._refresh_thread.start()
    
    def _on_employees_fetched(self, employees: list):
        """Handle employees fetched from devices."""
        # Update display from database (includes any previously saved data)
        self._update_employee_display()
    
    def _on_refresh_complete(self):
        """Handle refresh completion."""
        if hasattr(self, '_refresh_thread') and self._refresh_thread:
            self._refresh_thread.quit()
            self._refresh_thread.wait()
            self._refresh_thread = None
            self._refresh_worker = None
    
    def _update_employee_display(self):
        """Update employee table display from database."""
        employees = self.db.get_employees()
        self.employee_table.setRowCount(len(employees))
        
        for row, emp in enumerate(employees):
            # Name
            self.employee_table.setItem(row, 0, QTableWidgetItem(emp.get('name', 'N/A')))
            # User ID
            self.employee_table.setItem(row, 1, QTableWidgetItem(str(emp.get('user_id', ''))))
            # Device
            self.employee_table.setItem(row, 2, QTableWidgetItem(emp.get('device_id', '')))
            # Last Seen
            last_seen = emp.get('last_seen')
            if last_seen:
                try:
                    if isinstance(last_seen, str):
                        dt = datetime.fromisoformat(last_seen)
                    else:
                        dt = last_seen
                    self.employee_table.setItem(row, 3, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.employee_table.setItem(row, 3, QTableWidgetItem(str(last_seen)))
            else:
                self.employee_table.setItem(row, 3, QTableWidgetItem("Never"))
            
            # Sync checkbox
            sync_checkbox = QCheckBox()
            sync_enabled = emp.get('sync_enabled', 1) != 0
            sync_checkbox.setChecked(sync_enabled)
            sync_checkbox.setToolTip("Enable/disable syncing this employee to ERPNext")
            # Store user_id and device_id for the callback (use default args to avoid closure issues)
            user_id = str(emp.get('user_id', ''))
            device_id = str(emp.get('device_id', ''))
            # Create a lambda with default arguments to capture the values correctly
            def make_handler(uid, did):
                return lambda state: self._on_sync_enabled_changed(uid, did, state == Qt.CheckState.Checked.value)
            sync_checkbox.stateChanged.connect(make_handler(user_id, device_id))
            # Center the checkbox in the cell
            sync_checkbox.setStyleSheet("margin-left:50%; margin-right:50%;")
            self.employee_table.setCellWidget(row, 4, sync_checkbox)
        
        # Resize columns to fit content
        self.employee_table.resizeColumnsToContents()
    
    def _on_sync_enabled_changed(self, user_id: str, device_id: str, enabled: bool):
        """Handle sync enabled checkbox change."""
        self.db.update_employee_sync_enabled(user_id, device_id, enabled)
    
    def _get_attendance_date_range(self):
        """Get start and end dates based on selected range for attendance page."""
        if not hasattr(self, 'attendance_range_combo'):
            # Fallback to last 7 days if combo not initialized
            today = datetime.now().date()
            return today - timedelta(days=6), today
        
        range_type = self.attendance_range_combo.currentData()
        today = datetime.now().date()
        
        if range_type == "present":
            # Current month - include today
            start_date = datetime(today.year, today.month, 1).date()
            end_date = today  # Today is included
        elif range_type == "last":
            # Last month
            first_day_this_month = datetime(today.year, today.month, 1)
            last_day_last_month = first_day_this_month - timedelta(days=1)
            start_date = datetime(last_day_last_month.year, last_day_last_month.month, 1).date()
            end_date = last_day_last_month.date()
        else:  # custom
            start_qdate = self.attendance_start_date_edit.date()
            end_qdate = self.attendance_end_date_edit.date()
            start_date = datetime(start_qdate.year(), start_qdate.month(), start_qdate.day()).date()
            end_date = datetime(end_qdate.year(), end_qdate.month(), end_qdate.day()).date()
        
        return start_date, end_date
    
    def _update_attendance_layout(self):
        """Update attendance page layout based on widget width - move controls below title when width < 500px."""
        if not hasattr(self, 'attendance_title_label') or not hasattr(self, 'attendance_controls_container'):
            return
        
        # Find the attendance page widget
        attendance_widget = None
        for i in range(self.content_stack.count()):
            widget = self.content_stack.widget(i)
            if widget and hasattr(widget, 'layout') and widget.layout() == self.attendance_page_layout:
                attendance_widget = widget
                break
        
        if not attendance_widget:
            return
        
        width = attendance_widget.width()
        
        # Find current positions of title and controls
        title_index = -1
        controls_index = -1
        header_widget = None
        header_index = -1
        
        for i in range(self.attendance_page_layout.count()):
            item = self.attendance_page_layout.itemAt(i)
            if item:
                widget_item = item.widget()
                if widget_item == self.attendance_title_label:
                    title_index = i
                elif widget_item == self.attendance_controls_container:
                    controls_index = i
                elif widget_item and hasattr(widget_item, 'objectName') and widget_item.objectName() == 'attendanceHeaderWidget':
                    header_widget = widget_item
                    header_index = i
        
        # Handle export button position (move to detail view row when width < 600px)
        export_in_controls = False
        export_in_detail = False
        
        # Check if export button is in controls container
        for i in range(self.attendance_controls_layout.count()):
            item = self.attendance_controls_layout.itemAt(i)
            if item and item.widget() == self.attendance_export_btn:
                export_in_controls = True
                break
        
        # Check if export button is in detail view container
        for i in range(self.attendance_detail_view_layout.count()):
            item = self.attendance_detail_view_layout.itemAt(i)
            if item and item.widget() == self.attendance_export_btn:
                export_in_detail = True
                break
        
        if width < 600:
            # Move export button to detail view row (right-aligned)
            if export_in_controls:
                self.attendance_controls_layout.removeWidget(self.attendance_export_btn)
                # Ensure stretch exists, then add button after it for right alignment
                # Check if stretch already exists
                has_stretch = False
                for i in range(self.attendance_detail_view_layout.count()):
                    item = self.attendance_detail_view_layout.itemAt(i)
                    if item and item.spacerItem():
                        has_stretch = True
                        break
                
                # If no stretch, add one first
                if not has_stretch:
                    self.attendance_detail_view_layout.addStretch()
                
                # Add export button after stretch (will be right-aligned)
                self.attendance_detail_view_layout.addWidget(self.attendance_export_btn)
        else:
            # Move export button back to controls container
            if export_in_detail:
                self.attendance_detail_view_layout.removeWidget(self.attendance_export_btn)
                self.attendance_controls_layout.addWidget(self.attendance_export_btn)
        
        if width < 500:
            # Narrow layout: title first, then controls below
            # Remove header widget if it exists
            if header_widget:
                header_layout = header_widget.layout()
                if header_layout:
                    # Extract title and controls from header
                    for i in range(header_layout.count()):
                        item = header_layout.itemAt(i)
                        if item and item.widget():
                            w = item.widget()
                            if w == self.attendance_title_label or w == self.attendance_controls_container:
                                header_layout.removeWidget(w)
                self.attendance_page_layout.removeWidget(header_widget)
                header_widget.deleteLater()
            
            # Ensure title is first
            if title_index != 0:
                if title_index > 0:
                    self.attendance_page_layout.removeWidget(self.attendance_title_label)
                self.attendance_page_layout.insertWidget(0, self.attendance_title_label)
            
            # Ensure controls are second (right after title)
            if controls_index != 1:
                if controls_index > 0:
                    self.attendance_page_layout.removeWidget(self.attendance_controls_container)
                self.attendance_page_layout.insertWidget(1, self.attendance_controls_container)
        else:
            # Wide layout: create horizontal header with title and controls side by side
            if not header_widget:
                # Create header widget
                header_widget = QWidget()
                header_widget.setObjectName('attendanceHeaderWidget')
                header_layout = QHBoxLayout(header_widget)
                header_layout.setContentsMargins(0, 0, 0, 0)
                header_layout.addWidget(self.attendance_title_label)
                header_layout.addStretch()
                header_layout.addWidget(self.attendance_controls_container)
                
                # Remove title and controls from main layout if they're there
                if title_index >= 0:
                    self.attendance_page_layout.removeWidget(self.attendance_title_label)
                if controls_index >= 0:
                    self.attendance_page_layout.removeWidget(self.attendance_controls_container)
                
                # Insert header at position 0
                self.attendance_page_layout.insertWidget(0, header_widget)
            else:
                # Header already exists, ensure title and controls are in it
                header_layout = header_widget.layout()
                if header_layout:
                    # Check if title and controls are already in header
                    title_in_header = False
                    controls_in_header = False
                    for i in range(header_layout.count()):
                        item = header_layout.itemAt(i)
                        if item and item.widget():
                            if item.widget() == self.attendance_title_label:
                                title_in_header = True
                            elif item.widget() == self.attendance_controls_container:
                                controls_in_header = True
                    
                    if not title_in_header:
                        if title_index >= 0:
                            self.attendance_page_layout.removeWidget(self.attendance_title_label)
                        header_layout.insertWidget(0, self.attendance_title_label)
                    
                    if not controls_in_header:
                        if controls_index >= 0:
                            self.attendance_page_layout.removeWidget(self.attendance_controls_container)
                        header_layout.addWidget(self.attendance_controls_container)
    
    def _on_attendance_range_changed(self, index):
        """Handle attendance date range selection change."""
        range_type = self.attendance_range_combo.currentData()
        
        # Save selected range type
        self.db.set_config('attendance_page_range', range_type)
        
        if range_type == "custom":
            self.attendance_start_date_edit.setVisible(True)
            self.attendance_date_separator.setVisible(True)
            self.attendance_end_date_edit.setVisible(True)
        else:
            self.attendance_start_date_edit.setVisible(False)
            self.attendance_date_separator.setVisible(False)
            self.attendance_end_date_edit.setVisible(False)
        
        self._refresh_attendance()
    
    def _on_attendance_custom_date_changed(self):
        """Handle custom date range change for attendance page."""
        if self.attendance_range_combo.currentData() == "custom":
            # Save custom date range
            start_date = self.attendance_start_date_edit.date()
            end_date = self.attendance_end_date_edit.date()
            self.db.set_config('attendance_page_start_date', start_date.toString('yyyy-MM-dd'))
            self.db.set_config('attendance_page_end_date', end_date.toString('yyyy-MM-dd'))
            self._refresh_attendance()
    
    def _on_attendance_detail_view_changed(self, state):
        """Handle detail view checkbox change."""
        detail_view_enabled = state == Qt.CheckState.Checked.value
        self.db.set_config('attendance_detail_view', 'true' if detail_view_enabled else 'false')
        self._refresh_attendance()
    
    def _export_attendance_to_excel(self):
        """Export attendance data to Excel file."""
        try:
            # Get file path from user
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export Attendance Data",
                f"attendance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)"
            )
            
            if not file_path:
                return  # User cancelled
            
            # Ensure .xlsx extension
            if not file_path.endswith('.xlsx'):
                file_path += '.xlsx'
            
            # Get attendance data
            employees = self.db.get_employees()
            start_date, end_date = self._get_attendance_date_range()
            num_days = (end_date - start_date).days + 1
            
            # Get unique employees - use user_id only (matching attendance page)
            employee_map = {}
            for emp in employees:
                user_id = str(emp.get('user_id', ''))
                if user_id and user_id not in employee_map:
                    employee_map[user_id] = emp
            
            # Check if detail view is enabled
            detail_view = hasattr(self, 'attendance_detail_view_checkbox') and self.attendance_detail_view_checkbox.isChecked()
            
            # Try to use openpyxl, fallback to csv if not available
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, Alignment, PatternFill
                from openpyxl.utils import get_column_letter
                
                wb = Workbook()
                ws = wb.active
                ws.title = "Attendance"
                
                # Header row
                headers = ["Employee", "User ID", "Device ID"]
                current_date = start_date
                if detail_view:
                    for i in range(num_days):
                        date_str = current_date.strftime("%m/%d %a")
                        headers.append(f"{date_str} - In")
                        headers.append(f"{date_str} - Out")
                        current_date += timedelta(days=1)
                else:
                    for i in range(num_days):
                        headers.append(current_date.strftime("%m/%d %a"))
                        current_date += timedelta(days=1)
                
                # Write headers
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.font = Font(bold=True)
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                    cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                    cell.font = Font(bold=True, color="FFFFFF")
                
                # Get all attendance logs for the entire date range once (matches attendance page)
                all_attendance_logs = self.db.get_attendance_logs(
                    start_date=datetime.combine(start_date, datetime.min.time()),
                    end_date=datetime.combine(end_date, datetime.max.time()),
                    sync_status='success'
                )
                
                # Group logs by date and user_id (matching attendance page logic)
                logs_by_date_user = {}
                for log in all_attendance_logs:
                    try:
                        log_timestamp = log.get('timestamp')
                        if not log_timestamp:
                            continue
                            
                        if isinstance(log_timestamp, str):
                            try:
                                log_dt = datetime.fromisoformat(log_timestamp)
                            except:
                                try:
                                    log_dt = datetime.fromisoformat(log_timestamp.replace('Z', '+00:00'))
                                except:
                                    log_dt = datetime.strptime(log_timestamp, '%Y-%m-%d %H:%M:%S')
                        else:
                            log_dt = log_timestamp if isinstance(log_timestamp, datetime) else datetime.fromtimestamp(log_timestamp)
                        
                        log_date = log_dt.date()
                        log_user_id = str(log.get('user_id', ''))
                        
                        if not log_user_id:
                            continue
                        
                        if log_date not in logs_by_date_user:
                            logs_by_date_user[log_date] = {}
                        if log_user_id not in logs_by_date_user[log_date]:
                            logs_by_date_user[log_date][log_user_id] = []
                        
                        logs_by_date_user[log_date][log_user_id].append(log)
                    except Exception:
                        continue
                
                # Write data
                for row_idx, (user_id_str, emp) in enumerate(employee_map.items(), 2):
                    name = emp.get('name', 'N/A')
                    if not name or name == '':
                        name = f"User {user_id_str}"
                    
                    ws.cell(row=row_idx, column=1, value=name)
                    ws.cell(row=row_idx, column=2, value=user_id_str)
                    ws.cell(row=row_idx, column=3, value=emp.get('device_id', ''))
                    
                    current_date = start_date
                    for day_idx in range(num_days):
                        # Get logs for this user and date from pre-grouped data
                        logs = logs_by_date_user.get(current_date, {}).get(user_id_str, [])
                        
                        if detail_view:
                            # Detail view: Show all In times and Out times
                            in_times = []
                            out_times = []
                            
                            if logs:
                                for log in logs:
                                    punch = log.get('punch')
                                    timestamp = log.get('timestamp')
                                    if not timestamp:
                                        continue
                                    
                                    try:
                                        if isinstance(timestamp, str):
                                            try:
                                                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                                            except:
                                                try:
                                                    dt = datetime.fromisoformat(timestamp)
                                                except:
                                                    dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                                        else:
                                            dt = timestamp if isinstance(timestamp, datetime) else datetime.fromtimestamp(timestamp)
                                        
                                        if punch in [0, 4]:  # Check-in
                                            in_times.append(dt)
                                        elif punch in [1, 5]:  # Check-out
                                            out_times.append(dt)
                                    except Exception:
                                        continue
                            
                            # In time column
                            in_col = day_idx * 2 + 4  # After Employee, User ID, Device ID
                            if in_times:
                                in_str = ", ".join([t.strftime("%H:%M") for t in in_times])
                            else:
                                in_str = "-"
                            ws.cell(row=row_idx, column=in_col, value=in_str)
                            
                            # Out time column
                            out_col = day_idx * 2 + 5
                            if out_times:
                                out_str = ", ".join([t.strftime("%H:%M") for t in out_times])
                            else:
                                out_str = "-"
                            ws.cell(row=row_idx, column=out_col, value=out_str)
                        else:
                            # Simple view: Show status
                            col = day_idx + 4  # After Employee, User ID, Device ID
                            if logs:
                                check_ins = sum(1 for log in logs if log.get('punch') in [0, 4])
                                check_outs = sum(1 for log in logs if log.get('punch') in [1, 5])
                                
                                if check_ins > 0 and check_outs > 0:
                                    status = "Present"
                                elif check_ins > 0:
                                    status = "In Only"
                                else:
                                    status = "?"
                            else:
                                today = datetime.now().date()
                                if current_date == today:
                                    status = "-"
                                else:
                                    status = "Absent"
                            
                            ws.cell(row=row_idx, column=col, value=status)
                        
                        current_date += timedelta(days=1)
                
                # Auto-adjust column widths
                for col in range(1, len(headers) + 1):
                    column_letter = get_column_letter(col)
                    max_length = 0
                    for row in ws[column_letter]:
                        try:
                            if len(str(row.value)) > max_length:
                                max_length = len(str(row.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width
                
                # Save file
                wb.save(file_path)
                
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Attendance data exported successfully to:\n{file_path}"
                )
                
            except ImportError:
                # Fallback: Export as CSV
                import csv
                file_path_csv = file_path.replace('.xlsx', '.csv')
                
                with open(file_path_csv, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    # Write headers
                    headers = ["Employee", "User ID", "Device ID"]
                    current_date = start_date
                    if detail_view:
                        for i in range(num_days):
                            date_str = current_date.strftime("%m/%d %a")
                            headers.append(f"{date_str} - In")
                            headers.append(f"{date_str} - Out")
                            current_date += timedelta(days=1)
                    else:
                        for i in range(num_days):
                            headers.append(current_date.strftime("%m/%d %a"))
                            current_date += timedelta(days=1)
                    
                    writer.writerow(headers)
                    
                    # Get all attendance logs for the entire date range once
                    all_attendance_logs = self.db.get_attendance_logs(
                        start_date=datetime.combine(start_date, datetime.min.time()),
                        end_date=datetime.combine(end_date, datetime.max.time()),
                        sync_status='success'
                    )
                    
                    # Group logs by date and user_id
                    logs_by_date_user = {}
                    for log in all_attendance_logs:
                        try:
                            log_timestamp = log.get('timestamp')
                            if not log_timestamp:
                                continue
                                
                            if isinstance(log_timestamp, str):
                                try:
                                    log_dt = datetime.fromisoformat(log_timestamp)
                                except:
                                    try:
                                        log_dt = datetime.fromisoformat(log_timestamp.replace('Z', '+00:00'))
                                    except:
                                        log_dt = datetime.strptime(log_timestamp, '%Y-%m-%d %H:%M:%S')
                            else:
                                log_dt = log_timestamp if isinstance(log_timestamp, datetime) else datetime.fromtimestamp(log_timestamp)
                            
                            log_date = log_dt.date()
                            log_user_id = str(log.get('user_id', ''))
                            
                            if not log_user_id:
                                continue
                            
                            if log_date not in logs_by_date_user:
                                logs_by_date_user[log_date] = {}
                            if log_user_id not in logs_by_date_user[log_date]:
                                logs_by_date_user[log_date][log_user_id] = []
                            
                            logs_by_date_user[log_date][log_user_id].append(log)
                        except Exception:
                            continue
                    
                    # Write data
                    for user_id_str, emp in employee_map.items():
                        name = emp.get('name', 'N/A')
                        if not name or name == '':
                            name = f"User {user_id_str}"
                        
                        row = [name, user_id_str, emp.get('device_id', '')]
                        
                        current_date = start_date
                        for day_idx in range(num_days):
                            # Get logs for this user and date from pre-grouped data
                            logs = logs_by_date_user.get(current_date, {}).get(user_id_str, [])
                            
                            if detail_view:
                                in_times = []
                                out_times = []
                                
                                if logs:
                                    for log in logs:
                                        punch = log.get('punch')
                                        timestamp = log.get('timestamp')
                                        if not timestamp:
                                            continue
                                        
                                        try:
                                            if isinstance(timestamp, str):
                                                try:
                                                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                                                except:
                                                    try:
                                                        dt = datetime.fromisoformat(timestamp)
                                                    except:
                                                        dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                                            else:
                                                dt = timestamp if isinstance(timestamp, datetime) else datetime.fromtimestamp(timestamp)
                                            
                                            if punch in [0, 4]:
                                                in_times.append(dt)
                                            elif punch in [1, 5]:
                                                out_times.append(dt)
                                        except Exception:
                                            continue
                                
                                # Sort times chronologically
                                in_times.sort()
                                out_times.sort()
                                
                                row.append(", ".join([t.strftime("%H:%M") for t in in_times]) if in_times else "-")
                                row.append(", ".join([t.strftime("%H:%M") for t in out_times]) if out_times else "-")
                            else:
                                if logs:
                                    check_ins = sum(1 for log in logs if log.get('punch') in [0, 4])
                                    check_outs = sum(1 for log in logs if log.get('punch') in [1, 5])
                                    
                                    if check_ins > 0 and check_outs > 0:
                                        status = "Present"
                                    elif check_ins > 0:
                                        status = "In Only"
                                    else:
                                        status = "?"
                                else:
                                    today = datetime.now().date()
                                    status = "-" if current_date == today else "Absent"
                                
                                row.append(status)
                            
                            current_date += timedelta(days=1)
                        
                        writer.writerow(row)
                
                QMessageBox.information(
                    self,
                    "Export Successful",
                    f"Attendance data exported as CSV to:\n{file_path_csv}\n\nNote: Install openpyxl for Excel format support."
                )
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "Export Failed",
                f"Failed to export attendance data:\n{str(e)}"
            )
    
    def _refresh_attendance(self):
        """
        Refresh attendance status for selected date range.
        
        Note: This method reads attendance data from the database only.
        It does not fetch data directly from devices. Data must be synced
        from devices to the database first (via sync service).
        """
        if not hasattr(self, 'attendance_table'):
            return
        
        # Get employees from database
        employees = self.db.get_employees()
        start_date, end_date = self._get_attendance_date_range()
        
        # Calculate number of days
        num_days = (end_date - start_date).days + 1
        
        # Get unique employees - use user_id as key (not device_id) to match overview chart
        # Overview chart groups by user_id only, not device_id
        employee_map = {}
        for emp in employees:
            user_id = str(emp.get('user_id', ''))
            # Use user_id as key (overview chart doesn't use device_id for grouping)
            if user_id and user_id not in employee_map:
                employee_map[user_id] = emp
        
        # Check if detail view is enabled
        detail_view = hasattr(self, 'attendance_detail_view_checkbox') and self.attendance_detail_view_checkbox.isChecked()
        
        # Set up table columns
        if detail_view:
            # Detail view: Employee + (In time + Out time) for each day
            self.attendance_table.setColumnCount(num_days * 2 + 1)  # Employee + (In/Out for each day)
            headers = ["Employee"]
            current_date = start_date
            for i in range(num_days):
                date_str = current_date.strftime("%m/%d\n%a")
                headers.append(f"{date_str}\nIn")
                headers.append(f"{date_str}\nOut")
                current_date += timedelta(days=1)
        else:
            # Simple view: Employee + one column per day
            self.attendance_table.setColumnCount(num_days + 1)  # Employee + days
            headers = ["Employee"]
            current_date = start_date
            for i in range(num_days):
                headers.append(current_date.strftime("%m/%d\n%a"))
                current_date += timedelta(days=1)
        
        self.attendance_table.setHorizontalHeaderLabels(headers)
        
        # Set columns to resize to contents
        header = self.attendance_table.horizontalHeader()
        for col in range(self.attendance_table.columnCount()):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        
        # Get all attendance logs for the entire date range once (matches overview chart approach)
        # Note: We show all attendance logs regardless of sync status
        # Sync status only indicates if data was sent to ERPNext, not if employee was present
        all_attendance_logs = self.db.get_attendance_logs(
            start_date=datetime.combine(start_date, datetime.min.time()),
            end_date=datetime.combine(end_date, datetime.max.time())
            # No sync_status filter - show all attendance records
        )
        
        # Group logs by date and user_id (exactly matching overview chart logic)
        logs_by_date_user = {}
        for log in all_attendance_logs:
            try:
                log_timestamp = log.get('timestamp')
                if not log_timestamp:
                    continue
                    
                # Parse timestamp to get date (matching overview chart parsing)
                if isinstance(log_timestamp, str):
                    try:
                        log_dt = datetime.fromisoformat(log_timestamp)
                    except:
                        try:
                            log_dt = datetime.fromisoformat(log_timestamp.replace('Z', '+00:00'))
                        except:
                            log_dt = datetime.strptime(log_timestamp, '%Y-%m-%d %H:%M:%S')
                else:
                    log_dt = log_timestamp if isinstance(log_timestamp, datetime) else datetime.fromtimestamp(log_timestamp)
                
                log_date = log_dt.date()
                log_user_id = str(log.get('user_id', ''))
                
                if not log_user_id:
                    continue
                
                if log_date not in logs_by_date_user:
                    logs_by_date_user[log_date] = {}
                if log_user_id not in logs_by_date_user[log_date]:
                    logs_by_date_user[log_date][log_user_id] = []
                
                logs_by_date_user[log_date][log_user_id].append(log)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.debug(f"Error processing log: {e}")
                continue
        
        self.attendance_table.setRowCount(len(employee_map))
        
        for row, (user_id_str, emp) in enumerate(employee_map.items()):
            # Employee name
            name = emp.get('name', 'N/A')
            if not name or name == '':
                name = f"User {user_id_str}"
            self.attendance_table.setItem(row, 0, QTableWidgetItem(name))
            
            # Get attendance for each day from the pre-grouped logs
            current_date = start_date
            for day_idx in range(num_days):
                # Get logs for this user and date from pre-grouped data
                logs = logs_by_date_user.get(current_date, {}).get(user_id_str, [])
                
                if detail_view:
                    # Detail view: Show all In times and Out times
                    in_times = []
                    out_times = []
                    
                    if logs:
                        # Collect all check-ins and check-outs in chronological order
                        for log in logs:
                            punch = log.get('punch')
                            timestamp = log.get('timestamp')
                            if not timestamp:
                                continue
                            
                            # Parse timestamp
                            try:
                                if isinstance(timestamp, str):
                                    # Try various timestamp formats
                                    try:
                                        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                                    except:
                                        try:
                                            dt = datetime.fromisoformat(timestamp)
                                        except:
                                            # Try SQLite timestamp format
                                            try:
                                                dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                                            except:
                                                dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S.%f')
                                else:
                                    # Already a datetime object
                                    dt = timestamp if isinstance(timestamp, datetime) else datetime.fromtimestamp(timestamp)
                                
                                # Sort by time for display
                                if punch in [0, 4]:  # Check-in (0=check-in, 4=check-in override)
                                    in_times.append(dt)
                                elif punch in [1, 5]:  # Check-out (1=check-out, 5=check-out override)
                                    out_times.append(dt)
                            except Exception as e:
                                # Log error but continue processing other logs
                                import logging
                                logger = logging.getLogger(__name__)
                                logger.debug(f"Error parsing timestamp {timestamp} for user {user_id_str}: {e}")
                                continue
                    
                    # Sort times chronologically
                    in_times.sort()
                    out_times.sort()
                    
                    # Format all in/out times as comma-separated list
                    if in_times:
                        in_str = ", ".join([t.strftime("%H:%M") for t in in_times])
                    else:
                        in_str = "-"
                    
                    if out_times:
                        out_str = ", ".join([t.strftime("%H:%M") for t in out_times])
                    else:
                        out_str = "-"
                    
                    # In time column
                    in_col = day_idx * 2 + 1
                    in_item = QTableWidgetItem(in_str)
                    in_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.attendance_table.setItem(row, in_col, in_item)
                    
                    # Out time column
                    out_col = day_idx * 2 + 2
                    out_item = QTableWidgetItem(out_str)
                    out_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    self.attendance_table.setItem(row, out_col, out_item)
                else:
                    # Simple view: Show status symbols
                    if logs:
                        # Count check-ins and check-outs
                        check_ins = sum(1 for log in logs if log.get('punch') in [0, 4])
                        check_outs = sum(1 for log in logs if log.get('punch') in [1, 5])
                        
                        if check_ins > 0 and check_outs > 0:
                            status = "✓"
                            color = COLORS['success']
                        elif check_ins > 0:
                            status = "IN"
                            color = COLORS['warning']
                        else:
                            status = "?"
                            color = COLORS['text_secondary']
                    else:
                        today = datetime.now().date()
                        if current_date == today:
                            status = "-"
                            color = COLORS['text_light']
                        else:
                            status = "✗"
                            color = COLORS['error']
                    
                    item = QTableWidgetItem(status)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    item.setForeground(Qt.GlobalColor.white if color == COLORS['success'] else Qt.GlobalColor.black)
                    self.attendance_table.setItem(row, day_idx + 1, item)
                
                current_date += timedelta(days=1)
        
        # Resize columns to fit content
        self.attendance_table.resizeColumnsToContents()
    
    def _refresh_sync_status(self):
        """Refresh sync status table."""
        devices = self.db.get_all_devices()
        sync_statuses = self.db.get_sync_status()
        
        # Create status map
        status_map = {s['device_id']: s for s in sync_statuses}
        
        self.sync_table.setRowCount(len(devices))
        
        for row, device in enumerate(devices):
            device_id = device.get('id', '')
            status = status_map.get(device_id, {})
            
            self.sync_table.setItem(row, 0, QTableWidgetItem(device.get('name', device_id)))
            
            # Last Pull
            last_pull = status.get('last_pull')
            if last_pull:
                try:
                    if isinstance(last_pull, str):
                        dt = datetime.fromisoformat(last_pull)
                    else:
                        dt = last_pull
                    self.sync_table.setItem(row, 1, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.sync_table.setItem(row, 1, QTableWidgetItem(str(last_pull)))
            else:
                self.sync_table.setItem(row, 1, QTableWidgetItem("Never"))
            
            # Last Push
            last_push = status.get('last_push')
            if last_push:
                try:
                    if isinstance(last_push, str):
                        dt = datetime.fromisoformat(last_push)
                    else:
                        dt = last_push
                    self.sync_table.setItem(row, 2, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.sync_table.setItem(row, 2, QTableWidgetItem(str(last_push)))
            else:
                self.sync_table.setItem(row, 2, QTableWidgetItem("Never"))
            
            # Last Success
            last_success = status.get('last_success')
            if last_success:
                try:
                    if isinstance(last_success, str):
                        dt = datetime.fromisoformat(last_success)
                    else:
                        dt = last_success
                    self.sync_table.setItem(row, 3, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.sync_table.setItem(row, 3, QTableWidgetItem(str(last_success)))
            else:
                self.sync_table.setItem(row, 3, QTableWidgetItem("Never"))
            
            # Status
            error_count = status.get('error_count', 0)
            if error_count == 0 and last_success:
                status_text = "✓ OK"
            elif error_count > 0:
                status_text = f"⚠ {error_count} errors"
            else:
                status_text = "Pending"
            self.sync_table.setItem(row, 4, QTableWidgetItem(status_text))
        
        # Resize columns to fit content
        self.sync_table.resizeColumnsToContents()
        
        # Update Auto Sync card with most recent sync time
        self._update_auto_sync_last_sync(sync_statuses)
    
    def _update_auto_sync_last_sync(self, sync_statuses: list):
        """Update Auto Sync card with most recent sync time from all devices."""
        if not hasattr(self, 'auto_sync_card'):
            return
        
        # Find the most recent last_success timestamp from all devices
        most_recent = None
        for status in sync_statuses:
            last_success = status.get('last_success')
            if last_success:
                try:
                    if isinstance(last_success, str):
                        dt = datetime.fromisoformat(last_success)
                    else:
                        dt = last_success
                    
                    if most_recent is None or dt > most_recent:
                        most_recent = dt
                except:
                    continue
        
        # Update the Auto Sync card
        if most_recent:
            # Format as "YYYY-MM-DD HH:MM"
            last_sync_text = most_recent.strftime("%Y-%m-%d %H:%M")
            self.auto_sync_card.set_last_sync(last_sync_text)
        else:
            self.auto_sync_card.set_last_sync("Never")
    
    def _refresh_health(self):
        """Refresh health indicators."""
        if hasattr(self, 'status_card'):
            self.status_card.update_status()
    
    def set_auto_sync(self, enabled: bool):
        """Set auto sync state."""
        if hasattr(self, 'auto_sync_card'):
            self.auto_sync_card.set_auto_sync(enabled)
    
    def set_sync_progress(self, current: int, total: int, visible: bool = True):
        """Set sync progress bar."""
        if visible and total > 0:
            self.progress_bar.setMaximum(total)
            self.progress_bar.setValue(current)
            self.progress_bar.setVisible(True)
        else:
            self.progress_bar.setVisible(False)
    
    def _apply_custom_scrollbar_to_widget(self, widget):
        """Apply custom scrollbar to a widget (table, text edit, etc.)."""
        from ..core.database import Database
        import os
        
        theme = 'light'
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    theme = detect_system_theme()
                elif theme_mode == 'dark':
                    theme = 'dark'
        except Exception:
            theme = detect_system_theme()
        
        apply_custom_scrollbar(widget, theme)