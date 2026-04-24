#!/bin/bash
# ML Scheduler Installation Verification Script

echo "========================================="
echo "ML Scheduler Installation Verification"
echo "========================================="
echo ""

ERRORS=0
WARNINGS=0

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

check_pass() {
    echo -e "${GREEN}✓${NC} $1"
}

check_fail() {
    echo -e "${RED}✗${NC} $1"
    ((ERRORS++))
}

check_warn() {
    echo -e "${YELLOW}⚠${NC} $1"
    ((WARNINGS++))
}

# System Checks
echo "=== System Requirements ==="

# Kernel version
KERNEL_VERSION=$(uname -r | cut -d. -f1-2)
KERNEL_MAJOR=$(echo $KERNEL_VERSION | cut -d. -f1)
KERNEL_MINOR=$(echo $KERNEL_VERSION | cut -d. -f2)

if [ "$KERNEL_MAJOR" -gt 5 ] || ([ "$KERNEL_MAJOR" -eq 5 ] && [ "$KERNEL_MINOR" -ge 4 ]); then
    check_pass "Kernel version: $KERNEL_VERSION (>= 5.4 required)"
else
    check_fail "Kernel version: $KERNEL_VERSION (need >= 5.4)"
fi

# Check BPF support
if [ -d "/sys/fs/bpf" ]; then
    check_pass "BPF filesystem mounted"
else
    check_warn "BPF filesystem not mounted"
fi

# Check debugfs
if [ -d "/sys/kernel/debug/tracing" ]; then
    check_pass "Debug filesystem available"
else
    check_warn "Debug filesystem not available (may need: mount -t debugfs none /sys/kernel/debug)"
fi

# Check cgroups
if [ -d "/sys/fs/cgroup" ]; then
    check_pass "CGroups available"
else
    check_warn "CGroups not available"
fi

# RAM check
TOTAL_RAM=$(free -g | awk '/^Mem:/{print $2}')
if [ "$TOTAL_RAM" -ge 2 ]; then
    check_pass "RAM: ${TOTAL_RAM}GB (>= 2GB required)"
else
    check_warn "RAM: ${TOTAL_RAM}GB (recommend >= 2GB)"
fi

# Disk space
DISK_FREE=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
if [ "$DISK_FREE" -ge 1 ]; then
    check_pass "Disk space: ${DISK_FREE}GB free (>= 1GB required)"
else
    check_fail "Disk space: ${DISK_FREE}GB free (need >= 1GB)"
fi

echo ""
echo "=== Required Tools ==="

# Check for required tools
tools=(
    "clang"
    "llvm-strip"
    "python3"
    "pip3"
    "gcc"
    "make"
)

for tool in "${tools[@]}"; do
    if command -v $tool &> /dev/null; then
        VERSION=$($tool --version 2>&1 | head -1)
        check_pass "$tool installed: $VERSION"
    else
        check_fail "$tool not installed"
    fi
done

echo ""
echo "=== Python Environment ==="

# Check Python version
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
    
    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
        check_pass "Python version: $PYTHON_VERSION (>= 3.8 required)"
    else
        check_fail "Python version: $PYTHON_VERSION (need >= 3.8)"
    fi
fi

# Check virtual environment
if [ -d "venv" ]; then
    check_pass "Virtual environment exists"
    
    # Check if activated
    if [ -n "$VIRTUAL_ENV" ]; then
        check_pass "Virtual environment activated"
    else
        check_warn "Virtual environment not activated (run: source venv/bin/activate)"
    fi
else
    check_warn "Virtual environment not created (run: python3 -m venv venv)"
fi

echo ""
echo "=== Project Files ==="

# Check for key files
key_files=(
    "ebpf/src/sched_switch.bpf.c"
    "ebpf/src/sched_wakeup.bpf.c"
    "collector/src/collector.c"
    "ml/features/feature_extractor.py"
    "ml/models/train_xgboost.py"
    "controller/src/controller.py"
    "orchestrator/main.py"
    "scripts/setup.sh"
    "requirements.txt"
    "README.md"
)

for file in "${key_files[@]}"; do
    if [ -f "$file" ]; then
        check_pass "$file exists"
    else
        check_fail "$file missing"
    fi
done

echo ""
echo "=== Compiled Artifacts ==="

# Check eBPF programs
if [ -f "ebpf/build/sched_switch.bpf.o" ]; then
    check_pass "eBPF programs compiled"
else
    check_warn "eBPF programs not compiled (run: cd ebpf && make)"
fi

# Check collector
if [ -f "collector/build/collector" ] && [ -x "collector/build/collector" ]; then
    check_pass "Collector compiled and executable"
else
    check_warn "Collector not compiled (run: cd collector && make)"
fi

echo ""
echo "=== Python Dependencies ==="

# Check if in venv
if [ -n "$VIRTUAL_ENV" ]; then
    # Check key packages
    packages=(
        "numpy"
        "pandas"
        "sklearn"
        "xgboost"
        "matplotlib"
    )
    
    for package in "${packages[@]}"; do
        if python3 -c "import $package" 2>/dev/null; then
            check_pass "$package installed"
        else
            check_warn "$package not installed"
        fi
    done
else
    check_warn "Cannot check packages (activate venv first)"
fi

echo ""
echo "=== Permissions ==="

# Check if running as root for some checks
if [ "$EUID" -eq 0 ]; then
    check_pass "Running as root (required for eBPF and controller)"
else
    check_warn "Not running as root (required for data collection and real-time mode)"
fi

# Check script permissions
if [ -x "scripts/setup.sh" ]; then
    check_pass "Scripts are executable"
else
    check_warn "Scripts may not be executable (run: chmod +x scripts/*.sh)"
fi

echo ""
echo "=== Directory Structure ==="

# Check key directories
key_dirs=(
    "ml/data/raw"
    "ml/data/processed"
    "ml/saved_models"
    "results/logs"
    "evaluation/reports"
)

for dir in "${key_dirs[@]}"; do
    if [ -d "$dir" ]; then
        check_pass "$dir exists"
    else
        check_warn "$dir missing (will be created automatically)"
    fi
done

echo ""
echo "========================================="
echo "Verification Summary"
echo "========================================="

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}✓ All checks passed!${NC}"
    echo ""
    echo "Your ML Scheduler installation is ready!"
    echo ""
    echo "Next steps:"
    echo "  1. source venv/bin/activate"
    echo "  2. sudo ./scripts/collect_data.sh -d 60"
    echo "  3. ./scripts/run_pipeline.sh"
elif [ $ERRORS -eq 0 ]; then
    echo -e "${YELLOW}⚠ $WARNINGS warnings${NC}"
    echo ""
    echo "Installation is usable but some optional features may not work."
    echo "Review warnings above for details."
else
    echo -e "${RED}✗ $ERRORS errors, $WARNINGS warnings${NC}"
    echo ""
    echo "Please fix the errors above before proceeding."
    echo "Run: ./scripts/setup.sh to install missing dependencies."
    exit 1
fi

echo ""
echo "For help, see:"
echo "  - README.md (full documentation)"
echo "  - QUICKSTART.md (quick start guide)"
echo "  - ./scripts/setup.sh --help"
