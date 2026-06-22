# Run components for demo (PowerShell)
# 1) Start Kafka stack:
# docker-compose up -d
# 2) Start producer (streams CSV into Kafka):
# python .\kafka\producer.py
# 3) Optionally run Spark processing to Parquet:
# python .\spark\process.py
# 4) Train simple ML model (optional):
# python .\models\train.py
# 5) Start UI:
# streamlit run .\ui\app.py

Write-Host 'Follow steps in README.md to run the demo.'
