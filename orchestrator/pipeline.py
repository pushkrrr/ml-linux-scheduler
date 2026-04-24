#!/usr/bin/env python3
"""
ML Scheduler Pipeline Orchestrator
Coordinates data collection, feature extraction, prediction, and control
"""

import time
import logging
import signal
import sys
from pathlib import Path
from typing import Dict, Optional
import threading
import queue

sys.path.append(str(Path(__file__).parent.parent))

from ml.inference.predictor import SchedulerPredictor
from controller.src.controller import SchedulerController

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SchedulerPipeline:
    """
    Main pipeline orchestrator
    """
    
    def __init__(self, config: Dict):
        """
        Initialize pipeline
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.running = False
        
        # Initialize components
        self.predictor = None
        self.controller = None
        
        # Event queue for processing
        self.event_queue = queue.Queue(maxsize=10000)
        
        # Statistics
        self.stats = {
            'events_processed': 0,
            'predictions_made': 0,
            'actions_applied': 0,
            'start_time': None
        }
    
    def initialize(self):
        """Initialize all pipeline components"""
        logger.info("Initializing ML Scheduler Pipeline...")
        
        # Load ML model
        model_path = self.config.get('model_path', '../ml/saved_models/xgboost.pkl')
        logger.info(f"Loading model from {model_path}")
        self.predictor = SchedulerPredictor(model_path, self.config.get('ml', {}))
        
        # Initialize controller
        controller_config = self.config.get('controller_config', 
                                           '../controller/config/policy.yaml')
        logger.info(f"Initializing controller with config: {controller_config}")
        self.controller = SchedulerController(controller_config)
        
        logger.info("Pipeline initialized successfully")
    
    def process_events_from_file(self, events_file: str, max_events: Optional[int] = None):
        """
        Process events from a CSV file (offline mode)
        
        Args:
            events_file: Path to events CSV
            max_events: Maximum number of events to process
        """
        import pandas as pd
        
        logger.info(f"Loading events from {events_file}")
        events_df = pd.read_csv(events_file)
        
        if max_events:
            events_df = events_df.head(max_events)
        
        logger.info(f"Processing {len(events_df)} events...")
        
        self.stats['start_time'] = time.time()
        
        for idx, row in events_df.iterrows():
            event = row.to_dict()
            self._process_event(event)
            
            # Print progress
            if (idx + 1) % 1000 == 0:
                logger.info(f"Processed {idx + 1}/{len(events_df)} events")
                self._print_stats()
        
        logger.info("Finished processing events")
        self._print_stats()
    
    def run_realtime(self, duration: Optional[int] = None):
        """
        Run in real-time mode (reading from collector)
        
        Args:
            duration: Optional duration in seconds
        """
        logger.info("Starting real-time pipeline...")
        
        self.running = True
        self.stats['start_time'] = time.time()
        
        # Start worker threads
        prediction_thread = threading.Thread(target=self._prediction_worker)
        prediction_thread.start()
        
        control_thread = threading.Thread(target=self._control_worker)
        control_thread.start()
        
        # Main loop - would read from collector in real implementation
        start_time = time.time()
        
        try:
            while self.running:
                # In real implementation, this would read from collector
                # For now, just sleep and check duration
                time.sleep(1)
                
                if duration and (time.time() - start_time) >= duration:
                    logger.info(f"Duration limit ({duration}s) reached")
                    break
                
                # Print periodic stats
                if int(time.time() - start_time) % 10 == 0:
                    self._print_stats()
        
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
        
        finally:
            self.running = False
            prediction_thread.join()
            control_thread.join()
            
            logger.info("Pipeline stopped")
            self._print_stats()
    
    def _process_event(self, event: Dict):
        """Process a single scheduling event"""
        # Feed event to predictor
        self.predictor.process_event(event)
        
        self.stats['events_processed'] += 1
        
        # Make predictions periodically
        if self.stats['events_processed'] % self.config.get('prediction_interval', 100) == 0:
            self._make_predictions()
    
    def _make_predictions(self):
        """Make predictions for active tasks"""
        # Get top priority tasks
        top_n = self.config.get('top_priority_tasks', 10)
        predictions = self.predictor.get_top_priority_tasks(n=top_n)
        
        if not predictions:
            return
        
        self.stats['predictions_made'] += len(predictions)
        
        # Apply predictions through controller
        results = self.controller.apply_predictions_batch(predictions)
        
        self.stats['actions_applied'] += results.get('applied', 0)
    
    def _prediction_worker(self):
        """Worker thread for making predictions"""
        logger.info("Prediction worker started")
        
        while self.running:
            try:
                self._make_predictions()
                time.sleep(self.config.get('prediction_interval_sec', 1))
            except Exception as e:
                logger.error(f"Error in prediction worker: {e}")
    
    def _control_worker(self):
        """Worker thread for applying control actions"""
        logger.info("Control worker started")
        
        while self.running:
            try:
                # Periodic cleanup and monitoring
                time.sleep(self.config.get('control_interval_sec', 5))
            except Exception as e:
                logger.error(f"Error in control worker: {e}")
    
    def _print_stats(self):
        """Print pipeline statistics"""
        elapsed = time.time() - self.stats['start_time'] if self.stats['start_time'] else 0
        
        logger.info("=" * 60)
        logger.info("PIPELINE STATISTICS")
        logger.info("=" * 60)
        logger.info(f"Events processed:    {self.stats['events_processed']}")
        logger.info(f"Predictions made:    {self.stats['predictions_made']}")
        logger.info(f"Actions applied:     {self.stats['actions_applied']}")
        logger.info(f"Elapsed time:        {elapsed:.1f}s")
        
        if elapsed > 0:
            logger.info(f"Events/sec:          {self.stats['events_processed'] / elapsed:.1f}")
        
        # Get component stats
        predictor_stats = self.predictor.get_statistics()
        controller_stats = self.controller.get_statistics()
        
        logger.info(f"\nPredictor: {predictor_stats}")
        logger.info(f"Controller: {controller_stats}")
        logger.info("=" * 60)
    
    def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up pipeline...")
        
        if self.controller:
            self.controller.cleanup()
        
        self._print_stats()


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info("Received shutdown signal")
    sys.exit(0)


def main():
    """Main entry point"""
    import argparse
    import yaml
    
    parser = argparse.ArgumentParser(description='ML Scheduler Pipeline')
    parser.add_argument('--config', required=True, help='Path to pipeline config')
    parser.add_argument('--mode', choices=['offline', 'realtime'], default='offline',
                       help='Pipeline mode')
    parser.add_argument('--events-file', help='Events file for offline mode')
    parser.add_argument('--duration', type=int, help='Duration in seconds')
    parser.add_argument('--max-events', type=int, help='Max events to process (offline)')
    
    args = parser.parse_args()
    
    # Load configuration
    with open(args.config, 'r') as f:
        config = yaml.safe_load(f)
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and run pipeline
    pipeline = SchedulerPipeline(config)
    
    try:
        pipeline.initialize()
        
        if args.mode == 'offline':
            if not args.events_file:
                logger.error("--events-file required for offline mode")
                return 1
            
            pipeline.process_events_from_file(args.events_file, args.max_events)
        
        else:  # realtime
            pipeline.run_realtime(args.duration)
    
    except Exception as e:
        logger.error(f"Pipeline error: {e}", exc_info=True)
        return 1
    
    finally:
        pipeline.cleanup()
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
