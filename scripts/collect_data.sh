#!/bin/bash
# Data Collection Script

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Default parameters
DURATION=60
OUTPUT_FILE="$PROJECT_ROOT/ml/data/raw/events.csv"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -d|--duration)
            DURATION="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_FILE="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [-d duration] [-o output_file]"
            exit 1
            ;;
    esac
done

echo "========================================="
echo "Collecting Scheduler Events"
echo "========================================="
echo "Duration: ${DURATION}s"
echo "Output: $OUTPUT_FILE"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "Error: This script must be run as root"
    echo "Please run: sudo $0"
    exit 1
fi

# Check if collector exists
COLLECTOR="$PROJECT_ROOT/collector/build/collector"
if [ ! -f "$COLLECTOR" ]; then
    echo "Error: Collector not found at $COLLECTOR"
    echo "Please run: make -C $PROJECT_ROOT/collector"
    exit 1
fi

# Check if eBPF program exists
EBPF_PROG="$PROJECT_ROOT/ebpf/build/sched_switch.bpf.o"
if [ ! -f "$EBPF_PROG" ]; then
    echo "Error: eBPF program not found at $EBPF_PROG"
    echo "Please run: make -C $PROJECT_ROOT/ebpf"
    exit 1
fi

# Create output directory
mkdir -p "$(dirname "$OUTPUT_FILE")"

# Run collector
echo "Starting collector..."
echo "Press Ctrl+C to stop early"
echo ""

$COLLECTOR \
    -b "$EBPF_PROG" \
    -o "$OUTPUT_FILE" \
    -d "$DURATION" \
    || {
    echo "Collector failed"
    exit 1
}

echo ""
echo "========================================="
echo "Collection Complete!"
echo "========================================="
echo "Events saved to: $OUTPUT_FILE"

# Show statistics
if [ -f "$OUTPUT_FILE" ]; then
    NUM_EVENTS=$(wc -l < "$OUTPUT_FILE")
    FILE_SIZE=$(du -h "$OUTPUT_FILE" | cut -f1)
    echo "Events collected: $((NUM_EVENTS - 1))"  # -1 for header
    echo "File size: $FILE_SIZE"
fi
