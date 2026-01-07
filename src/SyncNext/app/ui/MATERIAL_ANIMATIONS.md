# Material Design Animations

This module provides Material Design motion patterns for PyQt6 applications.

## Available Animations

### 1. Ripple Effect
Material Design ripple effect for buttons and clickable elements.

```python
from app.ui.material_animations import MaterialRippleEffect
from PyQt6.QtGui import QColor

# Add ripple to a button
ripple = MaterialRippleEffect(button, color=QColor(255, 255, 255, 120), duration=300)
```

### 2. Fade Transitions
Smooth fade in/out animations.

```python
from app.ui.material_animations import MaterialFadeTransition

# Fade in
MaterialFadeTransition.fade_in(widget, duration=200)

# Fade out
MaterialFadeTransition.fade_out(widget, duration=200, callback=lambda: widget.hide())
```

### 3. Slide Transitions
Slide animations for navigation and content changes.

```python
from app.ui.material_animations import MaterialSlideTransition

# Slide in from right
MaterialSlideTransition.slide_in_right(widget, duration=300)

# Slide out to left
MaterialSlideTransition.slide_out_left(widget, duration=300)
```

### 4. Elevation Animations
Animate shadow depth (elevation) for cards and surfaces.

```python
from app.ui.material_animations import MaterialElevationAnimation

# Raise elevation (on hover)
MaterialElevationAnimation.raise_elevation(card, from_elevation=2, to_elevation=8)

# Lower elevation
MaterialElevationAnimation.lower_elevation(card, from_elevation=8, to_elevation=2)
```

### 5. Scale Animations
Scale animations for buttons and icons.

```python
from app.ui.material_animations import MaterialScaleAnimation

# Scale up (on hover/press)
MaterialScaleAnimation.scale_up(button, scale=1.1, duration=150)

# Scale down (back to normal)
MaterialScaleAnimation.scale_down(button, duration=150)
```

### 6. Button Animation (Combined)
Complete button animation with ripple, scale, and elevation.

```python
from app.ui.material_animations import MaterialButtonAnimation

# Setup button animations
button_anim = MaterialButtonAnimation(button)

# Connect to events
button.mousePressEvent = lambda e: (button_anim.on_press(), button.mousePressEvent(e))
button.mouseReleaseEvent = lambda e: (button_anim.on_release(), button.mouseReleaseEvent(e))
button.enterEvent = lambda e: (button_anim.on_hover_enter(), button.enterEvent(e))
button.leaveEvent = lambda e: (button_anim.on_hover_leave(), button.leaveEvent(e))
```

## Easing Curves

Material Design standard easing curves are available:

- `MaterialEasingCurves.STANDARD` - Most common, for elements entering/leaving
- `MaterialEasingCurves.DECELERATE` - Elements entering screen
- `MaterialEasingCurves.ACCELERATE` - Elements leaving screen
- `MaterialEasingCurves.SHARP` - Quick transitions

## Usage Examples

### Animated Card with Hover Effect

```python
from app.ui.material_animations import MaterialElevationAnimation

class AnimatedCard(QWidget):
    def __init__(self):
        super().__init__()
        # Setup card...
        
    def enterEvent(self, event):
        MaterialElevationAnimation.raise_elevation(self, 2, 8)
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        MaterialElevationAnimation.lower_elevation(self, 8, 2)
        super().leaveEvent(event)
```

### Page Transition

```python
from app.ui.material_animations import MaterialSlideTransition, MaterialFadeTransition

def switch_page(old_page, new_page):
    # Fade out old page
    MaterialFadeTransition.fade_out(old_page, callback=lambda: old_page.hide())
    
    # Slide in new page
    new_page.show()
    MaterialSlideTransition.slide_in_right(new_page)
```

## Material Design Motion Principles

These animations follow Material Design motion principles:

1. **Responsive** - Animations respond to user input
2. **Natural** - Motion feels natural and fluid
3. **Aware** - Elements are aware of their context
4. **Intentional** - Motion guides user attention

All animations use Material Design standard durations:
- **Quick**: 100-150ms (micro-interactions)
- **Standard**: 200-300ms (most transitions)
- **Complex**: 300-400ms (page transitions)
