from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit, 
                             QDialogButtonBox, QCheckBox, QDoubleSpinBox, QHBoxLayout, QLabel, 
                             QComboBox, QSpinBox, QTabWidget, QFontComboBox, QPushButton, QColorDialog, QWidget, QGroupBox)
from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt, pyqtSignal

class AxisSettingsDialog(QDialog):
    """
    Dialog to configure axis settings with Tabs: Text & Appearance, Line & Ticks, Grid.
    Supports Live Apply and Persistent State.
    """
    apply_clicked = pyqtSignal(dict) # Signal to emit settings on Apply

    def __init__(self, initial_settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{initial_settings.get('title', 'Axis')} Settings")
        self.resize(500, 550) # Increased height for split grid sections
        self.current_settings = initial_settings.copy()
        
        main_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)
        
        # --- Tab 1: Text & Appearance ---
        self.tab_text = QWidget()
        self.setup_text_tab()
        self.tabs.addTab(self.tab_text, "Text & Appearance")
        
        # --- Tab 2: Line & Ticks ---
        self.tab_line = QWidget()
        self.setup_line_tab()
        self.tabs.addTab(self.tab_line, "Line & Ticks")

        # --- Tab 3: Grid ---
        self.tab_grid = QWidget()
        self.setup_grid_tab()
        self.tabs.addTab(self.tab_grid, "Grid")
        
        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                           QDialogButtonBox.StandardButton.Cancel | 
                                           QDialogButtonBox.StandardButton.Apply)
        
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.button_box.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(self.on_apply)
        
        main_layout.addWidget(self.button_box)
        
        # Load Initial Values
        self.load_settings(initial_settings)

    def setup_text_tab(self):
        layout = QFormLayout(self.tab_text)
        
        self.label_edit = QLineEdit()
        layout.addRow("Title Text:", self.label_edit)
        
        font_layout = QHBoxLayout()
        self.font_combo = QFontComboBox()
        self.font_size = QSpinBox()
        self.font_size.setRange(5, 72)
        self.bold_check = QCheckBox("Bold")
        font_layout.addWidget(self.font_combo)
        font_layout.addWidget(self.font_size)
        font_layout.addWidget(self.bold_check)
        layout.addRow("Title Font:", font_layout)
        
        # Title Color
        color_layout = QHBoxLayout()
        self.btn_title_color = QPushButton("Select Color")
        self.lbl_title_preview = QLabel("   ")
        self.lbl_title_preview.setFixedSize(20, 20)
        self.btn_title_color.clicked.connect(lambda: self.choose_color("title"))
        color_layout.addWidget(self.btn_title_color)
        color_layout.addWidget(self.lbl_title_preview)
        layout.addRow("Title Color:", color_layout)
        
        self.col_title = QColor("black")

    def setup_line_tab(self):
        layout = QFormLayout(self.tab_line)
        
        # Range
        range_layout = QHBoxLayout()
        self.min_spin = QDoubleSpinBox()
        self.min_spin.setRange(-1e50, 1e50)
        self.min_spin.setDecimals(4) 
        self.max_spin = QDoubleSpinBox()
        self.max_spin.setRange(-1e50, 1e50)
        self.max_spin.setDecimals(4)
        range_layout.addWidget(QLabel("Min:"))
        range_layout.addWidget(self.min_spin)
        range_layout.addWidget(QLabel("Max:"))
        range_layout.addWidget(self.max_spin)
        layout.addRow("Range:", range_layout)
        
        # Scale
        self.scale_combo = QComboBox()
        self.scale_combo.addItems(["Linear", "Logarithmic", "Reciprocal"])
        layout.addRow("Scale Type:", self.scale_combo)
        
        # Axis Line Color
        line_color_layout = QHBoxLayout()
        self.btn_line_color = QPushButton("Select Color")
        self.lbl_line_preview = QLabel("   ")
        self.lbl_line_preview.setFixedSize(20, 20)
        self.btn_line_color.clicked.connect(lambda: self.choose_color("line"))
        line_color_layout.addWidget(self.btn_line_color)
        line_color_layout.addWidget(self.lbl_line_preview)
        layout.addRow("Axis Line Color:", line_color_layout)
        self.col_line = QColor("black")

        # Ticks (Interval based)
        ticks_layout = QHBoxLayout()
        self.major_interval = QDoubleSpinBox()
        self.major_interval.setRange(0, 1e9)
        self.major_interval.setDecimals(4)
        self.major_interval.setSpecialValueText("Auto") # 0 = Auto
        
        self.minor_interval = QDoubleSpinBox()
        self.minor_interval.setRange(0, 1e9)
        self.minor_interval.setDecimals(4)
        self.minor_interval.setSpecialValueText("Auto")
        
        ticks_layout.addWidget(QLabel("Major Interval:"))
        ticks_layout.addWidget(self.major_interval)
        ticks_layout.addWidget(QLabel("Minor Interval:"))
        ticks_layout.addWidget(self.minor_interval)
        layout.addRow("Ticks (Distance):", ticks_layout)
        
        # Framing
        self.frame_check = QCheckBox("Show Frame (Top/Right Axes)")
        layout.addRow("Frame:", self.frame_check)
        
    def setup_grid_tab(self):
        layout = QVBoxLayout(self.tab_grid)
        
        # X Axis Grid Group
        group_x = QGroupBox("X-Axis Grid")
        form_x = QFormLayout(group_x)
        self.grid_x_check = QCheckBox("Show Vertical Grid")
        form_x.addRow(self.grid_x_check)
        
        # Color X
        col_x_layout = QHBoxLayout()
        self.btn_grid_x_color = QPushButton("Select Color")
        self.lbl_grid_x_preview = QLabel("   ")
        self.lbl_grid_x_preview.setFixedSize(20, 20)
        self.btn_grid_x_color.clicked.connect(lambda: self.choose_color("grid_x"))
        col_x_layout.addWidget(self.btn_grid_x_color)
        col_x_layout.addWidget(self.lbl_grid_x_preview)
        form_x.addRow("Grid Color:", col_x_layout)
        self.col_grid_x = QColor("gray")
        
        # Transparency X
        self.trans_x_spin = QSpinBox()
        self.trans_x_spin.setRange(0, 100)
        self.trans_x_spin.setSuffix("%")
        self.trans_x_spin.setValue(50)
        form_x.addRow("Transparency:", self.trans_x_spin)
        
        layout.addWidget(group_x)

        # Y Axis Grid Group
        group_y = QGroupBox("Y-Axis Grid")
        form_y = QFormLayout(group_y)
        self.grid_y_check = QCheckBox("Show Horizontal Grid")
        form_y.addRow(self.grid_y_check)
        
        # Color Y
        col_y_layout = QHBoxLayout()
        self.btn_grid_y_color = QPushButton("Select Color")
        self.lbl_grid_y_preview = QLabel("   ")
        self.lbl_grid_y_preview.setFixedSize(20, 20)
        self.btn_grid_y_color.clicked.connect(lambda: self.choose_color("grid_y"))
        col_y_layout.addWidget(self.btn_grid_y_color)
        col_y_layout.addWidget(self.lbl_grid_y_preview)
        form_y.addRow("Grid Color:", col_y_layout)
        self.col_grid_y = QColor("gray")

        # Transparency Y
        self.trans_y_spin = QSpinBox()
        self.trans_y_spin.setRange(0, 100)
        self.trans_y_spin.setSuffix("%")
        self.trans_y_spin.setValue(50)
        form_y.addRow("Transparency:", self.trans_y_spin)
        
        layout.addWidget(group_y)
        layout.addStretch()

    def load_settings(self, s):
        # Text
        self.label_edit.setText(s.get('label', ''))
        self.font_combo.setCurrentText(s.get('font_family', 'Segoe UI'))
        self.font_size.setValue(s.get('font_size', 10))
        self.bold_check.setChecked(s.get('bold', False))
        
        self.col_title = QColor(s.get('title_color', 'black'))
        self.update_color_preview(self.lbl_title_preview, self.col_title)
        
        # Line
        self.min_spin.setValue(s.get('min', 0.0))
        self.max_spin.setValue(s.get('max', 1.0))
        self.scale_combo.setCurrentIndex(1 if s.get('log', False) else 0)
        
        self.col_line = QColor(s.get('line_color', 'black'))
        self.update_color_preview(self.lbl_line_preview, self.col_line)
        
        # Ticks (Interval)
        self.major_interval.setValue(s.get('major_interval', 0.0))
        self.minor_interval.setValue(s.get('minor_interval', 0.0))
        self.frame_check.setChecked(s.get('show_frame', False))
        
        # Grid X
        self.grid_x_check.setChecked(s.get('grid_x_show', False))
        self.col_grid_x = QColor(s.get('grid_x_color', 'gray'))
        self.trans_x_spin.setValue(s.get('grid_x_transparency', 50))
        self.update_color_preview(self.lbl_grid_x_preview, self.col_grid_x)
        
        # Grid Y
        self.grid_y_check.setChecked(s.get('grid_y_show', False))
        self.col_grid_y = QColor(s.get('grid_y_color', 'gray'))
        self.trans_y_spin.setValue(s.get('grid_y_transparency', 50))
        self.update_color_preview(self.lbl_grid_y_preview, self.col_grid_y)

    def update_color_preview(self, label, color):
        label.setStyleSheet(f"background-color: {color.name()}; border: 1px solid gray;")

    def choose_color(self, target):
        initial = {
            "title": self.col_title,
            "line": self.col_line,
            "grid_x": self.col_grid_x,
            "grid_y": self.col_grid_y
        }[target]
        
        c = QColorDialog.getColor(initial, self, f"Select Color")
        if c.isValid():
            if target == "title":
                self.col_title = c
                self.update_color_preview(self.lbl_title_preview, c)
            elif target == "line":
                self.col_line = c
                self.update_color_preview(self.lbl_line_preview, c)
            elif target == "grid_x":
                self.col_grid_x = c
                self.update_color_preview(self.lbl_grid_x_preview, c)
            elif target == "grid_y":
                self.col_grid_y = c
                self.update_color_preview(self.lbl_grid_y_preview, c)

    def get_settings(self):
        return {
            "label": self.label_edit.text(),
            "font_family": self.font_combo.currentFont().family(),
            "font_size": self.font_size.value(),
            "bold": self.bold_check.isChecked(),
            "title_color": self.col_title.name(),
            "line_color": self.col_line.name(),
            "min": self.min_spin.value(),
            "max": self.max_spin.value(),
            "log": self.scale_combo.currentIndex() == 1,
            "major_interval": self.major_interval.value(),
            "minor_interval": self.minor_interval.value(),
            "show_frame": self.frame_check.isChecked(),
            # Grid Stats
            "grid_x_show": self.grid_x_check.isChecked(),
            "grid_x_color": self.col_grid_x.name(),
            "grid_x_transparency": self.trans_x_spin.value(),
            "grid_y_show": self.grid_y_check.isChecked(),
            "grid_y_color": self.col_grid_y.name(),
            "grid_y_transparency": self.trans_y_spin.value()
        }

    def on_apply(self):
        self.apply_clicked.emit(self.get_settings())
        # Do not close
