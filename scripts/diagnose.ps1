$env:PYTHONPATH = (Resolve-Path ".\src").Path
.\.venv\Scripts\python.exe -m lmms_mcp --config ".\config\default.json" 2>&1 | Select-Object -First 5
Write-Host "--- pytest ---"
.\.venv\Scripts\python.exe -m pytest -q