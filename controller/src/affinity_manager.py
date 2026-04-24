#!/usr/bin/env python3
"""
Affinity Manager - Manages CPU affinity using taskset
"""

import subprocess
import logging
from typing import Dict, List, Optional, Set
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AffinityManager:
    """
    Manages CPU affinity for processes
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize affinity manager
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or self._default_config()
        self.num_cpus = os.cpu_count() or 4
        self.affinity_history = {}
        
        logger.info(f"Detected {self.num_cpus} CPUs")
    
    def _default_config(self) -> Dict:
        """Default configuration"""
        return {
            'enable_affinity': True,
            'reserved_cpus': [],  # CPUs to reserve for system
            'max_changes_per_task': 5,
        }
    
    def set_affinity(self, pid: int, cpu_list: List[int]) -> bool:
        """
        Set CPU affinity for a process
        
        Args:
            pid: Process ID
            cpu_list: List of CPU IDs to bind to
            
        Returns:
            True if successful
        """
        if not self.config['enable_affinity']:
            return False
        
        # Validate CPU list
        cpu_list = [c for c in cpu_list if 0 <= c < self.num_cpus]
        if not cpu_list:
            logger.warning(f"Invalid CPU list for PID {pid}")
            return False
        
        # Create CPU mask string
        cpu_mask = ','.join(map(str, sorted(cpu_list)))
        
        try:
            # Use taskset command
            result = subprocess.run(
                ['taskset', '-pc', cpu_mask, str(pid)],
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode == 0:
                logger.debug(f"Set PID {pid} affinity to CPUs {cpu_mask}")
                self._record_change(pid, cpu_list)
                return True
            else:
                logger.warning(f"Failed to set affinity for PID {pid}: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error setting affinity for PID {pid}: {e}")
            return False
    
    def set_affinity_mask(self, pid: int, cpu_mask: str) -> bool:
        """
        Set CPU affinity using hex mask
        
        Args:
            pid: Process ID
            cpu_mask: Hexadecimal CPU mask
            
        Returns:
            True if successful
        """
        try:
            result = subprocess.run(
                ['taskset', '-p', cpu_mask, str(pid)],
                capture_output=True,
                text=True,
                check=False
            )
            
            return result.returncode == 0
            
        except Exception as e:
            logger.error(f"Error setting affinity mask for PID {pid}: {e}")
            return False
    
    def spread_tasks(self, pids: List[int]) -> bool:
        """
        Spread tasks evenly across CPUs
        
        Args:
            pids: List of process IDs
            
        Returns:
            True if successful
        """
        available_cpus = [c for c in range(self.num_cpus) 
                         if c not in self.config['reserved_cpus']]
        
        if not available_cpus:
            return False
        
        success_count = 0
        for i, pid in enumerate(pids):
            # Assign to CPU in round-robin fashion
            cpu = available_cpus[i % len(available_cpus)]
            if self.set_affinity(pid, [cpu]):
                success_count += 1
        
        logger.info(f"Spread {success_count}/{len(pids)} tasks across CPUs")
        return success_count > 0
    
    def isolate_task(self, pid: int, cpu_id: int) -> bool:
        """
        Isolate a task to a specific CPU
        
        Args:
            pid: Process ID
            cpu_id: CPU to bind to
            
        Returns:
            True if successful
        """
        return self.set_affinity(pid, [cpu_id])
    
    def allow_all_cpus(self, pid: int) -> bool:
        """
        Allow task to run on all CPUs
        
        Args:
            pid: Process ID
            
        Returns:
            True if successful
        """
        all_cpus = list(range(self.num_cpus))
        return self.set_affinity(pid, all_cpus)
    
    def get_affinity(self, pid: int) -> Optional[Set[int]]:
        """
        Get current CPU affinity for a process
        
        Args:
            pid: Process ID
            
        Returns:
            Set of CPU IDs or None
        """
        try:
            result = subprocess.run(
                ['taskset', '-pc', str(pid)],
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode != 0:
                return None
            
            # Parse output: "pid's current affinity list: 0,1,2,3"
            output = result.stdout.strip()
            if ':' in output:
                cpu_str = output.split(':')[1].strip()
                
                cpus = set()
                for part in cpu_str.split(','):
                    if '-' in part:
                        # Range like "0-3"
                        start, end = map(int, part.split('-'))
                        cpus.update(range(start, end + 1))
                    else:
                        cpus.add(int(part))
                
                return cpus
            
            return None
            
        except Exception as e:
            logger.debug(f"Could not get affinity for PID {pid}: {e}")
            return None
    
    def apply_ml_prediction(self, prediction: Dict) -> bool:
        """
        Apply ML-based affinity decision
        
        Args:
            prediction: Prediction with suggested affinity
            
        Returns:
            True if applied
        """
        pid = prediction['pid']
        
        # Check change limit
        if self._check_change_limit(pid):
            return False
        
        # Get action from prediction
        action = prediction.get('action', 'none')
        
        if action == 'isolate':
            # Isolate to least loaded CPU
            cpu = self._find_least_loaded_cpu()
            return self.isolate_task(pid, cpu)
        
        elif action == 'spread':
            # Allow all CPUs
            return self.allow_all_cpus(pid)
        
        return False
    
    def _find_least_loaded_cpu(self) -> int:
        """Find CPU with least load"""
        # Simple heuristic: return a random available CPU
        # In production, this should check actual CPU load
        available = [c for c in range(self.num_cpus) 
                    if c not in self.config['reserved_cpus']]
        
        if available:
            return available[0]
        return 0
    
    def _record_change(self, pid: int, cpu_list: List[int]):
        """Record an affinity change"""
        if pid not in self.affinity_history:
            self.affinity_history[pid] = []
        
        self.affinity_history[pid].append(cpu_list)
        
        if len(self.affinity_history[pid]) > 50:
            self.affinity_history[pid] = self.affinity_history[pid][-50:]
    
    def _check_change_limit(self, pid: int) -> bool:
        """Check if change limit reached"""
        if pid not in self.affinity_history:
            return False
        
        return len(self.affinity_history[pid]) >= self.config['max_changes_per_task']
    
    def get_statistics(self) -> Dict:
        """Get affinity manager statistics"""
        return {
            'num_cpus': self.num_cpus,
            'tracked_tasks': len(self.affinity_history),
            'total_changes': sum(len(h) for h in self.affinity_history.values()),
        }
