from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit, 
                             QDialogButtonBox, QCheckBox, QDoubleSpinBox, QHBoxLayout, QLabel, 
                             QComboBox, QSpinBox, QTabWidget, QFontComboBox, QPushButton, QColorDialog, QWidget, QGroupBox)
from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt, pyqtSignal

class PlotConfigurationDialog(QDialog):
    """
    Unified Dialog to configure ALL plot settings (Horizontal, Vertical, Grid, Frame).
    Supports Live Apply and Persistent State.
    """
    apply_clicked = pyqtSignal(dict) # Signal to emit FULL settings on Apply

    def __init__(self, current_settings, active_tab_index=0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Plot Configuration")
        self.resize(600, 600)
        self.settings = current_settings.copy() # Local copy to modify
        
        main_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # --- Tab 1: Horizontal Axis ---
        self.tab_x = QWidget()
        self.widgets_x = self.setup_axis_tab(self.tab_x, 'bottom')
        self.tabs.addTab(self.tab_x, "Horizontal Axis")
        
        # --- Tab 2: Vertical Axis ---
        self.tab_y = QWidget()
        self.widgets_y = self.setup_axis_tab(self.tab_y, 'left')
        self.tabs.addTab(self.tab_y, "Vertical Axis")

        # --- Tab 3: Grid ---
        self.tab_grid = QWidget()
        self.widgets_grid = self.setup_grid_tab(self.tab_grid)
        self.tabs.addTab(self.tab_grid, "Grid")
        
        # --- Tab 4: Frame ---
        self.tab_frame = QWidget()
        self.widgets_frame = self.setup_frame_tab(self.tab_frame)
        self.tabs.addTab(self.tab_frame, "Frame")
        
        # Set Initial Focus
        self.tabs.setCurrentIndex(active_tab_index)
        
        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel | 
                                           QDialogButtonBox.StandardButton.Apply)
        
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.on_apply)
        
        main_layout.addWidget(self.button_box)
        
        # Load Values into Widgets
        self.load_values()

    def setup_axis_tab(self, parent_widget, axis_key):
        """Creates widgets for an axis tab (Horizontal or Vertical)."""
        layout = QFormLayout(parent_widget)
        widgets = {}
        
        # Title
        widgets['label'] = QLineEdit()
        layout.addRow("Title Text:", widgets['label'])
        
        # Font Group
        font_layout = QHBoxLayout()
        widgets['font_family'] = QFontComboBox()
        widgets['font_size'] = QSpinBox()
        widgets['font_size'].setRange(5, 72)
        widgets['bold'] = QCheckBox("Bold")
        font_layout.addWidget(widgets['font_family'])
        font_layout.addWidget(widgets['font_size'])
        font_layout.addWidget(widgets['bold'])
        layout.addRow("Title Font:", font_layout)
        
        # Title Color
        col_layout = QHBoxLayout()
        widgets['title_color_btn'] = QPushButton("Select Color")
        widgets['title_color_preview'] = QLabel("   ")
        widgets['title_color_preview'].setFixedSize(20, 20)
        widgets['title_color_val'] = QColor("black") # Storage
        widgets['title_color_btn'].clicked.connect(lambda: self.choose_color(widgets['title_color_val'], widgets['title_color_preview']))
        col_layout.addWidget(widgets['title_color_btn'])
        col_layout.addWidget(widgets['title_color_preview'])
        layout.addRow("Title Color:", col_layout)
        
        # Range
        range_layout = QHBoxLayout()
        widgets['min'] = QDoubleSpinBox()
        widgets['min'].setRange(-1e50, 1e50)
        widgets['min'].setDecimals(4)
        widgets['max'] = QDoubleSpinBox()
        widgets['max'].setRange(-1e50, 1e50)
        widgets['max'].setDecimals(4)
        range_layout.addWidget(QLabel("Min:"))
        range_layout.addWidget(widgets['min'])
        range_layout.addWidget(QLabel("Max:"))
        range_layout.addWidget(widgets['max'])
        layout.addRow("Range:", range_layout)
        
        # Scale
        widgets['scale'] = QComboBox()
        widgets['scale'].addItems(["Linear", "Logarithmic", "Reciprocal"])
        layout.addRow("Scale Type:", widgets['scale'])
        
        # Axis Line Color
        line_col_layout = QHBoxLayout()
        widgets['line_color_btn'] = QPushButton("Select Color")
        widgets['line_color_preview'] = QLabel("   ")
        widgets['line_color_preview'].setFixedSize(20, 20)
        widgets['line_color_val'] = QColor("black")
        widgets['line_color_btn'].clicked.connect(lambda: self.choose_color(widgets['line_color_val'], widgets['line_color_preview']))
        line_col_layout.addWidget(widgets['line_color_btn'])
        line_col_layout.addWidget(widgets['line_color_preview'])
        layout.addRow("Axis Line Color:", line_col_layout)

        # Line Width
        widgets['line_width'] = QSpinBox()
        widgets['line_width'].setRange(0, 10)
        widgets['line_width'].setValue(1)
        layout.addRow("Line Width:", widgets['line_width'])

        # Tick Labels Styling
        labels_layout = QHBoxLayout()
        widgets['tick_size'] = QSpinBox()
        widgets['tick_size'].setRange(5, 72)
        widgets['tick_size'].setValue(10)
        
        widgets['tick_color_btn'] = QPushButton("Color")
        widgets['tick_color_preview'] = QLabel("   ")
        widgets['tick_color_preview'].setFixedSize(20, 20)
        widgets['tick_color_val'] = QColor("black")
        widgets['tick_color_btn'].clicked.connect(lambda: self.choose_color(widgets['tick_color_val'], widgets['tick_color_preview']))
        
        labels_layout.addWidget(QLabel("Size:"))
        labels_layout.addWidget(widgets['tick_size'])
        labels_layout.addWidget(widgets['tick_color_btn'])
        labels_layout.addWidget(widgets['tick_color_preview'])
        layout.addRow("Tick Labels:", labels_layout)

        # Ticks
        ticks_layout = QHBoxLayout()
        widgets['major_interval'] = QDoubleSpinBox()
        widgets['major_interval'].setRange(0, 1e9)
        widgets['major_interval'].setDecimals(4)
        widgets['major_interval'].setSpecialValueText("Auto")
        widgets['minor_interval'] = QDoubleSpinBox()
        widgets['minor_interval'].setRange(0, 1e9)
        widgets['minor_interval'].setDecimals(4)
        widgets['minor_interval'].setSpecialValueText("Auto")
        
        ticks_layout.addWidget(QLabel("Major Interval:"))
        ticks_layout.addWidget(widgets['major_interval'])
        ticks_layout.addWidget(QLabel("Minor Interval:"))
        ticks_layout.addWidget(widgets['minor_interval'])
        layout.addRow("Ticks (Distance):", ticks_layout)
        
        return widgets

    def setup_grid_tab(self, parent_widget):
        layout = QVBoxLayout(parent_widget)
        widgets = {}
        
        # X Grid
        group_x = QGroupBox("X-Axis Grid (Vertical Lines)")
        form_x = QFormLayout(group_x)
        widgets['x_show'] = QCheckBox("Show")
        form_x.addRow(widgets['x_show'])
        
        col_x_layout = QHBoxLayout()
        widgets['x_color_btn'] = QPushButton("Select Color")
        widgets['x_color_preview'] = QLabel("   ")
        widgets['x_color_preview'].setFixedSize(20, 20)
        widgets['x_color_val'] = QColor("gray")
        widgets['x_color_btn'].clicked.connect(lambda: self.choose_color(widgets['x_color_val'], widgets['x_color_preview']))
        col_x_layout.addWidget(widgets['x_color_btn'])
        col_x_layout.addWidget(widgets['x_color_preview'])
        form_x.addRow("Color:", col_x_layout)
        
        widgets['x_alpha'] = QSpinBox()
        widgets['x_alpha'].setRange(0, 100)
        widgets['x_alpha'].setSuffix("%")
        form_x.addRow("Transparency:", widgets['x_alpha'])
        layout.addWidget(group_x)
        
        # Y Grid
        group_y = QGroupBox("Y-Axis Grid (Horizontal Lines)")
        form_y = QFormLayout(group_y)
        widgets['y_show'] = QCheckBox("Show")
        form_y.addRow(widgets['y_show'])
        
        col_y_layout = QHBoxLayout()
        widgets['y_color_btn'] = QPushButton("Select Color")
        widgets['y_color_preview'] = QLabel("   ")
        widgets['y_color_preview'].setFixedSize(20, 20)
        widgets['y_color_val'] = QColor("gray")
        widgets['y_color_btn'].clicked.connect(lambda: self.choose_color(widgets['y_color_val'], widgets['y_color_preview']))
        col_y_layout.addWidget(widgets['y_color_btn'])
        col_y_layout.addWidget(widgets['y_color_preview'])
        form_y.addRow("Color:", col_y_layout)
        
        widgets['y_alpha'] = QSpinBox()
        widgets['y_alpha'].setRange(0, 100)
        widgets['y_alpha'].setSuffix("%")
        form_y.addRow("Transparency:", widgets['y_alpha'])
        layout.addWidget(group_y)
        
        layout.addStretch()
        return widgets

    def setup_frame_tab(self, parent_widget):
        layout = QFormLayout(parent_widget)
        widgets = {}
        widgets['show_frame'] = QCheckBox("Show Top & Right Axis Frame")
        layout.addRow(widgets['show_frame'])
        layout.addRow(QLabel("(Frame inherits style from Horizontal/Vertical axes)"))
        return widgets

    def update_color_preview(self, label, color):
        label.setStyleSheet(f"background-color: {color.name()}; border: 1px solid gray;")

    def choose_color(self, color_store, preview_label):
        c = QColorDialog.getColor(color_store, self, "Select Color")
        if c.isValid():
            color_store.setNamedColor(c.name()) 
            self.update_color_preview(preview_label, c)
            preview_label.setProperty("selected_color", c)

    def load_values(self):
        s = self.settings
        
        # Helper to load axis
        def load_axis(widgets, key):
             start = s.get(key, {})
             widgets['label'].setText(start.get('label', ''))
             widgets['font_family'].setCurrentText(start.get('font_family', 'Segoe UI'))
             widgets['font_size'].setValue(start.get('font_size', 10))
             widgets['bold'].setChecked(start.get('bold', False))
             
             c_title = QColor(start.get('title_color', 'black'))
             widgets['title_color_preview'].setProperty("selected_color", c_title)
             self.update_color_preview(widgets['title_color_preview'], c_title)
             
             widgets['min'].setValue(start.get('min', 0.0))
             widgets['max'].setValue(start.get('max', 1.0))
             widgets['scale'].setCurrentIndex(1 if start.get('log', False) else 0)
             
             c_line = QColor(start.get('line_color', 'black'))
             widgets['line_color_preview'].setProperty("selected_color", c_line)
             self.update_color_preview(widgets['line_color_preview'], c_line)
             widgets['line_width'].setValue(start.get('line_width', 1))
             
             widgets['tick_size'].setValue(start.get('tick_label_size', 9))
             c_tick = QColor(start.get('tick_label_color', 'black'))
             widgets['tick_color_preview'].setProperty("selected_color", c_tick)
             self.update_color_preview(widgets['tick_color_preview'], c_tick)
             
             widgets['major_interval'].setValue(start.get('major_interval', 0.0))
             widgets['minor_interval'].setValue(start.get('minor_interval', 0.0))

        load_axis(self.widgets_x, 'bottom')
        load_axis(self.widgets_y, 'left')
        
        # Grid
        g = s.get('grid', {})
        self.widgets_grid['x_show'].setChecked(g.get('x_show', False))
        c_gx = QColor(g.get('x_color', 'gray'))
        self.widgets_grid['x_color_preview'].setProperty("selected_color", c_gx)
        self.update_color_preview(self.widgets_grid['x_color_preview'], c_gx)
        self.widgets_grid['x_alpha'].setValue(g.get('x_transparency', 50))
        
        self.widgets_grid['y_show'].setChecked(g.get('y_show', False))
        c_gy = QColor(g.get('y_color', 'gray'))
        self.widgets_grid['y_color_preview'].setProperty("selected_color", c_gy)
        self.update_color_preview(self.widgets_grid['y_color_preview'], c_gy)
        self.widgets_grid['y_alpha'].setValue(g.get('y_transparency', 50))
        
        # Frame
        f = s.get('frame', {})
        self.widgets_frame['show_frame'].setChecked(f.get('show', False))

    def get_settings(self):
        s = self.settings.copy()
        
        def get_axis(widgets):
            return {
                'label': widgets['label'].text(),
                'font_family': widgets['font_family'].currentFont().family(),
                'font_size': widgets['font_size'].value(),
                'bold': widgets['bold'].isChecked(),
                'title_color': widgets['title_color_preview'].property("selected_color").name(),
                'min': widgets['min'].value(),
                'max': widgets['max'].value(),
                'log': widgets['scale'].currentIndex() == 1,
                'line_color': widgets['line_color_preview'].property("selected_color").name(),
                'line_width': widgets['line_width'].value(),
                'tick_label_size': widgets['tick_size'].value(),
                'tick_label_color': widgets['tick_color_preview'].property("selected_color").name(),
                'major_interval': widgets['major_interval'].value(),
                'minor_interval': widgets['minor_interval'].value()
            }
            
        s['bottom'] = get_axis(self.widgets_x)
        s['left'] = get_axis(self.widgets_y)
        
        s['grid'] = {
            'x_show': self.widgets_grid['x_show'].isChecked(),
            'x_color': self.widgets_grid['x_color_preview'].property("selected_color").name(),
            'x_transparency': self.widgets_grid['x_alpha'].value(),
            'y_show': self.widgets_grid['y_show'].isChecked(),
            'y_color': self.widgets_grid['y_color_preview'].property("selected_color").name(),
            'y_transparency': self.widgets_grid['y_alpha'].value()
        }
        
        s['frame'] = {
            'show': self.widgets_frame['show_frame'].isChecked()
        }
        return s

    def on_apply(self):
        self.apply_clicked.emit(self.get_settings())

class SeriesThemeDialog(QDialog):
    """
    Dialog to select a global color theme or manually set colors for each series.
    """
    apply_clicked = pyqtSignal(dict)

    def __init__(self, current_settings, series_labels, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Plot Themes & Series Colors")
        self.resize(500, 400)
        
        self.settings = current_settings.copy()
        self.series_labels = series_labels # List of (x_label, y_label) tuples
        
        # Define Palettes
        self.palettes = {
            "Default": ['#0000FF', '#FF8C00', '#228B22', '#B22222', '#4B0082'],
            "Vibrant": ['#E41A1C', '#377EB8', '#4DAF4A', '#984EA3', '#FF7F00'],
            "Warm Autumn Glow": ['#003049','#D62828','#F77F00','#FCBF49','#EAE2B7'],
            "Open SEA": ['#1f77b4', '#17becf', '#9edae5', '#000080', '#4169e1'],
            "Pastel": ['#FBB4AE', '#B3CDE3', '#CCEBC5', '#DECBE4', '#FED9A6'],
            "Colorblind Safe": ['#0173B2', '#DE8F05', '#029E73', '#D55E00', '#CC78BC'],
            "Gray scale": ['#000000','#333333', '#666666', '#999999', '#CCCCCC'], 
            "Qualitative": ['#cecece', '#a559aa', '#59a89c','#f0c571', '#082a54'],
            "Divergent": ['#2066a8','#8ec1da', '#cdelec','#ededed','#f6d6c2','#d47264','#ae282c'],
            "Sequential": ['#b5d1ae', '#80ae9a','#568b87','#326b77','#1b485e','#122740'],
        }

        self.init_ui()
        self.load_settings()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # --- Theme Selection ---
        theme_group = QGroupBox("Global Color Theme")
        theme_layout = QFormLayout(theme_group)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(self.palettes.keys()))
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        theme_layout.addRow("Palette:", self.theme_combo)
        layout.addWidget(theme_group)
        
        # --- Manual Colors ---
        manual_group = QGroupBox("Series Individual Colors")
        self.series_layout = QFormLayout(manual_group)
        self.manual_widgets = []
        
        # Create a scroll area if there are many series
        from PyQt6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        container.setLayout(self.series_layout)
        scroll.setWidget(container)
        layout.addWidget(manual_group)
        layout.addWidget(scroll)

        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel | 
                                           QDialogButtonBox.StandardButton.Apply)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.on_apply_clicked)
        layout.addWidget(self.button_box)

    def load_settings(self):
        theme_name = self.settings.get('theme_name', 'Default')
        if theme_name in self.palettes:
             self.theme_combo.setCurrentText(theme_name)
        
        self.update_series_list()

    def update_series_list(self):
        # Clear existing
        for i in reversed(range(self.series_layout.count())): 
            self.series_layout.itemAt(i).widget().setParent(None)
        self.manual_widgets = []
        
        manual_colors = self.settings.get('manual_colors', [])
        manual_styles = self.settings.get('manual_styles', [])
        manual_alphas = self.settings.get('manual_alphas', [])
        current_palette = self.palettes.get(self.theme_combo.currentText(), self.palettes["Default"])
        
        for i, (lx, ly) in enumerate(self.series_labels):
            label = QLabel(f"S{i+1}: {ly}")
            label.setToolTip(f"X: {lx}")
            
            # --- Color Pick ---
            color_btn = QPushButton("Color")
            color_preview = QLabel("   ")
            color_preview.setFixedSize(24, 24)
            color_val = QColor(manual_colors[i] if i < len(manual_colors) else current_palette[i % len(current_palette)])
            self.update_color_preview(color_preview, color_val)
            color_btn.clicked.connect(lambda checked, c_val=color_val, c_prev=color_preview: self.choose_color(c_val, c_prev))
            
            # --- Style Pick ---
            style_combo = QComboBox()
            style_combo.addItems(["Solid", "Dashed", "Dotted", "Dash-Dot"])
            style_val = manual_styles[i] if i < len(manual_styles) else "Solid"
            style_combo.setCurrentText(style_val)
            
            # --- Alpha Pick ---
            alpha_sb = QSpinBox()
            alpha_sb.setRange(0, 100)
            alpha_sb.setSuffix("%")
            alpha_val = manual_alphas[i] if i < len(manual_alphas) else 100
            alpha_sb.setValue(alpha_val)

            row_layout = QHBoxLayout()
            row_layout.addWidget(color_btn)
            row_layout.addWidget(color_preview)
            row_layout.addWidget(QLabel("Style:"))
            row_layout.addWidget(style_combo)
            row_layout.addWidget(QLabel("Opacity:"))
            row_layout.addWidget(alpha_sb)
            
            self.series_layout.addRow(label, row_layout)
            self.manual_widgets.append({
                'preview': color_preview,
                'style': style_combo,
                'alpha': alpha_sb
            })

    def update_color_preview(self, label, color):
        label.setStyleSheet(f"background-color: {color.name()}; border: 1px solid gray;")
        label.setProperty("selected_color", color)

    def choose_color(self, color_store, preview_label):
        c = QColorDialog.getColor(color_store, self, "Select Series Color")
        if c.isValid():
            self.update_color_preview(preview_label, c)

    def on_theme_changed(self, theme_name):
        palette = self.palettes.get(theme_name)
        for i, widgets in enumerate(self.manual_widgets):
             color = QColor(palette[i % len(palette)])
             self.update_color_preview(widgets['preview'], color)

    def get_settings(self):
        colors = []
        styles = []
        alphas = []
        for w in self.manual_widgets:
            colors.append(w['preview'].property("selected_color").name())
            styles.append(w['style'].currentText())
            alphas.append(w['alpha'].value())
            
        return {
            'theme_name': self.theme_combo.currentText(),
            'manual_colors': colors,
            'manual_styles': styles,
            'manual_alphas': alphas
        }

    def on_apply_clicked(self):
        self.apply_clicked.emit(self.get_settings())

class ErrorBarSettingsDialog(QDialog):
    """
    Dialog to configure error bar visibility, thickness, caps, and colors.
    """
    apply_clicked = pyqtSignal(dict)

    def __init__(self, current_settings, series_labels, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Error Bar Settings")
        self.resize(400, 500)
        
        self.settings = current_settings.copy()
        self.series_labels = series_labels # List of (x_label, y_label) tuples
        
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # --- Global Settings ---
        global_group = QGroupBox("Global Settings")
        global_layout = QFormLayout(global_group)
        
        self.show_cb = QCheckBox("Show Error Bars")
        global_layout.addRow(self.show_cb)
        
        self.thickness_sb = QDoubleSpinBox()
        self.thickness_sb.setRange(0.1, 10.0)
        self.thickness_sb.setSingleStep(0.1)
        global_layout.addRow("Line Thickness:", self.thickness_sb)
        
        self.cap_sb = QDoubleSpinBox()
        self.cap_sb.setRange(0.0, 50.0)
        self.cap_sb.setSingleStep(0.1)
        global_layout.addRow("Cap Width (px):", self.cap_sb)
        
        layout.addWidget(global_group)
        
        # --- Individual Colors ---
        manual_group = QGroupBox("Series Error Colors")
        self.series_layout = QFormLayout(manual_group)
        self.manual_widgets = []
        
        from PyQt6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        container.setLayout(self.series_layout)
        scroll.setWidget(container)
        layout.addWidget(manual_group)
        layout.addWidget(scroll)

        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel | 
                                           QDialogButtonBox.StandardButton.Apply)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.on_apply_clicked)
        layout.addWidget(self.button_box)

    def load_settings(self):
        self.show_cb.setChecked(self.settings.get('show', True))
        self.thickness_sb.setValue(self.settings.get('thickness', 1.0))
        self.cap_sb.setValue(self.settings.get('cap_size', 0.0))
        
        self.update_series_list()

    def update_series_list(self):
        # Clear existing
        for i in reversed(range(self.series_layout.count())): 
            self.series_layout.itemAt(i).widget().setParent(None)
        self.manual_widgets = []
        
        manual_colors = self.settings.get('manual_colors', [])
        
        for i, (lx, ly) in enumerate(self.series_labels):
            label = QLabel(f"S{i+1} Errors: {ly}")
            
            row_layout = QHBoxLayout()
            color_btn = QPushButton("Color")
            color_preview = QLabel("   ")
            color_preview.setFixedSize(24, 24)
            
            # Default behavior is to match series color (represented by empty string or 'auto')
            color_str = manual_colors[i] if i < len(manual_colors) else ""
            
            if color_str and color_str != "auto":
                color_val = QColor(color_str)
            else:
                color_val = QColor("gray") # Default placeholder if not set
                color_str = "auto"
            
            self.update_color_preview(color_preview, color_val, color_str == "auto")
            
            # Reset button to auto-match series color
            reset_btn = QPushButton("Match Series")
            reset_btn.clicked.connect(lambda checked, cp=color_preview: self.reset_color(cp))
            
            color_btn.clicked.connect(lambda checked, cv=color_val, cp=color_preview: self.choose_color(cv, cp))
            
            row_layout.addWidget(color_btn)
            row_layout.addWidget(reset_btn)
            row_layout.addWidget(color_preview)
            
            self.series_layout.addRow(label, row_layout)
            self.manual_widgets.append(color_preview)

    def update_color_preview(self, label, color, is_auto=False):
        if is_auto:
            label.setStyleSheet("background-color: transparent; border: 1px dashed gray;")
            label.setText("Auto")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setProperty("selected_color", "auto")
        else:
            label.setStyleSheet(f"background-color: {color.name()}; border: 1px solid gray;")
            label.setText("")
            label.setProperty("selected_color", color.name())

    def choose_color(self, color_store, preview_label):
        c = QColorDialog.getColor(color_store, self, "Select Error Bar Color")
        if c.isValid():
            self.update_color_preview(preview_label, c, False)

    def reset_color(self, preview_label):
        self.update_color_preview(preview_label, QColor("gray"), True)

    def get_settings(self):
        colors = []
        for widget in self.manual_widgets:
            colors.append(widget.property("selected_color"))
            
        return {
            'show': self.show_cb.isChecked(),
            'thickness': self.thickness_sb.value(),
            'cap_size': self.cap_sb.value(),
            'manual_colors': colors
        }

    def on_apply_clicked(self):
        self.apply_clicked.emit(self.get_settings())

class ExcelImportDialog(QDialog):
    """
    Dialog to configure Excel import options (sheet, range, headers).
    """
    def __init__(self, sheet_names, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import Excel Options")
        self.resize(350, 200)
        self.init_ui(sheet_names)

    def init_ui(self, sheet_names):
        layout = QFormLayout(self)
        
        self.sheet_combo = QComboBox()
        self.sheet_combo.addItems(sheet_names)
        layout.addRow("Select Sheet:", self.sheet_combo)
        
        self.col_range = QLineEdit()
        self.col_range.setPlaceholderText("e.g., A:C or A, B, D")
        layout.addRow("Column Range:", self.col_range)
        
        self.row_range = QLineEdit()
        self.row_range.setPlaceholderText("e.g., 1:100")
        layout.addRow("Row Range:", self.row_range)
        
        self.header_cb = QCheckBox("First row contains headers")
        self.header_cb.setChecked(True)
        layout.addRow(self.header_cb)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addRow(self.button_box)

    def get_options(self):
        return {
            'sheet_name': self.sheet_combo.currentText(),
            'col_range': self.col_range.text().strip(),
            'row_range': self.row_range.text().strip(),
            'has_headers': self.header_cb.isChecked()
        }

class CSVImportDialog(QDialog):
    """
    Dialog to configure CSV import options (separator, headers).
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Import CSV Options")
        self.resize(300, 150)
        self.init_ui()

    def init_ui(self):
        layout = QFormLayout(self)
        
        self.sep_combo = QComboBox()
        self.sep_combo.addItems([", (Comma)", "; (Semicolon)", "\\t (Tab)", "| (Pipe)"])
        self.sep_combo.setEditable(True)
        layout.addRow("Separator:", self.sep_combo)
        
        self.header_cb = QCheckBox("First row contains headers")
        self.header_cb.setChecked(True)
        layout.addRow(self.header_cb)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addRow(self.button_box)

    def get_options(self):
        sep_text = self.sep_combo.currentText()
        if "(Comma)" in sep_text: sep = ","
        elif "(Semicolon)" in sep_text: sep = ";"
        elif "\\t" in sep_text: sep = "\t"
        elif "(Pipe)" in sep_text: sep = "|"
        else: sep = sep_text
        
        return {
            'sep': sep,
            'has_headers': self.header_cb.isChecked()
        }

class SettingsDialog(QDialog):
    """
    Dialog to configure global application settings.
    """
    def __init__(self, parent=None, current_settings=None):
        super().__init__(parent)
        self.setWindowTitle("Configuration")
        self.resize(300, 100)
        self.settings = current_settings or {'date_format': 'DD/MM/YYYY'}
        self.init_ui()

    def init_ui(self):
        layout = QFormLayout(self)
        
        self.date_format_combo = QComboBox()
        self.date_format_combo.addItems(["DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD"])
        self.date_format_combo.setCurrentText(self.settings.get('date_format', 'DD/MM/YYYY'))
        layout.addRow("Date Format:", self.date_format_combo)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addRow(self.button_box)

    def get_settings(self):
        return {
            'date_format': self.date_format_combo.currentText()
        }

class SanityCheckDialog(QDialog):
    """
    Dialog to show a summary of formatting errors and allow auto-fixing.
    """
    def __init__(self, report, column_names, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Data Sanity Check")
        self.resize(400, 300)
        self.report = report # col_idx: error_count
        self.column_names = column_names
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        label = QLabel("The following formatting issues were found:")
        layout.addWidget(label)
        
        self.list_widget = QListWidget()
        for col_idx, count in self.report.items():
            name = self.column_names[col_idx]
            item = QListWidgetItem(f"Column {name}: {count} errors")
            item.setData(Qt.ItemDataRole.UserRole, col_idx)
            item.setCheckState(Qt.CheckState.Checked)
            self.list_widget.addItem(item)
            
        layout.addWidget(self.list_widget)
        
        hint = QLabel("Auto-fix will strip whitespace and correct decimals in selected columns.")
        hint.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(hint)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel)
        self.button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Fix Selected")
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def get_selected_columns(self):
        cols = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                cols.append(item.data(Qt.ItemDataRole.UserRole))
        return cols
