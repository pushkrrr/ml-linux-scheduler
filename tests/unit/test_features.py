"""
Unit tests for feature extraction
"""

import pytest
import pandas as pd
import numpy as np
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ml.features.utils import (
    extract_task_features,
    calculate_interarrival_time,
    normalize_features,
    fill_missing_values
)
from ml.features.sliding_window import SlidingWindow


class TestFeatureExtraction:
    
    @pytest.fixture
    def sample_events(self):
        """Create sample event data"""
        return pd.DataFrame({
            'timestamp': [1000, 2000, 3000, 4000, 5000],
            'event_type': ['SWITCH', 'WAKEUP', 'SWITCH', 'SWITCH', 'WAKEUP'],
            'cpu': [0, 1, 0, 1, 0],
            'prev_pid': [100, 0, 200, 100, 0],
            'prev_prio': [120, 0, 110, 120, 0],
            'next_pid': [200, 100, 100, 200, 200],
            'next_prio': [110, 120, 120, 110, 110],
            'prev_state': [0, 0, 0, 0, 0]
        })
    
    def test_extract_task_features(self, sample_events):
        """Test task feature extraction"""
        features = extract_task_features(sample_events, pid=100)
        
        assert 'pid' in features
        assert features['pid'] == 100
        assert 'num_switches' in features
        assert features['num_switches'] > 0
    
    def test_calculate_interarrival_time(self, sample_events):
        """Test inter-arrival time calculation"""
        iat_stats = calculate_interarrival_time(sample_events, group_by='next_pid')
        
        assert not iat_stats.empty
        assert 'iat_mean' in iat_stats.columns
        assert 'iat_std' in iat_stats.columns
    
    def test_normalize_features(self):
        """Test feature normalization"""
        df = pd.DataFrame({
            'pid': [1, 2, 3],
            'feature1': [10, 20, 30],
            'feature2': [100, 200, 300]
        })
        
        normalized, params = normalize_features(df, exclude_cols=['pid'])
        
        assert 'feature1' in params
        assert 'feature2' in params
        assert normalized['feature1'].mean() == pytest.approx(0, abs=1e-10)
    
    def test_fill_missing_values(self):
        """Test missing value filling"""
        df = pd.DataFrame({
            'feature1': [1.0, np.nan, 3.0],
            'feature2': [10.0, 20.0, np.nan]
        })
        
        filled = fill_missing_values(df, strategy='mean')
        
        assert not filled.isna().any().any()


class TestSlidingWindow:
    
    @pytest.fixture
    def sample_event(self):
        """Create sample event"""
        return {
            'timestamp': 1000,
            'event_type': 'SWITCH',
            'cpu': 0,
            'prev_pid': 100,
            'prev_prio': 120,
            'next_pid': 200,
            'next_prio': 110,
            'prev_state': 0
        }
    
    def test_window_creation(self):
        """Test sliding window creation"""
        window = SlidingWindow(window_size=10)
        
        assert len(window.events) == 0
        assert window.window_size == 10
    
    def test_add_event(self, sample_event):
        """Test adding events to window"""
        window = SlidingWindow(window_size=5)
        
        window.add_event(sample_event)
        
        assert len(window.events) == 1
    
    def test_window_overflow(self, sample_event):
        """Test window size limit"""
        window = SlidingWindow(window_size=3)
        
        for i in range(5):
            event = sample_event.copy()
            event['timestamp'] = 1000 + i
            window.add_event(event)
        
        assert len(window.events) == 3  # Should cap at window_size
    
    def test_get_features(self, sample_event):
        """Test feature extraction from window"""
        window = SlidingWindow(window_size=10)
        
        for i in range(5):
            event = sample_event.copy()
            event['timestamp'] = 1000 + i * 1000
            window.add_event(event)
        
        features = window.get_features()
        
        assert 'window_size' in features
        assert features['window_size'] == 5
        assert 'num_switches' in features


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
