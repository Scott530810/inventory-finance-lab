# Run API
cd api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:DB_DSN="postgresql://postgres:postgres@localhost:5432/inventory_finance"
uvicorn main:app --host 0.0.0.0 --port 8001
