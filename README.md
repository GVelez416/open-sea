# Open SEA 🌊 (Open Scientific Environment for Analytical Chemistry)  

Open SEA is an open-source alternative to OriginPro, designed specifically for analytical chemistry workflows. It provides a robust, **no-code GUI environment** designed to make advanced data processing, sophisticated chemical analysis, and high-performance visualization accessible to everyone.  

## Tech Stack  

| Component | Technology | Description |  
| :--- | :--- | :--- |  
| **GUI** | PyQt6 | Modern, responsive user interface framework. |  
| **Data Engine** | Pandas / NumPy | High-performance data structures and numerical computing. |  
| **Scientific Analysis** | SciPy | Advanced algorithms for signal processing and curve fitting. |  
| **Plotting** | PyQtGraph | Fast, interactive scientific visualization and graphing. |  

## Project Architecture  

The project follows a modular architecture designed for scalability and maintainability:  

*   **`core/`**: Contains the essential business logic, including the `ProjectManager` for state handling and `DataSheet` for managing tabular data.  
*   **`gui/`**: Houses all user interface components and views, powered by PyQt6.  
*   **`analysis/`**: Dedicated to scientific algorithms and analysis modules, derived from a common base class.  

## Core Features  

- [ ] Scientific DataSheets for sample management.  
- [ ] Interactive plotting for chemical spectra and chromatograms.  
- [ ] Regression and Curve Fitting modules (SciPy integration).  
- [ ] Support for common lab formats (CSV, Excel, TXT).  

## Installation  

To set up the environment and run Open SEA:  

```bash  
conda activate opensea  
pip install -r requirements.txt  
python main.py  
```
