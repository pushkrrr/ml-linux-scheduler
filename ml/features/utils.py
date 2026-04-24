"""
Utility functions for feature engineering
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def calculate_cpu_utilization(events_df: pd.DataFrame, window_size: int = 1000) -> pd.DataFrame:
    """
    Calculate CPU utilization metrics
    
    Args:
        events_df: DataFrame with scheduling events
        window_size: Number of events in sliding window
        
    Returns:
        DataFrame with CPU utilization features
    """
    # Calculate per-CPU metrics
    cpu_metrics = []
    
    for cpu in events_df['cpu'].unique():
        cpu_events = events_df[events_df['cpu'] == cpu].copy()
        cpu_events = cpu_events.sort_values('timestamp')
        
        # Calculate time between events
        cpu_events['time_delta'] = cpu_events['timestamp'].diff()
        
        cpu_metrics.append({
            'cpu': cpu,
            'num_events': len(cpu_events),
            'avg_time_delta': cpu_events['time_delta'].mean(),
            'std_time_delta': cpu_events['time_delta'].std()
        })
    
    return pd.DataFrame(cpu_metrics)


def extract_task_features(events_df: pd.DataFrame, pid: int) -> Dict:
    """
    Extract features for a specific task/PID
    
    Args:
        events_df: DataFrame with scheduling events
        pid: Process ID
        
    Returns:
        Dictionary of task features
    """
    # Filter events for this task
    task_events = events_df[
        (events_df['prev_pid'] == pid) | (events_df['next_pid'] == pid)
    ].copy()
    
    if len(task_events) == 0:
        return {}
    
    # Calculate features
    features = {
        'pid': pid,
        'num_switches': len(task_events[task_events['prev_pid'] == pid]),
        'num_wakeups': len(task_events[
            (events_df['event_type'] == 'WAKEUP') & (events_df['next_pid'] == pid)
        ]),
        'avg_priority': task_events[task_events['next_pid'] == pid]['next_prio'].mean(),
        'std_priority': task_events[task_events['next_pid'] == pid]['next_prio'].std(),
    }
    
    # Calculate runtime statistics
    switch_events = task_events[task_events['prev_pid'] == pid].copy()
    if len(switch_events) > 1:
        switch_events = switch_events.sort_values('timestamp')
        switch_events['runtime'] = switch_events['timestamp'].diff()
        
        features.update({
            'total_runtime': switch_events['runtime'].sum(),
            'avg_runtime': switch_events['runtime'].mean(),
            'std_runtime': switch_events['runtime'].std(),
            'min_runtime': switch_events['runtime'].min(),
            'max_runtime': switch_events['runtime'].max(),
        })
    
    return features


def calculate_interarrival_time(events_df: pd.DataFrame, group_by: str = 'next_pid') -> pd.DataFrame:
    """
    Calculate inter-arrival time statistics
    
    Args:
        events_df: DataFrame with scheduling events
        group_by: Column to group by ('next_pid' or 'cpu')
        
    Returns:
        DataFrame with inter-arrival statistics
    """
    events_df = events_df.sort_values('timestamp')
    events_df['time_delta'] = events_df.groupby(group_by)['timestamp'].diff()
    
    stats = events_df.groupby(group_by)['time_delta'].agg([
        'mean', 'std', 'min', 'max', 'count'
    ]).reset_index()
    
    stats.columns = [group_by, 'iat_mean', 'iat_std', 'iat_min', 'iat_max', 'iat_count']
    
    return stats


def detect_task_patterns(events_df: pd.DataFrame, pid: int) -> Dict[str, float]:
    """
    Detect behavioral patterns for a task
    
    Args:
        events_df: DataFrame with scheduling events
        pid: Process ID
        
    Returns:
        Dictionary of pattern features
    """
    task_events = events_df[
        (events_df['prev_pid'] == pid) | (events_df['next_pid'] == pid)
    ].sort_values('timestamp').copy()
    
    if len(task_events) < 10:
        return {}
    
    # Calculate various pattern indicators
    patterns = {}
    
    # CPU affinity (how spread out across CPUs)
    cpu_counts = task_events['cpu'].value_counts()
    patterns['cpu_affinity_score'] = (cpu_counts.max() / len(task_events)) if len(task_events) > 0 else 0
    patterns['num_cpus_used'] = len(cpu_counts)
    
    # Periodicity detection (simplified)
    if 'timestamp' in task_events.columns:
        timestamps = task_events['timestamp'].values
        if len(timestamps) > 1:
            intervals = np.diff(timestamps)
            if len(intervals) > 0:
                patterns['interval_regularity'] = 1.0 - (np.std(intervals) / (np.mean(intervals) + 1e-9))
    
    # State transition patterns
    if 'prev_state' in task_events.columns:
        state_changes = task_events[task_events['prev_pid'] == pid]['prev_state'].value_counts()
        total = len(task_events[task_events['prev_pid'] == pid])
        if total > 0:
            patterns['sleep_ratio'] = state_changes.get(1, 0) / total  # State 1 = interruptible sleep
    
    return patterns


def create_time_windows(events_df: pd.DataFrame, window_size_ms: float = 100.0) -> List[pd.DataFrame]:
    """
    Split events into time windows
    
    Args:
        events_df: DataFrame with scheduling events
        window_size_ms: Window size in milliseconds
        
    Returns:
        List of DataFrames, one per window
    """
    events_df = events_df.sort_values('timestamp')
    
    # Convert window size to nanoseconds
    window_size_ns = window_size_ms * 1e6
    
    # Find min and max timestamps
    min_ts = events_df['timestamp'].min()
    max_ts = events_df['timestamp'].max()
    
    windows = []
    current_start = min_ts
    
    while current_start < max_ts:
        current_end = current_start + window_size_ns
        window_events = events_df[
            (events_df['timestamp'] >= current_start) & 
            (events_df['timestamp'] < current_end)
        ]
        
        if len(window_events) > 0:
            windows.append(window_events.copy())
        
        current_start = current_end
    
    logger.info(f"Created {len(windows)} time windows of {window_size_ms}ms each")
    
    return windows


def normalize_features(features_df: pd.DataFrame, exclude_cols: List[str] = None) -> Tuple[pd.DataFrame, Dict]:
    """
    Normalize features using z-score normalization
    
    Args:
        features_df: DataFrame with features
        exclude_cols: Columns to exclude from normalization
        
    Returns:
        Tuple of (normalized DataFrame, normalization parameters)
    """
    if exclude_cols is None:
        exclude_cols = ['pid', 'timestamp']
    
    normalized_df = features_df.copy()
    norm_params = {}
    
    for col in features_df.columns:
        if col not in exclude_cols and pd.api.types.is_numeric_dtype(features_df[col]):
            mean_val = features_df[col].mean()
            std_val = features_df[col].std()
            
            if std_val > 0:
                normalized_df[col] = (features_df[col] - mean_val) / std_val
                norm_params[col] = {'mean': mean_val, 'std': std_val}
    
    return normalized_df, norm_params


def fill_missing_values(features_df: pd.DataFrame, strategy: str = 'mean') -> pd.DataFrame:
    """
    Fill missing values in features
    
    Args:
        features_df: DataFrame with features
        strategy: 'mean', 'median', 'zero', or 'forward_fill'
        
    Returns:
        DataFrame with filled values
    """
    filled_df = features_df.copy()
    
    for col in filled_df.columns:
        if pd.api.types.is_numeric_dtype(filled_df[col]):
            if strategy == 'mean':
                filled_df[col].fillna(filled_df[col].mean(), inplace=True)
            elif strategy == 'median':
                filled_df[col].fillna(filled_df[col].median(), inplace=True)
            elif strategy == 'zero':
                filled_df[col].fillna(0, inplace=True)
            elif strategy == 'forward_fill':
                filled_df[col].fillna(method='ffill', inplace=True)
    
    # Fill any remaining NaN with 0
    filled_df.fillna(0, inplace=True)
    
    return filled_df
