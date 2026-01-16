from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtGui import QColor, QPen, QFont
import pyqtgraph as pg
import numpy as np
from PyQt6.QtCore import Qt
from gui.dialogs import PlotConfigurationDialog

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
                tab_idx = 0 if self.orientation == 'bottom' else 1
                self.plot_window_ref.open_plot_settings(tab_idx)
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
             if self.plot_window_ref:
                tab_idx = 0 if self.orientation == 'bottom' else 1
                self.plot_window_ref.open_plot_settings(tab_idx)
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
        
        # Unified Persistent State
        self.plot_settings = {
            'bottom': {
                'label': '', 'font_family': 'Segoe UI', 'font_size': 10, 'bold': False, 'title_color': 'black',
                'min': 0.0, 'max': 1.0, 'log': False, 'line_color': 'black', 'line_width': 1,
                'major_interval': 0.0, 'minor_interval': 0.0, 'tick_label_size': 9, 'tick_label_color': 'black'
            },
            'left': {
                'label': '', 'font_family': 'Segoe UI', 'font_size': 10, 'bold': False, 'title_color': 'black',
                'min': 0.0, 'max': 1.0, 'log': False, 'line_color': 'black', 'line_width': 1,
                'major_interval': 0.0, 'minor_interval': 0.0, 'tick_label_size': 9, 'tick_label_color': 'black'
            },
            'grid': {
                'x_show': False, 'x_color': 'gray', 'x_transparency': 50,
                'y_show': False, 'y_color': 'gray', 'y_transparency': 50
            },
            'frame': {
                'show': False
            }
        }
        
        # Initial Apply
        self.axis_bottom.setPen(pg.mkPen('k', width=1))
        self.axis_left.setPen(pg.mkPen('k', width=1))

    def open_plot_settings(self, initial_tab=0):
        """
        Opens the Unified Configuration Dialog.
        """
        plot_item = self.plot_widget.plotItem
        
        # Sync Ranges
        vb = plot_item.getViewBox()
        view_range = vb.viewRange()
        
        # Sync Bottom
        self.plot_settings['bottom']['min'] = view_range[0][0]
        self.plot_settings['bottom']['max'] = view_range[0][1]
        self.plot_settings['bottom']['log'] = plot_item.getAxis('bottom').logMode
        if not self.plot_settings['bottom']['label']:
             self.plot_settings['bottom']['label'] = self.axis_bottom.labelText
             
        # Sync Left
        self.plot_settings['left']['min'] = view_range[1][0]
        self.plot_settings['left']['max'] = view_range[1][1]
        self.plot_settings['left']['log'] = plot_item.getAxis('left').logMode
        if not self.plot_settings['left']['label']:
             self.plot_settings['left']['label'] = self.axis_left.labelText

        dialog = PlotConfigurationDialog(self.plot_settings, active_tab_index=initial_tab, parent=self)
        dialog.apply_clicked.connect(self.apply_plot_settings)
        
        if dialog.exec():
            self.apply_plot_settings(dialog.get_settings())

    def apply_plot_settings(self, settings):
        """
        Applies settings using standard API (Safe Mode).
        """
        self.plot_settings = settings
        plot_item = self.plot_widget.plotItem
        
        # --- Axis Helper ---
        def apply_axis(name, s):
            axis = plot_item.getAxis(name)
            
            # 1. Title (HTML Safe Decoupling)
            weight = "bold" if s['bold'] else "normal"
            html = f'<span style="color:{s["title_color"]}; font-size:{s["font_size"]}pt; font-family:{s["font_family"]}; font-weight:{weight}">{s["label"]}</span>'
            axis.setLabel(text=html)
            
            # 2. Line Color (Standard)
            pen = pg.mkPen(color=s['line_color'], width=s['line_width'])
            axis.setPen(pen)
            
            # 3. Tick Labels Style
            tick_font = QFont()
            tick_font.setPointSize(s.get('tick_label_size', 9))
            axis.setTickFont(tick_font)
            axis.setTextPen(pg.mkPen(s.get('tick_label_color', 'black')))
            
            # 4. Ticks
            major = s['major_interval']
            minor = s['minor_interval']
            if major > 0:
                # Note: passing minor usually just creates ticks, PG shouldn't label minor ticks by default.
                # If minor labels appear, it might be due to very small major interval or scale issues.
                axis.setTickSpacing(major, minor if minor > 0 else major)
            else:
                axis.setTicks(None)
                
        apply_axis('bottom', settings['bottom'])
        apply_axis('left', settings['left'])
        
        # --- Range & Log ---
        plot_item.setXRange(settings['bottom']['min'], settings['bottom']['max'], padding=0)
        plot_item.setYRange(settings['left']['min'], settings['left']['max'], padding=0)
        plot_item.setLogMode(x=settings['bottom']['log'], y=settings['left']['log'])
        
        # --- Grid ---
        g = settings['grid']
        
        # Helper for Grid Pen
        def apply_grid(axis_name, show, color, transparency):
            axis = plot_item.getAxis(axis_name)
            if show:
                alpha = int((100 - transparency) / 100.0 * 255)
                c = QColor(color)
                c.setAlpha(alpha)
                pen = pg.mkPen(c)
                
                # Try specific grid pen (modern PG)
                if hasattr(axis, 'setGridPen'):
                    axis.setGridPen(pen)
                else:
                    # Fallback (Legacy): setGrid sets alpha only
                    axis.setGrid(alpha)
                
                # Ensure visibility via plotItem (global toggle, but specific pen rules if supported)
                # If we rely on axis.setGrid, we still need plotItem.showGrid for axis to paint?
                # Actually axis.setGrid(alpha) IS the toggler for that axis in some versions.
                # But showGrid(x=True) ensures the ViewBox flags it.
            else:
                if hasattr(axis, 'setGridPen'):
                     axis.setGridPen(None)
                axis.setGrid(False)

        # Apply Independent Grids
        # Note: plotItem.showGrid(x=True) might override pen if not careful, 
        # so we set pen logic primarily.
        apply_grid('bottom', g['x_show'], g['x_color'], g['x_transparency'])
        apply_grid('left', g['y_show'], g['y_color'], g['y_transparency'])
        
        # We also call showGrid to ensure ViewBox updates its state, 
        # passing alpha=1.0 so we don't dim it further (pen has alpha).
        plot_item.showGrid(x=g['x_show'], y=g['y_show'], alpha=1.0)
        
        # --- Frame ---
        if settings['frame']['show']:
            plot_item.showAxis('top', True)
            plot_item.showAxis('right', True)
            
            # Inherit style from primary axes
            top = plot_item.getAxis('top')
            top.setStyle(showValues=False)
            top.setPen(pg.mkPen(color=settings['bottom']['line_color'], width=settings['bottom']['line_width']))
            
            # Apply Ticks to Frame (Sync)
            # We must apply the same tick spacing to top/right for the "frame" marks to align
            major_b = settings['bottom']['major_interval']
            minor_b = settings['bottom']['minor_interval']
            if major_b > 0: 
                top.setTickSpacing(major_b, minor_b if minor_b > 0 else major_b)
            else:
                top.setTicks(None)
            
            right = plot_item.getAxis('right')
            right.setStyle(showValues=False)
            right.setPen(pg.mkPen(color=settings['left']['line_color'], width=settings['left']['line_width']))
            
            major_l = settings['left']['major_interval']
            minor_l = settings['left']['minor_interval']
            if major_l > 0:
                right.setTickSpacing(major_l, minor_l if minor_l > 0 else major_l)
            else:
                right.setTicks(None)
                
        else:
            plot_item.showAxis('top', False)
            plot_item.showAxis('right', False)

    def update_plot(self, data_x, data_y, plot_type="line", x_err=None, y_err=None, x_label="", y_label=""):
        try:
            self.plot_widget.clear()
            if not data_x or not data_y:
                return
    
            # Auto-Set Labels from Data (if currently empty/default)
            if not self.plot_settings['bottom']['label'] and x_label:
                 self.plot_settings['bottom']['label'] = x_label
                 
            if not self.plot_settings['left']['label'] and y_label:
                 self.plot_settings['left']['label'] = y_label
                 
            # Apply these changes (this will render the titles)
            self.apply_plot_settings(self.plot_settings)
    
            x = np.array(data_x)
            y = np.array(data_y)
    
            if plot_type == "line":
                self.plot_widget.plot(x, y, pen=pg.mkPen('b', width=2))
            elif plot_type == "scatter":
                self.plot_widget.plot(x, y, pen=None, symbol='o', symbolBrush='b', symbolSize=8)
                
            # Error Bars with Log Logic
            if x_err is not None or y_err is not None:
                kwargs = {'x': x, 'y': y}
                
                # Check Log Mode
                is_log_x = self.plot_settings['bottom']['log']
                is_log_y = self.plot_settings['left']['log']
                
                if is_log_y and y_err is not None:
                    # Transform Y Error for Log Scale
                    y_arr = np.array(y)
                    y_err_arr = np.array(y_err)
                    
                    # Log requires positive values
                    # We assume data is valid or user handles it. 
                    
                    log_y = np.log10(y_arr)
                    
                    # Top Bar Length (in log coords)
                    # top = log(y + err) - log(y)
                    top_val = y_arr + y_err_arr
                    top_len = np.log10(top_val) - log_y
                    
                    # Bottom Bar Length
                    # bottom = log(y) - log(y - err)
                    bottom_val = y_arr - y_err_arr
                    bottom_val = np.maximum(bottom_val, 1e-10) # Clip
                    bottom_len = log_y - np.log10(bottom_val)
                    
                    kwargs['top'] = top_len
                    kwargs['bottom'] = bottom_len
                    kwargs['y'] = log_y # Must pass log coordinates for Y
                    
                elif y_err is not None:
                     kwargs['height'] = np.array(y_err) * 2
    
                if is_log_x and x_err is not None:
                    # Similar logic for X if needed, for now standard width for linear
                    if x_err: kwargs['width'] = np.array(x_err) * 2
                elif x_err is not None:
                    kwargs['width'] = np.array(x_err) * 2
                
                err = pg.ErrorBarItem(**kwargs, pen={'color': 'k', 'width': 1})
                self.plot_widget.addItem(err)
    
            self.plot_widget.plotItem.enableAutoRange()
        except Exception as e:
            print(f"Error updating plot: {e}")
            pass
