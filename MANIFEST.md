# ML-Augmented Scheduler Project Manifest
# Complete file listing with descriptions

## eBPF Programs (Kernel Event Collection)
ebpf/src/sched_switch.bpf.c       - Context switch tracing eBPF program
ebpf/src/sched_wakeup.bpf.c       - Wakeup event tracing eBPF program
ebpf/src/common.h                  - Shared data structures for eBPF
ebpf/include/bpf_helpers.h         - BPF helper function definitions
ebpf/Makefile                      - eBPF compilation makefile
ebpf/scripts/load_ebpf.sh          - Script to load eBPF programs

## Collector (User-Space Event Processing)
collector/src/collector.c          - Main libbpf-based event collector
collector/src/event_parser.c       - Event parsing and CSV output
collector/src/event_parser.h       - Event parser header
collector/Makefile                 - Collector compilation makefile
collector/config/collector_config.yaml - Collector configuration

## Machine Learning Pipeline
ml/features/feature_extractor.py   - Main feature extraction pipeline
ml/features/sliding_window.py      - Sliding window implementation
ml/features/utils.py               - Feature engineering utilities
ml/models/train_decision_tree.py   - Decision Tree training script
ml/models/train_xgboost.py         - XGBoost training script
ml/models/evaluate.py              - Model evaluation script
ml/models/model_utils.py           - ML utility functions
ml/inference/predictor.py          - Real-time inference engine
ml/inference/loader.py             - Model loading utilities

## Controller (Scheduler Control)
controller/src/controller.py       - Main controller orchestrator
controller/src/priority_manager.py - Priority management (renice)
controller/src/affinity_manager.py - CPU affinity control (taskset)
controller/src/cgroup_manager.py   - CGroup resource management
controller/config/policy.yaml      - Controller policy configuration

## Orchestrator (Pipeline Coordination)
orchestrator/main.py               - Main entry point
orchestrator/pipeline.py           - Pipeline orchestration logic
orchestrator/config.yaml           - Orchestrator configuration

## Evaluation Framework
evaluation/metrics/throughput.py   - Throughput calculations
evaluation/metrics/latency.py      - Latency analysis
evaluation/metrics/fairness.py     - Fairness metrics (Jain's index)
evaluation/metrics/cpu_usage.py    - CPU utilization tracking
evaluation/benchmarks/run_cfs.sh   - CFS baseline benchmark
evaluation/benchmarks/run_ml_scheduler.sh - ML scheduler benchmark
evaluation/compare_results.py      - Results comparison and visualization

## Scripts (Automation)
scripts/setup.sh                   - Complete system setup
scripts/collect_data.sh            - Data collection script
scripts/run_pipeline.sh            - Full pipeline execution
scripts/stress_test.sh             - Workload stress testing

## Tests
tests/unit/test_features.py        - Feature extraction unit tests
tests/unit/test_controller.py      - Controller unit tests
tests/integration/                 - Integration test directory
pytest.ini                         - Pytest configuration

## Documentation
docs/report/paper.tex              - LaTeX research paper template
docs/diagrams/                     - Architecture diagrams
docs/README_assets/                - README images and assets
README.md                          - Complete project documentation

## Configuration
config/global_config.yaml          - Global system configuration
requirements.txt                   - Python dependencies
Dockerfile                         - Container build file
docker-entrypoint.sh               - Docker entrypoint script

## Data Directories (Created at Runtime)
ml/data/raw/                       - Raw event CSV files
ml/data/processed/                 - Extracted features
ml/data/labels/                    - Training labels
ml/saved_models/                   - Trained ML models
results/logs/                      - Execution logs
results/graphs/                    - Performance plots
results/comparisons/               - Benchmark comparisons
evaluation/reports/                - Evaluation reports

## Build Artifacts (Generated)
ebpf/build/*.bpf.o                 - Compiled eBPF programs
collector/build/collector          - Compiled collector binary
venv/                              - Python virtual environment

---

## Quick Reference

### Total Lines of Code
- eBPF Programs: ~500 lines C
- Collector: ~800 lines C
- ML Pipeline: ~2000 lines Python
- Controller: ~1200 lines Python
- Orchestrator: ~400 lines Python
- Evaluation: ~600 lines Python
- Tests: ~400 lines Python
- Scripts: ~500 lines Bash
- Documentation: ~1500 lines Markdown/LaTeX

### Key Technologies
- eBPF/libbpf for kernel event tracing
- C with LLVM/Clang for eBPF compilation
- Python 3.8+ for ML and orchestration
- scikit-learn & XGBoost for machine learning
- pandas & NumPy for data processing
- matplotlib & seaborn for visualization
- YAML for configuration
- pytest for testing

### Prerequisites
- Linux kernel 5.4+ with eBPF support
- Root/CAP_BPF for eBPF and scheduler control
- 2+ GB RAM, 1 GB disk space
- clang, llvm, libbpf-dev
- Python 3.8+ with pip

### Quick Start Commands
1. ./scripts/setup.sh                    # Setup system
2. source venv/bin/activate              # Activate environment
3. sudo ./scripts/collect_data.sh        # Collect data
4. ./scripts/run_pipeline.sh             # Run pipeline
5. ./evaluation/benchmarks/run_cfs.sh    # Benchmark CFS
6. ./evaluation/benchmarks/run_ml_scheduler.sh  # Benchmark ML

### File Count Summary
- Total Files: 50+
- Source Files: 35+
- Configuration Files: 6
- Scripts: 8
- Documentation Files: 4
- Test Files: 2+
