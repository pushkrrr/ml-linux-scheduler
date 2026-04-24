#!/usr/bin/env python3
"""
Priority Manager - Adjusts process priorities using renice
"""

import subprocess
import logging
from typing import Dict, List, Optional
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PriorityManager:
    """
    Manages process priorities (nice values)
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize priority manager
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or self._default_config()
        self.priority_history = {}  # Track priority changes
        
    def _default_config(self) -> Dict:
        """Default configuration"""
        return {
            'min_nice': -20,  # Highest priority
            'max_nice': 19,   # Lowest priority
            'default_nice': 0,
            'boost_amount': -5,
            'decrease_amount': 5,
            'max_changes_per_task': 10,  # Prevent oscillation
        }
    
    def set_priority(self, pid: int, nice_value: int) -> bool:
        """
        Set process priority using renice
        
        Args:
            pid: Process ID
            nice_value: Nice value (-20 to 19)
            
        Returns:
            True if successful
        """
        # Validate nice value
        nice_value = max(self.config['min_nice'], min(nice_value, self.config['max_nice']))
        
        try:
            # Use renice command
            result = subprocess.run(
                ['renice', '-n', str(nice_value), '-p', str(pid)],
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode == 0:
                logger.debug(f"Set PID {pid} priority to {nice_value}")
                self._record_change(pid, nice_value)
                return True
            else:
                logger.warning(f"Failed to set priority for PID {pid}: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error setting priority for PID {pid}: {e}")
            return False
    
    def boost_priority(self, pid: int) -> bool:
        """
        Boost process priority (decrease nice value)
        
        Args:
            pid: Process ID
            
        Returns:
            True if successful
        """
        current_nice = self._get_current_nice(pid)
        if current_nice is None:
            return False
        
        new_nice = current_nice + self.config['boost_amount']
        return self.set_priority(pid, new_nice)
    
    def decrease_priority(self, pid: int) -> bool:
        """
        Decrease process priority (increase nice value)
        
        Args:
            pid: Process ID
            
        Returns:
            True if successful
        """
        current_nice = self._get_current_nice(pid)
        if current_nice is None:
            return False
        
        new_nice = current_nice + self.config['decrease_amount']
        return self.set_priority(pid, new_nice)
    
    def reset_priority(self, pid: int) -> bool:
        """
        Reset process priority to default
        
        Args:
            pid: Process ID
            
        Returns:
            True if successful
        """
        return self.set_priority(pid, self.config['default_nice'])
    
    def apply_ml_prediction(self, prediction: Dict) -> bool:
        """
        Apply ML prediction to adjust priority
        
        Args:
            prediction: Prediction dictionary with 'pid' and 'action'
            
        Returns:
            True if action was applied
        """
        pid = prediction['pid']
        action = prediction['action']
        confidence = prediction.get('confidence', 0.5)
        
        # Check if we've changed this task too many times
        if self._check_change_limit(pid):
            logger.debug(f"Skipping PID {pid}: change limit reached")
            return False
        
        # Apply action based on prediction
        if action == 'boost':
            return self.boost_priority(pid)
        elif action == 'increase_priority':
            return self.boost_priority(pid)
        elif action == 'decrease_priority':
            return self.decrease_priority(pid)
        elif action == 'reset':
            return self.reset_priority(pid)
        else:
            return False
    
    def batch_apply_predictions(self, predictions: List[Dict]) -> Dict:
        """
        Apply multiple predictions
        
        Args:
            predictions: List of prediction dictionaries
            
        Returns:
            Statistics dictionary
        """
        stats = {
            'total': len(predictions),
            'applied': 0,
            'skipped': 0,
            'failed': 0
        }
        
        for pred in predictions:
            if pred['action'] == 'none':
                stats['skipped'] += 1
                continue
            
            if self.apply_ml_prediction(pred):
                stats['applied'] += 1
            else:
                stats['failed'] += 1
        
        return stats
    
    def _get_current_nice(self, pid: int) -> Optional[int]:
        """Get current nice value of a process"""
        try:
            # Read from /proc/<pid>/stat
            stat_path = f"/proc/{pid}/stat"
            
            if not os.path.exists(stat_path):
                logger.debug(f"Process {pid} not found")
                return None
            
            with open(stat_path, 'r') as f:
                stat = f.read().split()
                # Nice value is the 19th field (index 18)
                nice_value = int(stat[18])
                return nice_value
                
        except Exception as e:
            logger.debug(f"Could not get nice value for PID {pid}: {e}")
            return None
    
    def _record_change(self, pid: int, nice_value: int):
        """Record a priority change"""
        if pid not in self.priority_history:
            self.priority_history[pid] = []
        
        self.priority_history[pid].append(nice_value)
        
        # Keep only recent history
        if len(self.priority_history[pid]) > 100:
            self.priority_history[pid] = self.priority_history[pid][-100:]
    
    def _check_change_limit(self, pid: int) -> bool:
        """
        Check if a task has been changed too many times recently
        
        Returns:
            True if limit reached
        """
        if pid not in self.priority_history:
            return False
        
        # Count recent changes (last 10)
        recent_changes = self.priority_history[pid][-10:]
        
        if len(recent_changes) >= self.config['max_changes_per_task']:
            # Check if oscillating
            if len(set(recent_changes)) > 3:
                return True
        
        return False
    
    def get_statistics(self) -> Dict:
        """Get priority manager statistics"""
        return {
            'tracked_tasks': len(self.priority_history),
            'total_changes': sum(len(h) for h in self.priority_history.values()),
            'config': self.config
        }
