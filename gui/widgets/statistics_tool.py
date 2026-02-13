from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QListWidget, QListWidgetItem, QCheckBox, 
                             QPushButton, QTableWidget, QTableWidgetItem, 
                             QMainWindow, QWidget, QAbstractItemView, QApplication)
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtCore import Qt
import numpy as np

class StatisticsDialog(QDialog):
    """
    Dialog to select columns and statistics to calculate.
    """
    def __init__(self, column_names, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Get Statistics by Column")
        self.resize(400, 500)
        self.column_names = column_names
        self.selected_columns = []
        self.selected_stats = []
        
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        
        layout.addWidget(QLabel("Select Columns:"))
        self.column_list = QListWidget()
        self.column_list.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        for name in self.column_names:
            self.column_list.addItem(name)
        layout.addWidget(self.column_list)
        
        layout.addWidget(QLabel("Select Statistics:"))
        self.check_avg = QCheckBox("Average (Mean)")
        self.check_avg.setChecked(True)
        self.check_sd = QCheckBox("Standard Deviation (SD)")
        self.check_sd.setChecked(True)
        self.check_cv = QCheckBox("% Coefficient of Variation (%CV)")
        self.check_cv.setChecked(True)
        
        layout.addWidget(self.check_avg)
        layout.addWidget(self.check_sd)
        layout.addWidget(self.check_cv)
        
        btn_layout = QHBoxLayout()
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)
        
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

    def get_selection(self):
        """Returns (list of indices, list of stat names)."""
        selected_indices = [idx.row() for idx in self.column_list.selectedIndexes()]
        stats = []
        if self.check_avg.isChecked(): stats.append("Average")
        if self.check_sd.isChecked(): stats.append("SD")
        if self.check_cv.isChecked(): stats.append("%CV")
        return selected_indices, stats

class CopyableTable(QTableWidget):
    """A QTableWidget that supports Ctrl+C copying to clipboard."""
    def keyPressEvent(self, event: QKeyEvent):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_C:
            self.copy_to_clipboard()
            return
        super().keyPressEvent(event)

    def copy_to_clipboard(self):
        selection = self.selectedRanges()
        if not selection:
            return
        
        r = selection[0]
        rows = []
        for row in range(r.topRow(), r.bottomRow() + 1):
            row_data = []
            for col in range(r.leftColumn(), r.rightColumn() + 1):
                item = self.item(row, col)
                row_data.append(item.text() if item else "")
            rows.append("\t".join(row_data))
        
        QApplication.clipboard().setText("\n".join(rows))

class StatisticsResultWindow(QMainWindow):
    """
    Window to display calculated statistics.
    """
    def __init__(self, data_results, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Column Statistics Results")
        self.resize(600, 400)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # data_results should be a list of dicts: 
        # {'Column': str, 'Average': float, 'SD': float, '%CV': float}
        
        if not data_results:
            layout.addWidget(QLabel("No data to display."))
            return
            
        columns = list(data_results[0].keys())
        self.table = CopyableTable(len(data_results), len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        
        for r, res in enumerate(data_results):
            for c, col_name in enumerate(columns):
                val = res.get(col_name, "")
                if isinstance(val, float):
                    val_str = f"{val:.4f}"
                else:
                    val_str = str(val)
                self.table.setItem(r, c, QTableWidgetItem(val_str))
        
        self.table.resizeColumnsToContents()
        layout.addWidget(self.table)
        
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.close)
        layout.addWidget(self.btn_close)

def calculate_statistics(data, stats_to_calc):
    """
    Helper to calculate specific stats for a numeric list.
    """
    results = {}
    if not data:
        return {s: "N/A" for s in stats_to_calc}
    
    arr = np.array(data)
    if "Average" in stats_to_calc:
        results["Average"] = np.mean(arr)
    if "SD" in stats_to_calc:
        results["SD"] = np.std(arr, ddof=1) # Sample SD
    if "%CV" in stats_to_calc:
        mean = np.mean(arr)
        sd = np.std(arr, ddof=1)
        if mean != 0:
            results["%CV"] = (sd / mean) * 100
        else:
            results["%CV"] = np.nan
            
    return results
