"""
Main feature extraction pipeline
Converts raw scheduling events to ML-ready features
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from features.utils import (
    extract_task_features,
    calculate_interarrival_time,
    detect_task_patterns,
    normalize_features,
    fill_missing_values
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FeatureExtractor:
    """
    Extract features from raw scheduling events
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize feature extractor
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or self._default_config()
        self.feature_names = []
        
    def _default_config(self) -> Dict:
        """Default configuration"""
        return {
            'window_size': 1000,
            'min_events_per_task': 10,
            'include_patterns': True,
            'normalize': True,
        }
    
    def load_events(self, events_path: str) -> pd.DataFrame:
        """
        Load scheduling events from CSV
        
        Args:
            events_path: Path to events CSV file
            
        Returns:
            DataFrame with events
        """
        logger.info(f"Loading events from {events_path}")
        
        try:
            df = pd.read_csv(events_path)
            logger.info(f"Loaded {len(df)} events")
            
            # Convert timestamp to numeric if it's a string
            if df['timestamp'].dtype == 'object':
                df['timestamp'] = pd.to_numeric(df['timestamp'])
            
            return df
        
        except Exception as e:
            logger.error(f"Failed to load events: {e}")
            raise
    
    def extract_global_features(self, events_df: pd.DataFrame) -> Dict:
        """
        Extract global system-level features
        
        Args:
            events_df: DataFrame with events
            
        Returns:
            Dictionary of global features
        """
        features = {}
        
        # Basic statistics
        features['total_events'] = len(events_df)
        features['num_switches'] = len(events_df[events_df['event_type'] == 'SWITCH'])
        features['num_wakeups'] = len(events_df[events_df['event_type'] == 'WAKEUP'])
        
        # Time span
        time_span = (events_df['timestamp'].max() - events_df['timestamp'].min()) / 1e9
        features['time_span_seconds'] = time_span
        features['event_rate'] = len(events_df) / max(time_span, 1)
        
        # CPU statistics
        features['num_cpus'] = events_df['cpu'].nunique()
        cpu_counts = events_df['cpu'].value_counts()
        features['cpu_load_imbalance'] = cpu_counts.std() / (cpu_counts.mean() + 1e-9)
        
        # Task statistics
        all_pids = set(events_df['prev_pid'].unique()) | set(events_df['next_pid'].unique())
        all_pids.discard(0)  # Remove idle
        features['num_tasks'] = len(all_pids)
        features['avg_events_per_task'] = len(events_df) / max(len(all_pids), 1)
        
        # Priority statistics
        priorities = pd.concat([events_df['prev_prio'], events_df['next_prio']])
        priorities = priorities[priorities > 0]
        features['avg_priority'] = priorities.mean()
        features['std_priority'] = priorities.std()
        
        return features
    
    def extract_per_task_features(self, events_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract features for each task
        
        Args:
            events_df: DataFrame with events
            
        Returns:
            DataFrame with per-task features
        """
        logger.info("Extracting per-task features")
        
        # Get all unique PIDs
        all_pids = set(events_df['prev_pid'].unique()) | set(events_df['next_pid'].unique())
        all_pids.discard(0)  # Remove idle task
        
        task_features_list = []
        
        for pid in all_pids:
            # Basic task features
            basic_features = extract_task_features(events_df, pid)
            
            if not basic_features or basic_features.get('num_switches', 0) < self.config['min_events_per_task']:
                continue
            
            # Pattern features
            if self.config['include_patterns']:
                pattern_features = detect_task_patterns(events_df, pid)
                basic_features.update(pattern_features)
            
            # Inter-arrival time features
            task_events = events_df[events_df['next_pid'] == pid]
            if len(task_events) > 1:
                task_events = task_events.sort_values('timestamp')
                iat = task_events['timestamp'].diff().dropna()
                
                if len(iat) > 0:
                    basic_features['iat_mean'] = iat.mean()
                    basic_features['iat_std'] = iat.std()
                    basic_features['iat_cv'] = iat.std() / (iat.mean() + 1e-9)  # Coefficient of variation
            
            task_features_list.append(basic_features)
        
        features_df = pd.DataFrame(task_features_list)
        
        # Fill missing values
        features_df = fill_missing_values(features_df, strategy='zero')
        
        logger.info(f"Extracted features for {len(features_df)} tasks")
        
        return features_df
    
    def extract_temporal_features(self, events_df: pd.DataFrame, window_size: int = 1000) -> pd.DataFrame:
        """
        Extract features using sliding windows
        
        Args:
            events_df: DataFrame with events
            window_size: Window size in number of events
            
        Returns:
            DataFrame with temporal features
        """
        logger.info(f"Extracting temporal features with window size {window_size}")
        
        events_df = events_df.sort_values('timestamp')
        temporal_features = []
        
        for i in range(window_size, len(events_df), window_size // 2):  # 50% overlap
            window = events_df.iloc[i-window_size:i]
            
            features = {
                'window_start': window['timestamp'].min(),
                'window_end': window['timestamp'].max(),
                'num_events': len(window),
                'num_switches': len(window[window['event_type'] == 'SWITCH']),
                'num_wakeups': len(window[window['event_type'] == 'WAKEUP']),
            }
            
            # CPU utilization
            cpu_counts = window['cpu'].value_counts()
            features['cpu_entropy'] = -(cpu_counts / len(window) * np.log(cpu_counts / len(window))).sum()
            features['active_cpus'] = len(cpu_counts)
            
            # Task diversity
            active_tasks = set(window['prev_pid'].unique()) | set(window['next_pid'].unique())
            active_tasks.discard(0)
            features['active_tasks'] = len(active_tasks)
            features['task_entropy'] = np.log(len(active_tasks) + 1)
            
            # Priority statistics
            priorities = pd.concat([window['prev_prio'], window['next_prio']])
            priorities = priorities[priorities > 0]
            features['priority_mean'] = priorities.mean()
            features['priority_std'] = priorities.std()
            
            temporal_features.append(features)
        
        return pd.DataFrame(temporal_features)
    
    def create_labeled_dataset(self, 
                                features_df: pd.DataFrame, 
                                events_df: pd.DataFrame,
                                label_strategy: str = 'runtime') -> pd.DataFrame:
        """
        Create labeled dataset for supervised learning
        
        Args:
            features_df: DataFrame with features
            events_df: DataFrame with events
            label_strategy: Strategy for creating labels ('runtime', 'priority', 'fairness')
            
        Returns:
            DataFrame with features and labels
        """
        logger.info(f"Creating labels using strategy: {label_strategy}")
        
        labeled_df = features_df.copy()
        
        if label_strategy == 'runtime':
            # Label based on runtime (higher runtime = needs better priority)
            if 'total_runtime' in labeled_df.columns:
                runtime_median = labeled_df['total_runtime'].median()
                labeled_df['label'] = (labeled_df['total_runtime'] < runtime_median).astype(int)
                labeled_df['label_name'] = labeled_df['label'].map({0: 'high_runtime', 1: 'low_runtime'})
        
        elif label_strategy == 'priority':
            # Label based on priority (lower priority value = higher importance)
            if 'avg_priority' in labeled_df.columns:
                priority_median = labeled_df['avg_priority'].median()
                labeled_df['label'] = (labeled_df['avg_priority'] < priority_median).astype(int)
                labeled_df['label_name'] = labeled_df['label'].map({0: 'low_prio', 1: 'high_prio'})
        
        elif label_strategy == 'fairness':
            # Label based on fairness (tasks that need more CPU time)
            if 'num_switches' in labeled_df.columns and 'total_runtime' in labeled_df.columns:
                # Calculate runtime per switch
                labeled_df['runtime_per_switch'] = labeled_df['total_runtime'] / (labeled_df['num_switches'] + 1)
                rps_median = labeled_df['runtime_per_switch'].median()
                labeled_df['label'] = (labeled_df['runtime_per_switch'] < rps_median).astype(int)
                labeled_df['label_name'] = labeled_df['label'].map({0: 'fair', 1: 'needs_boost'})
        
        logger.info(f"Created {len(labeled_df)} labeled samples")
        if 'label' in labeled_df.columns:
            logger.info(f"Label distribution:\n{labeled_df['label'].value_counts()}")
        
        return labeled_df
    
    def process_dataset(self, 
                        events_path: str, 
                        output_path: str,
                        labels_path: Optional[str] = None,
                        label_strategy: str = 'runtime') -> pd.DataFrame:
        """
        Complete feature extraction pipeline
        
        Args:
            events_path: Path to raw events CSV
            output_path: Path to save features CSV
            labels_path: Optional path to save labels CSV
            label_strategy: Strategy for creating labels
            
        Returns:
            DataFrame with features (and labels if labels_path provided)
        """
        # Load events
        events_df = self.load_events(events_path)
        
        # Extract features
        features_df = self.extract_per_task_features(events_df)
        
        # Create labels if requested
        if labels_path:
            features_df = self.create_labeled_dataset(features_df, events_df, label_strategy)
        
        # Normalize features
        if self.config['normalize']:
            numeric_cols = features_df.select_dtypes(include=[np.number]).columns
            exclude = ['pid', 'label'] if 'label' in features_df.columns else ['pid']
            normalize_cols = [c for c in numeric_cols if c not in exclude]
            
            if normalize_cols:
                normalized_df, norm_params = normalize_features(
                    features_df[normalize_cols + exclude]
                )
                
                # Update only normalized columns
                for col in normalize_cols:
                    features_df[col] = normalized_df[col]
        
        # Save features
        features_df.to_csv(output_path, index=False)
        logger.info(f"Saved features to {output_path}")
        
        # Save labels separately if requested
        if labels_path and 'label' in features_df.columns:
            labels_df = features_df[['pid', 'label', 'label_name']]
            labels_df.to_csv(labels_path, index=False)
            logger.info(f"Saved labels to {labels_path}")
        
        return features_df


def main():
    """Main function for standalone execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Extract features from scheduling events')
    parser.add_argument('--events', required=True, help='Path to events CSV')
    parser.add_argument('--output', required=True, help='Path to output features CSV')
    parser.add_argument('--labels', help='Path to output labels CSV')
    parser.add_argument('--label-strategy', default='runtime', 
                       choices=['runtime', 'priority', 'fairness'],
                       help='Label generation strategy')
    parser.add_argument('--window-size', type=int, default=1000, help='Sliding window size')
    
    args = parser.parse_args()
    
    # Create feature extractor
    config = {
        'window_size': args.window_size,
        'min_events_per_task': 10,
        'include_patterns': True,
        'normalize': True,
    }
    
    extractor = FeatureExtractor(config)
    
    # Process dataset
    features_df = extractor.process_dataset(
        events_path=args.events,
        output_path=args.output,
        labels_path=args.labels,
        label_strategy=args.label_strategy
    )
    
    logger.info("Feature extraction complete!")
    logger.info(f"Extracted {len(features_df.columns)} features for {len(features_df)} tasks")


if __name__ == '__main__':
    main()
