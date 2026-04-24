#!/usr/bin/env python3
"""
Main Scheduler Controller
Integrates priority, affinity, and cgroup management
"""

import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional
import yaml

sys.path.append(str(Path(__file__).parent))
from priority_manager import PriorityManager
from affinity_manager import AffinityManager
from cgroup_manager import CGroupManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SchedulerController:
    """
    Main controller for ML-based scheduler adjustments
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize scheduler controller
        
        Args:
            config_path: Path to configuration file
        """
        self.config = self._load_config(config_path) if config_path else {}
        
        # Initialize managers
        self.priority_manager = PriorityManager(self.config.get('priority', {}))
        self.affinity_manager = AffinityManager(self.config.get('affinity', {}))
        self.cgroup_manager = CGroupManager(self.config.get('cgroup', {}))
        
        # Initialize cgroups
        if self.config.get('cgroup', {}).get('enable_cgroups', True):
            self.cgroup_manager.initialize()
        
        # Control strategy
        self.strategy = self.config.get('strategy', 'priority_first')
        
        logger.info(f"Controller initialized with strategy: {self.strategy}")
    
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            return {}
    
    def apply_prediction(self, prediction: Dict) -> Dict[str, bool]:
        """
        Apply a single ML prediction
        
        Args:
            prediction: Prediction dictionary with pid, action, confidence
            
        Returns:
            Dictionary with results for each control mechanism
        """
        results = {
            'priority': False,
            'affinity': False,
            'cgroup': False
        }
        
        # Check if action should be taken
        if prediction.get('action', 'none') == 'none':
            return results
        
        # Apply based on strategy
        if self.strategy == 'priority_first':
            results['priority'] = self.priority_manager.apply_ml_prediction(prediction)
            
        elif self.strategy == 'cgroup_first':
            results['cgroup'] = self.cgroup_manager.apply_ml_prediction(prediction)
            
        elif self.strategy == 'combined':
            results['priority'] = self.priority_manager.apply_ml_prediction(prediction)
            results['cgroup'] = self.cgroup_manager.apply_ml_prediction(prediction)
            
        elif self.strategy == 'all':
            results['priority'] = self.priority_manager.apply_ml_prediction(prediction)
            results['affinity'] = self.affinity_manager.apply_ml_prediction(prediction)
            results['cgroup'] = self.cgroup_manager.apply_ml_prediction(prediction)
        
        return results
    
    def apply_predictions_batch(self, predictions: List[Dict]) -> Dict:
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
            'priority_changes': 0,
            'affinity_changes': 0,
            'cgroup_changes': 0
        }
        
        for pred in predictions:
            if pred.get('action') == 'none':
                stats['skipped'] += 1
                continue
            
            results = self.apply_prediction(pred)
            
            if any(results.values()):
                stats['applied'] += 1
                if results['priority']:
                    stats['priority_changes'] += 1
                if results['affinity']:
                    stats['affinity_changes'] += 1
                if results['cgroup']:
                    stats['cgroup_changes'] += 1
        
        logger.info(f"Applied {stats['applied']}/{stats['total']} predictions")
        
        return stats
    
    def apply_high_priority_tasks(self, predictions: List[Dict], top_n: int = 10):
        """
        Apply predictions only for top N high-priority tasks
        
        Args:
            predictions: List of predictions
            top_n: Number of top tasks to prioritize
        """
        # Filter for tasks needing priority boost
        priority_tasks = [p for p in predictions 
                         if p.get('action') in ['boost', 'increase_priority']]
        
        # Sort by confidence
        priority_tasks.sort(key=lambda x: x.get('confidence', 0), reverse=True)
        
        # Take top N
        top_tasks = priority_tasks[:top_n]
        
        logger.info(f"Applying changes to top {len(top_tasks)} priority tasks")
        
        return self.apply_predictions_batch(top_tasks)
    
    def reset_task(self, pid: int) -> bool:
        """
        Reset a task to default scheduling parameters
        
        Args:
            pid: Process ID
            
        Returns:
            True if successful
        """
        success = True
        
        # Reset priority
        if not self.priority_manager.reset_priority(pid):
            success = False
        
        # Reset affinity (allow all CPUs)
        if not self.affinity_manager.allow_all_cpus(pid):
            success = False
        
        # Move to normal cgroup
        if not self.cgroup_manager.assign_to_cgroup(pid, 'normal'):
            success = False
        
        return success
    
    def get_statistics(self) -> Dict:
        """Get combined statistics from all managers"""
        return {
            'priority': self.priority_manager.get_statistics(),
            'affinity': self.affinity_manager.get_statistics(),
            'cgroup': self.cgroup_manager.get_statistics(),
            'strategy': self.strategy
        }
    
    def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up controller...")
        self.cgroup_manager.cleanup()


def main():
    """Test controller"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Scheduler Controller')
    parser.add_argument('--config', help='Path to config file')
    parser.add_argument('--test-pid', type=int, help='Test PID for priority boost')
    
    args = parser.parse_args()
    
    # Initialize controller
    controller = SchedulerController(args.config)
    
    if args.test_pid:
        # Test with a specific PID
        test_prediction = {
            'pid': args.test_pid,
            'action': 'boost',
            'confidence': 0.9
        }
        
        logger.info(f"Testing with PID {args.test_pid}")
        results = controller.apply_prediction(test_prediction)
        logger.info(f"Results: {results}")
    
    # Print statistics
    stats = controller.get_statistics()
    logger.info(f"Statistics: {stats}")
    
    # Cleanup
    controller.cleanup()


if __name__ == '__main__':
    main()
