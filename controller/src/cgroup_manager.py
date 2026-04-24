#!/usr/bin/env python3
"""
CGroup Manager - Manages cgroup resource limits
"""

import os
import logging
from typing import Dict, List, Optional
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CGroupManager:
    """
    Manages cgroup-based resource control
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize cgroup manager
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or self._default_config()
        self.cgroup_root = Path('/sys/fs/cgroup')
        self.ml_scheduler_root = self.cgroup_root / 'ml_scheduler'
        
        # Check if cgroups v2 is available
        self.cgroup_v2 = (self.cgroup_root / 'cgroup.controllers').exists()
        
        logger.info(f"CGroup version: {'v2' if self.cgroup_v2 else 'v1'}")
    
    def _default_config(self) -> Dict:
        """Default configuration"""
        return {
            'enable_cgroups': True,
            'cpu_quota_high_priority': 80000,  # 80% of CPU (out of 100000)
            'cpu_quota_normal': 50000,         # 50% of CPU
            'cpu_quota_low_priority': 20000,   # 20% of CPU
        }
    
    def initialize(self) -> bool:
        """
        Initialize ML scheduler cgroup hierarchy
        
        Returns:
            True if successful
        """
        if not self.config['enable_cgroups']:
            return False
        
        try:
            # Create main cgroup
            self.ml_scheduler_root.mkdir(parents=True, exist_ok=True)
            
            # Create sub-groups for different priority levels
            for priority in ['high', 'normal', 'low']:
                priority_group = self.ml_scheduler_root / priority
                priority_group.mkdir(exist_ok=True)
                logger.info(f"Created cgroup: {priority_group}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize cgroups: {e}")
            return False
    
    def assign_to_cgroup(self, pid: int, priority_level: str) -> bool:
        """
        Assign process to a cgroup
        
        Args:
            pid: Process ID
            priority_level: 'high', 'normal', or 'low'
            
        Returns:
            True if successful
        """
        if not self.config['enable_cgroups']:
            return False
        
        try:
            cgroup_path = self.ml_scheduler_root / priority_level
            
            if not cgroup_path.exists():
                logger.warning(f"CGroup {priority_level} does not exist")
                return False
            
            # Add PID to cgroup
            procs_file = cgroup_path / 'cgroup.procs'
            with open(procs_file, 'w') as f:
                f.write(str(pid))
            
            logger.debug(f"Assigned PID {pid} to {priority_level} cgroup")
            
            # Set CPU quota based on priority
            self._set_cpu_quota(cgroup_path, priority_level)
            
            return True
            
        except Exception as e:
            logger.debug(f"Failed to assign PID {pid} to cgroup: {e}")
            return False
    
    def _set_cpu_quota(self, cgroup_path: Path, priority_level: str) -> bool:
        """Set CPU quota for a cgroup"""
        try:
            if self.cgroup_v2:
                # CGroups v2
                cpu_max_file = cgroup_path / 'cpu.max'
                
                quota_map = {
                    'high': self.config['cpu_quota_high_priority'],
                    'normal': self.config['cpu_quota_normal'],
                    'low': self.config['cpu_quota_low_priority'],
                }
                
                quota = quota_map.get(priority_level, self.config['cpu_quota_normal'])
                
                # Write quota (format: "quota period")
                with open(cpu_max_file, 'w') as f:
                    f.write(f"{quota} 100000")
                
                return True
            else:
                # CGroups v1
                cpu_cfs_quota_file = cgroup_path / 'cpu.cfs_quota_us'
                
                quota_map = {
                    'high': 80000,
                    'normal': 50000,
                    'low': 20000,
                }
                
                quota = quota_map.get(priority_level, 50000)
                
                with open(cpu_cfs_quota_file, 'w') as f:
                    f.write(str(quota))
                
                return True
                
        except Exception as e:
            logger.debug(f"Could not set CPU quota: {e}")
            return False
    
    def set_cpu_shares(self, pid: int, shares: int) -> bool:
        """
        Set CPU shares (weight) for a process
        
        Args:
            pid: Process ID
            shares: CPU shares (typically 100-10000)
            
        Returns:
            True if successful
        """
        try:
            # First assign to a temporary cgroup
            temp_cgroup = self.ml_scheduler_root / f"task_{pid}"
            temp_cgroup.mkdir(exist_ok=True)
            
            # Add PID
            procs_file = temp_cgroup / 'cgroup.procs'
            with open(procs_file, 'w') as f:
                f.write(str(pid))
            
            # Set shares
            if self.cgroup_v2:
                weight_file = temp_cgroup / 'cpu.weight'
                # Convert shares to weight (1-10000)
                weight = max(1, min(shares // 10, 10000))
                with open(weight_file, 'w') as f:
                    f.write(str(weight))
            else:
                shares_file = temp_cgroup / 'cpu.shares'
                with open(shares_file, 'w') as f:
                    f.write(str(shares))
            
            logger.debug(f"Set CPU shares for PID {pid} to {shares}")
            return True
            
        except Exception as e:
            logger.debug(f"Failed to set CPU shares for PID {pid}: {e}")
            return False
    
    def apply_ml_prediction(self, prediction: Dict) -> bool:
        """
        Apply ML prediction to cgroup assignment
        
        Args:
            prediction: Prediction dictionary
            
        Returns:
            True if applied
        """
        pid = prediction['pid']
        action = prediction.get('action', 'none')
        
        # Map actions to cgroup priorities
        if action == 'boost':
            return self.assign_to_cgroup(pid, 'high')
        elif action == 'increase_priority':
            return self.assign_to_cgroup(pid, 'normal')
        elif action == 'decrease_priority':
            return self.assign_to_cgroup(pid, 'low')
        
        return False
    
    def cleanup(self) -> bool:
        """
        Cleanup ML scheduler cgroups
        
        Returns:
            True if successful
        """
        try:
            # Move all processes back to root cgroup
            for priority in ['high', 'normal', 'low']:
                priority_group = self.ml_scheduler_root / priority
                if priority_group.exists():
                    procs_file = priority_group / 'cgroup.procs'
                    if procs_file.exists():
                        # Read PIDs
                        with open(procs_file, 'r') as f:
                            pids = f.read().strip().split('\n')
                        
                        # Move to root
                        root_procs = self.cgroup_root / 'cgroup.procs'
                        for pid in pids:
                            if pid:
                                try:
                                    with open(root_procs, 'w') as f:
                                        f.write(pid)
                                except:
                                    pass
            
            # Remove cgroup directories
            for priority in ['high', 'normal', 'low']:
                priority_group = self.ml_scheduler_root / priority
                if priority_group.exists():
                    priority_group.rmdir()
            
            if self.ml_scheduler_root.exists():
                self.ml_scheduler_root.rmdir()
            
            logger.info("Cleaned up cgroups")
            return True
            
        except Exception as e:
            logger.error(f"Failed to cleanup cgroups: {e}")
            return False
    
    def get_statistics(self) -> Dict:
        """Get cgroup statistics"""
        stats = {
            'enabled': self.config['enable_cgroups'],
            'version': 'v2' if self.cgroup_v2 else 'v1',
            'groups': {}
        }
        
        for priority in ['high', 'normal', 'low']:
            priority_group = self.ml_scheduler_root / priority
            if priority_group.exists():
                procs_file = priority_group / 'cgroup.procs'
                if procs_file.exists():
                    try:
                        with open(procs_file, 'r') as f:
                            pids = [p for p in f.read().strip().split('\n') if p]
                        stats['groups'][priority] = len(pids)
                    except:
                        stats['groups'][priority] = 0
        
        return stats
