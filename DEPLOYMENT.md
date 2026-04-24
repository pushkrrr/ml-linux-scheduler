# 🚀 Complete Deployment & Usage Guide

## 📦 What You Have

You have received a **complete, production-ready** ML-Augmented Scheduler implementation:

- **52 files** across 8 major components
- **~7,500+ lines** of code
- **Full documentation** and automation
- **Ready to deploy** on any modern Linux system

## 📥 Installation

### Option 1: Extract Archive

```bash
# Extract the archive
tar -xzf ml-scheduler.tar.gz
cd ml-scheduler

# Verify contents
ls -la

# Run installation verification
./scripts/verify_installation.sh

# Automated setup
./scripts/setup.sh
```

### Option 2: Manual Setup

```bash
cd ml-scheduler

# Install system dependencies
sudo apt-get update
sudo apt-get install -y \
    build-essential clang llvm libbpf-dev libelf-dev \
    linux-headers-$(uname -r) python3-pip stress-ng

# Create Python environment
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip install -r requirements.txt

# Compile eBPF programs
cd ebpf && make clean && make all && cd ..

# Build collector
cd collector && make clean && make all && cd ..

# Verify installation
./scripts/verify_installation.sh
```

## 🎯 Quick Start (5 Minutes)

```bash
# 1. Navigate to project
cd ml-scheduler

# 2. Activate environment
source venv/bin/activate

# 3. Collect training data (60 seconds)
sudo ./scripts/collect_data.sh -d 60

# 4. Train models and run pipeline
./scripts/run_pipeline.sh

# 5. Check results
cat evaluation/reports/summary.txt
```

## 📊 Complete Workflow

### Phase 1: Data Collection

```bash
# Basic collection
sudo ./scripts/collect_data.sh -d 60

# Collection with workload
sudo ./scripts/collect_data.sh -d 120 &
sleep 5
./scripts/stress_test.sh -t mixed -w 8 -d 120

# Custom output
sudo ./scripts/collect_data.sh -d 60 -o /tmp/my_events.csv
```

**Output**: `ml/data/raw/events.csv`

### Phase 2: Feature Extraction

```bash
python ml/features/feature_extractor.py \
    --events ml/data/raw/events.csv \
    --output ml/data/processed/features.csv \
    --labels ml/data/labels/labels.csv \
    --label-strategy runtime
```

**Output**: 
- `ml/data/processed/features.csv` (features)
- `ml/data/labels/labels.csv` (labels)

### Phase 3: Model Training

```bash
# Decision Tree
python ml/models/train_decision_tree.py \
    --features ml/data/processed/features.csv \
    --output ml/saved_models/decision_tree.pkl

# XGBoost
python ml/models/train_xgboost.py \
    --features ml/data/processed/features.csv \
    --output ml/saved_models/xgboost.pkl

# Evaluate
python ml/models/evaluate.py \
    --features ml/data/processed/features.csv \
    --models ml/saved_models/*.pkl \
    --names DecisionTree XGBoost \
    --output-dir evaluation/reports
```

**Output**: 
- `ml/saved_models/decision_tree.pkl`
- `ml/saved_models/xgboost.pkl`
- `evaluation/reports/model_comparison.*`

### Phase 4: Deployment

#### Offline Mode (Simulation)
```bash
python orchestrator/main.py \
    --config orchestrator/config.yaml \
    --mode offline \
    --events ml/data/raw/events.csv \
    --max-events 10000
```

#### Real-time Mode (Active Control)
```bash
sudo python orchestrator/main.py \
    --config orchestrator/config.yaml \
    --mode realtime \
    --duration 60
```

### Phase 5: Benchmarking

```bash
# Baseline CFS
./evaluation/benchmarks/run_cfs.sh

# ML Scheduler
./evaluation/benchmarks/run_ml_scheduler.sh

# Compare results
python evaluation/compare_results.py \
    --baseline results/comparisons/cfs_results.json \
    --ml results/comparisons/ml_results.json \
    --output-dir evaluation/reports
```

**Output**: 
- `evaluation/reports/summary.txt`
- `evaluation/reports/comparison_plot.png`

## ⚙️ Configuration

### Key Configuration Files

1. **Global Settings**: `config/global_config.yaml`
2. **Collector**: `collector/config/collector_config.yaml`
3. **Controller**: `controller/config/policy.yaml`
4. **Orchestrator**: `orchestrator/config.yaml`

### Common Tuning Parameters

```yaml
# orchestrator/config.yaml
pipeline:
  prediction_interval: 100      # Events between predictions
  top_priority_tasks: 10        # Focus on N tasks
  min_confidence: 0.6           # Minimum confidence threshold

# controller/config/policy.yaml
strategy: combined               # priority_first, cgroup_first, combined, all
priority:
  boost_amount: -5              # Nice value change
  max_changes_per_task: 10      # Anti-oscillation limit
```

## 🧪 Testing

### Unit Tests
```bash
# All tests
pytest tests/unit/ -v

# Specific test
pytest tests/unit/test_features.py -v

# With coverage
pytest tests/ --cov=. --cov-report=html
```

### Integration Tests
```bash
# Requires root
sudo pytest tests/integration/ -v
```

### Manual Testing
```bash
# Test collector
sudo ./collector/build/collector -d 10

# Test feature extraction
python ml/features/feature_extractor.py --events ml/data/raw/events.csv --output /tmp/features.csv

# Test controller
sudo python controller/src/controller.py --test-pid $$
```

## 📈 Monitoring & Debugging

### View Logs
```bash
# Pipeline logs
tail -f results/logs/pipeline.log

# Collector output
sudo ./collector/build/collector -v

# System logs
dmesg | grep -i bpf
journalctl -xe
```

### Check eBPF Programs
```bash
# List loaded programs
sudo bpftool prog list

# Show program details
sudo bpftool prog show id <ID>

# List maps
sudo bpftool map list

# Dump map contents
sudo bpftool map dump id <ID>
```

### Monitor Performance
```bash
# System stats during collection
sudo ./scripts/collect_data.sh -d 60 &
watch -n 1 'ps aux | grep collector'

# CPU usage
mpstat -P ALL 1

# Memory usage
free -h
```

## 🐳 Docker Deployment

```bash
# Build image
docker build -t ml-scheduler .

# Run container
docker run --privileged \
    --name ml-scheduler \
    -v /sys/kernel/debug:/sys/kernel/debug \
    -v $(pwd)/results:/ml-scheduler/results \
    ml-scheduler

# Interactive shell
docker run -it --privileged \
    -v /sys/kernel/debug:/sys/kernel/debug \
    ml-scheduler /bin/bash

# Inside container
source venv/bin/activate
./scripts/collect_data.sh -d 30
```

## 🔧 Troubleshooting

### eBPF Issues

**Problem**: "Failed to load BPF object"

```bash
# Check kernel config
cat /boot/config-$(uname -r) | grep CONFIG_BPF

# Install headers
sudo apt-get install linux-headers-$(uname -r)

# Recompile
cd ebpf && make clean && make all
```

**Problem**: "Operation not permitted"

```bash
# Need root
sudo ./collector/build/collector

# Or specific capabilities
sudo setcap cap_bpf,cap_perfmon+ep ./collector/build/collector
```

### Python Issues

**Problem**: "Module not found"

```bash
# Activate venv
source venv/bin/activate

# Reinstall
pip install -r requirements.txt --force-reinstall
```

**Problem**: "No module named 'sklearn'"

```bash
# scikit-learn package name
pip install scikit-learn
```

### Data Collection Issues

**Problem**: "No events collected"

```bash
# Check tracepoints
ls /sys/kernel/debug/tracing/events/sched/

# Mount debugfs
sudo mount -t debugfs none /sys/kernel/debug

# Check BPF programs loaded
sudo bpftool prog list | grep sched
```

## 📚 File Descriptions

### Core Components

| File | Purpose |
|------|---------|
| `ebpf/src/sched_switch.bpf.c` | Context switch tracing |
| `ebpf/src/sched_wakeup.bpf.c` | Wakeup event tracing |
| `collector/src/collector.c` | Event collector (libbpf) |
| `ml/features/feature_extractor.py` | Feature engineering |
| `ml/models/train_xgboost.py` | XGBoost training |
| `controller/src/controller.py` | Scheduler control |
| `orchestrator/main.py` | Pipeline orchestration |

### Scripts

| Script | Purpose |
|--------|---------|
| `scripts/setup.sh` | Complete system setup |
| `scripts/collect_data.sh` | Data collection |
| `scripts/run_pipeline.sh` | Full pipeline |
| `scripts/stress_test.sh` | Workload generation |
| `scripts/verify_installation.sh` | Installation check |

### Documentation

| File | Purpose |
|------|---------|
| `README.md` | Complete documentation |
| `QUICKSTART.md` | Quick start guide |
| `PROJECT_SUMMARY.md` | Project overview |
| `MANIFEST.md` | File listing |

## 🎓 Research & Publications

### Using for Research

1. **Collect diverse datasets**:
```bash
# Different workloads
sudo ./scripts/collect_data.sh -d 300 -o data/workload1.csv
```

2. **Train workload-specific models**:
```bash
python ml/models/train_xgboost.py \
    --features features_workload1.csv \
    --output models/workload1.pkl
```

3. **Compare performance**:
```bash
./evaluation/benchmarks/run_cfs.sh
./evaluation/benchmarks/run_ml_scheduler.sh
```

4. **Generate figures**: Results in `evaluation/reports/`

5. **Write paper**: Template in `docs/report/paper.tex`

### Citation

```bibtex
@software{ml_scheduler_2024,
  title={ML-Augmented User-Space Scheduler using eBPF},
  author={Your Name},
  year={2024},
  url={https://github.com/yourusername/ml-scheduler}
}
```

## 🤝 Contributing

### Development Workflow

```bash
# 1. Make changes
vim ml/models/train_xgboost.py

# 2. Test
pytest tests/unit/test_models.py -v

# 3. Run pipeline
./scripts/run_pipeline.sh

# 4. Benchmark
./evaluation/benchmarks/run_ml_scheduler.sh
```

### Adding New Features

1. Create new file in appropriate directory
2. Add unit tests in `tests/unit/`
3. Update configuration if needed
4. Document in README
5. Test end-to-end

## 📞 Support Resources

- **README.md**: Full documentation
- **QUICKSTART.md**: Quick start
- **PROJECT_SUMMARY.md**: Overview
- **Source code comments**: Inline documentation
- **Configuration files**: YAML comments

## ✅ Success Criteria

Your installation is ready when:

- ✅ `./scripts/verify_installation.sh` passes
- ✅ eBPF programs compile without errors
- ✅ Collector runs and captures events
- ✅ Models train successfully
- ✅ Pipeline completes without errors
- ✅ Benchmarks produce results

---

**You now have everything needed to run, test, and extend the ML-Augmented Scheduler!**

For detailed information, see the comprehensive README.md file.

Good luck with your research! 🚀
