#!/bin/bash
# Stress Test Script for Benchmarking

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Default parameters
DURATION=30
WORKERS=4
TEST_TYPE="cpu"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -d|--duration)
            DURATION="$2"
            shift 2
            ;;
        -w|--workers)
            WORKERS="$2"
            shift 2
            ;;
        -t|--type)
            TEST_TYPE="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [-d duration] [-w workers] [-t cpu|io|vm|mixed]"
            exit 1
            ;;
    esac
done

echo "========================================="
echo "Running Stress Test"
echo "========================================="
echo "Type: $TEST_TYPE"
echo "Duration: ${DURATION}s"
echo "Workers: $WORKERS"
echo ""

# Check if stress-ng is installed
if ! command -v stress-ng &> /dev/null; then
    echo "Installing stress-ng..."
    sudo apt-get update && sudo apt-get install -y stress-ng
fi

# Run appropriate stress test
case $TEST_TYPE in
    cpu)
        stress-ng --cpu $WORKERS --timeout ${DURATION}s --metrics-brief
        ;;
    io)
        stress-ng --io $WORKERS --timeout ${DURATION}s --metrics-brief
        ;;
    vm)
        stress-ng --vm $WORKERS --vm-bytes 256M --timeout ${DURATION}s --metrics-brief
        ;;
    mixed)
        stress-ng \
            --cpu $((WORKERS/2)) \
            --io $((WORKERS/4)) \
            --vm $((WORKERS/4)) \
            --vm-bytes 128M \
            --timeout ${DURATION}s \
            --metrics-brief
        ;;
    *)
        echo "Unknown test type: $TEST_TYPE"
        exit 1
        ;;
esac

echo ""
echo "Stress test complete"
