"""
Real-time ML inference for scheduler predictions
"""

import numpy as np
import pickle
import json
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))
from features.sliding_window import SlidingWindow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SchedulerPredictor:
    """
    Real-time scheduler predictor using trained ML model
    """
    
    def __init__(self, model_path: str, config: Optional[Dict] = None):
        """
        Initialize predictor
        
        Args:
            model_path: Path to trained model pickle file
            config: Optional configuration
        """
        self.model_path = model_path
        self.config = config or {}
        
        # Load model
        self.model, self.metadata = self._load_model()
        self.feature_names = self.metadata.get('feature_names', [])
        
        # Initialize sliding window for feature extraction
        window_size = self.config.get('window_size', 1000)
        self.window = SlidingWindow(window_size=window_size)
        
        # Prediction cache
        self.prediction_cache = {}
        self.cache_ttl = self.config.get('cache_ttl', 100)  # events
        self.cache_counter = 0
        
        logger.info(f"Predictor initialized with {len(self.feature_names)} features")
    
    def _load_model(self) -> Tuple:
        """Load model and metadata"""
        with open(self.model_path, 'rb') as f:
            model = pickle.load(f)
        
        metadata_path = Path(self.model_path).with_suffix('.json')
        metadata = {}
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
        
        return model, metadata
    
    def process_event(self, event: Dict):
        """
        Process a new scheduling event
        
        Args:
            event: Event dictionary from collector
        """
        self.window.add_event(event)
        
        # Clear cache periodically
        self.cache_counter += 1
        if self.cache_counter >= self.cache_ttl:
            self.prediction_cache.clear()
            self.cache_counter = 0
    
    def predict_task_priority(self, pid: int) -> Dict:
        """
        Predict scheduling action for a task
        
        Args:
            pid: Process ID
            
        Returns:
            Dictionary with prediction and confidence
        """
        # Check cache
        if pid in self.prediction_cache:
            return self.prediction_cache[pid]
        
        # Extract features for this task
        features = self.window.get_task_features(pid)
        
        if not features:
            return {
                'pid': pid,
                'prediction': 0,
                'confidence': 0.0,
                'action': 'none',
                'reason': 'insufficient_data'
            }
        
        # Prepare feature vector
        feature_vector = self._prepare_feature_vector(features)
        
        # Make prediction
        prediction = self.model.predict([feature_vector])[0]
        
        # Get prediction probability if available
        confidence = 0.5
        if hasattr(self.model, 'predict_proba'):
            proba = self.model.predict_proba([feature_vector])[0]
            confidence = proba[prediction]
        
        # Determine action
        action = self._prediction_to_action(prediction, confidence)
        
        result = {
            'pid': pid,
            'prediction': int(prediction),
            'confidence': float(confidence),
            'action': action,
            'features': features
        }
        
        # Cache result
        self.prediction_cache[pid] = result
        
        return result
    
    def predict_batch(self, pids: List[int]) -> List[Dict]:
        """
        Predict for multiple tasks
        
        Args:
            pids: List of process IDs
            
        Returns:
            List of prediction dictionaries
        """
        return [self.predict_task_priority(pid) for pid in pids]
    
    def get_top_priority_tasks(self, n: int = 10) -> List[Dict]:
        """
        Get top N tasks that should be prioritized
        
        Args:
            n: Number of tasks to return
            
        Returns:
            List of task predictions sorted by priority
        """
        all_tasks = self.window.get_all_tasks()
        predictions = self.predict_batch(all_tasks)
        
        # Filter for tasks that need priority boost
        priority_tasks = [p for p in predictions if p['action'] in ['increase_priority', 'boost']]
        
        # Sort by confidence
        priority_tasks.sort(key=lambda x: x['confidence'], reverse=True)
        
        return priority_tasks[:n]
    
    def _prepare_feature_vector(self, features: Dict) -> np.ndarray:
        """
        Prepare feature vector in correct order
        
        Args:
            features: Feature dictionary
            
        Returns:
            Numpy array with features in model's expected order
        """
        if not self.feature_names:
            # If no feature names in metadata, use all numeric values
            return np.array(list(features.values()))
        
        # Build feature vector in correct order
        feature_vector = []
        for name in self.feature_names:
            # Handle missing features
            value = features.get(name, 0.0)
            
            # Handle non-numeric values
            if not isinstance(value, (int, float)):
                value = 0.0
            
            feature_vector.append(value)
        
        return np.array(feature_vector)
    
    def _prediction_to_action(self, prediction: int, confidence: float) -> str:
        """
        Convert model prediction to scheduling action
        
        Args:
            prediction: Model prediction (0 or 1)
            confidence: Prediction confidence
            
        Returns:
            Action string
        """
        # Define confidence thresholds
        high_confidence = self.config.get('high_confidence_threshold', 0.8)
        low_confidence = self.config.get('low_confidence_threshold', 0.6)
        
        if confidence < low_confidence:
            return 'none'
        
        # Map prediction to action
        if prediction == 1:  # Needs priority
            if confidence >= high_confidence:
                return 'boost'  # Strong boost
            else:
                return 'increase_priority'  # Moderate increase
        else:
            if confidence >= high_confidence:
                return 'decrease_priority'  # Can lower priority
            else:
                return 'none'  # Uncertain, no action
    
    def get_statistics(self) -> Dict:
        """Get predictor statistics"""
        return {
            'window_size': len(self.window.events),
            'tracked_tasks': len(self.window.task_stats),
            'cache_size': len(self.prediction_cache),
            'model_type': self.metadata.get('model_type', 'unknown'),
            'num_features': len(self.feature_names)
        }


class EnsemblePredictor:
    """
    Ensemble predictor using multiple models
    """
    
    def __init__(self, model_paths: Dict[str, str], weights: Optional[Dict[str, float]] = None):
        """
        Initialize ensemble predictor
        
        Args:
            model_paths: Dictionary of {name: path} for models
            weights: Optional weights for each model
        """
        self.predictors = {}
        
        for name, path in model_paths.items():
            self.predictors[name] = SchedulerPredictor(path)
        
        # Set equal weights if not provided
        self.weights = weights or {name: 1.0 / len(model_paths) for name in model_paths}
        
        logger.info(f"Ensemble initialized with {len(self.predictors)} models")
    
    def process_event(self, event: Dict):
        """Process event in all predictors"""
        for predictor in self.predictors.values():
            predictor.process_event(event)
    
    def predict_task_priority(self, pid: int) -> Dict:
        """
        Predict using ensemble voting
        
        Args:
            pid: Process ID
            
        Returns:
            Ensemble prediction
        """
        predictions = {}
        
        for name, predictor in self.predictors.items():
            pred = predictor.predict_task_priority(pid)
            predictions[name] = pred
        
        # Weighted voting
        weighted_sum = 0.0
        confidence_sum = 0.0
        
        for name, pred in predictions.items():
            weight = self.weights[name]
            weighted_sum += pred['prediction'] * pred['confidence'] * weight
            confidence_sum += pred['confidence'] * weight
        
        ensemble_prediction = 1 if weighted_sum / confidence_sum > 0.5 else 0
        ensemble_confidence = confidence_sum / sum(self.weights.values())
        
        # Use first predictor's action mapping
        first_predictor = list(self.predictors.values())[0]
        action = first_predictor._prediction_to_action(ensemble_prediction, ensemble_confidence)
        
        return {
            'pid': pid,
            'prediction': ensemble_prediction,
            'confidence': ensemble_confidence,
            'action': action,
            'individual_predictions': predictions
        }


def main():
    """Test predictor"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test ML predictor')
    parser.add_argument('--model', required=True, help='Path to model file')
    parser.add_argument('--test-events', required=True, help='Path to test events CSV')
    
    args = parser.parse_args()
    
    # Initialize predictor
    predictor = SchedulerPredictor(args.model)
    
    # Load test events
    import pandas as pd
    events_df = pd.read_csv(args.test_events)
    
    logger.info(f"Processing {len(events_df)} events...")
    
    # Process events
    for _, row in events_df.iterrows():
        event = row.to_dict()
        predictor.process_event(event)
    
    # Get predictions for active tasks
    top_tasks = predictor.get_top_priority_tasks(n=10)
    
    logger.info("\nTop 10 tasks to prioritize:")
    for i, task in enumerate(top_tasks, 1):
        logger.info(f"{i}. PID {task['pid']}: {task['action']} (confidence: {task['confidence']:.3f})")
    
    # Print statistics
    stats = predictor.get_statistics()
    logger.info(f"\nPredictor statistics: {stats}")


if __name__ == '__main__':
    main()
