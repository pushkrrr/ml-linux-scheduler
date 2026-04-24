# 🚀 Quick Start Guide

Get the ML-Augmented Scheduler running in 10 minutes!

## Prerequisites Check

```bash
# Check kernel version (need 5.4+)
uname -r

# Check if you have root access
sudo -v

# Check available disk space (need 1GB+)
df -h .

# Check RAM (need 2GB+)
free -h
```

## Step 1: Setup (5 minutes)

```bash
cd ml-scheduler
chmod +x scripts/setup.sh
./scripts/setup.sh
```

This installs all dependencies, compiles eBPF programs, and builds the collector.

## Step 2: Activate Environment

```bash
source venv/bin/activate
```

## Step 3: Collect Training Data (1-2 minutes)

```bash
# Collect 60 seconds of scheduling events
sudo ./scripts/collect_data.sh -d 60
```

**What's happening?**  
- eBPF programs attach to kernel tracepoints
- Scheduling events are collected to CSV
- Data saved to `ml/data/raw/events.csv`

## Step 4: Train Models (2-3 minutes)

```bash
./scripts/run_pipeline.sh
```

**What's happening?**
- Features extracted from raw events
- Decision Tree model trained
- XGBoost model trained
- Models evaluated and saved

## Step 5: Run the ML Scheduler

### Option A: Offline Mode (Simulation)
```bash
python orchestrator/main.py \
    --config orchestrator/config.yaml \
    --mode offline \
    --events ml/data/raw/events.csv
```

### Option B: Real-time Mode (Active Control)
```bash
sudo python orchestrator/main.py \
    --config orchestrator/config.yaml \
    --mode realtime \
    --duration 60
```

## Step 6: View Results

```bash
# Check trained models
ls -lh ml/saved_models/

# View logs
tail -100 results/logs/pipeline.log

# Check evaluation report
cat evaluation/reports/summary.txt

# View comparison plots
xdg-open evaluation/reports/model_comparison.png
```

## What's Next?

### Run Benchmarks

Compare CFS vs ML scheduler:

```bash
# Baseline CFS
./evaluation/benchmarks/run_cfs.sh

# ML Scheduler
./evaluation/benchmarks/run_ml_scheduler.sh

# Compare
python evaluation/compare_results.py \
    --baseline results/comparisons/cfs_results.json \
    --ml results/comparisons/ml_results.json
```

### Tune Parameters

Edit configurations:
- `orchestrator/config.yaml` - Pipeline settings
- `controller/config/policy.yaml` - Control strategy
- `config/global_config.yaml` - System-wide settings

### Collect More Data

```bash
# Collect with specific workload
sudo ./scripts/collect_data.sh -d 120 &
sleep 5
./scripts/stress_test.sh -t mixed -w 8 -d 120
```

### Experiment with Models

```bash
# Train with different parameters
python ml/models/train_xgboost.py \
    --features ml/data/processed/features.csv \
    --output ml/saved_models/xgboost_custom.pkl \
    --max-depth 8 \
    --n-estimators 200
```

## Common Issues

### "eBPF program failed to load"
```bash
# Check kernel headers
sudo apt-get install linux-headers-$(uname -r)

# Recompile eBPF programs
cd ebpf && make clean && make all
```

### "Permission denied"
```bash
# Collector and real-time mode need root
sudo ./scripts/collect_data.sh
sudo python orchestrator/main.py ...
```

### "Module not found"
```bash
# Ensure venv is activated
source venv/bin/activate

# Reinstall packages
pip install -r requirements.txt
```

### "No events collected"
```bash
# Check if BPF is enabled
cat /boot/config-$(uname -r) | grep CONFIG_BPF

# Check tracepoints exist
ls /sys/kernel/debug/tracing/events/sched/

# Run with verbose output
sudo ./collector/build/collector -v
```

## Performance Tips

1. **Increase buffer size** for high-traffic systems:
   ```yaml
   # collector/config/collector_config.yaml
   ring_buffer_size: 524288  # 512 KB
   ```

2. **Adjust prediction interval** for faster response:
   ```yaml
   # orchestrator/config.yaml
   prediction_interval: 50  # More frequent predictions
   ```

3. **Focus on top tasks** to reduce overhead:
   ```yaml
   # orchestrator/config.yaml
   top_priority_tasks: 20  # Track more tasks
   ```

4. **Enable ensemble** for better accuracy:
   ```yaml
   # orchestrator/config.yaml
   experimental:
     ensemble_prediction: true
   ```

## Testing

```bash
# Run unit tests
pytest tests/unit/ -v

# Run specific test
pytest tests/unit/test_features.py::TestSlidingWindow -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

## Getting Help

- **Documentation**: See `README.md` for full details
- **Examples**: Check `docs/` directory
- **Troubleshooting**: See README "Troubleshooting" section
- **Architecture**: See `MANIFEST.md` for file descriptions

## Development Workflow

```bash
# 1. Make changes to code
vim ml/models/train_xgboost.py

# 2. Test changes
pytest tests/unit/test_models.py

# 3. Collect new data if needed
sudo ./scripts/collect_data.sh -d 30

# 4. Retrain models
python ml/models/train_xgboost.py --features ...

# 5. Evaluate
python ml/models/evaluate.py ...

# 6. Run end-to-end
./scripts/run_pipeline.sh
```

## Production Deployment

For production use:

1. **Tune for your workload**:
   - Collect data during representative periods
   - Train separate models for different workload types
   - Use cross-validation to avoid overfitting

2. **Monitor performance**:
   - Log predictions and actions
   - Track metrics continuously
   - Set up alerting for anomalies

3. **Safety limits**:
   ```yaml
   # config/global_config.yaml
   safety:
     max_priority_changes_per_second: 50
     prevent_oscillation: true
   ```

4. **Gradual rollout**:
   - Start with low confidence thresholds
   - Monitor for a week
   - Gradually increase aggressiveness

## Next Steps

- Read the full README.md
- Explore the code architecture
- Run benchmarks
- Customize for your workload
- Contribute improvements!

---

**Congratulations!** You now have a working ML-augmented scheduler. 🎉

For questions or issues, refer to the troubleshooting guide in README.md.
