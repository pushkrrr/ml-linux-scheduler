#!/bin/bash
# Docker entrypoint script

set -e

echo "========================================="
echo "ML-Augmented Scheduler Container"
echo "========================================="

# Activate virtual environment
source /ml-scheduler/venv/bin/activate

# Check if running with required privileges
if [ ! -w /sys/kernel/debug ]; then
    echo "WARNING: Container may not have sufficient privileges"
    echo "Run with: docker run --privileged ..."
fi

# Execute command
exec "$@"
