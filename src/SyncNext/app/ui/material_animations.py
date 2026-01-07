"""
Material Design animations for PyQt6.
Implements Material Design motion principles and easing curves.
"""
from PyQt6.QtCore import (QPropertyAnimation, QEasingCurve, QPoint, QPointF, 
                          QRect, QSize, QParallelAnimationGroup, 
                          QSequentialAnimationGroup, Qt, pyqtProperty, QObject, QEvent)
from PyQt6.QtWidgets import QWidget, QGraphicsOpacityEffect, QGraphicsDropShadowEffect
from PyQt6.QtGui import QColor
from typing import Optional, Callable


class MaterialEasingCurves:
    """Material Design standard easing curves."""
    
    # Standard curve - Most common, for elements entering/leaving screen
    STANDARD = QEasingCurve.Type.OutCubic
    
    # Decelerate - Elements entering screen
    DECELERATE = QEasingCurve.Type.OutCubic
    
    # Accelerate - Elements leaving screen
    ACCELERATE = QEasingCurve.Type.InCubic
    
    # Sharp - Quick transitions
    SHARP = QEasingCurve.Type.InOutCubic
    
    # Standard decelerate - Smooth entry
    STANDARD_DECELERATE = QEasingCurve.Type.OutCubic
    
    # Standard accelerate - Smooth exit
    STANDARD_ACCELERATE = QEasingCurve.Type.InCubic


class MaterialRippleEffect(QObject):
    """
    Material Design ripple effect for buttons and clickable elements.
    Creates a circular ripple animation on click.
    """
    
    def __init__(self, widget: QWidget, color: QColor = None, duration: int = 300):
        """
        Initialize ripple effect.
        
        Args:
            widget: Widget to apply ripple to
            color: Ripple color (default: semi-transparent white)
            duration: Animation duration in milliseconds
        """
        super().__init__(widget)
        self.widget = widget
        self.color = color or QColor(255, 255, 255, 120)
        self.duration = duration
        self.ripple_animations = []
        
        # Enable mouse tracking for click position
        widget.setAttribute(Qt.WidgetAttribute.WA_AcceptTouchEvents, True)
        
        # Use event filter instead of replacing mousePressEvent
        # This allows the button to handle clicks normally while we add ripple effect
        widget.installEventFilter(self)
    
    def eventFilter(self, obj, event):
        """Filter events to add ripple effect on mouse press."""
        if obj == self.widget and event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                self.create_ripple(event.pos())
        # Always return False to allow normal event processing
        return False
    
    def create_ripple(self, position: QPoint, radius: int = 100):
        """
        Create a ripple animation at the given position.
        
        Args:
            position: Click position relative to widget
            radius: Maximum ripple radius
        """
        # Create ripple widget (circular overlay)
        ripple = QWidget(self.widget)
        ripple.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        ripple.setStyleSheet(f"""
            background-color: {self.color.name(QColor.NameFormat.HexArgb)};
            border-radius: {radius}px;
        """)
        
        # Start at click position, size 0
        start_size = 0
        end_size = radius * 2
        center_x = position.x() - radius
        center_y = position.y() - radius
        
        ripple.setGeometry(center_x, center_y, start_size, start_size)
        ripple.show()
        
        # Create size animation
        size_anim = QPropertyAnimation(ripple, b"size")
        size_anim.setDuration(self.duration)
        size_anim.setStartValue(QSize(start_size, start_size))
        size_anim.setEndValue(QSize(end_size, end_size))
        size_anim.setEasingCurve(MaterialEasingCurves.STANDARD)
        
        # Create opacity animation
        opacity_effect = QGraphicsOpacityEffect(ripple)
        ripple.setGraphicsEffect(opacity_effect)
        
        opacity_anim = QPropertyAnimation(opacity_effect, b"opacity")
        opacity_anim.setDuration(self.duration)
        opacity_anim.setStartValue(0.6)
        opacity_anim.setEndValue(0.0)
        opacity_anim.setEasingCurve(MaterialEasingCurves.ACCELERATE)
        
        # Create position animation (center the ripple)
        pos_anim = QPropertyAnimation(ripple, b"pos")
        pos_anim.setDuration(self.duration)
        pos_anim.setStartValue(QPoint(center_x, center_y))
        pos_anim.setEndValue(QPoint(center_x, center_y))
        pos_anim.setEasingCurve(MaterialEasingCurves.STANDARD)
        
        # Group animations
        group = QParallelAnimationGroup()
        group.addAnimation(size_anim)
        group.addAnimation(opacity_anim)
        
        # Clean up after animation
        group.finished.connect(lambda: ripple.deleteLater())
        
        group.start()
        self.ripple_animations.append(group)


class MaterialFadeTransition:
    """Material Design fade transition for content changes."""
    
    @staticmethod
    def fade_in(widget: QWidget, duration: int = 200, 
                easing: QEasingCurve.Type = MaterialEasingCurves.STANDARD,
                callback: Optional[Callable] = None):
        """
        Fade in a widget.
        
        Args:
            widget: Widget to fade in
            duration: Animation duration in milliseconds
            easing: Easing curve type
            callback: Optional callback when animation completes
        """
        # Check if widget already has an opacity effect
        existing_effect = widget.graphicsEffect()
        if isinstance(existing_effect, QGraphicsOpacityEffect):
            effect = existing_effect
            # If already visible, don't animate
            if effect.opacity() >= 1.0:
                return None
        else:
            effect = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(effect)
            # Set initial opacity to 0 only if not already set
            effect.setOpacity(0.0)
        
        anim = QPropertyAnimation(effect, b"opacity")
        anim.setDuration(duration)
        anim.setStartValue(effect.opacity())
        anim.setEndValue(1.0)
        anim.setEasingCurve(easing)
        
        if callback:
            anim.finished.connect(callback)
        
        anim.start()
        return anim
    
    @staticmethod
    def fade_out(widget: QWidget, duration: int = 200,
                 easing: QEasingCurve.Type = MaterialEasingCurves.ACCELERATE,
                 callback: Optional[Callable] = None):
        """
        Fade out a widget.
        
        Args:
            widget: Widget to fade out
            duration: Animation duration in milliseconds
            easing: Easing curve type
            callback: Optional callback when animation completes
        """
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        
        anim = QPropertyAnimation(effect, b"opacity")
        anim.setDuration(duration)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(easing)
        
        if callback:
            anim.finished.connect(callback)
        
        anim.start()
        return anim


class MaterialSlideTransition:
    """Material Design slide transitions for navigation."""
    
    @staticmethod
    def slide_in_right(widget: QWidget, duration: int = 300,
                       easing: QEasingCurve.Type = MaterialEasingCurves.STANDARD,
                       callback: Optional[Callable] = None):
        """Slide widget in from right."""
        parent = widget.parent()
        if not parent:
            return None
        
        start_x = parent.width()
        end_x = 0
        
        anim = QPropertyAnimation(widget, b"pos")
        anim.setDuration(duration)
        anim.setStartValue(QPoint(start_x, widget.y()))
        anim.setEndValue(QPoint(end_x, widget.y()))
        anim.setEasingCurve(easing)
        
        if callback:
            anim.finished.connect(callback)
        
        anim.start()
        return anim
    
    @staticmethod
    def slide_out_left(widget: QWidget, duration: int = 300,
                       easing: QEasingCurve.Type = MaterialEasingCurves.ACCELERATE,
                       callback: Optional[Callable] = None):
        """Slide widget out to left."""
        parent = widget.parent()
        if not parent:
            return None
        
        start_x = widget.x()
        end_x = -widget.width()
        
        anim = QPropertyAnimation(widget, b"pos")
        anim.setDuration(duration)
        anim.setStartValue(QPoint(start_x, widget.y()))
        anim.setEndValue(QPoint(end_x, widget.y()))
        anim.setEasingCurve(easing)
        
        if callback:
            anim.finished.connect(callback)
        
        anim.start()
        return anim


class MaterialElevationAnimation:
    """Material Design elevation animations for cards and surfaces."""
    
    @staticmethod
    def raise_elevation(widget: QWidget, from_elevation: int = 2, to_elevation: int = 8,
                       duration: int = 200,
                       easing: QEasingCurve.Type = MaterialEasingCurves.STANDARD):
        """
        Animate elevation change (shadow depth).
        
        Args:
            widget: Widget to animate
            from_elevation: Starting elevation (shadow blur radius)
            to_elevation: Target elevation (shadow blur radius)
            duration: Animation duration
            easing: Easing curve
        """
        # Get or create shadow effect
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsDropShadowEffect):
            effect = QGraphicsDropShadowEffect(widget)
            widget.setGraphicsEffect(effect)
            effect.setColor(QColor(0, 0, 0, 100))
            effect.setXOffset(0)
            effect.setYOffset(2)
        
        # Animate blur radius (elevation)
        anim = QPropertyAnimation(effect, b"blurRadius")
        anim.setDuration(duration)
        anim.setStartValue(from_elevation)
        anim.setEndValue(to_elevation)
        anim.setEasingCurve(easing)
        
        # Also animate Y offset for more realistic elevation
        offset_anim = QPropertyAnimation(effect, b"yOffset")
        offset_anim.setDuration(duration)
        offset_anim.setStartValue(2)
        offset_anim.setEndValue(4)
        offset_anim.setEasingCurve(easing)
        
        group = QParallelAnimationGroup()
        group.addAnimation(anim)
        group.addAnimation(offset_anim)
        group.start()
        
        return group
    
    @staticmethod
    def lower_elevation(widget: QWidget, from_elevation: int = 8, to_elevation: int = 2,
                       duration: int = 200,
                       easing: QEasingCurve.Type = MaterialEasingCurves.STANDARD):
        """Lower elevation (reduce shadow)."""
        effect = widget.graphicsEffect()
        if not isinstance(effect, QGraphicsDropShadowEffect):
            return None
        
        anim = QPropertyAnimation(effect, b"blurRadius")
        anim.setDuration(duration)
        anim.setStartValue(from_elevation)
        anim.setEndValue(to_elevation)
        anim.setEasingCurve(easing)
        
        offset_anim = QPropertyAnimation(effect, b"yOffset")
        offset_anim.setDuration(duration)
        offset_anim.setStartValue(4)
        offset_anim.setEndValue(2)
        offset_anim.setEasingCurve(easing)
        
        group = QParallelAnimationGroup()
        group.addAnimation(anim)
        group.addAnimation(offset_anim)
        group.start()
        
        return group


class MaterialScaleAnimation:
    """Material Design scale animations for buttons and icons."""
    
    @staticmethod
    def scale_up(widget: QWidget, scale: float = 1.1, duration: int = 150,
                 easing: QEasingCurve.Type = MaterialEasingCurves.STANDARD):
        """
        Scale up widget (for hover/press effects).
        
        Args:
            widget: Widget to scale
            scale: Scale factor (1.1 = 110%)
            duration: Animation duration
            easing: Easing curve
        """
        # Store original size
        if not hasattr(widget, '_original_size'):
            widget._original_size = widget.size()
        
        original_width = widget._original_size.width()
        original_height = widget._original_size.height()
        
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        
        # Calculate center point for scaling
        center_x = widget.x() + original_width / 2
        center_y = widget.y() + original_height / 2
        
        new_x = int(center_x - new_width / 2)
        new_y = int(center_y - new_height / 2)
        
        # Animate size
        size_anim = QPropertyAnimation(widget, b"size")
        size_anim.setDuration(duration)
        size_anim.setStartValue(widget.size())
        size_anim.setEndValue(QSize(new_width, new_height))
        size_anim.setEasingCurve(easing)
        
        # Animate position to keep centered
        pos_anim = QPropertyAnimation(widget, b"pos")
        pos_anim.setDuration(duration)
        pos_anim.setStartValue(widget.pos())
        pos_anim.setEndValue(QPoint(new_x, new_y))
        pos_anim.setEasingCurve(easing)
        
        group = QParallelAnimationGroup()
        group.addAnimation(size_anim)
        group.addAnimation(pos_anim)
        group.start()
        
        return group
    
    @staticmethod
    def scale_down(widget: QWidget, duration: int = 150,
                   easing: QEasingCurve.Type = MaterialEasingCurves.STANDARD):
        """Scale widget back to original size."""
        if not hasattr(widget, '_original_size'):
            return None
        
        original_size = widget._original_size
        original_pos = widget.pos()
        
        # Calculate original position (assuming it was centered)
        current_center_x = widget.x() + widget.width() / 2
        current_center_y = widget.y() + widget.height() / 2
        
        original_x = int(current_center_x - original_size.width() / 2)
        original_y = int(current_center_y - original_size.height() / 2)
        
        size_anim = QPropertyAnimation(widget, b"size")
        size_anim.setDuration(duration)
        size_anim.setStartValue(widget.size())
        size_anim.setEndValue(original_size)
        size_anim.setEasingCurve(easing)
        
        pos_anim = QPropertyAnimation(widget, b"pos")
        pos_anim.setDuration(duration)
        pos_anim.setStartValue(widget.pos())
        pos_anim.setEndValue(QPoint(original_x, original_y))
        pos_anim.setEasingCurve(easing)
        
        group = QParallelAnimationGroup()
        group.addAnimation(size_anim)
        group.addAnimation(pos_anim)
        group.start()
        
        return group


class MaterialButtonAnimation:
    """Material Design button animations (combines ripple, scale, elevation)."""
    
    def __init__(self, button: QWidget):
        """
        Initialize button animations.
        
        Args:
            button: Button widget to animate
        """
        self.button = button
        self.ripple = MaterialRippleEffect(button)
        
        # Store original size for scale animations
        button._original_size = button.size()
    
    def on_press(self):
        """Animate button press."""
        # Slight scale down
        MaterialScaleAnimation.scale_up(self.button, scale=0.98, duration=100)
    
    def on_release(self):
        """Animate button release."""
        # Scale back up
        MaterialScaleAnimation.scale_down(self.button, duration=100)
    
    def on_hover_enter(self):
        """Animate hover enter."""
        MaterialElevationAnimation.raise_elevation(
            self.button, from_elevation=2, to_elevation=4, duration=150
        )
    
    def on_hover_leave(self):
        """Animate hover leave."""
        MaterialElevationAnimation.lower_elevation(
            self.button, from_elevation=4, to_elevation=2, duration=150
        )
