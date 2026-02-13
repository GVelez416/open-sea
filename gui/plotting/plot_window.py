from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtGui import QColor, QPen, QFont
import pyqtgraph as pg
import numpy as np
from PyQt6.QtCore import Qt, pyqtSignal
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
    point_selected = pyqtSignal(float, float)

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
            },
            'theme': {
                'theme_name': 'Default',
                'manual_colors': [],
                'manual_styles': [], # List of strings: Solid, Dashed, Dotted, etc.
                'manual_alphas': []  # List of integers 0-100
            },
            'error_bars': {
                'show': True,
                'thickness': 1.0,
                'cap_size': 0.0,
                'manual_colors': []
            }
        }
        
        self.last_datasets = None
        self.last_plot_type = "line"
        self.pointer_active = False
        
        # Connect mouse clicks on the plot area
        self.plot_widget.scene().sigMouseClicked.connect(self.handle_mouse_click)
        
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
        if settings != self.plot_settings:
            self.plot_settings = settings
            if self.last_datasets:
                self.update_plot(self.last_datasets, self.last_plot_type)
        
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

    def open_theme_settings(self, series_labels):
        """
        Opens the Series/Theme configuration dialog.
        """
        from gui.dialogs import SeriesThemeDialog
        
        # We pass only the theme sub-dictionary
        dialog = SeriesThemeDialog(self.plot_settings['theme'], series_labels, parent=self)
        dialog.apply_clicked.connect(self.apply_theme_settings)
        
        if dialog.exec():
            self.apply_theme_settings(dialog.get_settings())

    def apply_theme_settings(self, theme_settings):
        """
        Applies a list of colors or a theme to the current plot.
        """
        self.plot_settings['theme'] = theme_settings
        if self.last_datasets:
            self.update_plot(self.last_datasets, self.last_plot_type)

    def open_error_bar_settings(self, series_labels):
        """
        Opens the Error Bar configuration dialog.
        """
        from gui.dialogs import ErrorBarSettingsDialog
        
        dialog = ErrorBarSettingsDialog(self.plot_settings['error_bars'], series_labels, parent=self)
        dialog.apply_clicked.connect(self.apply_error_bar_settings)
        
        if dialog.exec():
            self.apply_error_bar_settings(dialog.get_settings())

    def apply_error_bar_settings(self, error_settings):
        """
        Applies error bar visual settings.
        """
        self.plot_settings['error_bars'] = error_settings
        if self.last_datasets:
            self.update_plot(self.last_datasets, self.last_plot_type)

    def toggle_pointer_mode(self, active):
        """Enable or disable the coordinate pointer tool."""
        self.pointer_active = active
        if active:
            self.plot_widget.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.plot_widget.unsetCursor()

    def handle_mouse_click(self, event):
        """Map click coordinates to the NEAREST data point and emit signal."""
        if self.pointer_active and event.button() == Qt.MouseButton.LeftButton:
            vb = self.plot_widget.plotItem.vb
            scene_pos = event.scenePos()
            
            if self.plot_widget.plotItem.sceneBoundingRect().contains(scene_pos):
                mouse_point = vb.mapSceneToView(scene_pos)
                mx, my = mouse_point.x(), mouse_point.y()
                
                # Find nearest neighbor in cached datasets
                if not self.last_datasets:
                    return

                best_dist = float('inf')
                best_point = (None, None)
                
                # We should normalize distances based on the current view range 
                # to make snapping feel "natural" regardless of axis scales.
                view_range = vb.viewRange()
                x_scale = view_range[0][1] - view_range[0][0]
                y_scale = view_range[1][1] - view_range[1][0]
                
                if x_scale == 0 or y_scale == 0:
                    return

                for data_x, data_y, _, _, _, _ in self.last_datasets:
                    dx_arr = np.array(data_x)
                    dy_arr = np.array(data_y)
                    
                    if len(dx_arr) == 0:
                        continue
                        
                    # Normalized Euclidean Distance
                    dist_sq = ((dx_arr - mx) / x_scale)**2 + ((dy_arr - my) / y_scale)**2
                    min_idx = np.argmin(dist_sq)
                    
                    if dist_sq[min_idx] < best_dist:
                        best_dist = dist_sq[min_idx]
                        best_point = (dx_arr[min_idx], dy_arr[min_idx])
                
                if best_point[0] is not None:
                    self.point_selected.emit(best_point[0], best_point[1])

    def update_plot(self, datasets, plot_type="line"):
        # Cache for live apply
        self.last_datasets = datasets
        self.last_plot_type = plot_type
        
        try:
            self.plot_widget.clear()
            if not datasets:
                return
    
            # Color Source Logic
            theme = self.plot_settings.get('theme', {})
            manual_colors = theme.get('manual_colors', [])
            manual_styles = theme.get('manual_styles', [])
            manual_alphas = theme.get('manual_alphas', [])
            
            # Default Palette Fallback
            default_palette = ['b', '#FF8C00', '#228B22', '#B22222', '#4B0082']
            
            # Style Mapping
            style_map = {
                "Solid": Qt.PenStyle.SolidLine,
                "Dashed": Qt.PenStyle.DashLine,
                "Dotted": Qt.PenStyle.DotLine,
                "Dash-Dot": Qt.PenStyle.DashDotLine
            }
            
            for i, (data_x, data_y, x_err, y_err, x_label, y_label) in enumerate(datasets):
                # 1. Color and Alpha Logic
                if i < len(manual_colors):
                    color_base = QColor(manual_colors[i])
                else:
                    color_base = QColor(default_palette[i % len(default_palette)])
                
                alpha = manual_alphas[i] if i < len(manual_alphas) else 100
                color_base.setAlpha(int(alpha / 100.0 * 255))
                
                # 2. Style Logic
                style_str = manual_styles[i] if i < len(manual_styles) else "Solid"
                pen_style = style_map.get(style_str, Qt.PenStyle.SolidLine)
                
                # Auto-Set Labels from the FIRST dataset (if currently empty)
                if i == 0:
                    if not self.plot_settings['bottom']['label'] and x_label:
                         self.plot_settings['bottom']['label'] = x_label
                    if not self.plot_settings['left']['label'] and y_label:
                         self.plot_settings['left']['label'] = y_label
                    self.apply_plot_settings(self.plot_settings)
    
                x = np.array(data_x)
                y = np.array(data_y)
    
                if plot_type == "line":
                    self.plot_widget.plot(x, y, pen=pg.mkPen(color_base, width=2, style=pen_style))
                elif plot_type == "scatter":
                    self.plot_widget.plot(x, y, pen=None, symbol='o', symbolBrush=color_base, symbolSize=8)
                
                # Error Bars with Log Logic
                eb_settings = self.plot_settings.get('error_bars', {})
                if eb_settings.get('show', True) and (x_err is not None or y_err is not None):
                    kwargs = {'x': x, 'y': y}
                    
                    # 1. Color Logic (Manual override or series match color_base)
                    err_manual_colors = eb_settings.get('manual_colors', [])
                    if i < len(err_manual_colors) and err_manual_colors[i] != "auto":
                        err_color = QColor(err_manual_colors[i])
                        # Respect the alpha of the series if it was manually set? 
                        # User didn't specify, but let's stick to the manual err_color's natural alpha.
                    else:
                        err_color = color_base # Use the transparent series color

                    # 2. Visual Style
                    eb_pen = pg.mkPen(color=err_color, width=eb_settings.get('thickness', 1))
                    eb_beam = eb_settings.get('cap_size', 0.0)
                    
                    # Check Log Mode
                    is_log_x = self.plot_settings['bottom']['log']
                    is_log_y = self.plot_settings['left']['log']
                    
                    if is_log_y and y_err is not None:
                        # Transform Y Error for Log Scale
                        y_arr = np.array(y)
                        y_err_arr = np.array(y_err)
                        log_y = np.log10(y_arr)
                        
                        top_val = y_arr + y_err_arr
                        top_len = np.log10(top_val) - log_y
                        
                        bottom_val = y_arr - y_err_arr
                        bottom_val = np.maximum(bottom_val, 1e-10) 
                        bottom_len = log_y - np.log10(bottom_val)
                        
                        kwargs['top'] = top_len
                        kwargs['bottom'] = bottom_len
                        kwargs['y'] = log_y 
                        
                    elif y_err is not None:
                         kwargs['height'] = np.array(y_err) * 2
        
                    if is_log_x and x_err is not None:
                        # Standard width for now
                        kwargs['width'] = np.array(x_err) * 2
                    elif x_err is not None:
                        kwargs['width'] = np.array(x_err) * 2
                    
                    # Note: beam in ErrorBarItem is the cap width
                    err = pg.ErrorBarItem(**kwargs, pen=eb_pen, beam=eb_beam)
                    self.plot_widget.addItem(err)
    
            self.plot_widget.plotItem.enableAutoRange()
        except Exception as e:
            print(f"Error updating plot: {e}")
            pass
