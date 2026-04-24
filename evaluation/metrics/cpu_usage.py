#!/usr/bin/env python3
"""CPU usage metrics"""
import pandas as pd
import numpy as np

def calculate_cpu_usage(events_df):
    """Calculate CPU utilization metrics"""
    cpu_counts = events_df.groupby('cpu').size()
    total_events = len(events_df)
    
    utilization = (cpu_counts / total_events * 100).to_dict()
    
    return {
        'cpu_utilization': utilization,
        'mean_utilization': np.mean(list(utilization.values())),
        'std_utilization': np.std(list(utilization.values())),
        'load_imbalance': np.std(list(utilization.values())) / (np.mean(list(utilization.values())) + 1e-9)
    }
