# NZ Sports Bronze Engine

Generic recursive Bronze ingestion engine.

Bronze Table Rule

- One Bronze table is created per top-level MinIO folder.
- Example: `Active NZ Survey/...` loads into `bronze.bronze_active_nz_survey`.
- Recursive subfolders stay in the same top-level folder table.
- Row metadata keeps the exact object path and recursive source folder.
- Different file layouts in the same folder evolve the same table by adding columns.

Features

- Recursive MinIO scanning
- CSV Reader
- Excel Reader
- JSON Reader
- ZIP Extraction
- PostgreSQL Loading
- Metadata Tracking
- Validation
- Logging

Maintenance

- Preview empty Bronze tables left by failed loads:
  `python maintenance\cleanup_empty_bronze.py`
- Drop empty `bronze_schema_*` tables that have no successful catalog load:
  `python maintenance\cleanup_empty_bronze.py --apply`
- After rerunning with folder-based tables, preview old unreferenced schema tables:
  `python maintenance\cleanup_unreferenced_schema_tables.py`
- Drop old unreferenced `bronze_schema_*` tables:
  `python maintenance\cleanup_unreferenced_schema_tables.py --apply`

Supported Files

- CSV
- XLSX
- JSON
- ZIP

Ignored Files

- PDF
- DOCX
