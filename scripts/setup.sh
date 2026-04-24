#!/bin/bash
# ML Scheduler Setup Script

set -e

echo "========================================="
echo "ML-Augmented Scheduler Setup"
echo "========================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Check if running as root for some operations
if [ "$EUID" -eq 0 ]; then
    echo -e "${YELLOW}Warning: Running as root${NC}"
fi

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Project root: $PROJECT_ROOT"
echo ""

# Step 1: Install system dependencies
echo -e "${GREEN}Step 1: Installing system dependencies${NC}"
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    clang \
    llvm \
    libbpf-dev \
    libelf-dev \
    zlib1g-dev \
    linux-headers-$(uname -r) \
    linux-tools-generic \
    python3-pip \
    python3-venv \
    stress-ng \
    sysstat \
    bpftool || {
    echo -e "${YELLOW}Some packages may have failed - continuing anyway${NC}"
}

# Step 2: Create Python virtual environment
echo ""
echo -e "${GREEN}Step 2: Setting up Python environment${NC}"
cd "$PROJECT_ROOT"

if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Created virtual environment"
fi

source venv/bin/activate

# Step 3: Install Python dependencies
echo ""
echo -e "${GREEN}Step 3: Installing Python dependencies${NC}"
pip install --upgrade pip

pip install \
    pandas \
    numpy \
    scikit-learn \
    xgboost \
    matplotlib \
    seaborn \
    pyyaml \
    psutil || {
    echo -e "${RED}Failed to install Python packages${NC}"
    exit 1
}

# Step 4: Compile eBPF programs
echo ""
echo -e "${GREEN}Step 4: Compiling eBPF programs${NC}"
cd "$PROJECT_ROOT/ebpf"
make clean
make all || {
    echo -e "${RED}Failed to compile eBPF programs${NC}"
    echo "This may be due to missing kernel headers or BPF development tools"
    exit 1
}

# Step 5: Build collector
echo ""
echo -e "${GREEN}Step 5: Building collector${NC}"
cd "$PROJECT_ROOT/collector"
make clean
make all || {
    echo -e "${RED}Failed to build collector${NC}"
    exit 1
}

# Step 6: Create necessary directories
echo ""
echo -e "${GREEN}Step 6: Creating directories${NC}"
cd "$PROJECT_ROOT"
mkdir -p \
    ml/data/raw \
    ml/data/processed \
    ml/data/labels \
    ml/saved_models \
    results/logs \
    results/graphs \
    results/comparisons \
    evaluation/reports

# Step 7: Set permissions
echo ""
echo -e "${GREEN}Step 7: Setting permissions${NC}"
chmod +x scripts/*.sh
chmod +x collector/build/collector 2>/dev/null || true
chmod +x orchestrator/main.py
chmod +x controller/src/*.py

# Step 8: Verify installation
echo ""
echo -e "${GREEN}Step 8: Verifying installation${NC}"

echo "Checking eBPF programs..."
ls -l ebpf/build/*.bpf.o

echo ""
echo "Checking collector..."
ls -l collector/build/collector

echo ""
echo "Checking Python packages..."
python -c "import pandas, numpy, sklearn, xgboost; print('✓ All Python packages imported successfully')"

echo ""
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}Setup Complete!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo "Next steps:"
echo "  1. Activate venv: source venv/bin/activate"
echo "  2. Collect data: sudo ./scripts/collect_data.sh"
echo "  3. Run pipeline: ./scripts/run_pipeline.sh"
echo ""
echo -e "${YELLOW}Note: Collector and eBPF programs require root privileges${NC}"
