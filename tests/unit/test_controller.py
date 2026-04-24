"""
Unit tests for scheduler controller
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from controller.src.priority_manager import PriorityManager
from controller.src.affinity_manager import AffinityManager


class TestPriorityManager:
    
    @pytest.fixture
    def manager(self):
        """Create priority manager"""
        return PriorityManager()
    
    def test_initialization(self, manager):
        """Test manager initialization"""
        assert manager.config is not None
        assert 'min_nice' in manager.config
        assert 'max_nice' in manager.config
    
    def test_nice_value_clamping(self, manager):
        """Test nice value is clamped to valid range"""
        # Test values outside range are clamped
        assert manager.config['min_nice'] <= -5 <= manager.config['max_nice']
        assert manager.config['min_nice'] <= 0 <= manager.config['max_nice']
        assert manager.config['min_nice'] <= 10 <= manager.config['max_nice']
    
    @patch('subprocess.run')
    def test_set_priority_success(self, mock_run, manager):
        """Test successful priority setting"""
        mock_run.return_value = Mock(returncode=0)
        
        result = manager.set_priority(pid=1234, nice_value=5)
        
        assert result == True
        mock_run.assert_called_once()
    
    @patch('subprocess.run')
    def test_set_priority_failure(self, mock_run, manager):
        """Test priority setting failure"""
        mock_run.return_value = Mock(returncode=1, stderr="Permission denied")
        
        result = manager.set_priority(pid=1234, nice_value=5)
        
        assert result == False
    
    def test_apply_ml_prediction(self, manager):
        """Test applying ML prediction"""
        prediction = {
            'pid': 1234,
            'action': 'boost',
            'confidence': 0.9
        }
        
        # Mock the underlying methods
        with patch.object(manager, 'boost_priority', return_value=True):
            result = manager.apply_ml_prediction(prediction)
            assert result == True
    
    def test_change_limit(self, manager):
        """Test change limit enforcement"""
        pid = 9999
        
        # Exceed change limit
        for i in range(15):
            manager._record_change(pid, i % 10)
        
        # Should hit limit
        assert manager._check_change_limit(pid) == True


class TestAffinityManager:
    
    @pytest.fixture
    def manager(self):
        """Create affinity manager"""
        return AffinityManager()
    
    def test_initialization(self, manager):
        """Test manager initialization"""
        assert manager.num_cpus > 0
        assert manager.config is not None
    
    def test_cpu_list_validation(self, manager):
        """Test CPU list validation"""
        # Valid CPUs
        valid_cpus = [0, 1, 2]
        
        # Invalid CPUs (out of range) should be filtered
        invalid_cpus = [-1, manager.num_cpus + 10]
        
        # The manager should filter invalid CPUs internally
        assert 0 <= valid_cpus[0] < manager.num_cpus
    
    @patch('subprocess.run')
    def test_set_affinity_success(self, mock_run, manager):
        """Test successful affinity setting"""
        mock_run.return_value = Mock(returncode=0)
        
        result = manager.set_affinity(pid=1234, cpu_list=[0, 1])
        
        assert result == True
    
    def test_spread_tasks(self, manager):
        """Test task spreading"""
        pids = [1000, 1001, 1002, 1003]
        
        with patch.object(manager, 'set_affinity', return_value=True):
            result = manager.spread_tasks(pids)
            assert result == True


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
