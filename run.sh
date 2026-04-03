#!/bin/bash

# fetchr — startup script

echo "🔍 fetchr — Research Agent with x402 Payments"
echo "=============================================="

# Add project to Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

MODE=${1:-demo}

if [ "$MODE" == "test" ]; then
    echo "Running API tests..."
    python3 -c "
from sources.data_sources import DataSourceManager
manager = DataSourceManager()
manager.set_budget(5.0)

print('Testing all sources...')
tests = [
    ('polymarket', 'election'),
    ('coingecko', 'bitcoin'),
    ('defillama', 'protocols'),
    ('sec_edgar', 'NVDA'),
]
for source_id, query in tests:
    result = manager.query_source(source_id, query)
    status = '✅' if result.get('success') else '❌'
    print(f'{status} {source_id}')
print()
print(manager.get_spending_report())
"

elif [ "$MODE" == "ui" ]; then
    echo "Starting Streamlit UI on port 8501..."
    echo "Open http://localhost:8501 in your browser"
    streamlit run ui/app.py --server.port 8501

elif [ "$MODE" == "demo" ]; then
    echo "Starting fetchr demo..."
    echo ""
    echo "Open http://localhost:8501 in your browser"
    echo ""
    streamlit run ui/app.py --server.port 8501

else
    echo "Usage: ./run.sh [demo|ui|test]"
    echo ""
    echo "  demo  - Run Streamlit UI (default)"
    echo "  ui    - Same as demo"
    echo "  test  - Run API tests"
fi
