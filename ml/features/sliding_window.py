"""
Sliding window feature extraction for real-time processing
"""

import pandas as pd
import numpy as np
from collections import deque
from typing import Dict, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SlidingWindow:
    """
    Sliding window for maintaining recent events and computing features
    """
    
    def __init__(self, window_size: int = 1000, time_window_ns: Optional[int] = None):
        """
        Initialize sliding window
        
        Args:
            window_size: Maximum number of events to keep
            time_window_ns: Optional time-based window in nanoseconds
        """
        self.window_size = window_size
        self.time_window_ns = time_window_ns
        self.events = deque(maxlen=window_size)
        self.task_stats = {}  # Per-task statistics
        
    def add_event(self, event: Dict):
        """
        Add a new event to the window
        
        Args:
            event: Event dictionary
        """
        self.events.append(event)
        self._update_task_stats(event)
        
        # Remove old events if using time-based window
        if self.time_window_ns:
            self._prune_old_events()
    
    def _update_task_stats(self, event: Dict):
        """Update per-task statistics"""
        # Update stats for previous task (if context switch)
        if event['event_type'] == 'SWITCH' and event['prev_pid'] > 0:
            pid = event['prev_pid']
            if pid not in self.task_stats:
                self.task_stats[pid] = {
                    'switches': 0,
                    'wakeups': 0,
                    'total_time': 0,
                    'priorities': [],
                    'last_seen': 0
                }
            
            self.task_stats[pid]['switches'] += 1
            self.task_stats[pid]['priorities'].append(event['prev_prio'])
            self.task_stats[pid]['last_seen'] = event['timestamp']
        
        # Update stats for next task
        if event['next_pid'] > 0:
            pid = event['next_pid']
            if pid not in self.task_stats:
                self.task_stats[pid] = {
                    'switches': 0,
                    'wakeups': 0,
                    'total_time': 0,
                    'priorities': [],
                    'last_seen': 0
                }
            
            if event['event_type'] == 'WAKEUP':
                self.task_stats[pid]['wakeups'] += 1
            
            self.task_stats[pid]['last_seen'] = event['timestamp']
    
    def _prune_old_events(self):
        """Remove events outside time window"""
        if not self.events or not self.time_window_ns:
            return
        
        current_time = self.events[-1]['timestamp']
        cutoff_time = current_time - self.time_window_ns
        
        while self.events and self.events[0]['timestamp'] < cutoff_time:
            self.events.popleft()
    
    def get_features(self, pid: Optional[int] = None) -> Dict:
        """
        Extract features from current window
        
        Args:
            pid: Optional PID to extract features for specific task
            
        Returns:
            Dictionary of features
        """
        if not self.events:
            return {}
        
        features = {}
        
        # Global features
        features['window_size'] = len(self.events)
        features['time_span'] = (self.events[-1]['timestamp'] - 
                                 self.events[0]['timestamp']) / 1e9  # Convert to seconds
        
        # Event type distribution
        event_types = [e['event_type'] for e in self.events]
        features['num_switches'] = event_types.count('SWITCH')
        features['num_wakeups'] = event_types.count('WAKEUP')
        features['switch_rate'] = features['num_switches'] / max(features['time_span'], 1e-9)
        
        # CPU distribution
        cpus = [e['cpu'] for e in self.events]
        features['num_active_cpus'] = len(set(cpus))
        features['avg_events_per_cpu'] = len(self.events) / max(features['num_active_cpus'], 1)
        
        # Priority statistics
        priorities = [e.get('next_prio', 0) for e in self.events if e.get('next_prio')]
        if priorities:
            features['avg_priority'] = np.mean(priorities)
            features['std_priority'] = np.std(priorities)
            features['min_priority'] = np.min(priorities)
            features['max_priority'] = np.max(priorities)
        
        # Task-specific features
        if pid and pid in self.task_stats:
            stats = self.task_stats[pid]
            features['task_switches'] = stats['switches']
            features['task_wakeups'] = stats['wakeups']
            
            if stats['priorities']:
                features['task_avg_priority'] = np.mean(stats['priorities'][-10:])  # Last 10
            
            # Time since last seen
            features['time_since_last_seen'] = (self.events[-1]['timestamp'] - 
                                                 stats['last_seen']) / 1e9
        
        return features
    
    def get_task_features(self, pid: int) -> Dict:
        """
        Get features for a specific task
        
        Args:
            pid: Process ID
            
        Returns:
            Dictionary of task-specific features
        """
        if pid not in self.task_stats:
            return {}
        
        stats = self.task_stats[pid]
        
        features = {
            'pid': pid,
            'num_switches': stats['switches'],
            'num_wakeups': stats['wakeups'],
        }
        
        if stats['priorities']:
            recent_priorities = stats['priorities'][-20:]  # Last 20 priorities
            features['avg_priority'] = np.mean(recent_priorities)
            features['std_priority'] = np.std(recent_priorities)
            features['priority_trend'] = self._calculate_trend(recent_priorities)
        
        # Calculate activity rate
        if self.events:
            features['activity_rate'] = (stats['switches'] + stats['wakeups']) / len(self.events)
        
        return features
    
    def _calculate_trend(self, values: List[float]) -> float:
        """
        Calculate trend (increasing/decreasing) in values
        
        Args:
            values: List of values
            
        Returns:
            Trend coefficient (positive = increasing, negative = decreasing)
        """
        if len(values) < 2:
            return 0.0
        
        x = np.arange(len(values))
        y = np.array(values)
        
        # Simple linear regression
        if len(x) > 1 and np.std(x) > 0:
            coeffs = np.polyfit(x, y, 1)
            return coeffs[0]
        
        return 0.0
    
    def get_all_tasks(self) -> List[int]:
        """Get list of all PIDs in window"""
        return list(self.task_stats.keys())
    
    def clear(self):
        """Clear the window"""
        self.events.clear()
        self.task_stats.clear()


class MultiWindowFeatureExtractor:
    """
    Feature extractor with multiple time scales
    """
    
    def __init__(self, 
                 window_sizes: List[int] = [100, 500, 1000],
                 time_windows_ms: List[float] = [10, 50, 100]):
        """
        Initialize multi-window feature extractor
        
        Args:
            window_sizes: List of event-based window sizes
            time_windows_ms: List of time-based window sizes in milliseconds
        """
        self.windows = {}
        
        # Create event-based windows
        for size in window_sizes:
            self.windows[f'event_{size}'] = SlidingWindow(window_size=size)
        
        # Create time-based windows
        for time_ms in time_windows_ms:
            time_ns = int(time_ms * 1e6)
            self.windows[f'time_{time_ms}ms'] = SlidingWindow(
                window_size=10000,  # Large buffer for time-based
                time_window_ns=time_ns
            )
    
    def add_event(self, event: Dict):
        """Add event to all windows"""
        for window in self.windows.values():
            window.add_event(event)
    
    def extract_features(self, pid: Optional[int] = None) -> Dict:
        """
        Extract features from all windows
        
        Args:
            pid: Optional PID for task-specific features
            
        Returns:
            Dictionary of features with window prefixes
        """
        all_features = {}
        
        for window_name, window in self.windows.items():
            features = window.get_features(pid)
            
            # Add window name prefix to features
            for key, value in features.items():
                all_features[f'{window_name}_{key}'] = value
        
        return all_features
    
    def extract_task_features(self, pid: int) -> Dict:
        """
        Extract task-specific features from all windows
        
        Args:
            pid: Process ID
            
        Returns:
            Dictionary of task features
        """
        all_features = {'pid': pid}
        
        for window_name, window in self.windows.items():
            features = window.get_task_features(pid)
            
            for key, value in features.items():
                if key != 'pid':
                    all_features[f'{window_name}_{key}'] = value
        
        return all_features
