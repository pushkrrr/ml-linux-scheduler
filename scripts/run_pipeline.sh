#!/bin/bash
# Complete Pipeline Execution Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "========================================="
echo "ML Scheduler Pipeline"
echo "========================================="
echo ""

# Activate virtual environment
if [ -d "$PROJECT_ROOT/venv" ]; then
    source "$PROJECT_ROOT/venv/bin/activate"
else
    echo "Error: Virtual environment not found"
    echo "Please run: ./scripts/setup.sh"
    exit 1
fi

# Check for events file
EVENTS_FILE="$PROJECT_ROOT/ml/data/raw/events.csv"
if [ ! -f "$EVENTS_FILE" ]; then
    echo "Error: Events file not found: $EVENTS_FILE"
    echo "Please run: sudo ./scripts/collect_data.sh"
    exit 1
fi

echo "Step 1: Extract Features"
echo "-------------------------"
python "$PROJECT_ROOT/ml/features/feature_extractor.py" \
    --events "$EVENTS_FILE" \
    --output "$PROJECT_ROOT/ml/data/processed/features.csv" \
    --labels "$PROJECT_ROOT/ml/data/labels/labels.csv" \
    --label-strategy runtime

echo ""
echo "Step 2: Train Decision Tree"
echo "----------------------------"
python "$PROJECT_ROOT/ml/models/train_decision_tree.py" \
    --features "$PROJECT_ROOT/ml/data/processed/features.csv" \
    --output "$PROJECT_ROOT/ml/saved_models/decision_tree.pkl"

echo ""
echo "Step 3: Train XGBoost"
echo "---------------------"
python "$PROJECT_ROOT/ml/models/train_xgboost.py" \
    --features "$PROJECT_ROOT/ml/data/processed/features.csv" \
    --output "$PROJECT_ROOT/ml/saved_models/xgboost.pkl"

echo ""
echo "Step 4: Evaluate Models"
echo "-----------------------"
python "$PROJECT_ROOT/ml/models/evaluate.py" \
    --features "$PROJECT_ROOT/ml/data/processed/features.csv" \
    --models \
        "$PROJECT_ROOT/ml/saved_models/decision_tree.pkl" \
        "$PROJECT_ROOT/ml/saved_models/xgboost.pkl" \
    --names DecisionTree XGBoost \
    --output-dir "$PROJECT_ROOT/evaluation/reports"

echo ""
echo "Step 5: Run Orchestrator (Offline Mode)"
echo "----------------------------------------"
python "$PROJECT_ROOT/orchestrator/main.py" \
    --config "$PROJECT_ROOT/orchestrator/config.yaml" \
    --mode offline \
    --events "$EVENTS_FILE" \
    --max-events 10000

echo ""
echo "========================================="
echo "Pipeline Complete!"
echo "========================================="
echo ""
echo "Results saved to:"
echo "  - Models: ml/saved_models/"
echo "  - Reports: evaluation/reports/"
echo "  - Logs: results/logs/"
