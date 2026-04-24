#!/usr/bin/env python3
"""
Compare CFS baseline vs ML scheduler results
"""

import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import sys
from pathlib import Path

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)


def load_results(baseline_path, ml_path):
    """Load benchmark results"""
    with open(baseline_path) as f:
        baseline = json.load(f)
    
    with open(ml_path) as f:
        ml = json.load(f)
    
    return baseline, ml


def calculate_improvements(baseline, ml):
    """Calculate percentage improvements"""
    improvements = {}
    
    # Throughput
    baseline_throughput = baseline['throughput']['total_event_rate']
    ml_throughput = ml['throughput']['total_event_rate']
    improvements['throughput'] = ((ml_throughput - baseline_throughput) / baseline_throughput) * 100
    
    # Latency (lower is better, so inverse the calculation)
    baseline_latency = baseline['latency']['mean_latency_ns']
    ml_latency = ml['latency']['mean_latency_ns']
    improvements['latency_mean'] = ((baseline_latency - ml_latency) / baseline_latency) * 100
    
    baseline_p99 = baseline['latency']['p99_latency_ns']
    ml_p99 = ml['latency']['p99_latency_ns']
    improvements['latency_p99'] = ((baseline_p99 - ml_p99) / baseline_p99) * 100
    
    # Fairness (higher is better)
    baseline_fairness = baseline['fairness']['jain_fairness_tasks']
    ml_fairness = ml['fairness']['jain_fairness_tasks']
    improvements['fairness'] = ((ml_fairness - baseline_fairness) / baseline_fairness) * 100
    
    # Load imbalance (lower is better)
    baseline_imbalance = baseline['cpu_usage']['load_imbalance']
    ml_imbalance = ml['cpu_usage']['load_imbalance']
    improvements['load_imbalance'] = ((baseline_imbalance - ml_imbalance) / baseline_imbalance) * 100
    
    return improvements


def plot_comparison(baseline, ml, output_dir):
    """Create comparison plots"""
    
    # Create figure with subplots
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('CFS vs ML-Augmented Scheduler Comparison', fontsize=16, fontweight='bold')
    
    # 1. Throughput comparison
    ax = axes[0, 0]
    schedulers = ['CFS', 'ML-Augmented']
    throughput = [
        baseline['throughput']['total_event_rate'],
        ml['throughput']['total_event_rate']
    ]
    bars = ax.bar(schedulers, throughput, color=['#3498db', '#e74c3c'])
    ax.set_ylabel('Events/Second')
    ax.set_title('Throughput')
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}',
                ha='center', va='bottom')
    
    # 2. Latency comparison
    ax = axes[0, 1]
    metrics = ['Mean', 'P95', 'P99']
    baseline_latencies = [
        baseline['latency']['mean_latency_ns'] / 1e6,
        baseline['latency']['p95_latency_ns'] / 1e6,
        baseline['latency']['p99_latency_ns'] / 1e6
    ]
    ml_latencies = [
        ml['latency']['mean_latency_ns'] / 1e6,
        ml['latency']['p95_latency_ns'] / 1e6,
        ml['latency']['p99_latency_ns'] / 1e6
    ]
    
    x = range(len(metrics))
    width = 0.35
    ax.bar([i - width/2 for i in x], baseline_latencies, width, label='CFS', color='#3498db')
    ax.bar([i + width/2 for i in x], ml_latencies, width, label='ML-Augmented', color='#e74c3c')
    ax.set_ylabel('Latency (ms)')
    ax.set_title('Scheduling Latency')
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    
    # 3. Fairness comparison
    ax = axes[1, 0]
    fairness = [
        baseline['fairness']['jain_fairness_tasks'],
        ml['fairness']['jain_fairness_tasks']
    ]
    bars = ax.bar(schedulers, fairness, color=['#3498db', '#e74c3c'])
    ax.set_ylabel('Jain\'s Fairness Index')
    ax.set_title('Task Fairness (higher is better)')
    ax.set_ylim([0, 1])
    ax.grid(axis='y', alpha=0.3)
    
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.4f}',
                ha='center', va='bottom')
    
    # 4. CPU Load Imbalance
    ax = axes[1, 1]
    imbalance = [
        baseline['cpu_usage']['load_imbalance'],
        ml['cpu_usage']['load_imbalance']
    ]
    bars = ax.bar(schedulers, imbalance, color=['#3498db', '#e74c3c'])
    ax.set_ylabel('Load Imbalance Coefficient')
    ax.set_title('CPU Load Imbalance (lower is better)')
    ax.grid(axis='y', alpha=0.3)
    
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.4f}',
                ha='center', va='bottom')
    
    plt.tight_layout()
    
    # Save plot
    output_path = Path(output_dir) / 'comparison_plot.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\nPlot saved to: {output_path}")
    
    return fig


def print_summary(baseline, ml, improvements):
    """Print comparison summary"""
    
    print("\n" + "="*70)
    print("SCHEDULER COMPARISON SUMMARY")
    print("="*70)
    
    print("\n--- Throughput ---")
    print(f"CFS:           {baseline['throughput']['total_event_rate']:.2f} events/sec")
    print(f"ML-Augmented:  {ml['throughput']['total_event_rate']:.2f} events/sec")
    print(f"Improvement:   {improvements['throughput']:+.2f}%")
    
    print("\n--- Latency ---")
    print(f"Mean Latency:")
    print(f"  CFS:           {baseline['latency']['mean_latency_ns']/1e6:.2f} ms")
    print(f"  ML-Augmented:  {ml['latency']['mean_latency_ns']/1e6:.2f} ms")
    print(f"  Improvement:   {improvements['latency_mean']:+.2f}%")
    
    print(f"\nP99 Latency:")
    print(f"  CFS:           {baseline['latency']['p99_latency_ns']/1e6:.2f} ms")
    print(f"  ML-Augmented:  {ml['latency']['p99_latency_ns']/1e6:.2f} ms")
    print(f"  Improvement:   {improvements['latency_p99']:+.2f}%")
    
    print("\n--- Fairness ---")
    print(f"CFS:           {baseline['fairness']['jain_fairness_tasks']:.4f}")
    print(f"ML-Augmented:  {ml['fairness']['jain_fairness_tasks']:.4f}")
    print(f"Improvement:   {improvements['fairness']:+.2f}%")
    
    print("\n--- CPU Load Imbalance ---")
    print(f"CFS:           {baseline['cpu_usage']['load_imbalance']:.4f}")
    print(f"ML-Augmented:  {ml['cpu_usage']['load_imbalance']:.4f}")
    print(f"Improvement:   {improvements['load_imbalance']:+.2f}%")
    
    print("\n" + "="*70)


def save_summary_report(baseline, ml, improvements, output_dir):
    """Save text summary report"""
    
    output_path = Path(output_dir) / 'summary.txt'
    
    with open(output_path, 'w') as f:
        f.write("="*70 + "\n")
        f.write("ML-AUGMENTED SCHEDULER EVALUATION REPORT\n")
        f.write("="*70 + "\n\n")
        
        f.write(f"Workload: {baseline.get('workload', 'mixed')}\n")
        f.write(f"Duration: {baseline.get('duration', 60)}s\n")
        f.write(f"Workers: {baseline.get('workers', 4)}\n\n")
        
        f.write("--- THROUGHPUT ---\n")
        f.write(f"CFS:           {baseline['throughput']['total_event_rate']:.2f} events/sec\n")
        f.write(f"ML-Augmented:  {ml['throughput']['total_event_rate']:.2f} events/sec\n")
        f.write(f"Improvement:   {improvements['throughput']:+.2f}%\n\n")
        
        f.write("--- LATENCY ---\n")
        f.write(f"Mean:\n")
        f.write(f"  CFS:           {baseline['latency']['mean_latency_ns']/1e6:.2f} ms\n")
        f.write(f"  ML-Augmented:  {ml['latency']['mean_latency_ns']/1e6:.2f} ms\n")
        f.write(f"  Improvement:   {improvements['latency_mean']:+.2f}%\n\n")
        
        f.write(f"P99:\n")
        f.write(f"  CFS:           {baseline['latency']['p99_latency_ns']/1e6:.2f} ms\n")
        f.write(f"  ML-Augmented:  {ml['latency']['p99_latency_ns']/1e6:.2f} ms\n")
        f.write(f"  Improvement:   {improvements['latency_p99']:+.2f}%\n\n")
        
        f.write("--- FAIRNESS ---\n")
        f.write(f"CFS:           {baseline['fairness']['jain_fairness_tasks']:.4f}\n")
        f.write(f"ML-Augmented:  {ml['fairness']['jain_fairness_tasks']:.4f}\n")
        f.write(f"Improvement:   {improvements['fairness']:+.2f}%\n\n")
        
        f.write("--- CPU LOAD IMBALANCE ---\n")
        f.write(f"CFS:           {baseline['cpu_usage']['load_imbalance']:.4f}\n")
        f.write(f"ML-Augmented:  {ml['cpu_usage']['load_imbalance']:.4f}\n")
        f.write(f"Improvement:   {improvements['load_imbalance']:+.2f}%\n\n")
        
        f.write("="*70 + "\n")
    
    print(f"Report saved to: {output_path}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Compare scheduler benchmarks')
    parser.add_argument('--baseline', required=True, help='CFS baseline results JSON')
    parser.add_argument('--ml', required=True, help='ML scheduler results JSON')
    parser.add_argument('--output-dir', default='evaluation/reports', help='Output directory')
    
    args = parser.parse_args()
    
    # Load results
    print("Loading benchmark results...")
    baseline, ml = load_results(args.baseline, args.ml)
    
    # Calculate improvements
    improvements = calculate_improvements(baseline, ml)
    
    # Print summary
    print_summary(baseline, ml, improvements)
    
    # Create output directory
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    
    # Save report
    save_summary_report(baseline, ml, improvements, args.output_dir)
    
    # Create plots
    print("\nGenerating comparison plots...")
    plot_comparison(baseline, ml, args.output_dir)
    
    print("\n✓ Comparison complete!")


if __name__ == '__main__':
    main()
