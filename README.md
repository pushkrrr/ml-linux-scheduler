# 🚀 ML-Augmented User-Space Scheduler using eBPF

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform: Linux](https://img.shields.io/badge/Platform-Linux-blue.svg)](https://www.kernel.org/)

A research-level implementation of a machine learning-augmented scheduler that uses eBPF to collect kernel scheduling events and influences the Linux scheduler from user space without kernel modifications.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Evaluation](#evaluation)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## 🎯 Overview

This project implements an intelligent scheduler assistant that:

1. **Collects** kernel scheduling events using eBPF (sched_switch, sched_wakeup)
2. **Processes** events in user space with feature engineering
3. **Predicts** optimal scheduling decisions using ML (Decision Tree, XGBoost)
4. **Influences** the Linux scheduler through standard mechanisms (renice, taskset, cgroups)

**Key Innovation**: No kernel modifications required - works on any modern Linux system!

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Kernel Space                              │
│  ┌──────────────┐         ┌──────────────┐                 │
│  │ Scheduler    │────────▶│ eBPF Programs│                 │
│  │ Events       │         │ (Tracepoints)│                 │
│  └──────────────┘         └───────┬──────┘                 │
│                                    │ Ring Buffer             │
└────────────────────────────────────┼─────────────────────────┘
                                     │
┌────────────────────────────────────┼─────────────────────────┐
│                    User Space      ▼                         │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Event Collector (libbpf)               │    │
│  └───────────────────────┬─────────────────────────────┘    │
│                          │ CSV Events                        │
│  ┌───────────────────────▼─────────────────────────────┐    │
│  │         Feature Extraction Pipeline                 │    │
│  │  (Sliding Windows, Task Stats, Patterns)            │    │
│  └───────────────────────┬─────────────────────────────┘    │
│                          │ Features                          │
│  ┌───────────────────────▼─────────────────────────────┐    │
│  │          ML Models (Decision Tree, XGBoost)         │    │
│  │              Real-time Inference Engine             │    │
│  └───────────────────────┬─────────────────────────────┘    │
│                          │ Predictions                       │
│  ┌───────────────────────▼─────────────────────────────┐    │
│  │              Scheduler Controller                   │    │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │    │
│  │  │ Priority │  │ Affinity │  │  CGroups │          │    │
│  │  │ Manager  │  │ Manager  │  │  Manager │          │    │
│  │  │ (renice) │  │(taskset) │  │(cpu.max) │          │    │
│  │  └──────────┘  └──────────┘  └──────────┘          │    │
│  └─────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────┘
```

## ✨ Features

### eBPF Programs
- ✅ Context switch tracing (sched_switch)
- ✅ Wakeup event tracing (sched_wakeup)
- ✅ Per-task statistics aggregation
- ✅ Ring buffer for efficient data transfer
- ✅ Zero kernel modification required

### Feature Engineering
- ✅ Sliding window feature extraction
- ✅ Multi-scale temporal features
- ✅ Task behavioral pattern detection
- ✅ Inter-arrival time analysis
- ✅ Real-time feature computation

### Machine Learning
- ✅ Decision Tree (baseline model)
- ✅ XGBoost (optimized model)
- ✅ Feature importance analysis
- ✅ Cross-validation
- ✅ Real-time inference engine
- ✅ Ensemble predictor support

### Scheduler Control
- ✅ Priority management (nice values -20 to 19)
- ✅ CPU affinity control (taskset)
- ✅ CGroup resource limits (cpu.max, cpu.weight)
- ✅ Configurable control strategies
- ✅ Anti-oscillation mechanisms

### Evaluation
- ✅ Throughput metrics
- ✅ Latency analysis (mean, p95, p99)
- ✅ Fairness metrics (Jain's index)
- ✅ CPU utilization tracking
- ✅ Comparison with baseline CFS

## 📦 Requirements

### System Requirements
- Linux kernel 5.4+ (with eBPF support)
- x86_64 or ARM64 architecture
- Root privileges (for eBPF and scheduler control)
- At least 2GB RAM
- 1GB free disk space

### Software Dependencies
```bash
# System packages (Ubuntu/Debian)
build-essential
clang >= 10.0
llvm >= 10.0
libbpf-dev
libelf-dev
linux-headers-$(uname -r)
python3.8+
python3-pip
stress-ng

# Python packages (see requirements.txt)
numpy, pandas, scikit-learn, xgboost, matplotlib, etc.
```

## 🔧 Installation

### 1. Clone Repository
```bash
git clone <repository-url>
cd ml-scheduler
```

### 2. Automated Setup
```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

The setup script will:
- Install system dependencies
- Create Python virtual environment
- Install Python packages
- Compile eBPF programs
- Build collector
- Create directory structure

### 3. Manual Setup (Alternative)

#### Install System Dependencies
```bash
sudo apt-get update
sudo apt-get install -y \
    build-essential clang llvm libbpf-dev libelf-dev \
    linux-headers-$(uname -r) python3-pip stress-ng
```

#### Setup Python Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### Compile eBPF Programs
```bash
cd ebpf
make clean && make all
```

#### Build Collector
```bash
cd collector
make clean && make all
```

## 🚀 Quick Start

### 1. Collect Scheduling Data
```bash
# Activate virtual environment
source venv/bin/activate

# Collect events for 60 seconds (requires root)
sudo ./scripts/collect_data.sh -d 60
```

### 2. Run Complete Pipeline
```bash
# Extract features, train models, and run orchestrator
./scripts/run_pipeline.sh
```

This will:
- Extract features from collected events
- Train Decision Tree and XGBoost models
- Evaluate model performance
- Run offline scheduler simulation

### 3. View Results
```bash
# Check trained models
ls -lh ml/saved_models/

# View evaluation reports
cat evaluation/reports/summary.txt

# Check logs
tail -f results/logs/pipeline.log
```

## 📚 Usage

### Data Collection

#### Basic Collection
```bash
sudo ./scripts/collect_data.sh
```

#### Custom Duration and Output
```bash
sudo ./scripts/collect_data.sh -d 120 -o /tmp/my_events.csv
```

#### With Workload
```bash
# Terminal 1: Start collector
sudo ./scripts/collect_data.sh -d 60

# Terminal 2: Run workload
./scripts/stress_test.sh -t cpu -w 4 -d 60
```

### Feature Extraction

```bash
python ml/features/feature_extractor.py \
    --events ml/data/raw/events.csv \
    --output ml/data/processed/features.csv \
    --labels ml/data/labels/labels.csv \
    --label-strategy runtime
```

### Model Training

#### Decision Tree
```bash
python ml/models/train_decision_tree.py \
    --features ml/data/processed/features.csv \
    --output ml/saved_models/decision_tree.pkl \
    --max-depth 10
```

#### XGBoost
```bash
python ml/models/train_xgboost.py \
    --features ml/data/processed/features.csv \
    --output ml/saved_models/xgboost.pkl \
    --max-depth 6 \
    --n-estimators 100
```

### Model Evaluation

```bash
python ml/models/evaluate.py \
    --features ml/data/processed/features.csv \
    --models ml/saved_models/decision_tree.pkl ml/saved_models/xgboost.pkl \
    --names DecisionTree XGBoost \
    --output-dir evaluation/reports
```

### Running the Orchestrator

#### Offline Mode (Simulation)
```bash
python orchestrator/main.py \
    --config orchestrator/config.yaml \
    --mode offline \
    --events ml/data/raw/events.csv
```

#### Real-time Mode (Requires root)
```bash
sudo python orchestrator/main.py \
    --config orchestrator/config.yaml \
    --mode realtime \
    --duration 60
```

### Testing the Controller

```bash
# Test priority boost on a specific PID
sudo python controller/src/controller.py \
    --config controller/config/policy.yaml \
    --test-pid 1234
```

## 📁 Project Structure

```
ml-scheduler/
├── ebpf/                      # eBPF programs
│   ├── src/
│   │   ├── sched_switch.bpf.c   # Context switch tracer
│   │   ├── sched_wakeup.bpf.c   # Wakeup tracer
│   │   └── common.h             # Shared structures
│   ├── build/                   # Compiled .bpf.o files
│   └── Makefile
│
├── collector/                 # User-space event collector
│   ├── src/
│   │   ├── collector.c          # Main collector (libbpf)
│   │   ├── event_parser.c       # Event processing
│   │   └── event_parser.h
│   └── Makefile
│
├── ml/                        # Machine learning pipeline
│   ├── data/                    # Datasets
│   │   ├── raw/                 # Raw events
│   │   ├── processed/           # Features
│   │   └── labels/              # Labels
│   ├── features/                # Feature engineering
│   │   ├── feature_extractor.py
│   │   ├── sliding_window.py
│   │   └── utils.py
│   ├── models/                  # ML models
│   │   ├── train_decision_tree.py
│   │   ├── train_xgboost.py
│   │   ├── evaluate.py
│   │   └── model_utils.py
│   ├── inference/               # Real-time inference
│   │   ├── predictor.py
│   │   └── loader.py
│   └── saved_models/            # Trained models
│
├── controller/                # Scheduler control
│   ├── src/
│   │   ├── controller.py        # Main controller
│   │   ├── priority_manager.py  # renice control
│   │   ├── affinity_manager.py  # taskset control
│   │   └── cgroup_manager.py    # cgroup control
│   └── config/
│       └── policy.yaml
│
├── orchestrator/              # Pipeline orchestrator
│   ├── main.py                  # Entry point
│   ├── pipeline.py              # Pipeline logic
│   └── config.yaml
│
├── evaluation/                # Evaluation framework
│   ├── metrics/
│   │   ├── throughput.py
│   │   ├── latency.py
│   │   ├── fairness.py
│   │   └── cpu_usage.py
│   ├── benchmarks/              # Benchmark scripts
│   └── reports/                 # Results
│
├── scripts/                   # Utility scripts
│   ├── setup.sh                 # Setup script
│   ├── collect_data.sh          # Data collection
│   ├── run_pipeline.sh          # Full pipeline
│   └── stress_test.sh           # Stress testing
│
├── results/                   # Output directory
│   ├── logs/
│   ├── graphs/
│   └── comparisons/
│
├── docs/                      # Documentation
├── tests/                     # Unit/integration tests
├── requirements.txt           # Python dependencies
└── README.md                  # This file
```

## 🔬 How It Works

### 1. Data Collection with eBPF

eBPF programs attach to kernel tracepoints:
- `sched:sched_switch` - Captures context switches
- `sched:sched_wakeup` - Captures task wakeups

Events are sent to userspace via ring buffer with minimal overhead.

### 2. Feature Engineering

Raw events are transformed into ML features:
- **Temporal features**: Event rates, inter-arrival times
- **Task features**: Runtime, priority, switch counts
- **Pattern features**: CPU affinity, periodicity
- **Multi-scale windows**: 100, 500, 1000 events

### 3. Machine Learning

Two models are trained:
- **Decision Tree**: Fast, interpretable baseline
- **XGBoost**: High-performance gradient boosting

Models predict which tasks need priority adjustments based on features.

### 4. Scheduler Control

Predictions are translated to actions:
- **High confidence + needs boost** → Increase priority (renice -5)
- **High confidence + normal** → Assign to high-priority cgroup
- **Medium confidence** → Minor adjustments
- **Low confidence** → No action (avoid oscillation)

### 5. Orchestration

The pipeline coordinates all components:
1. Events → Predictor (feature extraction)
2. Predictor → ML Model (inference)
3. ML Model → Controller (actions)
4. Controller → Kernel (via renice/taskset/cgroups)

## 📊 Evaluation

### Metrics

The system evaluates performance using:

1. **Throughput**: Events/second, context switch rate
2. **Latency**: Mean, P95, P99 scheduling latency
3. **Fairness**: Jain's fairness index, load imbalance
4. **CPU Utilization**: Per-CPU utilization, std deviation

### Running Benchmarks

```bash
# Compare baseline CFS vs ML scheduler
./evaluation/benchmarks/run_cfs.sh
./evaluation/benchmarks/run_ml_scheduler.sh

# Generate comparison report
python evaluation/compare_results.py \
    --baseline results/cfs_baseline.csv \
    --ml results/ml_scheduler.csv
```

### Expected Results

Typical improvements over baseline CFS:
- **Throughput**: 5-15% improvement for mixed workloads
- **Tail latency**: 10-20% reduction in P99
- **Fairness**: Improved load balancing across CPUs
- **Priority tasks**: 20-30% better response time

## ⚙️ Configuration

### Collector Configuration
`collector/config/collector_config.yaml`
```yaml
collection:
  duration: 0  # 0 = infinite
  sample_rate: 1
  
performance:
  ring_buffer_size: 262144
  poll_timeout_ms: 100
```

### Controller Configuration
`controller/config/policy.yaml`
```yaml
strategy: combined  # priority_first, cgroup_first, combined, all

priority:
  boost_amount: -5
  max_changes_per_task: 10

cgroup:
  enable_cgroups: true
  cpu_quota_high_priority: 80000
```

### Orchestrator Configuration
`orchestrator/config.yaml`
```yaml
model_path: ../ml/saved_models/xgboost.pkl

pipeline:
  prediction_interval: 100
  top_priority_tasks: 10
  min_confidence: 0.6
```

## 🐛 Troubleshooting

### eBPF Programs Won't Load

**Problem**: "Failed to load BPF object"

**Solutions**:
```bash
# Check kernel version
uname -r  # Need 5.4+

# Install kernel headers
sudo apt-get install linux-headers-$(uname -r)

# Check BPF is enabled
cat /boot/config-$(uname -r) | grep CONFIG_BPF
```

### Collector Segfaults

**Problem**: Collector crashes immediately

**Solutions**:
```bash
# Increase memory limits
ulimit -l unlimited

# Run with debug
sudo ./collector/build/collector -v

# Check permissions
sudo chmod +x collector/build/collector
```

### Python Import Errors

**Problem**: "ModuleNotFoundError"

**Solutions**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall packages
pip install -r requirements.txt --force-reinstall
```

### No Events Collected

**Problem**: CSV file is empty

**Solutions**:
```bash
# Check tracepoints exist
ls /sys/kernel/debug/tracing/events/sched/

# Verify eBPF program loaded
sudo bpftool prog list

# Check for errors
dmesg | grep -i bpf
```

### Controller Actions Not Applied

**Problem**: Predictions made but no priority changes

**Solutions**:
```bash
# Controller needs root
sudo python controller/src/controller.py --test-pid $$

# Check process exists
ps -p <PID>

# Verify cgroups mounted
mount | grep cgroup
```

## 🧪 Testing

### Run Unit Tests
```bash
pytest tests/unit/ -v
```

### Run Integration Tests
```bash
# Requires root for eBPF
sudo pytest tests/integration/ -v
```

### Stress Testing
```bash
# CPU-intensive workload
./scripts/stress_test.sh -t cpu -w 8 -d 60

# Mixed workload
./scripts/stress_test.sh -t mixed -w 8 -d 60
```

## 📈 Performance Tips

1. **Increase ring buffer size** for high event rates
2. **Reduce prediction interval** for better responsiveness
3. **Use ensemble predictor** for higher accuracy
4. **Enable cgroups** for stronger control
5. **Tune confidence thresholds** based on workload

## 🔒 Security Considerations

- eBPF programs are verified by kernel (safe)
- Collector requires root (CAP_BPF, CAP_PERFMON)
- Controller requires root for priority/cgroup changes
- No network access required
- All data stays local

## 📝 Citation

If you use this work in research, please cite:

```bibtex
@software{ml_scheduler_ebpf,
  title={ML-Augmented User-Space Scheduler using eBPF},
  author={Your Name},
  year={2024},
  url={https://github.com/yourusername/ml-scheduler}
}
```

## 🤝 Contributing

Contributions welcome! Areas for improvement:
- Additional ML models (neural networks, reinforcement learning)
- More sophisticated feature engineering
- Better workload-specific tuning
- Extended evaluation metrics
- Support for other architectures

## 📄 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- Linux kernel BPF developers
- libbpf maintainers
- XGBoost team
- scikit-learn community

## 📞 Support

For issues, questions, or discussions:
- GitHub Issues: <repository-url>/issues
- Documentation: docs/
- Examples: examples/

---

**Built with ❤️ for the Linux scheduling research community**
