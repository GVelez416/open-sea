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
        s = {}
        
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
