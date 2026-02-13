from PyQt6.QtWidgets import QMainWindow, QStatusBar, QSplitter, QToolBar, QMessageBox, QFileDialog, QLabel, QTableWidgetItem
from PyQt6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QPen
from PyQt6.QtCore import Qt, QSize
from gui.widgets.sheet import ScientificSheet, SheetContainer
from gui.plotting.plot_window import PlotWindow
from gui.widgets.statistics_tool import StatisticsDialog, StatisticsResultWindow, calculate_statistics
from gui.menus import FileMenu
from core.project_manager import ProjectManager
import os
import pandas as pd

class MainWindow(QMainWindow):
    """
    Main application window for Open SEA with worksheet and plotting.
    """
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Open SEA - Scientific Environment for Analytical Chemistry")
        self.resize(1024, 768)

        # Components
        self.sheet_container = SheetContainer()
        self.sheet = self.sheet_container.sheet
        self.plot_area = PlotWindow()

        # Connect Sheet notifications
        self.sheet.statusBar_message_request.connect(lambda msg: self.statusBar().showMessage(msg, 5000))

        # Splitter Layout
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.sheet_container)
        self.splitter.addWidget(self.plot_area)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 1)
        
        self.setCentralWidget(self.splitter)

        # Persistence
        self.project_manager = ProjectManager()

        # Menus
        self.init_menus()

        # Toolbar
        self.init_toolbar()
        self.init_visual_toolbar()

        # Status Bar
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("Ready")
        
        # Styled Coordinate Display
        self.coord_label = QLabel("X: ---, Y: ---")
        self.coord_label.setStyleSheet("""
            QLabel {
                background-color: black;
                color: #39FF14; /* Brilliant Neon Green */
                font-family: 'Consolas', monospace;
                font-weight: bold;
                padding: 2px 10px;
                border: 1px solid #333;
                border-radius: 4px;
            }
        """)
        self.statusBar().addPermanentWidget(self.coord_label)
        
        # Connect Pointer signals
        self.plot_area.point_selected.connect(self.update_status_coords)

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

        elif icon_type == "pointer":
            # Simple cursor arrow
            painter.setPen(QPen(QColor("black"), 1.5))
            painter.setBrush(QColor("black"))
            
            # Triangle for cursor head
            from PyQt6.QtGui import QPolygon
            from PyQt6.QtCore import QPoint
            poly = QPolygon([
                QPoint(10, 8),
                QPoint(10, 24),
                QPoint(16, 20),
                QPoint(22, 24),
                QPoint(10, 8)
            ])
            painter.drawPolygon(poly)

        elif icon_type == "excel":
            # Excel-like icon (Greenish grid/document)
            painter.setPen(QPen(QColor("#1D6F42"), 1)) # Excel Green
            painter.setBrush(QColor("#EBF1DE"))
            painter.drawRect(6, 4, 20, 24)
            
            # Draw a small "X" or grid lines
            painter.setPen(QPen(QColor("#1D6F42"), 1))
            painter.drawLine(10, 10, 22, 10)
            painter.drawLine(10, 16, 22, 16)
            painter.drawLine(10, 22, 18, 22)
            painter.drawLine(14, 4, 14, 28)

        painter.end()
        return QIcon(pixmap)

    def init_menus(self):
        menubar = self.menuBar()
        
        # File Menu
        self.file_menu = FileMenu(self)
        menubar.addMenu(self.file_menu)
        
        # Connect Actions
        self.file_menu.new_action.triggered.connect(self.new_project)
        self.file_menu.open_action.triggered.connect(self.open_project)
        self.file_menu.save_action.triggered.connect(self.save_project)
        self.file_menu.save_as_action.triggered.connect(self.save_project_as)
        self.file_menu.import_csv_action.triggered.connect(self.import_csv)
        self.file_menu.import_excel_action.triggered.connect(self.import_excel)
        self.file_menu.config_action.triggered.connect(self.open_settings)
        self.file_menu.exit_action.triggered.connect(self.close)

        # Data Handling Menu
        data_menu = menubar.addMenu("Data Handling")
        
        stats_action = QAction("Get statistics by column", self)
        stats_action.setStatusTip("Calculate Average, SD, and %CV for selected columns")
        stats_action.triggered.connect(self.open_statistics_dialog)
        data_menu.addAction(stats_action)

        data_menu.addSeparator()

        sanity_action = QAction("Run Sanity Check", self)
        sanity_action.setStatusTip("Scan for formatting errors and auto-fix them")
        sanity_action.triggered.connect(self.trigger_sanity_check)
        data_menu.addAction(sanity_action)

    def get_app_state(self):
        """Extracts the full state of the application for saving."""
        # 1. Sheet Data & Metadata
        rows = self.sheet.rowCount()
        cols = self.sheet.columnCount()
        
        data_rows = []
        for r in range(3, rows): # Start from data rows
            row_data = []
            for c in range(cols):
                item = self.sheet.item(r, c)
                row_data.append(item.text() if item else "")
            data_rows.append(row_data)
        
        # We use a headerless DataFrame for internal state to avoid collision issues
        df = pd.DataFrame(data_rows)
        
        # Sheet Metadata
        units = {}
        formulas = {}
        long_names = {}
        for c in range(cols):
            u_item = self.sheet.item(1, c)
            units[str(c)] = u_item.text() if u_item else ""
            
            f_item = self.sheet.item(2, c)
            formulas[str(c)] = f_item.text() if f_item else ""
            
            ln_item = self.sheet.item(0, c)
            long_names[str(c)] = ln_item.text() if ln_item else ""

        state = {
            'metadata': {
                'title': self.windowTitle(),
                'version': '1.0'
            },
            'sheet': {
                'data': df,
                'designations': {str(k): v for k, v in self.sheet.column_designations.items()},
                'units': units,
                'long_names': long_names,
                'formulas': formulas,
                'column_data_types': {str(k): v.value for k, v in self.sheet.column_data_types.items()},
                'column_time_formats': {str(k): v for k, v in self.sheet.column_time_formats.items()},
                'global_date_format': self.sheet.global_date_format,
                'row_count': rows,
                'col_count': cols
            },
            'plot': self.plot_area.plot_settings,
            'plot_type': self.plot_area.last_plot_type
        }
        return state

    def apply_app_state(self, state):
        """Restores the application state from a dictionary."""
        if not state:
            return

        self.sheet.blockSignals(True)
        try:
            # 1. Restore Sheet Structure and Metadata
            sheet_meta = state.get('sheet_metadata', {})
            df = state.get('data')

            if sheet_meta:
                rows = sheet_meta.get('row_count', (df.shape[0] + 3) if df is not None else 10)
                cols = sheet_meta.get('col_count', (df.shape[1]) if df is not None else 2)
                
                self.sheet.setRowCount(rows)
                self.sheet.setColumnCount(cols)
                self.sheet.clearContents()
                self.sheet.init_metadata_rows()
                
                # Restore designations
                designations = sheet_meta.get('designations', {})
                self.sheet.column_designations = {int(k): v for k, v in designations.items()}
                
                # Restore Metadata Rows
                long_names = sheet_meta.get('long_names', {})
                units = sheet_meta.get('units', {})
                formulas = sheet_meta.get('formulas', {})
                
                # Restore types and formats
                from gui.widgets.sheet import ColumnDataType
                data_types = sheet_meta.get('column_data_types', {})
                self.sheet.column_data_types = {int(k): ColumnDataType(v) for k, v in data_types.items()}
                self.sheet.column_time_formats = {int(k): v for k, v in sheet_meta.get('column_time_formats', {}).items()}
                self.sheet.global_date_format = sheet_meta.get('global_date_format', "DD/MM/YYYY")

                for c_str, val in long_names.items():
                    self.sheet.setItem(0, int(c_str), QTableWidgetItem(val))
                for c_str, val in units.items():
                    self.sheet.setItem(1, int(c_str), QTableWidgetItem(val))
                for c_str, val in formulas.items():
                    self.sheet.setItem(2, int(c_str), QTableWidgetItem(val))
                
                # Restore Data
                if df is not None:
                    for r_idx, row in df.iterrows():
                        if r_idx + 3 >= self.sheet.rowCount():
                            break
                        for c_idx, val in enumerate(row):
                            if c_idx >= self.sheet.columnCount():
                                break
                            if pd.notna(val) and str(val).strip() != "":
                                item = QTableWidgetItem(str(val))
                                self.sheet.setItem(r_idx + 3, c_idx, item)
                                # Validate restored items
                                self.sheet._validate_item(item)
                
                self.sheet.update_headers()
                self.sheet.style_metadata_rows()

            # 2. Restore Plot Settings
            plot_settings = state.get('plot_settings')
            plot_type = state.get('metadata', {}).get('plot_type', 'line') # Fallback to metadata if needed
            # Actually I added 'plot_type' to the top level of the state in get_app_state
            plot_type = state.get('plot_type', plot_type)

            if plot_settings:
                self.plot_area.apply_plot_settings(plot_settings)
                # Force plot type update
                self.plot_area.last_plot_type = plot_type
                
                # Trigger plot update if data exists
                datasets = self.sheet.get_data()
                if datasets:
                    self.plot_area.update_plot(datasets, plot_type)
        finally:
            self.sheet.blockSignals(False)
            # Trigger one final update for formulas if data was restored
            self.sheet.update_all_formulas()

    def new_project(self):
        """Resets the workspace state."""
        reply = QMessageBox.question(self, 'New Project', 
                                    "This will clear all current data. Continue?",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            # Default to 10 rows and 2 columns as established in ScientificSheet
            self.sheet.setRowCount(10)
            self.sheet.setColumnCount(2)
            self.sheet.clearContents()
            self.sheet.column_designations = {}
            self.sheet.init_metadata_rows()
            self.sheet.update_headers()
            self.plot_area.plot_widget.clear()
            self.plot_area.last_datasets = None
            self.statusBar().showMessage("New Project Created")
            self.project_manager.current_project_path = None

    def open_project(self):
        """Loads a .osp project file."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Project", "", "Open SEA Projects (*.osp)")
        if file_path:
            state = self.project_manager.load_project(file_path)
            if state:
                self.apply_app_state(state)
                self.statusBar().showMessage(f"Loaded project: {os.path.basename(file_path)}")
            else:
                QMessageBox.critical(self, "Error", "Failed to load project file.")

    def save_project(self):
        """Saves current state to existing .osp file or triggers Save As."""
        if self.project_manager.current_project_path:
            state = self.get_app_state()
            if self.project_manager.save_project(self.project_manager.current_project_path, state):
                self.statusBar().showMessage(f"Project saved: {os.path.basename(self.project_manager.current_project_path)}")
            else:
                QMessageBox.critical(self, "Error", "Failed to save project.")
        else:
            self.save_project_as()

    def save_project_as(self):
        """Triggers file dialog to save project."""
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Project As", "", "Open SEA Projects (*.osp)")
        if file_path:
            if not file_path.endswith(".osp"):
                file_path += ".osp"
            state = self.get_app_state()
            if self.project_manager.save_project(file_path, state):
                self.statusBar().showMessage(f"Project saved: {os.path.basename(file_path)}")
            else:
                QMessageBox.critical(self, "Error", "Failed to save project.")

    def init_toolbar(self):
        toolbar = QToolBar("Plotting Tools")
        toolbar.setIconSize(QSize(32, 32))
        self.addToolBar(toolbar)

        # Import CSV
        import_action = QAction(self.create_plot_icon("import"), "Import CSV", self)
        import_action.setStatusTip("Import data from a CSV file")
        import_action.triggered.connect(self.import_csv)
        toolbar.addAction(import_action)

        # Import Excel
        import_excel_action = QAction(self.create_plot_icon("excel"), "Import Excel", self)
        import_excel_action.setStatusTip("Import data from an Excel file")
        import_excel_action.triggered.connect(self.import_excel)
        toolbar.addAction(import_excel_action)
        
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
        
        v_toolbar.addSeparator()

        # Coordinate Pointer Tool
        self.pointer_action = QAction(self.create_plot_icon("pointer"), "Data Pointer", self)
        self.pointer_action.setCheckable(True)
        self.pointer_action.setStatusTip("Click on the plot to see data coordinates in the status bar")
        self.pointer_action.triggered.connect(self.plot_area.toggle_pointer_mode)
        v_toolbar.addAction(self.pointer_action)

    def update_status_coords(self, x, y):
        self.coord_label.setText(f"X: {x:.4f}, Y: {y:.4f}")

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
            try:
                from gui.dialogs import CSVImportDialog
                dialog = CSVImportDialog(self)
                if dialog.exec() == CSVImportDialog.DialogCode.Accepted:
                    options = dialog.get_options()
                    self.sheet.load_csv(file_path, options)
                    self.statusBar().showMessage(f"Loaded CSV: {os.path.basename(file_path)}")
            except Exception as e:
                QMessageBox.critical(self, "Import Error", f"Failed to import CSV:\n{e}")

    def import_excel(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Import Excel", "", "Excel Files (*.xlsx *.xls);;All Files (*)")
        if file_path:
            try:
                # Need to preview sheets first
                excel_file = pd.ExcelFile(file_path)
                sheet_names = excel_file.sheet_names
                
                from gui.dialogs import ExcelImportDialog
                dialog = ExcelImportDialog(sheet_names, self)
                if dialog.exec() == ExcelImportDialog.DialogCode.Accepted:
                    options = dialog.get_options()
                    self.sheet.load_excel(file_path, options)
                    self.statusBar().showMessage(f"Loaded Excel: {os.path.basename(file_path)} [{options['sheet_name']}]")
            except Exception as e:
                QMessageBox.critical(self, "Import Error", f"Failed to read Excel file:\n{e}")

    def handle_plot(self, plot_type):
        datasets = self.sheet.get_data()
        
        if not datasets:
            QMessageBox.warning(self, "Incomplete Selection", 
                               "Please designate at least one X and one Y column with numeric data.")
            return

        # Pass all datasets to the plot area
        self.plot_area.update_plot(datasets, plot_type)
        self.statusBar().showMessage(f"Generated {plot_type} plot with {len(datasets)} series.")

    def open_statistics_dialog(self):
        column_names = self.sheet.get_column_names()
        dialog = StatisticsDialog(column_names, self)
        if dialog.exec() == StatisticsDialog.DialogCode.Accepted:
            selected_indices, stats_to_calc = dialog.get_selection()
            
            if not selected_indices:
                QMessageBox.warning(self, "No Selection", "Please select at least one column.")
                return
                
            results = []
            for idx in selected_indices:
                data = self.sheet.get_numeric_data(idx)
                col_name = column_names[idx]
                col_stats = calculate_statistics(data, stats_to_calc)
                col_stats['Column'] = col_name
                
                # Reorder so Column is first
                ordered_stats = {'Column': col_name}
                ordered_stats.update({s: col_stats.get(s, "N/A") for s in stats_to_calc})
                results.append(ordered_stats)
            
            self.stats_window = StatisticsResultWindow(results, self)
            self.stats_window.show()

    def open_settings(self):
        from gui.dialogs import SettingsDialog
        current_settings = {'date_format': getattr(self, 'global_date_format', 'DD/MM/YYYY')}
        dialog = SettingsDialog(self, current_settings)
        if dialog.exec() == SettingsDialog.DialogCode.Accepted:
            new_settings = dialog.get_settings()
            self.global_date_format = new_settings['date_format']
            self.sheet.set_date_format(self.global_date_format)
            self.statusBar().showMessage(f"Date format set to: {self.global_date_format}")

    def trigger_sanity_check(self):
        from gui.dialogs import SanityCheckDialog
        report = self.sheet.run_sanity_check()
        
        column_names = self.sheet.get_column_names()
        
        if not report:
            QMessageBox.information(self, "Sanity Check", "No formatting errors found. Your data is clean!")
            return

        dialog = SanityCheckDialog(report, column_names, self)
        if dialog.exec() == SanityCheckDialog.DialogCode.Accepted:
            selected_cols = dialog.get_selected_columns()
            for col in selected_cols:
                self.sheet.sanitize_column(col)
            self.statusBar().showMessage(f"Sanitized {len(selected_cols)} columns.")
