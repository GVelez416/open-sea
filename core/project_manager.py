import json
import zipfile
import io
import pandas as pd
import os

class ProjectManager:
    """
    Handles project serialization and state management for Open SEA (.osp files).
    Projects are stored as compressed ZIP files containing JSON metadata and CSV data.
    """
    def __init__(self):
        self.current_project_path: str = None

    def save_project(self, file_path: str, state: dict) -> bool:
        """
        Serializes the application state into a .osp file.
        
        Args:
            file_path: Path to the .osp file to save.
            state: dictionary containing application state:
                {
                    'metadata': {...},
                    'sheet': {
                        'data': pd.DataFrame,
                        'metadata': {...}, # designations, units, formulas, etc.
                        'column_data_types': {...}, # NEW
                        'column_time_formats': {...}, # NEW
                        'global_date_format': "..." # NEW
                    },
                    'plot': {...}
                }
        
        Returns:
            True if saved successfully, False otherwise.
        """
        try:
            with zipfile.ZipFile(file_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                # 1. Save App Metadata
                metadata = state.get('metadata', {})
                zip_file.writestr('metadata.json', json.dumps(metadata, indent=4))

                # 2. Save Sheet Data (CSV)
                sheet_state = state.get('sheet', {})
                df = sheet_state.get('data')
                if df is not None:
                    csv_buffer = io.StringIO()
                    df.to_csv(csv_buffer, index=False)
                    zip_file.writestr('data.csv', csv_buffer.getvalue())

                # 3. Save Sheet Metadata (Designations, Units, Formulas)
                sheet_meta = {
                    'designations': sheet_state.get('designations', {}),
                    'units': sheet_state.get('units', {}),
                    'long_names': sheet_state.get('long_names', {}),
                    'formulas': sheet_state.get('formulas', {}),
                    'column_data_types': sheet_state.get('column_data_types', {}),
                    'column_time_formats': sheet_state.get('column_time_formats', {}),
                    'global_date_format': sheet_state.get('global_date_format', "DD/MM/YYYY"),
                    'row_count': sheet_state.get('row_count', 10),
                    'col_count': sheet_state.get('col_count', 2)
                }
                zip_file.writestr('sheet_metadata.json', json.dumps(sheet_meta, indent=4))

                # 4. Save Plot Settings
                plot_settings = state.get('plot', {})
                zip_file.writestr('plot_settings.json', json.dumps(plot_settings, indent=4))

            self.current_project_path = file_path
            return True
        except Exception as e:
            # Using a logger would be better, but for now we just handle it silently or return False
            return False

    def load_project(self, file_path: str) -> dict:
        """
        Loads the application state from a .osp file.
        
        Args:
            file_path: Path to the .osp file.
            
        Returns:
            A dictionary containing the loaded state or None if failed.
        """
        try:
            state = {}
            with zipfile.ZipFile(file_path, 'r') as zip_file:
                # 1. Load App Metadata
                if 'metadata.json' in zip_file.namelist():
                    state['metadata'] = json.loads(zip_file.read('metadata.json'))

                # 2. Load Sheet Data
                if 'data.csv' in zip_file.namelist():
                    csv_data = zip_file.read('data.csv').decode('utf-8')
                    state['data'] = pd.read_csv(io.StringIO(csv_data))

                # 3. Load Sheet Metadata
                if 'sheet_metadata.json' in zip_file.namelist():
                    state['sheet_metadata'] = json.loads(zip_file.read('sheet_metadata.json'))

                # 4. Load Plot Settings
                if 'plot_settings.json' in zip_file.namelist():
                    state['plot_settings'] = json.loads(zip_file.read('plot_settings.json'))

            self.current_project_path = file_path
            return state
        except Exception as e:
            return None
