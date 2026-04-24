#!/bin/bash
# Run baseline CFS scheduler benchmark

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"

echo "========================================="
echo "CFS Baseline Benchmark"
echo "========================================="

# Parameters
DURATION=60
WORKLOAD_TYPE="mixed"
NUM_WORKERS=4
OUTPUT_DIR="$PROJECT_ROOT/results/comparisons"

mkdir -p "$OUTPUT_DIR"

# Step 1: Collect baseline events
echo ""
echo "Step 1: Collecting baseline events..."
sudo "$PROJECT_ROOT/scripts/collect_data.sh" \
    -d "$DURATION" \
    -o "$OUTPUT_DIR/cfs_events.csv" &

COLLECTOR_PID=$!

# Wait a bit for collector to start
sleep 2

# Step 2: Run workload
echo ""
echo "Step 2: Running workload..."
"$PROJECT_ROOT/scripts/stress_test.sh" \
    -t "$WORKLOAD_TYPE" \
    -w "$NUM_WORKERS" \
    -d "$DURATION"

# Wait for collector to finish
wait $COLLECTOR_PID

# Step 3: Calculate metrics
echo ""
echo "Step 3: Calculating metrics..."

source "$PROJECT_ROOT/venv/bin/activate"

python3 << EOF
import pandas as pd
import sys
sys.path.append('$PROJECT_ROOT/evaluation/metrics')

from throughput import calculate_throughput
from latency import calculate_latency
from fairness import calculate_fairness
from cpu_usage import calculate_cpu_usage

# Load events
df = pd.read_csv('$OUTPUT_DIR/cfs_events.csv')

# Calculate metrics
throughput = calculate_throughput(df)
latency = calculate_latency(df)
fairness = calculate_fairness(df)
cpu = calculate_cpu_usage(df)

# Save results
import json

results = {
    'scheduler': 'CFS',
    'duration': $DURATION,
    'workload': '$WORKLOAD_TYPE',
    'workers': $NUM_WORKERS,
    'throughput': throughput,
    'latency': latency,
    'fairness': fairness,
    'cpu_usage': cpu
}

with open('$OUTPUT_DIR/cfs_results.json', 'w') as f:
    json.dump(results, f, indent=2)

print("\n=== CFS Baseline Results ===")
print(f"Throughput: {throughput['total_event_rate']:.2f} events/sec")
print(f"Mean Latency: {latency['mean_latency_ns']/1e6:.2f} ms")
print(f"P99 Latency: {latency['p99_latency_ns']/1e6:.2f} ms")
print(f"Jain Fairness: {fairness['jain_fairness_tasks']:.4f}")
print(f"CPU Load Imbalance: {cpu['load_imbalance']:.4f}")
EOF

echo ""
echo "========================================="
echo "CFS Baseline Complete!"
echo "========================================="
echo "Results saved to: $OUTPUT_DIR/cfs_results.json"
