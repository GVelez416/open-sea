from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QMenu, QHeaderView, QMessageBox, QApplication, QWidget, QPushButton, QGridLayout, QStyledItemDelegate, QLineEdit, QCompleter
from PyQt6.QtGui import QKeyEvent, QColor, QBrush
from PyQt6.QtCore import Qt, pyqtSignal
from enum import Enum
import pandas as pd
import numpy as np
import re

class ColumnDataType(Enum):
    NUMERIC = "Numeric"
    CATEGORICAL = "Categorical"
    TIME = "Time"

DATE_FORMAT_MAP = {
    "DD/MM/YYYY": "%d/%m/%Y",
    "MM/DD/YYYY": "%m/%d/%Y",
    "YYYY-MM-DD": "%Y-%m-%d"
}

FORMULA_FUNCTIONS = {
    "AVERAGE": "Average of selected columns. Usage: AVERAGE(A, B, ...)",
    "SD": "Standard Deviation of selected columns. Usage: SD(A, B, ...)",
    "RSD": "Relative Standard Deviation (%CV). Usage: RSD(A, B, ...)"
}

def get_formula_tooltip():
    """Generates the formula guide tooltip from the registry."""
    lines = ["<b>Formula Guide:</b>", "Functions:"]
    for func, desc in FORMULA_FUNCTIONS.items():
        # Shorten for tooltip?
        syntax = desc.split("Usage: ")[1] if "Usage: " in desc else func
        lines.append(f" - {syntax}")
    lines.append("Math: +, -, *, /")
    lines.append("Variables: Use Column Letters (A, B, C...)")
    return "<br>".join(lines)

class FormulaDelegate(QStyledItemDelegate):
    """Provides autocomplete for the formula row."""
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        completer = QCompleter(list(FORMULA_FUNCTIONS.keys()), parent)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        # When activated, add parenthesis
        completer.activated.connect(lambda text: editor.setText(text + "("))
        editor.setCompleter(completer)
        return editor

class ScientificSheet(QTableWidget):
    """
    A scientific worksheet for data entry with X/Y/Error designations and CSV support.
    """
    # Signal to request status bar messages from parent
    statusBar_message_request = pyqtSignal(str)

    def __init__(self, rows: int = 50, cols: int = 10, parent: QWidget = None):
        """
        Initializes the scientific sheet.
        
        Args:
            rows: Number of initial rows.
            cols: Number of initial columns.
            parent: Parent widget.
        """
        super().__init__(rows, cols)
        self.column_designations: dict[int, str] = {} # col_index: 'X', 'Y', 'xErr', 'yErr'
        self.column_data_types: dict[int, ColumnDataType] = {}    # col_index: ColumnDataType
        self.column_time_formats: dict[int, str] = {}  # col_index: "HH:mm:ss"
        self.global_date_format: str = "DD/MM/YYYY" 
        self.init_ui()
        self.apply_styling()
        self.init_metadata_rows()
        self.setRowHidden(2, True) # Formula row hidden by default
        
        # Set delegate for Formula Row (Row 2)
        self.setItemDelegateForRow(2, FormulaDelegate(self))
        
        self.itemChanged.connect(self.handle_item_changed)
        self._updating_formulas: bool = False # Prevent recursion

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
        self.setVerticalHeaderItem(2, QTableWidgetItem("Formula"))
        
        tooltip = get_formula_tooltip()
        
        # Initialize with default values
        for col in range(self.columnCount()):
            if not self.item(0, col):
                self.setItem(0, col, QTableWidgetItem(f"Variable {col+1}"))
            if not self.item(1, col):
                self.setItem(1, col, QTableWidgetItem(""))
            if not self.item(2, col):
                formula_item = QTableWidgetItem("")
                formula_item.setToolTip(tooltip)
                self.setItem(2, col, formula_item)
                
        self.style_metadata_rows()

    def style_metadata_rows(self):
        """Applies light blue background to metadata rows."""
        light_blue = QColor('#9edae5')
        for row in range(min(3, self.rowCount())):
            for col in range(self.columnCount()):
                item = self.item(row, col)
                if item:
                    item.setBackground(QBrush(light_blue))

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
            
            # Data Type Icon
            dtype = self.column_data_types.get(i, ColumnDataType.NUMERIC)
            icon = ""
            if dtype == ColumnDataType.CATEGORICAL:
                icon = " 🏷️"
            elif dtype == ColumnDataType.TIME:
                icon = " 🕒"
            
            label = f"{char}({role}){icon}"
            
            self.setHorizontalHeaderItem(i, QTableWidgetItem(label))

    def show_header_menu(self, pos):
        col = self.horizontalHeader().visualIndexAt(pos.x())
        menu = QMenu(self)
        
        set_x = menu.addAction("Set as X")
        set_y = menu.addAction("Set as Y")
        set_x_err = menu.addAction("Set as X Error")
        set_y_err = menu.addAction("Set as Y Error")
        menu.addSeparator()
        
        # Data Type Sub-menu
        type_menu = menu.addMenu("Set Data Type")
        set_numeric = type_menu.addAction("Numeric")
        set_categorical = type_menu.addAction("Categorical")
        set_time = type_menu.addAction("Time/Date")
        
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
        elif action == set_numeric:
            self.column_data_types[col] = ColumnDataType.NUMERIC
            self.update_headers()
            # Trigger validation refresh
            for r in range(3, self.rowCount()):
                item = self.item(r, col)
                if item: self.handle_item_changed(item)
        elif action == set_categorical:
            self.column_data_types[col] = ColumnDataType.CATEGORICAL
            self.update_headers()
            # Clear highlights
            for r in range(3, self.rowCount()):
                item = self.item(r, col)
                if item: item.setBackground(QBrush(Qt.GlobalColor.transparent))
        elif action == set_time:
            self.column_data_types[col] = ColumnDataType.TIME
            if col not in self.column_time_formats:
                self.column_time_formats[col] = "HH:mm:ss"
            self.update_headers()
        elif action == clear_data:
            # Clear data starting from row 2
            for row in range(2, self.rowCount()):
                self.setItem(row, col, QTableWidgetItem(""))
                
        if action in [set_x, set_y, set_x_err, set_y_err]:
            self.update_headers()

    def set_date_format(self, fmt: str):
        """
        Updates the global date format, reformats existing values, and triggers a re-validation.
        
        Args:
            fmt: New date format string (e.g., "DD/MM/YYYY").
        """
        old_fmt = self.global_date_format
        self.global_date_format = fmt
        
        # Actual strftime patterns
        old_pattern = DATE_FORMAT_MAP.get(old_fmt, "%d/%m/%Y")
        new_pattern = DATE_FORMAT_MAP.get(fmt, "%d/%m/%Y")

        self._updating_formulas = True # Block intermediate updates
        try:
            for col in range(self.columnCount()):
                if self.column_data_types.get(col) == ColumnDataType.TIME:
                    for row in range(3, self.rowCount()):
                        item = self.item(row, col)
                        if item and item.text():
                            text = item.text().strip()
                            try:
                                # Try to parse with OLD format and convert to NEW
                                # Use errors='raise' to ensure we fall to the next block if format doesn't match
                                dt = pd.to_datetime(text, format=old_pattern, errors='raise')
                                item.setText(dt.strftime(new_pattern))
                                item.setBackground(QBrush(Qt.GlobalColor.transparent))
                            except:
                                # If it fails old format, maybe it's already in new or just invalid
                                try:
                                    # Just validate with new format
                                    pd.to_datetime(text, format=new_pattern, errors='raise')
                                    item.setBackground(QBrush(Qt.GlobalColor.transparent))
                                except:
                                    # Try a standard time format as fallback
                                    try:
                                        pd.to_datetime(text, format="%H:%M:%S", errors='raise')
                                        item.setBackground(QBrush(Qt.GlobalColor.transparent))
                                    except:
                                        try:
                                            pd.to_datetime(text, format="%H:%M", errors='raise')
                                            item.setBackground(QBrush(Qt.GlobalColor.transparent))
                                        except:
                                            item.setBackground(QBrush(QColor("#FFCCCC")))
        finally:
            self._updating_formulas = False
            
        self.update_all_formulas()

    def sanitize_column(self, col_idx: int):
        """
        Cleans data in a column: strips whitespace, replaces commas with dots for numeric.
        Preserves characters like °, ±, μ.
        
        Args:
            col_idx: Index of the column to sanitize.
        """
        self._updating_formulas = True
        try:
            dtype = self.column_data_types.get(col_idx, ColumnDataType.NUMERIC)
            for row in range(3, self.rowCount()):
                item = self.item(row, col_idx)
                if item and item.text():
                    text = item.text().strip()
                    if dtype == ColumnDataType.NUMERIC:
                        # Replace comma with dot if it looks like a number
                        # Regex: optional sign/symbol, digits, comma, digits, optional symbol
                        # Actually simpler to just replace all commas with dots if they are between digits
                        text = re.sub(r'(\d),(\d)', r'\1.\2', text)
                        # Remove whitespace around symbols
                        text = re.sub(r'\s*([°±μ])\s*', r'\1', text)
                    item.setText(text)
                    # Re-validate (indirectly via handle_item_changed logic)
                    self._validate_item(item)
        finally:
            self._updating_formulas = False
        self.update_all_formulas()

    def run_sanity_check(self) -> dict[int, int]:
        """
        Scans all columns and returns a report of errors.
        
        Returns:
            A dictionary mapping column index to error count.
        """
        report = {} # col_idx: count
        for col in range(self.columnCount()):
            errors = 0
            dtype = self.column_data_types.get(col, ColumnDataType.NUMERIC)
            for row in range(3, self.rowCount()):
                item = self.item(row, col)
                if item and item.text().strip():
                    if not self._is_valid(item.text().strip(), dtype):
                        errors += 1
            if errors > 0:
                report[col] = errors
        return report

    def _is_valid(self, text: str, dtype: ColumnDataType) -> bool:
        """
        Helper to check validity without setting background.
        
        Args:
            text: Cell content text.
            dtype: Data type to validate against.
            
        Returns:
            True if valid, False otherwise.
        """
        if not text: return True
        
        if dtype == ColumnDataType.NUMERIC:
            try:
                # Strip common chemical symbols and spaces for validation
                clean = re.sub(r'[°±μ\s]', '', text)
                if not clean: return False
                float(clean)
                return True
            except ValueError:
                return False
        elif dtype == ColumnDataType.TIME:
            pattern = DATE_FORMAT_MAP.get(self.global_date_format, "%d/%m/%Y")
            try:
                pd.to_datetime(text, format=pattern, errors='raise')
                return True
            except:
                # Check fallbacks HH:mm:ss, HH:mm
                for f in ["%H:%M:%S", "%H:%M"]:
                    try:
                        pd.to_datetime(text, format=f, errors='raise')
                        return True
                    except:
                        continue
                return False
        return True

    def _validate_item(self, item):
        """Internal helper to refresh background based on current content/type."""
        dtype = self.column_data_types.get(item.column(), ColumnDataType.NUMERIC)
        text = item.text().strip()
        if not text:
            item.setBackground(QBrush(Qt.GlobalColor.transparent))
            return

        if self._is_valid(text, dtype):
            item.setBackground(QBrush(Qt.GlobalColor.transparent))
        else:
            item.setBackground(QBrush(QColor("#FFCCCC")))

    def infer_column_type(self, values):
        """
        Heuristic to guess if a column is NUMERIC, TIME, or CATEGORICAL.
        """
        if not values:
            return ColumnDataType.NUMERIC
            
        numeric_hits = 0
        time_hits = 0
        total = 0
        
        for val in values:
            if not val or not str(val).strip():
                continue
            total += 1
            text = str(val).strip()
            
            # Test Numeric (allow for °±μ)
            if self._is_valid(text, ColumnDataType.NUMERIC):
                numeric_hits += 1
            
            # Test Time
            if self._is_valid(text, ColumnDataType.TIME):
                time_hits += 1
                
        if total == 0:
            return ColumnDataType.NUMERIC
            
        # Decision logic
        if time_hits / total > 0.7:
            return ColumnDataType.TIME
        if numeric_hits / total > 0.7:
            return ColumnDataType.NUMERIC
        return ColumnDataType.CATEGORICAL

    def add_column(self):
        """Inserts a new column at the end."""
        self.insertColumn(self.columnCount())
        self.update_headers()
        # Initialize metadata items
        col = self.columnCount() - 1
        self.setItem(0, col, QTableWidgetItem(f"Variable {col+1}"))
        self.setItem(1, col, QTableWidgetItem(""))
        formula_item = QTableWidgetItem("")
        formula_item.setToolTip(get_formula_tooltip())
        self.setItem(2, col, formula_item)
        self.style_metadata_rows()

    def remove_column(self):
        """Removes the last column."""
        if self.columnCount() > 1:
            self.removeColumn(self.columnCount() - 1)
            self.update_headers()

    def add_row(self):
        """Inserts a new row at the end."""
        self.insertRow(self.rowCount())
        # Apply styling explicitly to the new metadata rows if count was very small
        if self.rowCount() <= 3:
            self.style_metadata_rows()

    def remove_row(self):
        """Removes the last row (if not metadata)."""
        if self.rowCount() > 3:
            self.removeRow(self.rowCount() - 1)

    def load_csv(self, file_path, options=None):
        """
        Loads data from a CSV file with auto-detection, fault tolerance, and smart cleaning.
        """
        import csv
        try:
            if options is None:
                options = {'has_headers': True}
            
            # 1. Delimiter Detection
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    sample = f.read(2048)
                    sniffer = csv.Sniffer()
                    dialect = sniffer.sniff(sample, delimiters=[',', ';', '\t'])
                    sep = dialect.delimiter
                    quotechar = dialect.quotechar or '"'
            except:
                sep = ',' 
                quotechar = '"'

            # 2. Robust Parsing with csv.reader (handles quotes better)
            rows = []
            try:
                with open(file_path, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.reader(f, delimiter=sep, quotechar=quotechar, skipinitialspace=True)
                    for row in reader:
                        # Clean each field: strip whitespace and quotes (reader does quotes, but let's be sure)
                        clean_row = [str(cell).strip() for cell in row]
                        rows.append(clean_row)
            except Exception as e:
                print(f"Safe CSV reader failed: {e}")
                return

            if not rows:
                return

            # Determine headers
            if options.get('has_headers'):
                headers = rows[0]
                data_rows = rows[1:]
            else:
                headers = [f"Variable {i+1}" for i in range(len(rows[0]))]
                data_rows = rows

            # 3. Populate Sheet - Fault-tolerant normalization:
            # If a row has different column count than headers, treat it as a "bad" raw line in Col 0
            normalized_rows = []
            for row in data_rows:
                if len(row) != len(headers):
                    raw_line = sep.join(row)
                    new_row = [raw_line] + [""] * (len(headers) - 1)
                    normalized_rows.append(new_row)
                else:
                    normalized_rows.append(row)

            self._populate_from_dataframe(pd.DataFrame(normalized_rows, columns=headers), has_headers=options.get('has_headers', True))
            self.statusBar_message_request.emit("Import complete.")

        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Fatal error during CSV import:\n{e}")

    def _populate_from_dataframe(self, df: pd.DataFrame, has_headers: bool = True):
        """
        Shared logic to populate the sheet from a pandas DataFrame.
        
        Args:
            df: The DataFrame containing variables.
            has_headers: Whether to use DataFrame columns as Long Names.
        """
        self.setRowCount(df.shape[0] + 10 + 3)
        self.setColumnCount(max(df.shape[1], 10))
        self.clearContents()
        self.init_metadata_rows()
        self.column_designations = {}

        error_count = 0
        for col_idx, col_name in enumerate(df.columns):
            # Set Long Name
            ln = str(col_name) if has_headers else f"Variable {col_idx+1}"
            self.setItem(0, col_idx, QTableWidgetItem(ln))
            
            # Extract data and infer type
            col_values = [str(v) if pd.notna(v) else "" for v in df.iloc[:, col_idx]]
            dtype = self.infer_column_type(col_values)
            self.column_data_types[col_idx] = dtype
            
            for row_idx, value in enumerate(col_values):
                item = QTableWidgetItem(value)
                self.setItem(row_idx + 3, col_idx, item)
                if value and not self._is_valid(value, dtype):
                    item.setBackground(QBrush(QColor("#FFCCCC")))
                    error_count += 1
        
        self.update_headers()
        self.style_metadata_rows()
        
        if error_count > 0:
            self.statusBar_message_request.emit(
                f"Import complete: {error_count} cells have formatting errors (highlighted in red)."
            )
        else:
            self.statusBar_message_request.emit("Import complete. All data validated.")

    def load_excel(self, file_path: str, options: dict):
        """
        Loads data from an Excel file based on provided options.
        Options: {sheet_name, col_range, row_range, has_headers}
        """
        try:
            # Parse Ranges
            usecols = options.get('col_range') if options.get('col_range') else None
            
            # Row range handling (very simplified: start:end)
            skiprows = None
            nrows = None
            row_range = options.get('row_range')
            if row_range and ':' in row_range:
                try:
                    start, end = row_range.split(':')
                    # Pandas read_excel skiprows is 0-indexed, but users might think 1-indexed
                    skiprows = int(start) - 1 if start else None
                    if end:
                        nrows = int(end) - (int(start) if start else 1) + 1
                except:
                    pass

            header = 0 if options.get('has_headers') else None
            
            df = pd.read_excel(
                file_path, 
                sheet_name=options.get('sheet_name'),
                usecols=usecols,
                skiprows=skiprows,
                nrows=nrows,
                header=header
            )
            
            self._populate_from_dataframe(df, has_headers=options.get('has_headers', True))
            
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to load Excel:\n{e}")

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

            for row in range(3, self.rowCount()):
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

    def keyPressEvent(self, event: QKeyEvent):
        """Handle copy/paste shortcuts."""
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_C:
                self.copy_to_clipboard()
                return
            elif event.key() == Qt.Key.Key_V:
                self.paste_from_clipboard()
                return
        super().keyPressEvent(event)

    def copy_to_clipboard(self):
        """Copy selected cells to clipboard in TSV format (Excel compatible)."""
        selection = self.selectedRanges()
        if not selection:
            return

        # Simplified: take the first selection range
        r = selection[0]
        rows = []
        for row in range(r.topRow(), r.bottomRow() + 1):
            row_data = []
            for col in range(r.leftColumn(), r.rightColumn() + 1):
                item = self.item(row, col)
                row_data.append(item.text() if item else "")
            rows.append("\t".join(row_data))
        
        QApplication.clipboard().setText("\n".join(rows))

    def paste_from_clipboard(self):
        """Paste TSV data from clipboard starting at current cell."""
        text = QApplication.clipboard().text()
        if not text:
            return

        rows = text.splitlines()
        current_row = self.currentRow()
        current_col = self.currentColumn()

        for i, row_text in enumerate(rows):
            if current_row + i >= self.rowCount():
                break
            
            cells = row_text.split("\t")
            for j, cell_text in enumerate(cells):
                if current_col + j >= self.columnCount():
                    break
                
                # Check if we are trying to paste into metadata rows (optional restriction?)
                # For now, allow it but maybe warn if it's the role row (which is just visual header)
                # Row 0 and 1 are metadata.
                self.setItem(current_row + i, current_col + j, QTableWidgetItem(cell_text))
        
        self.update_headers() # In case metadata names changed

    def get_column_names(self):
        """Returns a list of labels for all columns."""
        names = []
        for i in range(self.columnCount()):
            char = chr(65 + i) if i < 26 else f"Col{i+1}"
            role = self.column_designations.get(i, "Y")
            name = self.item(0, i).text() if self.item(0, i) else f"Variable {i+1}"
            names.append(f"{char}({role}): {name}")
        return names

    def get_numeric_data(self, col_index):
        """Returns a list of numeric values from a column (skipping metadata)."""
        data = []
        for row in range(3, self.rowCount()):
            item = self.item(row, col_index)
            if item and item.text():
                try:
                    data.append(float(item.text()))
                except ValueError:
                    continue
        return data

    def handle_item_changed(self, item):
        """Reactive updates for formulas."""
        if self._updating_formulas:
            return
            
        row = item.row()
        col = item.column()
        
        # If formula changed or data changed, we might need a re-calc
        # If metadata row 2 (Formula) changed, re-calc that column
        if row == 2:
            self.update_column_formula(col)
        elif row >= 3:
            # Data validation for Numeric columns
            dtype = self.column_data_types.get(col, ColumnDataType.NUMERIC)
            if dtype == ColumnDataType.NUMERIC:
                text = item.text().strip()
                if text:
                    if re.match(r'^\d{1,2}/\d{1,2}/\d{2}$', text):
                        # Year auto-correction logic as before
                        base = text[:-2]
                        year = text[-2:]
                        item.setText(f"{base}20{year}")
                        return # handle_item_changed will re-fire
                    
                    self._validate_item(item)
                else:
                    item.setBackground(QBrush(Qt.GlobalColor.transparent))
            elif dtype == ColumnDataType.TIME:
                text = item.text().strip()
                if text:
                    # Year auto-correction: xx/xx/26 -> xx/xx/2026
                    if re.match(r'^\d{1,2}/\d{1,2}/\d{2}$', text):
                        base = text[:-2]
                        year = text[-2:]
                        text = f"{base}20{year}"
                        self._updating_formulas = True
                        item.setText(text)
                        self._updating_formulas = False

                    self._validate_item(item)
                else:
                    item.setBackground(QBrush(Qt.GlobalColor.transparent))
            
            # Data changed, check all columns for formulas and update
            self.update_all_formulas(changed_col=col)

    def update_all_formulas(self, changed_col: int = None):
        """
        Refreshes all formula-based columns.
        
        Args:
            changed_col: If provided, only updates columns whose formulas depend on this column.
                         (Currently simple: updates all columns with formulas).
        """
        if self._updating_formulas: return
        self._updating_formulas = True
        try:
            for col in range(self.columnCount()):
                formula_item = self.item(2, col)
                if formula_item and formula_item.text().strip():
                    # Optimization: if changed_col is provided, we could check if it's in the formula
                    formula = formula_item.text().strip()
                    if changed_col is not None:
                        char = chr(65 + changed_col) if changed_col < 26 else ""
                        if char and char not in formula.upper():
                            # If the changed column is not referenced in the formula, skip update
                            # Note: this is a simple heuristic; doesn't handle multi-letter refs (Col27...)
                            continue
                    
                    self.run_formula_on_column(col, formula)
        finally:
            self._updating_formulas = False

    def update_column_formula(self, col):
        if self._updating_formulas: return
        self._updating_formulas = True
        try:
            formula_item = self.item(2, col)
            formula = formula_item.text().strip() if formula_item else ""
            self.run_formula_on_column(col, formula)
        finally:
            self._updating_formulas = False

    def run_formula_on_column(self, col, formula):
        if not formula:
            return
            
        # Case-insensitive parsing
        formula = formula.upper()
            
        # Supported functions from Registry (mapped to numpy/internal)
        def AVERAGE_FUNC(*args): return np.mean(args) if args else np.nan
        def SD_FUNC(*args): return np.std(args, ddof=1) if len(args) > 1 else np.nan
        def RSD_FUNC(*args):
            m = np.mean(args)
            if m == 0 or np.isnan(m): return np.nan
            return (np.std(args, ddof=1) / m) * 100

        # Context mapping registry names to internal implementations
        context = {
            "AVERAGE": AVERAGE_FUNC,
            "SD": SD_FUNC,
            "RSD": RSD_FUNC,
            "NP": np
        }

        # Replace Col references (A, B, C...) with data lookups
        for r in range(3, self.rowCount()):
            try:
                # Prepare a clean copy of formula for this row
                eval_string = formula
                
                # Find all potential col references (standalone A-Z)
                refs = re.findall(r'\b[A-Z]\b', eval_string)
                
                # Replace refs with values
                for ref in set(refs):
                    ref_col = ord(ref) - 65
                    if ref_col < 0 or ref_col >= self.columnCount():
                        continue
                    
                    val_item = self.item(r, ref_col)
                    val_text = val_item.text() if val_item and val_item.text() else ""
                    
                    # Handle data types
                    ref_dtype = self.column_data_types.get(ref_col, ColumnDataType.NUMERIC)
                    
                    if ref_dtype == ColumnDataType.TIME and val_text:
                        try:
                            pattern = DATE_FORMAT_MAP.get(self.global_date_format, "%d/%m/%Y")
                            # Use exact format if possible
                            ts = pd.to_datetime(val_text, format=pattern, errors='coerce')
                            if pd.isna(ts):
                                ts = pd.to_datetime(val_text, errors='coerce')
                            
                            if pd.notna(ts):
                                val = str(ts.to_julian_date())
                            else:
                                val = "0"
                        except:
                            val = "0"
                    else:
                        val = val_text if val_text else "0"
                        # Ensure val is numeric-like for eval
                        try:
                            float_val = float(val)
                            if np.isnan(float_val): val = "np.nan"
                            else: val = str(float_val)
                        except:
                            val = "0"
                    
                    eval_string = re.sub(r'\b' + ref + r'\b', val, eval_string)
                
                # Eval math
                result = eval(eval_string, {"__builtins__": None}, context)
                
                # Set item
                if isinstance(result, (float, np.float64)) and np.isnan(result):
                    res_str = ""
                elif isinstance(result, (float, np.float64)):
                    # Heuristic: if any input column was TIME, or if the result looks like a duration
                    # (Julian date difference < 1 usually for small intervals)
                    # For now, let's check if the formula string contains references to Time columns
                    # Or just try to format if the result is "time-like"
                    was_time_involved = any(self.column_data_types.get(ord(r)-65) == ColumnDataType.TIME for r in refs)
                    
                    if was_time_involved:
                        # Convert back from Julian days to duration HH:mm:ss
                        # result is in Julian days. A difference (like A-B) will be fractional days.
                        # Small values are likely durations. Use round to avoid 2:59:59 precision issues.
                        total_seconds = round(abs(result) * 86400)
                        hours = int(total_seconds // 3600)
                        minutes = int((total_seconds % 3600) // 60)
                        seconds = int(total_seconds % 60)
                        
                        sign = "-" if result < 0 and abs(result) > 1e-9 else ""
                        if hours > 24:
                            days = hours // 24
                            hours = hours % 24
                            res_str = f"{sign}{days}d {hours:02d}:{minutes:02d}:{seconds:02d}"
                        else:
                            res_str = f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"
                    else:
                        res_str = f"{result:.4f}"
                else:
                    res_str = str(result)
                self.setItem(r, col, QTableWidgetItem(res_str))
            except Exception as e:
                self.setItem(r, col, QTableWidgetItem("Error"))

class SheetContainer(QWidget):
    """
    Layout wrapper for ScientificSheet with dynamic 'Add' buttons.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.sheet = ScientificSheet(10, 2)
        
        self.init_ui()

    def init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1) # Tighter spacing
        
        # Add Column Button (TOP)
        self.add_col_btn = QPushButton("+")
        self.add_col_btn.setToolTip("Add Column")
        self.add_col_btn.setFixedHeight(20) # Height of horizontal header area
        self.add_col_btn.setFixedWidth(40)
        self.add_col_btn.setStyleSheet("""
            QPushButton {
                background-color: #D0D0D0;
                border: 1px solid #A0A0A0;
                color: #333;
                font-weight: bold;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QPushButton:hover {
                background-color: #C0C0C0;
            }
        """)
        self.add_col_btn.clicked.connect(self.sheet.add_column)
        # Position at (0, 1) - Above the sheet
        layout.addWidget(self.add_col_btn, 0, 1, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)
        
        # Remove Column Button (TOP)
        self.rem_col_btn = QPushButton("-")
        self.rem_col_btn.setToolTip("Remove Column")
        self.rem_col_btn.setFixedHeight(20)
        self.rem_col_btn.setFixedWidth(40)
        self.rem_col_btn.setStyleSheet("""
            QPushButton {
                background-color: #D0D0D0;
                border: 1px solid #A0A0A0;
                color: #A00; /* Reddish minus */
                font-weight: bold;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-left: 1px;
            }
            QPushButton:hover {
                background-color: #C0C0C0;
            }
        """)
        self.rem_col_btn.clicked.connect(self.sheet.remove_column)
        layout.addWidget(self.rem_col_btn, 0, 2, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)
        
        # Formula Toggle Button (f(x))
        self.formula_btn = QPushButton("f(x)")
        self.formula_btn.setToolTip(get_formula_tooltip())
        self.formula_btn.setFixedHeight(20)
        self.formula_btn.setFixedWidth(50)
        self.formula_btn.setCheckable(True)
        self.formula_btn.setStyleSheet("""
            QPushButton {
                background-color: #D0D0D0;
                border: 1px solid #A0A0A0;
                color: #333;
                font-family: 'Times New Roman', serif;
                font-style: italic;
                font-weight: bold;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                margin-left: 1px;
            }
            QPushButton:checked {
                background-color: #9edae5; /* Match metadata color */
            }
            QPushButton:hover {
                background-color: #C0C0C0;
            }
        """)
        self.formula_btn.clicked.connect(self.toggle_formula_row)
        layout.addWidget(self.formula_btn, 0, 3, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)

        # Add Row Button (LEFT)
        self.add_row_btn = QPushButton("+")
        self.add_row_btn.setToolTip("Add Row")
        self.add_row_btn.setFixedWidth(20) # Width of vertical header area
        self.add_row_btn.setFixedHeight(40)
        self.add_row_btn.setStyleSheet("""
            QPushButton {
                background-color: #D0D0D0;
                border: 1px solid #A0A0A0;
                color: #333;
                font-weight: bold;
                border-right: none;
                border-top-left-radius: 4px;
                border-bottom-left-radius: 4px;
            }
            QPushButton:hover {
                background-color: #C0C0C0;
            }
        """)
        self.add_row_btn.clicked.connect(self.sheet.add_row)
        # Position at (1, 0) - Left of the sheet
        layout.addWidget(self.add_row_btn, 1, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)

        # Remove Row Button (LEFT)
        self.rem_row_btn = QPushButton("-")
        self.rem_row_btn.setToolTip("Remove Row")
        self.rem_row_btn.setFixedWidth(20)
        self.rem_row_btn.setFixedHeight(40)
        self.rem_row_btn.setStyleSheet("""
            QPushButton {
                background-color: #D0D0D0;
                border: 1px solid #A0A0A0;
                color: #A00;
                font-weight: bold;
                border-right: none;
                border-top-left-radius: 4px;
                border-bottom-left-radius: 4px;
                margin-top: 1px;
            }
            QPushButton:hover {
                background-color: #C0C0C0;
            }
        """)
        self.rem_row_btn.clicked.connect(self.sheet.remove_row)
        layout.addWidget(self.rem_row_btn, 2, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        
        # Add Sheet at (1, 1) - Spanning multiple rows/cols
        layout.addWidget(self.sheet, 1, 1, 2, 3)
        
        # Adjust behavior so buttons don't push the sheet away
        layout.setColumnStretch(1, 0)
        layout.setColumnStretch(2, 0)
        layout.setColumnStretch(3, 1) 
        layout.setRowStretch(1, 0)
        layout.setRowStretch(2, 1)

    def toggle_formula_row(self):
        """Toggle visibility of the formula row (index 2)."""
        is_visible = not self.sheet.isRowHidden(2)
        self.sheet.setRowHidden(2, is_visible)
