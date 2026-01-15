from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtGui import QColor, QPen
import pyqtgraph as pg
import numpy as np
from PyQt6.QtCore import Qt
from gui.dialogs import AxisSettingsDialog

class ClickableAxisItem(pg.AxisItem):
    """
    Subclass of AxisItem that intercepts clicks to open settings.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.plot_window_ref = None
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton | Qt.MouseButton.RightButton | Qt.MouseButton.MiddleButton)

    def mouseClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.plot_window_ref:
                name = 'bottom' if self.orientation == 'bottom' else 'left'
                click_pos = event.pos()
                label_rect = self.label.mapRectToParent(self.label.boundingRect())
                active_tab = 0 if label_rect.contains(click_pos) else 1
                self.plot_window_ref.open_axis_settings(name, active_tab)
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
             if self.plot_window_ref:
                name = 'bottom' if self.orientation == 'bottom' else 'left'
                self.plot_window_ref.open_axis_settings(name, 0)
             event.accept()
        else:
            super().mouseClickEvent(event)

class PlotWindow(QWidget):
    """
    Base class for scientific visualization using pyqtgraph.
    """
    def __init__(self):
        super().__init__()
        self.layout = QVBoxLayout(self)
        
        self.axis_bottom = ClickableAxisItem(orientation='bottom')
        self.axis_left = ClickableAxisItem(orientation='left')
        
        self.plot_widget = pg.PlotWidget(axisItems={'bottom': self.axis_bottom, 'left': self.axis_left})
        
        self.axis_bottom.plot_window_ref = self
        self.axis_left.plot_window_ref = self
        
        self.layout.addWidget(self.plot_widget)
        self.plot_widget.setBackground('w')
        
        # Default styles (Persistent State)
        self.axis_settings = {
            'bottom': {
                'title': 'X Axis', 'label': '', # Empty by default to rely on input data
                'min': 0.0, 'max': 1.0, 'log': False,
                'major_interval': 0, 'minor_interval': 0,
                'grid_x_show': False, 'grid_x_color': 'gray', 'grid_x_transparency': 50,
                'grid_y_show': False, 'grid_y_color': 'gray', 'grid_y_transparency': 50,
                'title_color': 'black', 'line_color': 'black'
            },
            'left': {
                'title': 'Y Axis', 'label': '',
                'min': 0.0, 'max': 1.0, 'log': False,
                'major_interval': 0, 'minor_interval': 0,
                'grid_x_show': False, 'grid_x_color': 'gray', 'grid_x_transparency': 50,
                'grid_y_show': False, 'grid_y_color': 'gray', 'grid_y_transparency': 50,
                'title_color': 'black', 'line_color': 'black'
            }
        }
        
        self.axis_bottom.setPen(pg.mkPen('k', width=1))
        self.axis_left.setPen(pg.mkPen('k', width=1))

    def open_axis_settings(self, axis_name, active_tab=0):
        axis = self.plot_widget.plotItem.getAxis(axis_name)
        plot_item = self.plot_widget.plotItem
        
        view_range = plot_item.viewRange()
        idx = 0 if axis_name == 'bottom' else 1
        current_min, current_max = view_range[idx]
        
        config = self.axis_settings.get(axis_name, {}).copy()
        
        config['title'] = axis_name.capitalize()
        # Default Persistence Fix: Only use worksheet label if current config label is empty/default
        # Actually logic is: Use axis.labelText if available?
        # User said: "Before opening... fetch existing label text... If label is empty, only then use Worksheet's Long Name"
        # Since I am using settings persistence, 'settings[label]' is the truth.
        # But if program updated axis label externally?
        # Let's rely on AxisItem.labelText as truth for the "current" state
        current_label = axis.labelText
        if current_label:
            config['label'] = current_label
        
        config['min'] = current_min
        config['max'] = current_max
        config['log'] = plot_item.getAxis(axis_name).logMode 
        
        # Defaults
        config.setdefault('font_family', 'Segoe UI')
        config.setdefault('font_size', 10)
        config.setdefault('bold', False)
        config.setdefault('title_color', 'black')
        config.setdefault('line_color', 'black')
        config.setdefault('show_frame', False)

        dialog = AxisSettingsDialog(config, self)
        dialog.tabs.setCurrentIndex(active_tab)
        dialog.apply_clicked.connect(lambda s: self.apply_axis_settings(axis_name, s))
        
        if dialog.exec():
            self.apply_axis_settings(axis_name, dialog.get_settings())

    def apply_axis_settings(self, axis_name, settings):
        self.axis_settings[axis_name] = settings
        
        axis = self.plot_widget.plotItem.getAxis(axis_name)
        plot_item = self.plot_widget.plotItem
        
        # 1. Title & Style (HTML Color Fix & Decoupling)
        color_hex = settings['title_color']
        font_size = settings['font_size']
        font_family = settings['font_family']
        
        # HTML formatting for robust color support
        # Use span for color and font styling
        weight = "bold" if settings['bold'] else "normal"
        label_text = settings['label']
        label_html = f'<span style="color: {color_hex}; font-size: {font_size}pt; font-family: {font_family}; font-weight: {weight};">{label_text}</span>'
        
        # setLabel args: text, units, args.
        # We pass the HTML string as 'text'.
        # Note: We must avoid passing conflicting kwargs if we use HTML.
        axis.setLabel(text=label_html)
        
        # 2. Axis Line Color (Decoupled)
        line_col = settings['line_color']
        pen = pg.mkPen(color=line_col, width=1)
        axis.setPen(pen)
        
        # 3. Range & Log
        if axis_name == 'bottom':
            plot_item.setXRange(settings['min'], settings['max'], padding=0)
            plot_item.setLogMode(x=settings['log'])
        else:
            plot_item.setYRange(settings['min'], settings['max'], padding=0)
            plot_item.setLogMode(y=settings['log'])
            
        # 4. Grid (Independent X/Y)
        # Grid X (Vertical lines)
        # 4. Grid (Independent X/Y)
        # Grid X (Vertical lines)
        show_x = settings['grid_x_show']
        if show_x:
            col_x_hex = settings['grid_x_color']
            trans_x = settings['grid_x_transparency'] # 0-100%
            alpha_x = int(((100 - trans_x) / 100.0) * 255)
            
            grid_color_x = QColor(col_x_hex)
            grid_color_x.setAlpha(alpha_x)
            grid_pen_x = pg.mkPen(color=grid_color_x)
            
            # Use axis-specific grid pen if available or plotItem global? 
            # Ideally independent. axis.setGrid(alpha) just sets alpha.
            # We want specific color too. axis.setGridPen is the standard way to decouple.
            axis_bottom = plot_item.getAxis('bottom')
            axis_bottom.setGrid(alpha_x) # Sets alpha to be used? Actually setGrid takes bool or alpha?
            # setGrid(False) hides it. setGrid(150) shows it with alpha 150.
            # But we also want custom Color.
            if hasattr(axis_bottom, 'setGridPen'):
                 axis_bottom.setGridPen(grid_pen_x) # Use specific pen
            
            plot_item.showGrid(x=True, alpha=1.0) # Enable, but let axis pen control look
            # If we rely on showGrid(alpha), it re-derives pen from style.
            # So we setGridPen AFTER showGrid might be safer, or just rely on axis.
        else:
            plot_item.showGrid(x=False)
            
        if settings['grid_y_show']:
            col_y_hex = settings['grid_y_color']
            trans_y = settings['grid_y_transparency']
            alpha_y = int(((100 - trans_y) / 100.0) * 255)
            
            grid_color_y = QColor(col_y_hex)
            grid_color_y.setAlpha(alpha_y)
            grid_pen_y = pg.mkPen(color=grid_color_y)
            
            axis_left = plot_item.getAxis('left')
            # axis_left.setGrid(alpha_y) # redundant if we set pen?
            if hasattr(axis_left, 'setGridPen'):
                axis_left.setGridPen(grid_pen_y)
                
            plot_item.showGrid(y=True, alpha=1.0)
        else:
            plot_item.showGrid(y=False)

        # 5. Framing
        if settings['show_frame']:
            plot_item.showAxis('top', True)
            plot_item.showAxis('right', True)
            plot_item.getAxis('top').setStyle(showValues=False)
            plot_item.getAxis('right').setStyle(showValues=False)
            plot_item.getAxis('top').setPen(pen)
            plot_item.getAxis('right').setPen(pen)
        else:
            plot_item.showAxis('top', False)
            plot_item.showAxis('right', False)
            
        # 6. Manual Tick Spacing (Intervals)
        major_interval = settings['major_interval']
        minor_interval = settings['minor_interval']
        
        if major_interval > 0:
            if minor_interval > 0:
                axis.setTickSpacing(major_interval, minor_interval)
            else:
                 # If only major specified, minor auto? or defaults?
                 # setTickSpacing(major, [minors])
                 axis.setTickSpacing(major_interval, major_interval)
        else:
            axis.setTicks(None) # Auto

    def update_plot(self, data_x, data_y, plot_type="line", x_err=None, y_err=None, x_label="", y_label=""):
        try:
            self.plot_widget.clear()
            if not data_x or not data_y:
                return
    
            self.plot_widget.setLabel('bottom', x_label)
            self.plot_widget.setLabel('left', y_label)
    
            x = np.array(data_x)
            y = np.array(data_y)
    
            if plot_type == "line":
                self.plot_widget.plot(x, y, pen=pg.mkPen('b', width=2))
            elif plot_type == "scatter":
                self.plot_widget.plot(x, y, pen=None, symbol='o', symbolBrush='b', symbolSize=8)
                
            # Error Bars with Log Logic
            if x_err is not None or y_err is not None:
                kwargs = {'x': x, 'y': y}
                
                # Check Log Mode (Current state)
                is_log_x = self.plot_widget.plotItem.getAxis('bottom').logMode
                is_log_y = self.plot_widget.plotItem.getAxis('left').logMode
                
                if is_log_y and y_err is not None:
                    # User Formula:
                    # log_y = np.log10(y_data)
                    # top = np.log10(y_data + y_error)
                    # bottom = np.log10(y_data - y_error)
                    
                    y_arr = np.array(y)
                    y_err_arr = np.array(y_err)
                    
                    # Ensure positive Y for log
                    valid_mask = y_arr > 0
                    # For now, we assume valid data or let numpy warn
                    
                    log_y = np.log10(y_arr)
                    
                    # Top
                    top_linear = y_arr + y_err_arr
                    top_log = np.log10(top_linear)
                    top_len = top_log - log_y
                    
                    # Bottom
                    bottom_linear = y_arr - y_err_arr
                    # clip bottom linear > 0
                    bottom_linear = np.maximum(bottom_linear, 1e-10) 
                    bottom_log = np.log10(bottom_linear)
                    bottom_len = log_y - bottom_log
                    
                    kwargs['top'] = top_len
                    kwargs['bottom'] = bottom_len
                    # Note: If we provide 'top' in log units, 'y' must be in log units.
                    kwargs['y'] = log_y
                    
                elif y_err is not None:
                    # Linear case
                     kwargs['height'] = np.array(y_err) * 2
    
                if is_log_x and x_err is not None:
                    if x_err:
                         kwargs['width'] = np.array(x_err) * 2
                elif x_err is not None:
                    kwargs['width'] = np.array(x_err) * 2
                    
                err = pg.ErrorBarItem(**kwargs, pen={'color': 'k', 'width': 1})
                self.plot_widget.addItem(err)
        except Exception as e:
            print(f"Error updating plot: {e}")
            # Optionally show UI message if we had access to parent
            pass
