from PyQt6.QtWidgets import QMainWindow, QStatusBar, QSplitter, QToolBar, QMessageBox, QFileDialog
from PyQt6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QPen
from PyQt6.QtCore import Qt, QSize
from gui.widgets.sheet import ScientificSheet
from gui.plotting.plot_window import PlotWindow
import os

class MainWindow(QMainWindow):
    """
    Main application window for Open SEA with worksheet and plotting.
    """
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Open SEA - Scientific Environment for Analytical Chemistry")
        self.resize(1024, 768)

        # Components
        self.sheet = ScientificSheet(50, 10)
        self.plot_area = PlotWindow()

        # Splitter Layout
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.sheet)
        self.splitter.addWidget(self.plot_area)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 1)
        
        self.setCentralWidget(self.splitter)

        # Toolbar
        self.init_toolbar()
        self.init_visual_toolbar()

        # Status Bar
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("Ready")

    def create_plot_icon(self, icon_type):
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        if icon_type == "line":
            pen = QPen(QColor("blue"), 2)
            painter.setPen(pen)
            # Draw a Zig Zag
            points = [
                (4, 28), (10, 10), (16, 22), (22, 6), (28, 18)
            ]
            for i in range(len(points) - 1):
                painter.drawLine(*points[i], *points[i+1])
                
        elif icon_type == "scatter":
            painter.setPen(Qt.PenStyle.NoPen)
            
            # Data-like distribution of dots
            dots = [
               (8, 24), (12, 12), (18, 20), (24, 8), (26, 16)
            ]
            painter.setBrush(QColor("blue"))
            for x, y in dots:
                painter.drawEllipse(x, y, 5, 5) # Slightly larger solid dots

        elif icon_type == "import":
            # Simple document icon
            painter.setPen(QColor("black"))
            painter.setBrush(QColor("#E0E0E0"))
            painter.drawRect(6, 4, 20, 24)
            painter.drawLine(10, 10, 22, 10)
            painter.drawLine(10, 16, 22, 16)
            painter.drawLine(10, 22, 18, 22)

        elif icon_type == "axis":
            # Drawing axis lines (L-shape)
            painter.setPen(QPen(QColor("black"), 2))
            painter.drawLine(6, 6, 6, 26)  # Y-Axis
            painter.drawLine(6, 26, 26, 26) # X-Axis
            
            # Small ticks
            painter.drawLine(6, 12, 9, 12)
            painter.drawLine(6, 19, 9, 19)
            painter.drawLine(12, 26, 12, 23)
            painter.drawLine(19, 26, 19, 23)
            
            # Little label indicators (simplified)
            painter.setPen(QPen(QColor("blue"), 1))
            painter.drawText(12, 16, "XY")

        elif icon_type == "palette":
            # Drawing a simple painter's palette
            painter.setPen(QColor("black"))
            painter.setBrush(QColor("#D2B48C")) # Tan color
            painter.drawEllipse(4, 4, 24, 24)
            
            # The "thumb hole"
            painter.setBrush(Qt.GlobalColor.white)
            painter.drawEllipse(20, 18, 5, 5)
            
            # Paint blobs
            blobs = [
                (QColor("red"), 8, 10),
                (QColor("blue"), 16, 8),
                (QColor("green"), 20, 14),
                (QColor("orange"), 10, 20)
            ]
            for color, x, y in blobs:
                painter.setBrush(color)
                painter.drawEllipse(x, y, 4, 4)

        elif icon_type == "error_bars":
            # Drawing a vertical line with caps
            painter.setPen(QPen(QColor("black"), 2))
            painter.drawLine(16, 6, 16, 26) # Vertical Stem
            painter.drawLine(10, 6, 22, 6)   # Top Cap
            painter.drawLine(10, 26, 22, 26) # Bottom Cap
            
            # A little blue "series" dot in the middle
            painter.setBrush(QColor("blue"))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(14, 14, 4, 4)

        painter.end()
        return QIcon(pixmap)

    def init_toolbar(self):
        toolbar = QToolBar("Plotting Tools")
        toolbar.setIconSize(QSize(32, 32))
        self.addToolBar(toolbar)

        # Import Data
        import_action = QAction(self.create_plot_icon("import"), "Import CSV", self)
        import_action.setStatusTip("Import data from a CSV file")
        import_action.triggered.connect(self.import_csv)
        toolbar.addAction(import_action)
        
        toolbar.addSeparator()

        # Line Plot
        line_plot_action = QAction(self.create_plot_icon("line"), "Line Plot", self)
        line_plot_action.setStatusTip("Generate a line plot from designated X and Y columns")
        line_plot_action.setToolTip("Line Plot")
        line_plot_action.triggered.connect(lambda: self.handle_plot("line"))
        toolbar.addAction(line_plot_action)

        # Scatter Plot
        scatter_plot_action = QAction(self.create_plot_icon("scatter"), "Scatter Plot", self)
        scatter_plot_action.setStatusTip("Generate a scatter plot from designated X and Y columns")
        scatter_plot_action.setToolTip("Scatter Plot")
        scatter_plot_action.triggered.connect(lambda: self.handle_plot("scatter"))
        toolbar.addAction(scatter_plot_action)

    def init_visual_toolbar(self):
        v_toolbar = QToolBar("Visual Settings")
        v_toolbar.setIconSize(QSize(32, 32))
        self.addToolBar(Qt.ToolBarArea.RightToolBarArea, v_toolbar)

        # Axis Configuration
        axis_config_action = QAction(self.create_plot_icon("axis"), "Axis Configuration", self)
        axis_config_action.setStatusTip("Configure axis labels, range, and log scales")
        axis_config_action.triggered.connect(self.plot_area.open_plot_settings)
        v_toolbar.addAction(axis_config_action)
        
        # Palette / Theme Configuration
        theme_action = QAction(self.create_plot_icon("palette"), "Plot Themes & Colors", self)
        theme_action.setStatusTip("Choose color palettes or set manual colors for each series")
        theme_action.triggered.connect(self.open_theme_dialog)
        v_toolbar.addAction(theme_action)
        
        # Error Bar Configuration
        error_config_action = QAction(self.create_plot_icon("error_bars"), "Error Bar Settings", self)
        error_config_action.setStatusTip("Toggle visibility, thickness, caps, and colors of error bars")
        error_config_action.triggered.connect(self.open_error_dialog)
        v_toolbar.addAction(error_config_action)

    def open_error_dialog(self):
        datasets = self.sheet.get_data()
        series_info = []
        for _, _, _, _, xl, yl in datasets:
            series_info.append((xl, yl))
            
        self.plot_area.open_error_bar_settings(series_info)
        
        if datasets:
            self.plot_area.update_plot(datasets)

    def open_theme_dialog(self):
        # We need to get the labels of current series from the sheet to show in the dialog
        datasets = self.sheet.get_data()
        series_info = [] # List of (x_label, y_label)
        for _, _, _, _, xl, yl in datasets:
            series_info.append((xl, yl))
            
        self.plot_area.open_theme_settings(series_info)
        
        # Trigger an immediate re-plot to apply colors if data exists
        if datasets:
            self.plot_area.update_plot(datasets)

    def import_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Import CSV", "", "CSV Files (*.csv);;All Files (*)")
        if file_path:
            self.sheet.load_csv(file_path)
            self.statusBar().showMessage(f"Loaded: {os.path.basename(file_path)}")

    def handle_plot(self, plot_type):
        datasets = self.sheet.get_data()
        
        if not datasets:
            QMessageBox.warning(self, "Incomplete Selection", 
                               "Please designate at least one X and one Y column with numeric data.")
            return

        # Pass all datasets to the plot area
        self.plot_area.update_plot(datasets, plot_type)
        self.statusBar().showMessage(f"Generated {plot_type} plot with {len(datasets)} series.")
