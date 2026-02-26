Write-Host "Starting UPI Fraud Detection System..."
.\venv\Scripts\uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
