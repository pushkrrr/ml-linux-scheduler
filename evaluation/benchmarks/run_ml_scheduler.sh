#!/bin/bash
# Run ML-augmented scheduler benchmark

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"

echo "========================================="
echo "ML Scheduler Benchmark"
echo "========================================="

# Parameters
DURATION=60
WORKLOAD_TYPE="mixed"
NUM_WORKERS=4
OUTPUT_DIR="$PROJECT_ROOT/results/comparisons"

mkdir -p "$OUTPUT_DIR"

# Check if models exist
if [ ! -f "$PROJECT_ROOT/ml/saved_models/xgboost.pkl" ]; then
    echo "Error: Model not found. Please train models first:"
    echo "  ./scripts/run_pipeline.sh"
    exit 1
fi

# Step 1: Start collector
echo ""
echo "Step 1: Starting event collector..."
sudo "$PROJECT_ROOT/scripts/collect_data.sh" \
    -d "$DURATION" \
    -o "$OUTPUT_DIR/ml_events.csv" &

COLLECTOR_PID=$!

sleep 2

# Step 2: Start ML scheduler (real-time mode)
echo ""
echo "Step 2: Starting ML scheduler..."

source "$PROJECT_ROOT/venv/bin/activate"

sudo python3 "$PROJECT_ROOT/orchestrator/main.py" \
    --config "$PROJECT_ROOT/orchestrator/config.yaml" \
    --mode realtime \
    --duration "$DURATION" \
    > "$OUTPUT_DIR/ml_scheduler.log" 2>&1 &

ML_SCHEDULER_PID=$!

sleep 2

# Step 3: Run workload
echo ""
echo "Step 3: Running workload..."
"$PROJECT_ROOT/scripts/stress_test.sh" \
    -t "$WORKLOAD_TYPE" \
    -w "$NUM_WORKERS" \
    -d "$DURATION"

# Wait for processes to finish
echo ""
echo "Waiting for collector and scheduler to finish..."
wait $COLLECTOR_PID 2>/dev/null || true
wait $ML_SCHEDULER_PID 2>/dev/null || true

# Step 4: Calculate metrics
echo ""
echo "Step 4: Calculating metrics..."

python3 << EOF
import pandas as pd
import sys
sys.path.append('$PROJECT_ROOT/evaluation/metrics')

from throughput import calculate_throughput
from latency import calculate_latency
from fairness import calculate_fairness
from cpu_usage import calculate_cpu_usage

# Load events
df = pd.read_csv('$OUTPUT_DIR/ml_events.csv')

# Calculate metrics
throughput = calculate_throughput(df)
latency = calculate_latency(df)
fairness = calculate_fairness(df)
cpu = calculate_cpu_usage(df)

# Save results
import json

results = {
    'scheduler': 'ML-Augmented',
    'duration': $DURATION,
    'workload': '$WORKLOAD_TYPE',
    'workers': $NUM_WORKERS,
    'throughput': throughput,
    'latency': latency,
    'fairness': fairness,
    'cpu_usage': cpu
}

with open('$OUTPUT_DIR/ml_results.json', 'w') as f:
    json.dump(results, f, indent=2)

print("\n=== ML Scheduler Results ===")
print(f"Throughput: {throughput['total_event_rate']:.2f} events/sec")
print(f"Mean Latency: {latency['mean_latency_ns']/1e6:.2f} ms")
print(f"P99 Latency: {latency['p99_latency_ns']/1e6:.2f} ms")
print(f"Jain Fairness: {fairness['jain_fairness_tasks']:.4f}")
print(f"CPU Load Imbalance: {cpu['load_imbalance']:.4f}")
EOF

echo ""
echo "========================================="
echo "ML Scheduler Benchmark Complete!"
echo "========================================="
echo "Results saved to: $OUTPUT_DIR/ml_results.json"
