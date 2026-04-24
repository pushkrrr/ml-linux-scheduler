#!/usr/bin/env python3
"""Fairness metrics"""
import pandas as pd
import numpy as np

def calculate_jain_fairness(values):
    """Calculate Jain's fairness index"""
    n = len(values)
    if n == 0:
        return 0
    sum_sq = sum(x**2 for x in values)
    sq_sum = sum(values)**2
    return sq_sum / (n * sum_sq) if sum_sq > 0 else 0

def calculate_fairness(events_df):
    """Calculate fairness metrics"""
    # CPU time distribution
    cpu_dist = events_df.groupby('cpu').size().values
    
    # Task runtime distribution
    task_events = events_df[events_df['prev_pid'] > 0]
    task_dist = task_events.groupby('prev_pid').size().values
    
    return {
        'jain_fairness_cpu': calculate_jain_fairness(cpu_dist),
        'jain_fairness_tasks': calculate_jain_fairness(task_dist),
        'cpu_load_std': np.std(cpu_dist),
        'task_distribution_std': np.std(task_dist)
    }
