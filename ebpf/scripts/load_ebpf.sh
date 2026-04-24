#!/bin/bash
# Script to load eBPF scheduler tracing programs

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${SCRIPT_DIR}/../build"

echo -e "${GREEN}=== eBPF Scheduler Tracer Loader ===${NC}"

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}Error: This script must be run as root${NC}"
    exit 1
fi

# Check if bpftool is available
if ! command -v bpftool &> /dev/null; then
    echo -e "${YELLOW}Warning: bpftool not found. Installing...${NC}"
    apt-get update && apt-get install -y linux-tools-generic || {
        echo -e "${RED}Failed to install bpftool${NC}"
        exit 1
    }
fi

# Check if eBPF programs are compiled
if [ ! -f "${BUILD_DIR}/sched_switch.bpf.o" ]; then
    echo -e "${YELLOW}eBPF programs not found. Compiling...${NC}"
    cd "${SCRIPT_DIR}/.."
    make all || {
        echo -e "${RED}Failed to compile eBPF programs${NC}"
        exit 1
    }
fi

echo ""
echo "Available eBPF programs:"
ls -lh "${BUILD_DIR}"/*.bpf.o

echo ""
echo -e "${GREEN}Note: eBPF programs will be loaded by the collector${NC}"
echo "The collector uses libbpf to:"
echo "  1. Load eBPF programs into the kernel"
echo "  2. Attach to tracepoints (sched:sched_switch, sched:sched_wakeup)"
echo "  3. Read events from ring buffers"
echo ""
echo "To manually inspect loaded programs:"
echo "  sudo bpftool prog list"
echo "  sudo bpftool map list"
echo ""
echo "To see active tracepoints:"
echo "  sudo bpftool perf list"
echo ""

# Function to check if tracepoints exist
check_tracepoint() {
    local tp=$1
    if [ -d "/sys/kernel/debug/tracing/events/${tp}" ]; then
        echo -e "${GREEN}✓${NC} Tracepoint ${tp} available"
        return 0
    else
        echo -e "${RED}✗${NC} Tracepoint ${tp} not available"
        return 1
    fi
}

echo "Checking required tracepoints:"
check_tracepoint "sched/sched_switch"
check_tracepoint "sched/sched_wakeup"
check_tracepoint "sched/sched_wakeup_new"

echo ""
echo -e "${GREEN}✓ eBPF programs are ready to be loaded by the collector${NC}"
echo ""
echo "Next steps:"
echo "  1. Build the collector: cd ../collector && make"
echo "  2. Run the collector: sudo ./build/collector"
