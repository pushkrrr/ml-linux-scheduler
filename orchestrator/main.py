#!/usr/bin/env python3
"""
Main entry point for ML Scheduler
"""

import sys
import logging
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

from pipeline import SchedulerPipeline
import yaml

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='ML-Augmented User-Space Scheduler',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run in offline mode with collected events
  python main.py --config config.yaml --mode offline --events ../ml/data/raw/events.csv
  
  # Run in real-time mode for 60 seconds
  python main.py --config config.yaml --mode realtime --duration 60
        """
    )
    
    parser.add_argument('--config', default='config.yaml',
                       help='Path to configuration file')
    parser.add_argument('--mode', choices=['offline', 'realtime'], 
                       default='offline',
                       help='Operating mode')
    parser.add_argument('--events', help='Events file (offline mode)')
    parser.add_argument('--duration', type=int, 
                       help='Duration in seconds (realtime mode)')
    parser.add_argument('--max-events', type=int,
                       help='Maximum events to process (offline mode)')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load configuration
    try:
        with open(args.config, 'r') as f:
            config = yaml.safe_load(f)
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return 1
    
    logger.info("=" * 60)
    logger.info("ML-AUGMENTED USER-SPACE SCHEDULER")
    logger.info("=" * 60)
    logger.info(f"Mode: {args.mode}")
    logger.info(f"Config: {args.config}")
    logger.info("=" * 60)
    
    # Create pipeline
    pipeline = SchedulerPipeline(config)
    
    try:
        pipeline.initialize()
        
        if args.mode == 'offline':
            events_file = args.events or config.get('events_file', 
                                                    '../ml/data/raw/events.csv')
            logger.info(f"Processing events from: {events_file}")
            pipeline.process_events_from_file(events_file, args.max_events)
        
        else:  # realtime
            logger.info("Starting real-time mode...")
            pipeline.run_realtime(args.duration)
    
    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
    
    except Exception as e:
        logger.error(f"Pipeline error: {e}", exc_info=True)
        return 1
    
    finally:
        pipeline.cleanup()
    
    logger.info("Scheduler stopped")
    return 0


if __name__ == '__main__':
    sys.exit(main())
