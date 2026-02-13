from PyQt6.QtWidgets import QMenu
from PyQt6.QtGui import QAction

class FileMenu(QMenu):
    """
    Standard File Menu for Open SEA.
    """
    def __init__(self, parent=None):
        super().__init__("&File", parent)
        self.init_actions()

    def init_actions(self):
        # New Project
        self.new_action = QAction("&New Project", self)
        self.new_action.setShortcut("Ctrl+N")
        self.addAction(self.new_action)

        # Open Project
        self.open_action = QAction("&Open Project...", self)
        self.open_action.setShortcut("Ctrl+O")
        self.addAction(self.open_action)

        self.addSeparator()

        # Save Project
        self.save_action = QAction("&Save Project", self)
        self.save_action.setShortcut("Ctrl+S")
        self.addAction(self.save_action)

        # Save Project As
        self.save_as_action = QAction("Save Project &As...", self)
        self.save_as_action.setShortcut("Ctrl+Shift+S")
        self.addAction(self.save_as_action)

        self.addSeparator()

        # Import Submenu
        self.import_menu = self.addMenu("&Import Data")
        
        self.import_csv_action = QAction("Import &CSV...", self)
        self.import_menu.addAction(self.import_csv_action)

        self.import_excel_action = QAction("Import &Excel...", self)
        self.import_excel_action.setEnabled(True) 
        self.import_menu.addAction(self.import_excel_action)

        self.addSeparator()

        self.config_action = QAction("Con&figuration...", self)
        self.addAction(self.config_action)

        self.addSeparator()

        # Exit
        self.exit_action = QAction("E&xit", self)
        self.exit_action.setShortcut("Alt+F4")
        self.addAction(self.exit_action)
