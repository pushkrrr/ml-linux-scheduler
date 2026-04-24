#!/usr/bin/env python3
"""
Throughput metric calculator
"""

import pandas as pd
import numpy as np
from typing import Dict


def calculate_throughput(events_df: pd.DataFrame) -> Dict[str, float]:
    """Calculate system throughput metrics"""
    
    time_span = (events_df['timestamp'].max() - events_df['timestamp'].min()) / 1e9
    num_switches = len(events_df[events_df['event_type'] == 'SWITCH'])
    num_wakeups = len(events_df[events_df['event_type'] == 'WAKEUP'])
    
    switch_rate = num_switches / time_span if time_span > 0 else 0
    wakeup_rate = num_wakeups / time_span if time_span > 0 else 0
    total_rate = (num_switches + num_wakeups) / time_span if time_span > 0 else 0
    
    num_cpus = events_df['cpu'].nunique()
    throughput_per_cpu = total_rate / num_cpus if num_cpus > 0 else 0
    
    return {
        'total_events': len(events_df),
        'time_span_seconds': time_span,
        'context_switches': num_switches,
        'wakeups': num_wakeups,
        'switch_rate': switch_rate,
        'wakeup_rate': wakeup_rate,
        'total_event_rate': total_rate,
        'throughput_per_cpu': throughput_per_cpu,
        'num_cpus': num_cpus
    }
