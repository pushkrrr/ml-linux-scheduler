#!/usr/bin/env python3
"""Latency metrics"""
import pandas as pd
import numpy as np

def calculate_latency(events_df):
    """Calculate scheduling latency metrics"""
    events_df = events_df.sort_values('timestamp')
    events_df['latency'] = events_df.groupby('next_pid')['timestamp'].diff()
    
    return {
        'mean_latency_ns': events_df['latency'].mean(),
        'median_latency_ns': events_df['latency'].median(),
        'p95_latency_ns': events_df['latency'].quantile(0.95),
        'p99_latency_ns': events_df['latency'].quantile(0.99),
        'max_latency_ns': events_df['latency'].max()
    }
