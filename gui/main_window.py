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

    def import_csv(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Import CSV", "", "CSV Files (*.csv);;All Files (*)")
        if file_path:
            self.sheet.load_csv(file_path)
            self.statusBar().showMessage(f"Loaded: {os.path.basename(file_path)}")

    def handle_plot(self, plot_type):
        x_data, y_data, x_err, y_err, x_label, y_label = self.sheet.get_data()
        
        if not x_data or not y_data:
            QMessageBox.warning(self, "Incomplete Selection", 
                               "Please designate at least one X and one Y column with numeric data.")
            return

        # Note: We pass errors to update_plot, but we need to update plot_window.py to handle them
        # For now, we just pass what we have, relying on plot_window to be updated in next step
        self.plot_area.update_plot(x_data, y_data, plot_type, x_err, y_err, x_label, y_label)
        self.statusBar().showMessage(f"Generated {plot_type} plot.")
