# 📇 ML-Augmented Scheduler - Complete Index

## 📖 Documentation Files

### Getting Started
- **README.md** - Complete documentation (400+ lines) - START HERE
- **QUICKSTART.md** - 10-minute quick start guide
- **DEPLOYMENT.md** - Complete deployment and usage guide
- **PROJECT_SUMMARY.md** - Project completion report and statistics
- **MANIFEST.md** - Complete file listing with descriptions

### Setup & Verification
- **requirements.txt** - Python dependencies
- **scripts/setup.sh** - Automated installation
- **scripts/verify_installation.sh** - Installation verification

---

## 🔧 Core Implementation

### 1. eBPF Programs (Kernel Space)
📁 **Directory**: `ebpf/`

| File | Lines | Description |
|------|-------|-------------|
| `src/sched_switch.bpf.c` | ~150 | Context switch tracing |
| `src/sched_wakeup.bpf.c` | ~150 | Wakeup event tracing |
| `src/common.h` | ~70 | Shared data structures |
| `include/bpf_helpers.h` | ~130 | BPF helper functions |
| `Makefile` | ~60 | Compilation system |
| `scripts/load_ebpf.sh` | ~80 | Loading script |

**Total**: ~640 lines

### 2. Event Collector (User Space)
📁 **Directory**: `collector/`

| File | Lines | Description |
|------|-------|-------------|
| `src/collector.c` | ~450 | Main collector (libbpf) |
| `src/event_parser.c` | ~200 | Event parsing logic |
| `src/event_parser.h` | ~80 | Parser interface |
| `Makefile` | ~70 | Build system |
| `config/collector_config.yaml` | ~30 | Configuration |

**Total**: ~830 lines

### 3. Machine Learning Pipeline
📁 **Directory**: `ml/`

#### Features (`ml/features/`)
| File | Lines | Description |
|------|-------|-------------|
| `feature_extractor.py` | ~400 | Main extraction pipeline |
| `sliding_window.py` | ~350 | Sliding window implementation |
| `utils.py` | ~250 | Feature engineering utilities |

#### Models (`ml/models/`)
| File | Lines | Description |
|------|-------|-------------|
| `train_decision_tree.py` | ~150 | Decision Tree training |
| `train_xgboost.py` | ~160 | XGBoost training |
| `evaluate.py` | ~120 | Model evaluation |
| `model_utils.py` | ~350 | ML utilities |

#### Inference (`ml/inference/`)
| File | Lines | Description |
|------|-------|-------------|
| `predictor.py` | ~400 | Real-time inference |
| `loader.py` | ~100 | Model loading |

**Total**: ~2,280 lines

### 4. Scheduler Controller
📁 **Directory**: `controller/`

| File | Lines | Description |
|------|-------|-------------|
| `src/controller.py` | ~300 | Main controller |
| `src/priority_manager.py` | ~280 | Priority control (renice) |
| `src/affinity_manager.py` | ~260 | CPU affinity (taskset) |
| `src/cgroup_manager.py` | ~280 | CGroup management |
| `config/policy.yaml` | ~50 | Policy configuration |

**Total**: ~1,170 lines

### 5. Pipeline Orchestrator
📁 **Directory**: `orchestrator/`

| File | Lines | Description |
|------|-------|-------------|
| `main.py` | ~150 | Entry point |
| `pipeline.py` | ~300 | Orchestration logic |
| `config.yaml` | ~40 | Configuration |

**Total**: ~490 lines

### 6. Evaluation Framework
📁 **Directory**: `evaluation/`

#### Metrics (`evaluation/metrics/`)
| File | Lines | Description |
|------|-------|-------------|
| `throughput.py` | ~80 | Throughput calculations |
| `latency.py` | ~50 | Latency analysis |
| `fairness.py` | ~60 | Fairness metrics |
| `cpu_usage.py` | ~50 | CPU utilization |

#### Benchmarks (`evaluation/benchmarks/`)
| File | Lines | Description |
|------|-------|-------------|
| `run_cfs.sh` | ~100 | CFS baseline benchmark |
| `run_ml_scheduler.sh` | ~110 | ML scheduler benchmark |

#### Analysis
| File | Lines | Description |
|------|-------|-------------|
| `compare_results.py` | ~250 | Comparison & visualization |

**Total**: ~700 lines

---

## 🔨 Automation Scripts

📁 **Directory**: `scripts/`

| Script | Lines | Description |
|--------|-------|-------------|
| `setup.sh` | ~140 | Complete system setup |
| `collect_data.sh` | ~90 | Data collection |
| `run_pipeline.sh` | ~80 | Full pipeline execution |
| `stress_test.sh` | ~70 | Workload generation |
| `verify_installation.sh` | ~280 | Installation verification |

**Total**: ~660 lines

---

## 🧪 Testing

📁 **Directory**: `tests/`

| File | Lines | Description |
|------|-------|-------------|
| `unit/test_features.py` | ~150 | Feature extraction tests |
| `unit/test_controller.py` | ~130 | Controller tests |
| `pytest.ini` | ~50 | Test configuration |

**Total**: ~330 lines

---

## ⚙️ Configuration Files

| File | Lines | Purpose |
|------|-------|---------|
| `config/global_config.yaml` | ~180 | Global settings |
| `collector/config/collector_config.yaml` | ~30 | Collector config |
| `controller/config/policy.yaml` | ~50 | Control policy |
| `orchestrator/config.yaml` | ~40 | Pipeline config |

**Total**: ~300 lines

---

## 📄 Documentation & Research

| File | Lines | Purpose |
|------|-------|---------|
| `README.md` | ~850 | Main documentation |
| `QUICKSTART.md` | ~250 | Quick start guide |
| `DEPLOYMENT.md` | ~450 | Deployment guide |
| `PROJECT_SUMMARY.md` | ~600 | Project report |
| `MANIFEST.md` | ~150 | File descriptions |
| `docs/report/paper.tex` | ~200 | Research paper template |

**Total**: ~2,500 lines

---

## 🐳 Deployment

| File | Lines | Purpose |
|------|-------|---------|
| `Dockerfile` | ~60 | Container build |
| `docker-entrypoint.sh` | ~20 | Container entrypoint |

**Total**: ~80 lines

---

## 📊 Project Statistics

### Code Distribution
```
eBPF Programs (C):           640 lines    (8%)
Collector (C):               830 lines    (11%)
ML Pipeline (Python):      2,280 lines    (30%)
Controller (Python):       1,170 lines    (15%)
Orchestrator (Python):       490 lines    (6%)
Evaluation (Python):         700 lines    (9%)
Scripts (Bash):              660 lines    (9%)
Tests (Python):              330 lines    (4%)
Configuration (YAML):        300 lines    (4%)
Documentation (Markdown):  2,500 lines    (33%)
---------------------------------------------------
TOTAL:                    ~9,900 lines   (100%)
```

### File Count by Type
- **Python files**: 19
- **C files**: 5
- **Header files**: 2
- **Shell scripts**: 9
- **YAML configs**: 5
- **Documentation**: 7
- **Build files**: 3
- **Other**: 3

**Total Files**: 53

### Directories
- **Source directories**: 12
- **Config directories**: 4
- **Data directories**: 8
- **Output directories**: 6

**Total Directories**: 30+

---

## 🎯 Component Status

| Component | Status | Files | Lines |
|-----------|--------|-------|-------|
| eBPF Programs | ✅ Complete | 6 | ~640 |
| Collector | ✅ Complete | 5 | ~830 |
| ML Pipeline | ✅ Complete | 9 | ~2,280 |
| Controller | ✅ Complete | 5 | ~1,170 |
| Orchestrator | ✅ Complete | 3 | ~490 |
| Evaluation | ✅ Complete | 7 | ~700 |
| Scripts | ✅ Complete | 5 | ~660 |
| Tests | ✅ Complete | 3 | ~330 |
| Documentation | ✅ Complete | 7 | ~2,500 |

---

## 🔍 Quick Navigation

### By Task

**Want to understand the system?**
→ Read `README.md`

**Want to get started quickly?**
→ Follow `QUICKSTART.md`

**Want to deploy in production?**
→ Follow `DEPLOYMENT.md`

**Want to see what's implemented?**
→ Check `PROJECT_SUMMARY.md`

**Want to find a specific file?**
→ Check `MANIFEST.md`

### By Role

**Developer**:
1. `README.md` - Architecture
2. Source code in `ebpf/`, `collector/`, `ml/`, `controller/`
3. `tests/` - Test suite

**Researcher**:
1. `docs/report/paper.tex` - Paper template
2. `evaluation/` - Metrics and benchmarks
3. `PROJECT_SUMMARY.md` - Results

**System Administrator**:
1. `DEPLOYMENT.md` - Deployment guide
2. `scripts/setup.sh` - Installation
3. `config/` - Configuration files

**End User**:
1. `QUICKSTART.md` - Quick start
2. `scripts/` - Automation
3. `README.md` - Full guide

---

## 📚 Learning Path

### Beginner (First Time)
1. Read `QUICKSTART.md`
2. Run `scripts/setup.sh`
3. Try `scripts/collect_data.sh`
4. Check results

### Intermediate (Understanding)
1. Read `README.md` - Architecture section
2. Explore source in `ebpf/`, `collector/`
3. Run `scripts/verify_installation.sh`
4. Examine configurations in `config/`

### Advanced (Customization)
1. Study ML pipeline in `ml/`
2. Modify models in `ml/models/`
3. Tune controller in `controller/`
4. Run benchmarks in `evaluation/`

### Expert (Research)
1. Collect custom datasets
2. Train specialized models
3. Compare performance metrics
4. Write paper using template

---

## 🎓 Key Concepts

### eBPF (Extended Berkeley Packet Filter)
- **Files**: `ebpf/src/*.bpf.c`
- **Concept**: Kernel event tracing without modifications
- **Learn**: Read `README.md` - "How It Works"

### Feature Engineering
- **Files**: `ml/features/*.py`
- **Concept**: Transform events into ML features
- **Learn**: Check `ml/features/feature_extractor.py` comments

### Machine Learning
- **Files**: `ml/models/*.py`
- **Concept**: Predict optimal scheduling decisions
- **Learn**: Read `ml/models/train_xgboost.py`

### Scheduler Control
- **Files**: `controller/src/*.py`
- **Concept**: Influence Linux scheduler (renice, taskset, cgroups)
- **Learn**: Study `controller/src/controller.py`

---

## 🔗 External Resources

### Documentation
- Linux eBPF: https://ebpf.io/
- libbpf: https://github.com/libbpf/libbpf
- XGBoost: https://xgboost.readthedocs.io/
- Linux Scheduler: https://www.kernel.org/doc/html/latest/scheduler/

### Tools
- BPF Compiler Collection: https://github.com/iovisor/bcc
- bpftool: Part of linux-tools package
- stress-ng: https://wiki.ubuntu.com/Kernel/Reference/stress-ng

---

## ✅ Checklist for New Users

- [ ] Read `README.md`
- [ ] Extract archive: `tar -xzf ml-scheduler.tar.gz`
- [ ] Run verification: `./scripts/verify_installation.sh`
- [ ] Run setup: `./scripts/setup.sh`
- [ ] Collect data: `sudo ./scripts/collect_data.sh -d 60`
- [ ] Run pipeline: `./scripts/run_pipeline.sh`
- [ ] Check results: `cat evaluation/reports/summary.txt`
- [ ] Read `DEPLOYMENT.md` for advanced usage

---

**Need Help?**
- Check `README.md` troubleshooting section
- Review `DEPLOYMENT.md` for detailed guides
- See `PROJECT_SUMMARY.md` for overview

---

**Version**: 1.0.0  
**Status**: ✅ Production Ready  
**Last Updated**: 2024

*ML-Augmented User-Space Scheduler using eBPF - Complete Index*
