from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QMenu, QHeaderView, QMessageBox
from PyQt6.QtCore import Qt
import pandas as pd

class ScientificSheet(QTableWidget):
    """
    A scientific worksheet for data entry with X/Y/Error designations and CSV support.
    """
    def __init__(self, rows=50, cols=10):
        super().__init__(rows, cols)
        self.column_designations = {} # col_index: 'X', 'Y', 'xErr', 'yErr'
        self.init_ui()
        self.apply_styling()
        self.init_metadata_rows()

    def init_ui(self):
        self.update_headers()
        self.horizontalHeader().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.horizontalHeader().customContextMenuRequested.connect(self.show_header_menu)

    def init_metadata_rows(self):
        """
        Initializes the first two rows as metadata rows (Long Name, Units).
        """
        # Ensure we have enough rows
        if self.rowCount() < 2:
            self.setRowCount(2)
            
        # Set row headers for metadata
        self.setVerticalHeaderItem(0, QTableWidgetItem("Long Name"))
        self.setVerticalHeaderItem(1, QTableWidgetItem("Units"))
        
        # Initialize with default values
        for col in range(self.columnCount()):
            if not self.item(0, col):
                self.setItem(0, col, QTableWidgetItem(f"Variable {col+1}"))
            if not self.item(1, col):
                self.setItem(1, col, QTableWidgetItem(""))
                
        # Style metadata rows slightly differently?
        # For now, relying on side headers to distinguish.

    def apply_styling(self):
        """
        Applies Excel/Origin-like styling to the table headers.
        """
        self.setStyleSheet("""
            QHeaderView::section {
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                                  stop:0 #E0E0E0, stop:1 #D0D0D0);
                color: black;
                font-weight: bold;
                border: 1px solid #A0A0A0;
                padding: 4px;
            }
            QTableWidget {
                gridline-color: #D0D0D0;
                selection-background-color: #A0C0E0;
                selection-color: black;
            }
        """)

    def update_headers(self):
        for i in range(self.columnCount()):
            char = chr(65 + i) if i < 26 else f"Col{i+1}" # Simple A-Z then Col27...
            
            # Default logic: 0->X, 1->Y, others->Y if not set
            if i not in self.column_designations:
                if i == 0: self.column_designations[i] = "X"
                else: self.column_designations[i] = "Y"
            
            role = self.column_designations[i]
            label = f"{char}({role})"
            
            self.setHorizontalHeaderItem(i, QTableWidgetItem(label))

    def show_header_menu(self, pos):
        col = self.horizontalHeader().visualIndexAt(pos.x())
        menu = QMenu(self)
        
        set_x = menu.addAction("Set as X")
        set_y = menu.addAction("Set as Y")
        set_x_err = menu.addAction("Set as X Error")
        set_y_err = menu.addAction("Set as Y Error")
        menu.addSeparator()
        clear_data = menu.addAction("Clear Data")
        
        action = menu.exec(self.horizontalHeader().mapToGlobal(pos))
        
        if action == set_x:
            self.column_designations[col] = "X"
        elif action == set_y:
            self.column_designations[col] = "Y"
        elif action == set_x_err:
            self.column_designations[col] = "xErr"
        elif action == set_y_err:
            self.column_designations[col] = "yErr"
        elif action == clear_data:
            # Clear data starting from row 2
            for row in range(2, self.rowCount()):
                self.setItem(row, col, QTableWidgetItem(""))
                
        if action in [set_x, set_y, set_x_err, set_y_err]:
            self.update_headers()

    def load_csv(self, file_path):
        try:
            df = pd.read_csv(file_path)
            
            # Reset table to fit data + metadata rows
            self.setRowCount(df.shape[0] + 10 + 2) # Add buffer + 2 metadata rows
            self.setColumnCount(max(df.shape[1], 10))
            self.clearContents() # Close enough to clear, but preserves headers often
            
            # Re-init metadata rows/headers just in case
            self.init_metadata_rows()
            
            # Reset designations (optional, maybe keep?)
            self.column_designations = {}
            
            # Populate data starting at row 2
            # Use CSV headers as "Long Name"
            for col_idx, col_name in enumerate(df.columns):
                # Set Long Name
                self.setItem(0, col_idx, QTableWidgetItem(str(col_name)))
                # Set Units (empty for now)
                self.setItem(1, col_idx, QTableWidgetItem(""))
                
                for row_idx, value in enumerate(df[col_name]):
                    item = QTableWidgetItem(str(value))
                    self.setItem(row_idx + 2, col_idx, item) # Shift by 2
                    
            self.update_headers()
            
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to load CSV:\n{e}")

    def get_data(self):
        """
        Returns a list of datasets for multi-series plotting.
        Each dataset: (x_data, y_data, x_err, y_err, x_label, y_label)
        """
        series_definitions = []
        active_x_col = None

        # Pass 1: Identify Series Relationships
        for col in range(self.columnCount()):
            role = self.column_designations.get(col)
            if role == 'X':
                active_x_col = col
            elif role == 'Y':
                if active_x_col is not None:
                    # Check for errors on the column immediately to the right
                    # "xerr and y err must apply to the column at left of them"
                    # means error is at i, applies to i-1.
                    
                    x_err_col = None
                    if self.column_designations.get(active_x_col + 1) == 'xErr':
                        x_err_col = active_x_col + 1
                        
                    y_err_col = None
                    if self.column_designations.get(col + 1) == 'yErr':
                        y_err_col = col + 1
                        
                    series_definitions.append({
                        'x': active_x_col,
                        'y': col,
                        'xe': x_err_col,
                        'ye': y_err_col
                    })

        if not series_definitions:
            return []

        all_series_data = []
        
        # Pass 2: Extract Data for each series
        for s in series_definitions:
            x_data, y_data, x_err, y_err = [], [], [], []
            
            # Label Generation
            def get_full_label(c):
                name = self.item(0, c).text() if self.item(0, c) else f"Col {c+1}"
                unit = self.item(1, c).text() if self.item(1, c) else ""
                return f"{name} ({unit})" if unit else name

            x_label = get_full_label(s['x'])
            y_label = get_full_label(s['y'])

            for row in range(2, self.rowCount()):
                def get_val(c):
                    if c is None: return None
                    item = self.item(row, c)
                    if item and item.text():
                        try:
                            return float(item.text())
                        except ValueError:
                            return None
                    return None

                vx = get_val(s['x'])
                vy = get_val(s['y'])
                
                if vx is not None and vy is not None:
                    x_data.append(vx)
                    y_data.append(vy)
                    
                    if s['xe'] is not None:
                        ve = get_val(s['xe'])
                        x_err.append(ve if ve is not None else 0.0)
                    if s['ye'] is not None:
                        ve = get_val(s['ye'])
                        y_err.append(ve if ve is not None else 0.0)

            all_series_data.append((
                x_data, y_data, 
                (x_err if s['xe'] is not None else None),
                (y_err if s['ye'] is not None else None),
                x_label, y_label
            ))

        return all_series_data
